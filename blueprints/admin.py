"""Admin portal: dashboard + full Add / Update / Delete / Search for every core table."""
from flask import Blueprint, render_template, session

from crud import C, Field, Resource, ValidationError, today
from db import query, scalar
from helpers import (DAYS, ENROLLMENT_STATUSES, ROLES, buildings_opts, classes_opts, clubs_opts,
                     courses_opts, departments_opts, instructors_opts, normalize_rows, plans_opts,
                     semesters_opts, students_opts)
from security import role_required

bp = Blueprint("admin", __name__, url_prefix="/admin")
ADMIN_ONLY = [role_required("Admin")]


# =============================================================================
# Dashboard
# =============================================================================
@bp.route("/")
@role_required("Admin")
def dashboard():
    kpis = query("""
        SELECT (SELECT COUNT(*) FROM student)     AS students,
               (SELECT COUNT(*) FROM instructor)  AS instructors,
               (SELECT COUNT(*) FROM course)      AS courses,
               (SELECT COUNT(*) FROM department)  AS departments,
               (SELECT COUNT(*) FROM enrollment WHERE Status = 'Enrolled') AS active_enrollments,
               (SELECT COUNT(*) FROM club)        AS clubs,
               (SELECT COUNT(*) FROM users)       AS users,
               (SELECT COUNT(*) FROM schedule)    AS schedules,
               (SELECT COUNT(*) FROM class)       AS classrooms
    """, one=True)
    by_department = query("""
        SELECT d.DepartmentName,
               COUNT(DISTINCT s.StudentID) AS Students,
               (SELECT COUNT(*) FROM instructor i WHERE i.DepartmentID = d.DepartmentID) AS Instructors,
               (SELECT COUNT(*) FROM course c WHERE c.DepartmentID = d.DepartmentID) AS Courses
        FROM department d LEFT JOIN student s ON s.DepartmentID = d.DepartmentID
        GROUP BY d.DepartmentID, d.DepartmentName ORDER BY Students DESC, d.DepartmentName
    """)
    by_course = query("""
        SELECT c.CourseID, c.CourseName, COUNT(e.EnrollmentID) AS Enrolled
        FROM course c LEFT JOIN enrollment e ON e.CourseID = c.CourseID AND e.Status = 'Enrolled'
        GROUP BY c.CourseID, c.CourseName ORDER BY Enrolled DESC, c.CourseID LIMIT 6
    """)
    clubs = query("""
        SELECT cb.ClubName, COUNT(s.StudentID) AS Members
        FROM club cb LEFT JOIN student s ON s.ClubID = cb.ClubID
        GROUP BY cb.ClubID, cb.ClubName ORDER BY Members DESC, cb.ClubName
    """)
    recent = normalize_rows(query("""
        SELECT e.EnrollmentID, s.Name AS StudentName, c.CourseName, se.SemesterName, e.EnrollmentDate, e.Status
        FROM enrollment e JOIN student s ON s.StudentID = e.StudentID
        JOIN course c ON c.CourseID = e.CourseID JOIN semester se ON se.SemesterID = e.SemesterID
        ORDER BY e.EnrollmentID DESC LIMIT 6
    """))
    plaintext_pw = scalar("SELECT COUNT(*) FROM users WHERE Password NOT LIKE 'pbkdf2:sha256:600000$%'")
    return render_template("admin/dashboard.html", kpis=kpis, by_department=by_department,
                           by_course=by_course, clubs=clubs, recent=recent, plaintext_pw=plaintext_pw)


# =============================================================================
# Linked user-account helpers (students & instructors)
# =============================================================================
def _create_or_link_user(cur, email, pw_hash, role):
    """Create a `users` row for a new profile, or link an existing un-linked account with that e-mail."""
    cur.execute("SELECT UserID, Role FROM users WHERE Email = %s", (email,))
    existing = cur.fetchone()
    if existing:
        cur.execute("SELECT 1 FROM student WHERE UserID = %s UNION SELECT 1 FROM instructor WHERE UserID = %s",
                    (existing["UserID"], existing["UserID"]))
        if cur.fetchall() or existing["Role"] != role:
            raise ValidationError("This email already belongs to another login account.")
        if pw_hash:
            cur.execute("UPDATE users SET Password = %s WHERE UserID = %s", (pw_hash, existing["UserID"]))
        return existing["UserID"]
    if not pw_hash:
        raise ValidationError("A login password is required to create the linked user account.")
    cur.execute("INSERT INTO users (Email, Password, Role) VALUES (%s, %s, %s)", (email, pw_hash, role))
    return cur.lastrowid


