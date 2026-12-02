"""Student portal: dashboard, club membership, course registration, schedule, grades and attendance."""
from datetime import date

import mysql.connector
from flask import Blueprint, flash, redirect, render_template, request, url_for

from db import query, transaction
from helpers import (ATTENDANCE_STATUSES, current_semester_id, departments_opts, friendly_db_error, group_by_day,
                     like_escape, normalize_row, normalize_rows, semesters_opts, to_minutes)
from security import current_profile_id, role_required

bp = Blueprint("student", __name__, url_prefix="/student")
STUDENT_STATUS_CHOICES = ["Enrolled", "Withdrawn"]


def me():
    return current_profile_id()


def _selected_semester():
    sem = request.values.get("semester", "").strip()
    valid = {str(v) for v, _ in semesters_opts()}
    if sem in valid:
        return sem
    cur = current_semester_id()
    return str(cur) if cur else ""


# =============================================================================
# Dashboard + club membership
# =============================================================================
@bp.route("/")
@role_required("Student")
def dashboard():
    sid = me()
    profile = normalize_row(query("""
        SELECT s.StudentID, s.Name, s.Email, s.DepartmentID, d.DepartmentName, s.ClubID, cb.ClubName, cb.Description
        FROM student s
        LEFT JOIN department d ON d.DepartmentID = s.DepartmentID
        LEFT JOIN club cb ON cb.ClubID = s.ClubID
        WHERE s.StudentID = %s""", (sid,), one=True))
    plan_courses = query("""
        SELECT p.PlanID, p.PlanName, pc.CourseID, c.CourseName, c.CreditHours, pc.RecommendedSemester, pc.IsRequired,
               (SELECT e.Status FROM enrollment e WHERE e.StudentID = %s AND e.CourseID = pc.CourseID
                  ORDER BY e.EnrollmentID DESC LIMIT 1) AS MyStatus
        FROM courseplan p
        JOIN courseplancourse pc ON pc.PlanID = p.PlanID
        JOIN course c ON c.CourseID = pc.CourseID
        WHERE p.DepartmentID = %s
        ORDER BY p.PlanID, pc.RecommendedSemester, pc.CourseID""", (sid, profile["DepartmentID"]))
    stats = query("""
        SELECT
          (SELECT COUNT(*) FROM enrollment e WHERE e.StudentID = %s AND e.Status = 'Enrolled') AS courses,
          (SELECT COALESCE(SUM(c.CreditHours), 0) FROM enrollment e JOIN course c ON c.CourseID = e.CourseID
             WHERE e.StudentID = %s AND e.Status = 'Enrolled') AS credits,
          (SELECT ROUND(AVG(g.Score), 1) FROM grade g WHERE g.StudentID = %s) AS avg_score,
          (SELECT ROUND(100 * AVG(a.Status IN ('Present','Late')), 1) FROM attendance a WHERE a.StudentID = %s)
             AS attendance_rate
    """, [sid] * 4, one=True)
    upcoming = normalize_rows(query("""
        SELECT x.ExamType, x.ExamDate, x.TotalMarks, c.CourseName
        FROM exam x JOIN course c ON c.CourseID = x.CourseID
        JOIN enrollment e ON e.CourseID = x.CourseID AND e.StudentID = %s AND e.Status = 'Enrolled'
        WHERE x.ExamDate >= CURDATE() GROUP BY x.ExamID, x.ExamType, x.ExamDate, x.TotalMarks, c.CourseName
        ORDER BY x.ExamDate LIMIT 5""", (sid,)))
    clubs = query("""SELECT cb.ClubID, cb.ClubName, cb.Description,
                            (SELECT COUNT(*) FROM student s WHERE s.ClubID = cb.ClubID) AS Members
                     FROM club cb ORDER BY cb.ClubName""")
    plans = {}
    for row in plan_courses:
        plans.setdefault(row["PlanName"], []).append(row)
    return render_template("student/dashboard.html", profile=profile, plans=plans, stats=stats,
                           upcoming=upcoming, clubs=clubs)


@bp.route("/club", methods=["POST"])
@role_required("Student")
def update_club():
    club = request.form.get("ClubID", "").strip()
    if club and not query("SELECT 1 FROM club WHERE ClubID = %s", (club,), one=True):
        flash("Please choose a valid club.", "warning")
        return redirect(url_for("student.dashboard"))
    try:
        with transaction() as cur:
            cur.execute("UPDATE student SET ClubID = %s WHERE StudentID = %s", (club or None, me()))
        flash("You joined the club successfully." if club else "You left your club.", "success")
    except mysql.connector.Error as exc:
        flash(friendly_db_error(exc), "danger")
    return redirect(url_for("student.dashboard"))


