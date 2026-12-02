"""Instructor portal: dashboard, roster, and scoped CRUD for exams, grades and attendance."""
from flask import Blueprint, render_template, request, session

from crud import C, Field, Resource, ValidationError, today
from db import query
from helpers import (ATTENDANCE_STATUSES, EXAM_TYPES, current_semester_id, group_by_day, like_escape,
                     normalize_row, normalize_rows, semesters_opts)
from security import current_profile_id, role_required

bp = Blueprint("instructor", __name__, url_prefix="/instructor")
INSTRUCTOR_ONLY = [role_required("Instructor")]


def me():
    return current_profile_id()


def _my_scope():
    """Row-level security: only rows belonging to the logged-in instructor's courses."""
    return "t.InstructorID = %s", [me()]


# ----------------------------------------------------------------------------- lookups
def my_courses_opts():
    return [(r["CourseID"], f"{r['CourseID']} - {r['CourseName']}")
            for r in query("SELECT CourseID, CourseName FROM course WHERE InstructorID = %s ORDER BY CourseID", (me(),))]


def my_exams_opts():
    rows = query("""
        SELECT e.ExamID, e.ExamType, e.ExamDate, e.CourseID, c.CourseName
        FROM exam e JOIN course c ON c.CourseID = e.CourseID
        WHERE c.InstructorID = %s ORDER BY e.ExamDate, e.ExamID""", (me(),))
    return [{"value": r["ExamID"], "key": str(r["CourseID"]),
             "label": f"{r['ExamType']} - {r['CourseName']} ({r['ExamDate'] or 'no date'})"} for r in rows]


def my_students_opts():
    """Students actively enrolled in this instructor's courses; `groups` = their course IDs (for dependent selects)."""
    rows = query("""
        SELECT s.StudentID, s.Name, GROUP_CONCAT(DISTINCT e.CourseID ORDER BY e.CourseID SEPARATOR ' ') AS Courses
        FROM enrollment e
        JOIN student s ON s.StudentID = e.StudentID
        JOIN course c ON c.CourseID = e.CourseID
        WHERE c.InstructorID = %s AND e.Status = 'Enrolled'
        GROUP BY s.StudentID, s.Name ORDER BY s.Name""", (me(),))
    return [{"value": r["StudentID"], "label": f"{r['Name']} ({r['StudentID']})", "groups": r["Courses"]}
            for r in rows]


def _is_enrolled(cur, student_id, course_id):
    cur.execute("SELECT 1 FROM enrollment WHERE StudentID = %s AND CourseID = %s AND Status = 'Enrolled' LIMIT 1",
                (student_id, course_id))
    return bool(cur.fetchall())