def _profile_hooks(role):
    def before_insert(cur, data):
        data["UserID"] = _create_or_link_user(cur, data["Email"], data.get("Password"), role)

    def before_update(cur, row, data):
        if row.get("UserID"):
            cur.execute("UPDATE users SET Email = %s WHERE UserID = %s", (data["Email"], row["UserID"]))
            if data.get("Password"):
                cur.execute("UPDATE users SET Password = %s WHERE UserID = %s", (data["Password"], row["UserID"]))
        elif data.get("Password"):
            data["UserID"] = _create_or_link_user(cur, data["Email"], data["Password"], role)

    def after_delete(cur, row, _cascade):
        if row.get("UserID"):
            cur.execute("DELETE FROM users WHERE UserID = %s AND Role = %s", (row["UserID"], role))

    return before_insert, before_update, after_delete


def _id_field(name, label="ID"):
    return Field(name, label, "number", min=1, placeholder="Auto", col=4,
                 help="Leave empty to auto-generate (MAX + 1).")


# =============================================================================
# Students
# =============================================================================
_s_ins, _s_upd, _s_del = _profile_hooks("Student")
Resource(
    "students", title="Students", singular="Student", table="student", pk="StudentID", icon="mortarboard",
    subtitle="Student records linked to departments, clubs and login accounts.",
    fields=[
        Field("StudentID", "Student ID", "number", min=1, placeholder="e.g. 4480001 (auto if empty)", col=4),
        Field("Name", "Full Name", required=True, maxlength=100, col=8),
        Field("Email", "Email", "email", required=True, maxlength=100, col=6,
              help="Also used as the login e-mail."),
        Field("Password", "Login Password", "password", db=False, minlength=6, col=6,
              help="Required for new students (stored as SHA-256).",
              edit_help="Leave blank to keep the current password."),
        Field("DepartmentID", "Department", "select", options=departments_opts, col=6),
        Field("ClubID", "Club", "select", options=clubs_opts, col=6),
    ],
    extra_columns=["UserID"],
    base_sql="""
        SELECT s.StudentID, s.Name, s.Email, s.DepartmentID, d.DepartmentName, s.ClubID, cb.ClubName,
               s.UserID, u.Role AS AccountRole,
               (SELECT COUNT(*) FROM enrollment e WHERE e.StudentID = s.StudentID AND e.Status = 'Enrolled')
                   AS ActiveEnrollments
        FROM student s
        LEFT JOIN department d ON d.DepartmentID = s.DepartmentID
        LEFT JOIN club cb ON cb.ClubID = s.ClubID
        LEFT JOIN users u ON u.UserID = s.UserID""",
    columns=[
        C("StudentID", "ID", "mono"), C("Name", "Student", "person", sub="Email"),
        C("DepartmentName", "Department"), C("ClubName", "Club", "pill"),
        C("ActiveEnrollments", "Active Courses", "count"), C("UserID", "Login", "account"),
    ],
    search=["StudentID", "Name", "Email", "DepartmentName", "ClubName"],
    filters=[
        {"param": "dept", "label": "All departments", "column": "DepartmentID", "options": departments_opts},
        {"param": "club", "label": "All clubs", "column": "ClubID", "options": clubs_opts},
    ],
    order_by="t.StudentID", label_col="Name",
    cascade=["DELETE FROM grade WHERE StudentID = %s",
             "DELETE FROM attendance WHERE StudentID = %s",
             "DELETE FROM enrollment WHERE StudentID = %s"],
    cascade_label="Also delete this student's enrollments, grades and attendance",
    delete_note="The linked student login account will also be removed.",
    before_insert=_s_ins, before_update=_s_upd, after_delete=_s_del,
).register(bp, ADMIN_ONLY)