# =============================================================================
# Course registration
# =============================================================================
def _check_can_enroll(cur, student_id, course_id, semester_id, exclude_enrollment=None):
    """Raise ValueError with a user-friendly message if the enrollment is not allowed."""
    cur.execute("SELECT CourseName FROM course WHERE CourseID = %s", (course_id,))
    course = cur.fetchone()
    if not course:
        raise ValueError("The selected course does not exist.")
    cur.execute("SELECT SemesterName, EndDate FROM semester WHERE SemesterID = %s", (semester_id,))
    sem = cur.fetchone()
    if not sem:
        raise ValueError("The selected semester does not exist.")
    if sem["EndDate"] and sem["EndDate"] < date.today():
        raise ValueError(f"Registration for {sem['SemesterName']} is closed (the semester has ended).")

    # Capacity: smallest room used by this course in the semester.
    cur.execute("""SELECT MIN(cl.Capacity) AS cap FROM schedule s JOIN class cl ON cl.ClassID = s.ClassID
                   WHERE s.CourseID = %s AND s.SemesterID = %s""", (course_id, semester_id))
    cap = cur.fetchone()["cap"]
    if cap:
        cur.execute("""SELECT COUNT(*) AS n FROM enrollment WHERE CourseID = %s AND SemesterID = %s
                       AND Status = 'Enrolled' AND EnrollmentID <> %s""",
                    (course_id, semester_id, exclude_enrollment or -1))
        if cur.fetchone()["n"] >= cap:
            raise ValueError(f"'{course['CourseName']}' is full ({cap} seats).")

    # Time conflicts with the student's other active courses in the same semester.
    cur.execute("SELECT Day, StartTime, EndTime FROM schedule WHERE CourseID = %s AND SemesterID = %s",
                (course_id, semester_id))
    new_sessions = cur.fetchall()
    cur.execute("""
        SELECT c.CourseName, s.Day, s.StartTime, s.EndTime
        FROM enrollment e
        JOIN schedule s ON s.CourseID = e.CourseID AND s.SemesterID = e.SemesterID
        JOIN course c ON c.CourseID = e.CourseID
        WHERE e.StudentID = %s AND e.SemesterID = %s AND e.Status = 'Enrolled'
          AND e.CourseID <> %s AND e.EnrollmentID <> %s""",
                (student_id, semester_id, course_id, exclude_enrollment or -1))
    for other in cur.fetchall():
        for new in new_sessions:
            if (new["Day"] == other["Day"]
                    and to_minutes(new["StartTime"]) < to_minutes(other["EndTime"])
                    and to_minutes(other["StartTime"]) < to_minutes(new["EndTime"])):
                raise ValueError(f"Time conflict with '{other['CourseName']}' on {other['Day']}.")
    return course["CourseName"]


@bp.route("/registration")
@role_required("Student")
def register():
    sid = me()
    semester = _selected_semester()
    q = request.args.get("q", "").strip()[:100]
    dept = request.args.get("dept", "").strip()
    where, params = [], []
    if q:
        like = f"%{like_escape(q)}%"
        where.append("(c.CourseName LIKE %s OR CAST(c.CourseID AS CHAR) LIKE %s OR i.Name LIKE %s "
                     "OR d.DepartmentName LIKE %s)")
        params += [like] * 4
    if dept:
        where.append("c.DepartmentID = %s")
        params.append(dept)
    wsql = (" WHERE " + " AND ".join(where)) if where else ""
    courses = query(f"""
        SELECT c.CourseID, c.CourseName, c.CreditHours, d.DepartmentName, i.Name AS InstructorName,
               GROUP_CONCAT(DISTINCT CONCAT(s.Day, ' ', SUBSTRING(CAST(s.StartTime AS CHAR), 1, 5), '-',
                            SUBSTRING(CAST(s.EndTime AS CHAR), 1, 5)) SEPARATOR ' | ') AS Sessions,
               GROUP_CONCAT(DISTINCT CONCAT(cl.RoomNumber, ' - ', b.BuildingName) SEPARATOR ' | ') AS Rooms,
               MIN(cl.Capacity) AS Capacity,
               (SELECT COUNT(*) FROM enrollment e2 WHERE e2.CourseID = c.CourseID AND e2.SemesterID = %s
                  AND e2.Status = 'Enrolled') AS EnrolledCount,
               (SELECT e3.EnrollmentID FROM enrollment e3 WHERE e3.CourseID = c.CourseID AND e3.SemesterID = %s
                  AND e3.StudentID = %s) AS MyEnrollmentID,
               (SELECT e4.Status FROM enrollment e4 WHERE e4.CourseID = c.CourseID AND e4.SemesterID = %s
                  AND e4.StudentID = %s) AS MyStatus
        FROM course c
        LEFT JOIN department d ON d.DepartmentID = c.DepartmentID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID
        LEFT JOIN schedule s ON s.CourseID = c.CourseID AND s.SemesterID = %s
        LEFT JOIN class cl ON cl.ClassID = s.ClassID
        LEFT JOIN building b ON b.BuildingID = cl.BuildingID
        {wsql}
        GROUP BY c.CourseID, c.CourseName, c.CreditHours, d.DepartmentName, i.Name
        ORDER BY (Sessions IS NULL), c.CourseID""",
        [semester, semester, sid, semester, sid, semester] + params)

    mine = normalize_rows(query("""
        SELECT e.EnrollmentID, e.CourseID, c.CourseName, c.CreditHours, i.Name AS InstructorName,
               e.SemesterID, se.SemesterName, e.EnrollmentDate, e.Status
        FROM enrollment e
        JOIN course c ON c.CourseID = e.CourseID
        JOIN semester se ON se.SemesterID = e.SemesterID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID
        WHERE e.StudentID = %s AND e.SemesterID = %s ORDER BY e.CourseID""", (sid, semester)))
    credits = sum(m["CreditHours"] or 0 for m in mine if m["Status"] == "Enrolled")
    return render_template("student/register.html", courses=courses, mine=mine, credits=credits,
                           semester=semester, semesters=semesters_opts(), q=q, dept=dept,
                           departments=departments_opts(), status_choices=STUDENT_STATUS_CHOICES)