# =============================================================================
# Dashboard
# =============================================================================
@bp.route("/")
@role_required("Instructor")
def dashboard():
    iid = me()
    profile = normalize_row(query("""
        SELECT i.InstructorID, i.Name, i.Email, d.DepartmentName, hd.DepartmentName AS HeadOf
        FROM instructor i
        LEFT JOIN department d ON d.DepartmentID = i.DepartmentID
        LEFT JOIN department hd ON hd.HeadInstructorID = i.InstructorID
        WHERE i.InstructorID = %s""", (iid,), one=True))
    courses = query("""
        SELECT c.CourseID, c.CourseName, c.CreditHours, d.DepartmentName,
               (SELECT COUNT(*) FROM enrollment e WHERE e.CourseID = c.CourseID AND e.Status = 'Enrolled') AS Enrolled,
               (SELECT COUNT(*) FROM exam x WHERE x.CourseID = c.CourseID) AS Exams,
               (SELECT COUNT(*) FROM schedule s WHERE s.CourseID = c.CourseID) AS Sessions
        FROM course c LEFT JOIN department d ON d.DepartmentID = c.DepartmentID
        WHERE c.InstructorID = %s ORDER BY c.CourseID""", (iid,))

    semester = request.args.get("semester", str(current_semester_id() or ""))
    params = [iid]
    sem_sql = ""
    if semester and semester != "all":
        sem_sql = " AND s.SemesterID = %s"
        params.append(semester)
    sessions = normalize_rows(query(f"""
        SELECT s.ScheduleID, s.Day, s.StartTime, s.EndTime, c.CourseID, c.CourseName,
               cl.RoomNumber, b.BuildingName, se.SemesterName
        FROM schedule s
        JOIN course c ON c.CourseID = s.CourseID
        LEFT JOIN class cl ON cl.ClassID = s.ClassID
        LEFT JOIN building b ON b.BuildingID = cl.BuildingID
        LEFT JOIN semester se ON se.SemesterID = s.SemesterID
        WHERE c.InstructorID = %s{sem_sql}
        ORDER BY FIELD(s.Day,'Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'), s.StartTime
    """, params))
    stats = query("""
        SELECT
          (SELECT COUNT(DISTINCT e.StudentID) FROM enrollment e JOIN course c ON c.CourseID = e.CourseID
             WHERE c.InstructorID = %s AND e.Status = 'Enrolled') AS students,
          (SELECT COUNT(*) FROM exam x JOIN course c ON c.CourseID = x.CourseID WHERE c.InstructorID = %s) AS exams,
          (SELECT COUNT(*) FROM grade g JOIN exam x ON x.ExamID = g.ExamID JOIN course c ON c.CourseID = x.CourseID
             WHERE c.InstructorID = %s) AS grades,
          (SELECT ROUND(AVG(g.Score), 1) FROM grade g JOIN exam x ON x.ExamID = g.ExamID
             JOIN course c ON c.CourseID = x.CourseID WHERE c.InstructorID = %s) AS avg_score,
          (SELECT ROUND(100 * AVG(a.Status IN ('Present','Late')), 1) FROM attendance a
             JOIN course c ON c.CourseID = a.CourseID WHERE c.InstructorID = %s) AS attendance_rate
    """, [iid] * 5, one=True)
    upcoming = normalize_rows(query("""
        SELECT e.ExamID, e.ExamType, e.ExamDate, e.TotalMarks, c.CourseName
        FROM exam e JOIN course c ON c.CourseID = e.CourseID
        WHERE c.InstructorID = %s AND e.ExamDate >= CURDATE() ORDER BY e.ExamDate LIMIT 5""", (iid,)))
    return render_template("instructor/dashboard.html", profile=profile, courses=courses,
                           week=group_by_day(sessions), sessions=sessions, stats=stats,
                           upcoming=upcoming, semesters=semesters_opts(), semester=semester)


# =============================================================================
# Roster (read-only, searchable)
# =============================================================================
@bp.route("/students")
@role_required("Instructor")
def roster():
    q = request.args.get("q", "").strip()[:100]
    course = request.args.get("course", "").strip()
    sql = """
        SELECT e.EnrollmentID, s.StudentID, s.Name, s.Email, c.CourseID, c.CourseName, se.SemesterName, e.Status,
               (SELECT ROUND(AVG(g.Score), 1) FROM grade g JOIN exam x ON x.ExamID = g.ExamID
                  WHERE g.StudentID = s.StudentID AND x.CourseID = c.CourseID) AS AvgScore,
               (SELECT COUNT(*) FROM attendance a WHERE a.StudentID = s.StudentID AND a.CourseID = c.CourseID) AS Sessions,
               (SELECT SUM(a.Status IN ('Present','Late')) FROM attendance a
                  WHERE a.StudentID = s.StudentID AND a.CourseID = c.CourseID) AS Attended
        FROM enrollment e
        JOIN student s ON s.StudentID = e.StudentID
        JOIN course c ON c.CourseID = e.CourseID
        JOIN semester se ON se.SemesterID = e.SemesterID
        WHERE c.InstructorID = %s"""
    params = [me()]
    if course:
        sql += " AND c.CourseID = %s"
        params.append(course)
    if q:
        like = f"%{like_escape(q)}%"
        sql += " AND (s.Name LIKE %s OR s.Email LIKE %s OR CAST(s.StudentID AS CHAR) LIKE %s OR c.CourseName LIKE %s)"
        params += [like] * 4
    sql += " ORDER BY c.CourseID, s.Name"
    rows = normalize_rows(query(sql, params))
    return render_template("instructor/roster.html", rows=rows, q=q, course=course, courses=my_courses_opts())