# =============================================================================
# Instructors
# =============================================================================
_i_ins, _i_upd, _i_del = _profile_hooks("Instructor")
Resource(
    "instructors", title="Instructors", singular="Instructor", table="instructor", pk="InstructorID",
    icon="person-badge", subtitle="Faculty members, their departments and login accounts.",
    fields=[
        _id_field("InstructorID", "Instructor ID"),
        Field("Name", "Full Name", required=True, maxlength=100, col=8),
        Field("Email", "Email", "email", required=True, maxlength=100, col=6, help="Also used as the login e-mail."),
        Field("Password", "Login Password", "password", db=False, minlength=6, col=6,
              help="Required for new instructors (stored as SHA-256).",
              edit_help="Leave blank to keep the current password."),
        Field("DepartmentID", "Department", "select", options=departments_opts, col=6),
    ],
    extra_columns=["UserID"],
    base_sql="""
        SELECT i.InstructorID, i.Name, i.Email, i.DepartmentID, d.DepartmentName, i.UserID,
               hd.DepartmentName AS HeadOf,
               (SELECT COUNT(*) FROM course c WHERE c.InstructorID = i.InstructorID) AS CourseCount
        FROM instructor i
        LEFT JOIN department d ON d.DepartmentID = i.DepartmentID
        LEFT JOIN department hd ON hd.HeadInstructorID = i.InstructorID""",
    columns=[
        C("InstructorID", "ID", "mono"), C("Name", "Instructor", "person", sub="Email"),
        C("DepartmentName", "Department"), C("HeadOf", "Head Of", "pill"),
        C("CourseCount", "Courses", "count"), C("UserID", "Login", "account"),
    ],
    search=["InstructorID", "Name", "Email", "DepartmentName"],
    filters=[{"param": "dept", "label": "All departments", "column": "DepartmentID", "options": departments_opts}],
    order_by="t.InstructorID", label_col="Name",
    cascade=["UPDATE course SET InstructorID = NULL WHERE InstructorID = %s"],
    cascade_label="Unassign this instructor from their courses",
    delete_note="Department-head links are cleared automatically and the linked login account is removed.",
    before_insert=_i_ins, before_update=_i_upd, after_delete=_i_del,
).register(bp, ADMIN_ONLY)


# =============================================================================
# Users
# =============================================================================
def _user_validate(cur, data, mode, row):
    if mode == "edit":
        if row["UserID"] == session.get("user_id") and data.get("Role") != "Admin":
            raise ValidationError("You cannot remove the Admin role from your own account.")
        if row.get("LinkedType") and data.get("Role") != row["LinkedType"]:
            raise ValidationError(f"This account is linked to a {row['LinkedType'].lower()} profile, "
                                  f"so its role must stay '{row['LinkedType']}'.")


def _user_after_update(cur, row, data):
    if data.get("Email") and data["Email"] != row["Email"]:
        cur.execute("UPDATE student SET Email = %s WHERE UserID = %s", (data["Email"], row["UserID"]))
        cur.execute("UPDATE instructor SET Email = %s WHERE UserID = %s", (data["Email"], row["UserID"]))


def _user_before_delete(cur, row, _cascade):
    if row["UserID"] == session.get("user_id"):
        raise ValidationError("You cannot delete the account you are currently signed in with.")


Resource(
    "users", title="User Accounts", singular="User account", table="users", pk="UserID", icon="shield-lock",
    auto_increment=True, subtitle="Login accounts and roles. New passwords are stored as PBKDF2 hashes.",
    fields=[
        Field("Email", "Email", "email", required=True, maxlength=100, col=6),
        Field("Role", "Role", "select", required=True, options=ROLES, col=6),
        Field("Password", "Password", "password", required=True, minlength=6, col=12,
              help="Stored as a salted PBKDF2 hash.", edit_help="Leave blank to keep the current password."),
    ],
    base_sql="""
        SELECT u.UserID, u.Email, u.Role,
               COALESCE(s.Name, i.Name) AS LinkedName,
               CASE WHEN s.StudentID IS NOT NULL THEN 'Student'
                    WHEN i.InstructorID IS NOT NULL THEN 'Instructor' END AS LinkedType,
               COALESCE(s.StudentID, i.InstructorID) AS LinkedID,
               CASE WHEN u.Password LIKE 'pbkdf2:sha256:600000$%' THEN 'PBKDF2' ELSE 'Legacy' END AS PasswordStorage
        FROM users u
        LEFT JOIN student s ON s.UserID = u.UserID
        LEFT JOIN instructor i ON i.UserID = u.UserID""",
    columns=[
        C("UserID", "ID", "mono"), C("Email", "Email", "strong"), C("Role", "Role", "badge"),
        C("LinkedName", "Linked Profile", "linked"), C("PasswordStorage", "Password Storage", "badge"),
    ],
    search=["UserID", "Email", "Role", "LinkedName"],
    filters=[{"param": "role", "label": "All roles", "column": "Role", "options": ROLES},
             {"param": "pw", "label": "Any storage", "column": "PasswordStorage",
              "options": ["PBKDF2", "Legacy"]}],
    order_by="t.UserID", label_col="Email",
    delete_note="A linked student/instructor profile is kept but unlinked (it will no longer be able to sign in).",
    validate=_user_validate, after_update=_user_after_update, before_delete=_user_before_delete,
).register(bp, ADMIN_ONLY)