def _back_to_registration():
    semester = request.form.get("semester", "")
    return redirect(url_for("student.register", semester=semester) if semester else url_for("student.register"))


@bp.route("/enroll", methods=["POST"])
@role_required("Student")
def enroll():
    sid = me()
    course_id = request.form.get("CourseID", "").strip()
    semester_id = request.form.get("semester", "").strip()
    if not course_id.isdigit() or not semester_id.isdigit():
        flash("Please choose a course and semester.", "warning")
        return _back_to_registration()
    try:
        with transaction() as cur:
            cur.execute("SELECT EnrollmentID, Status FROM enrollment WHERE StudentID = %s AND CourseID = %s "
                        "AND SemesterID = %s", (sid, course_id, semester_id))
            existing = cur.fetchone()
            if existing and existing["Status"] == "Enrolled":
                raise ValueError("You are already enrolled in this course for that semester.")
            name = _check_can_enroll(cur, sid, course_id, semester_id,
                                     existing["EnrollmentID"] if existing else None)
            if existing:  # re-activate a withdrawn/completed record instead of violating the UNIQUE key
                cur.execute("UPDATE enrollment SET Status = 'Enrolled', EnrollmentDate = CURDATE() "
                            "WHERE EnrollmentID = %s", (existing["EnrollmentID"],))
            else:
                cur.execute("INSERT INTO enrollment (StudentID, CourseID, SemesterID, EnrollmentDate, Status) "
                            "VALUES (%s, %s, %s, CURDATE(), 'Enrolled')", (sid, course_id, semester_id))
        flash(f"Enrolled in '{name}' successfully.", "success")
    except ValueError as exc:
        flash(str(exc), "warning")
    except mysql.connector.Error as exc:
        flash(friendly_db_error(exc), "danger")
    return _back_to_registration()


@bp.route("/enrollments/<int:enrollment_id>/status", methods=["POST"])
@role_required("Student")
def update_enrollment(enrollment_id):
    sid = me()
    status = request.form.get("Status", "")
    if status not in STUDENT_STATUS_CHOICES:
        flash("Please choose a valid status.", "warning")
        return _back_to_registration()
    try:
        with transaction() as cur:
            cur.execute("SELECT EnrollmentID, CourseID, SemesterID, Status FROM enrollment "
                        "WHERE EnrollmentID = %s AND StudentID = %s", (enrollment_id, sid))
            row = cur.fetchone()
            if not row:
                raise ValueError("Enrollment not found.")
            if status == "Enrolled" and row["Status"] != "Enrolled":
                _check_can_enroll(cur, sid, row["CourseID"], row["SemesterID"], enrollment_id)
            cur.execute("UPDATE enrollment SET Status = %s WHERE EnrollmentID = %s AND StudentID = %s",
                        (status, enrollment_id, sid))
        flash(f"Enrollment status updated to {status}.", "success")
    except ValueError as exc:
        flash(str(exc), "warning")
    except mysql.connector.Error as exc:
        flash(friendly_db_error(exc), "danger")
    return _back_to_registration()


@bp.route("/enrollments/<int:enrollment_id>/drop", methods=["POST"])
@role_required("Student")
def drop_enrollment(enrollment_id):
    try:
        with transaction() as cur:
            cur.execute("SELECT c.CourseName FROM enrollment e JOIN course c ON c.CourseID = e.CourseID "
                        "WHERE e.EnrollmentID = %s AND e.StudentID = %s", (enrollment_id, me()))
            row = cur.fetchone()
            if not row:
                raise ValueError("Enrollment not found.")
            cur.execute("DELETE FROM enrollment WHERE EnrollmentID = %s AND StudentID = %s", (enrollment_id, me()))
        flash(f"Dropped '{row['CourseName']}'.", "success")
    except ValueError as exc:
        flash(str(exc), "warning")
    except mysql.connector.Error as exc:
        flash(friendly_db_error(exc), "danger")
    return _back_to_registration()