# =============================================================================
# Exams
# =============================================================================
def _exam_validate(cur, data, mode, row):
    if data.get("TotalMarks") is not None and data["TotalMarks"] <= 0:
        raise ValidationError("Total marks must be greater than zero.")


Resource(
    "exams", title="Exams", singular="Exam", table="exam", pk="ExamID", icon="file-earmark-text",
    subtitle="Create and manage exams for the courses you teach.",
    fields=[
        Field("ExamID", "Exam ID", "number", min=1, placeholder="Auto", col=4,
              help="Leave empty to auto-generate (MAX + 1)."),
        Field("CourseID", "Course", "select", required=True, options=my_courses_opts, col=8),
        Field("ExamType", "Exam Type", "select", required=True, options=EXAM_TYPES, col=4),
        Field("ExamDate", "Exam Date", "date", required=True, default=today, col=4),
        Field("TotalMarks", "Total Marks", "number", required=True, min=1, max=1000, default=100, col=4),
    ],
    base_sql="""
        SELECT e.ExamID, e.CourseID, c.CourseName, c.InstructorID, e.ExamDate, e.ExamType, e.TotalMarks,
               (SELECT COUNT(*) FROM grade g WHERE g.ExamID = e.ExamID) AS GradedCount,
               (SELECT ROUND(AVG(g.Score), 1) FROM grade g WHERE g.ExamID = e.ExamID) AS AvgScore
        FROM exam e JOIN course c ON c.CourseID = e.CourseID""",
    columns=[
        C("ExamID", "ID", "mono"), C("CourseName", "Course", "strong", sub="CourseID"),
        C("ExamType", "Type", "badge"), C("ExamDate", "Date", "date"), C("TotalMarks", "Total Marks", "count"),
        C("GradedCount", "Graded", "count"), C("AvgScore", "Avg. Score"),
    ],
    search=["ExamID", "CourseID", "CourseName", "ExamType", "ExamDate"],
    filters=[{"param": "course", "label": "All my courses", "column": "CourseID", "options": my_courses_opts},
             {"param": "type", "label": "Any type", "column": "ExamType", "options": EXAM_TYPES}],
    order_by="t.ExamDate DESC, t.ExamID", label_col="ExamType",
    scope=_my_scope, validate=_exam_validate,
    cascade=["DELETE FROM grade WHERE ExamID = %s"],
    cascade_label="Also delete all grades recorded for this exam",
).register(bp, INSTRUCTOR_ONLY)


# =============================================================================
# Grades
# =============================================================================
def _grade_validate(cur, data, mode, row):
    if mode == "add":
        cur.execute("SELECT CourseID FROM exam WHERE ExamID = %s", (data["ExamID"],))
        exam = cur.fetchone()
        if not exam or not _is_enrolled(cur, data["StudentID"], exam["CourseID"]):
            raise ValidationError("This student is not actively enrolled in the exam's course.")