# =============================================================================
# Departments
# =============================================================================
Resource(
    "departments", title="Departments", singular="Department", table="department", pk="DepartmentID",
    icon="diagram-3", subtitle="Academic departments and their head instructors.",
    fields=[
        _id_field("DepartmentID", "Department ID"),
        Field("DepartmentName", "Department Name", required=True, maxlength=100, col=8),
        Field("HeadInstructorID", "Head Instructor", "select", options=instructors_opts, col=12,
              help="Each instructor can head at most one department."),
    ],
    base_sql="""
        SELECT d.DepartmentID, d.DepartmentName, d.HeadInstructorID, i.Name AS HeadName,
               (SELECT COUNT(*) FROM student s WHERE s.DepartmentID = d.DepartmentID) AS StudentCount,
               (SELECT COUNT(*) FROM instructor x WHERE x.DepartmentID = d.DepartmentID) AS InstructorCount,
               (SELECT COUNT(*) FROM course c WHERE c.DepartmentID = d.DepartmentID) AS CourseCount
        FROM department d LEFT JOIN instructor i ON i.InstructorID = d.HeadInstructorID""",
    columns=[
        C("DepartmentID", "ID", "mono"), C("DepartmentName", "Department", "strong"),
        C("HeadName", "Head Instructor"), C("StudentCount", "Students", "count"),
        C("InstructorCount", "Instructors", "count"), C("CourseCount", "Courses", "count"),
    ],
    search=["DepartmentID", "DepartmentName", "HeadName"],
    order_by="t.DepartmentID", label_col="DepartmentName",
    cascade=["UPDATE student SET DepartmentID = NULL WHERE DepartmentID = %s",
             "UPDATE instructor SET DepartmentID = NULL WHERE DepartmentID = %s",
             "UPDATE course SET DepartmentID = NULL WHERE DepartmentID = %s",
             "UPDATE courseplan SET DepartmentID = NULL WHERE DepartmentID = %s"],
    cascade_label="Unlink students, instructors, courses and study plans from this department",
).register(bp, ADMIN_ONLY)