# =============================================================================
# Schedule / grades / attendance (searchable views)
# =============================================================================
@bp.route("/schedule")
@role_required("Student")
def schedule():
    semester = _selected_semester()
    q = request.args.get("q", "").strip()[:100]
    sql = """
        SELECT s.ScheduleID, s.Day, s.StartTime, s.EndTime, c.CourseID, c.CourseName, c.CreditHours,
               i.Name AS InstructorName, cl.RoomNumber, b.BuildingName, b.Location, se.SemesterName
        FROM enrollment e
        JOIN schedule s ON s.CourseID = e.CourseID AND s.SemesterID = e.SemesterID
        JOIN course c ON c.CourseID = e.CourseID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID
        LEFT JOIN class cl ON cl.ClassID = s.ClassID
        LEFT JOIN building b ON b.BuildingID = cl.BuildingID
        LEFT JOIN semester se ON se.SemesterID = s.SemesterID
        WHERE e.StudentID = %s AND e.Status = 'Enrolled' AND e.SemesterID = %s"""
    params = [me(), semester]
    if q:
        like = f"%{like_escape(q)}%"
        sql += (" AND (c.CourseName LIKE %s OR CAST(c.CourseID AS CHAR) LIKE %s OR s.Day LIKE %s "
                "OR i.Name LIKE %s OR cl.RoomNumber LIKE %s OR b.BuildingName LIKE %s)")
        params += [like] * 6
    sql += " ORDER BY FIELD(s.Day,'Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'), s.StartTime"
    sessions = normalize_rows(query(sql, params))
    return render_template("student/schedule.html", sessions=sessions, week=group_by_day(sessions),
                           semester=semester, semesters=semesters_opts(), q=q)


@bp.route("/grades")
@role_required("Student")
def grades():
    q = request.args.get("q", "").strip()[:100]
    sql = """
        SELECT g.GradeID, g.Score, x.ExamID, x.ExamType, x.ExamDate, x.TotalMarks, c.CourseID, c.CourseName,
               i.Name AS InstructorName
        FROM grade g
        JOIN exam x ON x.ExamID = g.ExamID
        JOIN course c ON c.CourseID = x.CourseID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID
        WHERE g.StudentID = %s"""
    params = [me()]
    if q:
        like = f"%{like_escape(q)}%"
        sql += " AND (c.CourseName LIKE %s OR CAST(c.CourseID AS CHAR) LIKE %s OR x.ExamType LIKE %s)"
        params += [like] * 3
    sql += " ORDER BY x.ExamDate DESC, c.CourseID"
    rows = normalize_rows(query(sql, params))
    scores = [float(r["Score"]) for r in rows if r["Score"] is not None]
    summary = {"count": len(rows), "avg": round(sum(scores) / len(scores), 1) if scores else None,
               "best": max(scores) if scores else None}
    return render_template("student/grades.html", rows=rows, q=q, summary=summary)


@bp.route("/attendance")
@role_required("Student")
def attendance():
    q = request.args.get("q", "").strip()[:100]
    status = request.args.get("status", "").strip()
    sql = """
        SELECT a.AttendanceID, a.AttendanceDate, a.Status, c.CourseID, c.CourseName, i.Name AS InstructorName
        FROM attendance a
        JOIN course c ON c.CourseID = a.CourseID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID
        WHERE a.StudentID = %s"""
    params = [me()]
    if status in ATTENDANCE_STATUSES:
        sql += " AND a.Status = %s"
        params.append(status)
    if q:
        like = f"%{like_escape(q)}%"
        sql += " AND (c.CourseName LIKE %s OR CAST(c.CourseID AS CHAR) LIKE %s OR CAST(a.AttendanceDate AS CHAR) LIKE %s)"
        params += [like] * 3
    sql += " ORDER BY a.AttendanceDate DESC"
    rows = normalize_rows(query(sql, params))
    per_course = query("""
        SELECT c.CourseID, c.CourseName, COUNT(*) AS Total,
               SUM(a.Status = 'Present') AS Present, SUM(a.Status = 'Late') AS Late, SUM(a.Status = 'Absent') AS Absent
        FROM attendance a JOIN course c ON c.CourseID = a.CourseID
        WHERE a.StudentID = %s GROUP BY c.CourseID, c.CourseName ORDER BY c.CourseID""", (me(),))
    return render_template("student/attendance.html", rows=rows, q=q, status=status,
                           statuses=ATTENDANCE_STATUSES, per_course=per_course)