Resource(
    "grades", title="Student Grades", singular="Grade", table="grade", pk="GradeID", icon="award",
    auto_increment=True, subtitle="Enter, update and search exam scores for students in your courses.",
    fields=[
        Field("ExamID", "Exam", "select", required=True, options=my_exams_opts, readonly_on_edit=True,
              display="ExamLabel", col=12),
        Field("StudentID", "Student", "select", required=True, options=my_students_opts, readonly_on_edit=True,
              display="StudentLabel", depends_on="ExamID", col=8,
              help="Only students enrolled in the selected exam's course are listed."),
        Field("Score", "Score", "number", required=True, step="0.01", min=0, max=100, col=4),
    ],
    base_sql="""
        SELECT g.GradeID, g.StudentID, s.Name AS StudentName,
               CONCAT(s.Name, ' (', s.StudentID, ')') AS StudentLabel,
               g.ExamID, e.ExamType, e.ExamDate, e.TotalMarks, e.CourseID, c.CourseName, c.InstructorID, g.Score,
               CONCAT(e.ExamType, ' - ', c.CourseName) AS ExamLabel
        FROM grade g
        JOIN exam e ON e.ExamID = g.ExamID
        JOIN course c ON c.CourseID = e.CourseID
        JOIN student s ON s.StudentID = g.StudentID""",
    columns=[
        C("GradeID", "ID", "mono"), C("StudentName", "Student", "person", sub="StudentID"),
        C("ExamLabel", "Exam", sub="ExamDate"), C("Score", "Score", "score", total="TotalMarks"),
    ],
    search=["GradeID", "StudentID", "StudentName", "CourseName", "ExamType", "Score"],
    filters=[{"param": "course", "label": "All my courses", "column": "CourseID", "options": my_courses_opts},
             {"param": "exam", "label": "All exams", "column": "ExamID", "options":
                 lambda: [(o["value"], o["label"]) for o in my_exams_opts()]}],
    order_by="t.ExamDate DESC, t.StudentName", label_col="StudentName",
    scope=_my_scope, validate=_grade_validate,
).register(bp, INSTRUCTOR_ONLY)


# =============================================================================
# Attendance
# =============================================================================
def _attendance_validate(cur, data, mode, row):
    student = data.get("StudentID") or (row and row["StudentID"])
    course = data.get("CourseID") or (row and row["CourseID"])
    if mode == "add" and not _is_enrolled(cur, student, course):
        raise ValidationError("This student is not actively enrolled in the selected course.")
    cur.execute("""SELECT AttendanceID FROM attendance
                   WHERE StudentID = %s AND CourseID = %s AND AttendanceDate = %s AND AttendanceID <> %s""",
                (student, course, data["AttendanceDate"], row["AttendanceID"] if row else -1))
    if cur.fetchall():
        raise ValidationError("Attendance for this student, course and date has already been recorded.")


Resource(
    "attendance", title="Attendance", singular="Attendance record", table="attendance", pk="AttendanceID",
    icon="calendar-check", auto_increment=True,
    subtitle="Record and maintain Present / Absent / Late attendance for your courses.",
    fields=[
        Field("CourseID", "Course", "select", required=True, options=my_courses_opts, readonly_on_edit=True,
              display="CourseLabel", col=12),
        Field("StudentID", "Student", "select", required=True, options=my_students_opts, readonly_on_edit=True,
              display="StudentLabel", depends_on="CourseID", col=12,
              help="Only students enrolled in the selected course are listed."),
        Field("AttendanceDate", "Date", "date", required=True, default=today, col=6),
        Field("Status", "Status", "select", required=True, options=ATTENDANCE_STATUSES, default="Present", col=6),
    ],
    base_sql="""
        SELECT a.AttendanceID, a.StudentID, s.Name AS StudentName,
               CONCAT(s.Name, ' (', s.StudentID, ')') AS StudentLabel,
               a.CourseID, c.CourseName, CONCAT(c.CourseID, ' - ', c.CourseName) AS CourseLabel,
               c.InstructorID, a.AttendanceDate, a.Status
        FROM attendance a
        JOIN student s ON s.StudentID = a.StudentID
        JOIN course c ON c.CourseID = a.CourseID""",
    columns=[
        C("AttendanceID", "ID", "mono"), C("StudentName", "Student", "person", sub="StudentID"),
        C("CourseName", "Course", sub="CourseID"), C("AttendanceDate", "Date", "date"),
        C("Status", "Status", "badge"),
    ],
    search=["AttendanceID", "StudentID", "StudentName", "CourseName", "Status", "AttendanceDate"],
    filters=[{"param": "course", "label": "All my courses", "column": "CourseID", "options": my_courses_opts},
             {"param": "status", "label": "Any status", "column": "Status", "options": ATTENDANCE_STATUSES}],
    order_by="t.AttendanceDate DESC, t.StudentName", label_col="StudentName",
    scope=_my_scope, validate=_attendance_validate,
).register(bp, INSTRUCTOR_ONLY)