# =============================================================================
# Courses
# =============================================================================
Resource(
    "courses", title="Courses", singular="Course", table="course", pk="CourseID", icon="journal-bookmark",
    subtitle="Course catalogue with departments, credit hours and assigned instructors.",
    fields=[
        Field("CourseID", "Course ID", "number", min=1, placeholder="e.g. 111 (auto if empty)", col=4),
        Field("CourseName", "Course Name", required=True, maxlength=100, col=8),
        Field("CreditHours", "Credit Hours", "number", required=True, min=1, max=12, default=3, col=4),
        Field("DepartmentID", "Department", "select", options=departments_opts, col=4),
        Field("InstructorID", "Instructor", "select", options=instructors_opts, col=4),
    ],
    base_sql="""
        SELECT c.CourseID, c.CourseName, c.CreditHours, c.DepartmentID, d.DepartmentName,
               c.InstructorID, i.Name AS InstructorName,
               (SELECT COUNT(*) FROM enrollment e WHERE e.CourseID = c.CourseID AND e.Status = 'Enrolled') AS Enrolled,
               (SELECT COUNT(*) FROM schedule s WHERE s.CourseID = c.CourseID) AS Sessions
        FROM course c
        LEFT JOIN department d ON d.DepartmentID = c.DepartmentID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID""",
    columns=[
        C("CourseID", "ID", "mono"), C("CourseName", "Course", "strong"), C("CreditHours", "Credits", "count"),
        C("DepartmentName", "Department"), C("InstructorName", "Instructor"),
        C("Enrolled", "Enrolled", "count"), C("Sessions", "Sessions", "count"),
    ],
    search=["CourseID", "CourseName", "DepartmentName", "InstructorName"],
    filters=[{"param": "dept", "label": "All departments", "column": "DepartmentID", "options": departments_opts},
             {"param": "inst", "label": "All instructors", "column": "InstructorID", "options": instructors_opts}],
    order_by="t.CourseID", label_col="CourseName",
    cascade=["DELETE FROM grade WHERE ExamID IN (SELECT ExamID FROM exam WHERE CourseID = %s)",
             "DELETE FROM exam WHERE CourseID = %s",
             "DELETE FROM attendance WHERE CourseID = %s",
             "DELETE FROM enrollment WHERE CourseID = %s",
             "DELETE FROM schedule WHERE CourseID = %s",
             "DELETE FROM courseplancourse WHERE CourseID = %s"],
    cascade_label="Also delete schedules, enrollments, exams, grades, attendance and study-plan entries",
).register(bp, ADMIN_ONLY)


# =============================================================================
# Study plans (courseplan) & plan courses (courseplancourse)
# =============================================================================
Resource(
    "plans", title="Study Plans", singular="Study plan", table="courseplan", pk="PlanID", icon="list-check",
    subtitle="Department study plans. Add courses to a plan under Plan Courses.",
    fields=[
        _id_field("PlanID", "Plan ID"),
        Field("PlanName", "Plan Name", required=True, maxlength=100, col=8),
        Field("DepartmentID", "Department", "select", options=departments_opts, col=12),
        Field("Description", "Description", "textarea", maxlength=255, col=12),
    ],
    base_sql="""
        SELECT p.PlanID, p.PlanName, p.Description, p.DepartmentID, d.DepartmentName,
               COUNT(pc.CourseID) AS CourseCount, COALESCE(SUM(c.CreditHours), 0) AS TotalCredits
        FROM courseplan p
        LEFT JOIN department d ON d.DepartmentID = p.DepartmentID
        LEFT JOIN courseplancourse pc ON pc.PlanID = p.PlanID
        LEFT JOIN course c ON c.CourseID = pc.CourseID
        GROUP BY p.PlanID, p.PlanName, p.Description, p.DepartmentID, d.DepartmentName""",
    columns=[
        C("PlanID", "ID", "mono"), C("PlanName", "Plan", "person", sub="Description", avatar=False),
        C("DepartmentName", "Department"), C("CourseCount", "Courses", "count"),
        C("TotalCredits", "Credit Hours", "count"),
    ],
    search=["PlanID", "PlanName", "Description", "DepartmentName"],
    filters=[{"param": "dept", "label": "All departments", "column": "DepartmentID", "options": departments_opts}],
    order_by="t.PlanID", label_col="PlanName",
    cascade=["DELETE FROM courseplancourse WHERE PlanID = %s"],
    cascade_label="Also remove all courses from this plan",
).register(bp, ADMIN_ONLY)

Resource(
    "plancourses", title="Plan Courses", singular="Plan course", table="courseplancourse",
    pk=["PlanID", "CourseID"], icon="card-checklist",
    subtitle="Courses inside each study plan, with recommended semester and required/elective flag.",
    fields=[
        Field("PlanID", "Study Plan", "select", required=True, options=plans_opts, readonly_on_edit=True,
              display="PlanName", col=6),
        Field("CourseID", "Course", "select", required=True, options=courses_opts, readonly_on_edit=True,
              display="CourseLabel", col=6),
        Field("RecommendedSemester", "Recommended Semester", "number", min=1, max=12, default=1, col=6),
        Field("IsRequired", "Required course", "checkbox", default=1, col=6),
    ],
    base_sql="""
        SELECT pc.PlanID, p.PlanName, pc.CourseID, c.CourseName,
               CONCAT(c.CourseID, ' - ', c.CourseName) AS CourseLabel, c.CreditHours,
               pc.RecommendedSemester, pc.IsRequired,
               CASE WHEN pc.IsRequired = 1 THEN 'Required' ELSE 'Elective' END AS RequiredLabel
        FROM courseplancourse pc
        JOIN courseplan p ON p.PlanID = pc.PlanID
        JOIN course c ON c.CourseID = pc.CourseID""",
    columns=[
        C("PlanName", "Study Plan", "strong"), C("CourseLabel", "Course"), C("CreditHours", "Credits", "count"),
        C("RecommendedSemester", "Rec. Semester", "count"), C("RequiredLabel", "Type", "badge"),
    ],
    search=["PlanName", "CourseID", "CourseName", "RequiredLabel"],
    filters=[{"param": "plan", "label": "All plans", "column": "PlanID", "options": plans_opts}],
    order_by="t.PlanID, t.RecommendedSemester, t.CourseID", label_col="CourseLabel", per_page=20,
).register(bp, ADMIN_ONLY)


# =============================================================================
# Enrollments
# =============================================================================
Resource(
    "enrollments", title="Enrollments", singular="Enrollment", table="enrollment", pk="EnrollmentID",
    icon="person-check", auto_increment=True, subtitle="Student course registrations per semester.",
    fields=[
        Field("StudentID", "Student", "select", required=True, options=students_opts, col=12),
        Field("CourseID", "Course", "select", required=True, options=courses_opts, col=6),
        Field("SemesterID", "Semester", "select", required=True, options=semesters_opts, col=6),
        Field("EnrollmentDate", "Enrollment Date", "date", default=today, col=6),
        Field("Status", "Status", "select", required=True, options=ENROLLMENT_STATUSES, default="Enrolled", col=6),
    ],
    base_sql="""
        SELECT e.EnrollmentID, e.StudentID, s.Name AS StudentName, e.CourseID, c.CourseName,
               e.SemesterID, se.SemesterName, e.EnrollmentDate, e.Status
        FROM enrollment e
        JOIN student s ON s.StudentID = e.StudentID
        JOIN course c ON c.CourseID = e.CourseID
        JOIN semester se ON se.SemesterID = e.SemesterID""",
    columns=[
        C("EnrollmentID", "ID", "mono"), C("StudentName", "Student", "person", sub="StudentID"),
        C("CourseName", "Course", sub="CourseID"), C("SemesterName", "Semester"),
        C("EnrollmentDate", "Date", "date"), C("Status", "Status", "badge"),
    ],
    search=["EnrollmentID", "StudentID", "StudentName", "CourseID", "CourseName", "Status"],
    filters=[{"param": "sem", "label": "All semesters", "column": "SemesterID", "options": semesters_opts},
             {"param": "course", "label": "All courses", "column": "CourseID", "options": courses_opts},
             {"param": "status", "label": "Any status", "column": "Status", "options": ENROLLMENT_STATUSES}],
    order_by="t.EnrollmentID DESC", label_col="StudentName",
).register(bp, ADMIN_ONLY)


# =============================================================================
# Schedules
# =============================================================================
def _schedule_validate(cur, data, mode, row):
    if data["StartTime"] >= data["EndTime"]:
        raise ValidationError("End time must be after start time.")
    if data.get("ClassID"):
        cur.execute("""
            SELECT s.ScheduleID, c.CourseName FROM schedule s JOIN course c ON c.CourseID = s.CourseID
            WHERE s.ClassID = %s AND s.SemesterID = %s AND s.Day = %s
              AND s.StartTime < %s AND s.EndTime > %s AND s.ScheduleID <> %s
        """, (data["ClassID"], data["SemesterID"], data["Day"], data["EndTime"], data["StartTime"],
              row["ScheduleID"] if row else -1))
        clash = cur.fetchone()
        if clash:
            raise ValidationError(f"Room conflict: this classroom is already booked for "
                                  f"'{clash['CourseName']}' (schedule #{clash['ScheduleID']}) at that time.")


Resource(
    "schedules", title="Schedules", singular="Schedule", table="schedule", pk="ScheduleID", icon="calendar-week",
    subtitle="Weekly class sessions: course, classroom, semester, day and time.",
    fields=[
        _id_field("ScheduleID", "Schedule ID"),
        Field("CourseID", "Course", "select", required=True, options=courses_opts, col=8),
        Field("SemesterID", "Semester", "select", required=True, options=semesters_opts, col=6),
        Field("ClassID", "Classroom", "select", options=classes_opts, col=6),
        Field("Day", "Day", "select", required=True, options=DAYS, col=4),
        Field("StartTime", "Start Time", "time", required=True, default="08:00", col=4),
        Field("EndTime", "End Time", "time", required=True, default="09:30", col=4),
    ],
    base_sql="""
        SELECT sc.ScheduleID, sc.CourseID, c.CourseName, i.Name AS InstructorName, sc.ClassID, cl.RoomNumber,
               b.BuildingID, b.BuildingName, sc.SemesterID, se.SemesterName, sc.Day, sc.StartTime, sc.EndTime,
               FIELD(sc.Day, 'Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday') AS DayOrder
        FROM schedule sc
        LEFT JOIN course c ON c.CourseID = sc.CourseID
        LEFT JOIN instructor i ON i.InstructorID = c.InstructorID
        LEFT JOIN class cl ON cl.ClassID = sc.ClassID
        LEFT JOIN building b ON b.BuildingID = cl.BuildingID
        LEFT JOIN semester se ON se.SemesterID = sc.SemesterID""",
    columns=[
        C("ScheduleID", "ID", "mono"), C("CourseName", "Course", "strong", sub="InstructorName"),
        C("Day", "Day", "pill"), C("StartTime", "Time", "timerange", end="EndTime"),
        C("RoomNumber", "Room", sub="BuildingName"), C("SemesterName", "Semester"),
    ],
    search=["ScheduleID", "CourseID", "CourseName", "InstructorName", "Day", "RoomNumber", "BuildingName"],
    filters=[{"param": "sem", "label": "All semesters", "column": "SemesterID", "options": semesters_opts},
             {"param": "day", "label": "Any day", "column": "Day", "options": DAYS},
             {"param": "bld", "label": "All buildings", "column": "BuildingID", "options": buildings_opts}],
    order_by="t.SemesterID, t.DayOrder, t.StartTime", label_col="CourseName",
    validate=_schedule_validate,
).register(bp, ADMIN_ONLY)


# =============================================================================
# Buildings & classrooms
# =============================================================================
Resource(
    "buildings", title="Buildings", singular="Building", table="building", pk="BuildingID", icon="building",
    subtitle="Campus buildings that host classrooms.",
    fields=[
        _id_field("BuildingID", "Building ID"),
        Field("BuildingName", "Building Name", required=True, maxlength=100, col=8),
        Field("Location", "Location", maxlength=100, col=12),
    ],
    base_sql="""
        SELECT b.BuildingID, b.BuildingName, b.Location,
               (SELECT COUNT(*) FROM class c WHERE c.BuildingID = b.BuildingID) AS RoomCount,
               (SELECT COALESCE(SUM(c.Capacity), 0) FROM class c WHERE c.BuildingID = b.BuildingID) AS TotalCapacity
        FROM building b""",
    columns=[
        C("BuildingID", "ID", "mono"), C("BuildingName", "Building", "strong"), C("Location", "Location"),
        C("RoomCount", "Classrooms", "count"), C("TotalCapacity", "Total Seats", "count"),
    ],
    search=["BuildingID", "BuildingName", "Location"],
    order_by="t.BuildingID", label_col="BuildingName",
    cascade=["UPDATE schedule SET ClassID = NULL WHERE ClassID IN (SELECT ClassID FROM class WHERE BuildingID = %s)",
             "DELETE FROM class WHERE BuildingID = %s"],
    cascade_label="Also delete its classrooms (schedules using them become room-less)",
).register(bp, ADMIN_ONLY)

Resource(
    "classes", title="Classrooms", singular="Classroom", table="class", pk="ClassID", icon="door-open",
    subtitle="Rooms, capacities and the building they belong to.",
    fields=[
        _id_field("ClassID", "Class ID"),
        Field("RoomNumber", "Room Number", required=True, maxlength=20, col=4),
        Field("Capacity", "Capacity", "number", min=1, max=1000, col=4),
        Field("BuildingID", "Building", "select", required=True, options=buildings_opts, col=12),
    ],
    base_sql="""
        SELECT c.ClassID, c.RoomNumber, c.Capacity, c.BuildingID, b.BuildingName,
               (SELECT COUNT(*) FROM schedule s WHERE s.ClassID = c.ClassID) AS Sessions
        FROM class c LEFT JOIN building b ON b.BuildingID = c.BuildingID""",
    columns=[
        C("ClassID", "ID", "mono"), C("RoomNumber", "Room", "strong"), C("BuildingName", "Building"),
        C("Capacity", "Capacity", "count"), C("Sessions", "Weekly Sessions", "count"),
    ],
    search=["ClassID", "RoomNumber", "BuildingName"],
    filters=[{"param": "bld", "label": "All buildings", "column": "BuildingID", "options": buildings_opts}],
    order_by="t.ClassID", label_col="RoomNumber",
    cascade=["UPDATE schedule SET ClassID = NULL WHERE ClassID = %s"],
    cascade_label="Remove this room from any schedules that use it",
).register(bp, ADMIN_ONLY)


# =============================================================================
# Semesters
# =============================================================================
def _semester_validate(cur, data, mode, row):
    if data.get("StartDate") and data.get("EndDate") and data["StartDate"] >= data["EndDate"]:
        raise ValidationError("End date must be after the start date.")


Resource(
    "semesters", title="Semesters", singular="Semester", table="semester", pk="SemesterID", icon="calendar3",
    subtitle="Academic terms used by schedules and enrollments.",
    fields=[
        _id_field("SemesterID", "Semester ID"),
        Field("SemesterName", "Semester Name", required=True, maxlength=50, col=8),
        Field("StartDate", "Start Date", "date", required=True, col=6),
        Field("EndDate", "End Date", "date", required=True, col=6),
    ],
    base_sql="""
        SELECT s.SemesterID, s.SemesterName, s.StartDate, s.EndDate,
               CASE WHEN CURDATE() BETWEEN s.StartDate AND s.EndDate THEN 'Current'
                    WHEN CURDATE() < s.StartDate THEN 'Upcoming' ELSE 'Past' END AS Phase,
               (SELECT COUNT(*) FROM enrollment e WHERE e.SemesterID = s.SemesterID) AS Enrollments,
               (SELECT COUNT(*) FROM schedule x WHERE x.SemesterID = s.SemesterID) AS Sessions
        FROM semester s""",
    columns=[
        C("SemesterID", "ID", "mono"), C("SemesterName", "Semester", "strong"), C("StartDate", "Starts", "date"),
        C("EndDate", "Ends", "date"), C("Phase", "Status", "badge"),
        C("Enrollments", "Enrollments", "count"), C("Sessions", "Sessions", "count"),
    ],
    search=["SemesterID", "SemesterName", "Phase"],
    order_by="t.StartDate", label_col="SemesterName",
    cascade=["DELETE FROM enrollment WHERE SemesterID = %s", "DELETE FROM schedule WHERE SemesterID = %s"],
    cascade_label="Also delete this semester's enrollments and schedules",
    validate=_semester_validate,
).register(bp, ADMIN_ONLY)


# =============================================================================
# Clubs
# =============================================================================
Resource(
    "clubs", title="Clubs", singular="Club", table="club", pk="ClubID", icon="people",
    subtitle="Student clubs and their membership.",
    fields=[
        _id_field("ClubID", "Club ID"),
        Field("ClubName", "Club Name", required=True, maxlength=100, col=8),
        Field("Description", "Description", "textarea", maxlength=255, col=12),
    ],
    base_sql="""
        SELECT cb.ClubID, cb.ClubName, cb.Description,
               (SELECT COUNT(*) FROM student s WHERE s.ClubID = cb.ClubID) AS Members
        FROM club cb""",
    columns=[
        C("ClubID", "ID", "mono"), C("ClubName", "Club", "person", sub="Description", avatar=False),
        C("Members", "Members", "count"),
    ],
    search=["ClubID", "ClubName", "Description"],
    order_by="t.ClubID", label_col="ClubName",
    cascade=["UPDATE student SET ClubID = NULL WHERE ClubID = %s"],
    cascade_label="Remove all members from this club first",
).register(bp, ADMIN_ONLY)

