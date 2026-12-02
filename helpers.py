"""
helpers.py - formatting utilities, friendly database error messages and shared lookup queries.
"""
import datetime
import decimal
import re

from db import query

DAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
ENROLLMENT_STATUSES = ["Enrolled", "Withdrawn", "Completed"]
ATTENDANCE_STATUSES = ["Present", "Absent", "Late"]
EXAM_TYPES = ["Midterm", "Final", "Quiz", "Assignment", "Project", "Lab"]
ROLES = ["Admin", "Instructor", "Student"]


# ---------------------------------------------------------------------------
# Value formatting
# ---------------------------------------------------------------------------
def to_hhmm(value):
    """MySQL TIME columns come back as datetime.timedelta -> 'HH:MM'."""
    if value is None:
        return None
    if isinstance(value, datetime.timedelta):
        total = int(value.total_seconds())
        hours, rem = divmod(total, 3600)
        return f"{hours:02d}:{rem // 60:02d}"
    if isinstance(value, datetime.time):
        return value.strftime("%H:%M")
    return str(value)[:5]


def to_minutes(value):
    """'HH:MM' / timedelta -> minutes since midnight (for overlap checks)."""
    hhmm = to_hhmm(value)
    if not hhmm:
        return None
    h, m = hhmm.split(":")[:2]
    return int(h) * 60 + int(m)


def normalize_value(value):
    if isinstance(value, (datetime.timedelta, datetime.time)):
        return to_hhmm(value)
    if isinstance(value, datetime.datetime):
        return value.isoformat(sep=" ", timespec="minutes")
    if isinstance(value, datetime.date):
        return value.isoformat()
    if isinstance(value, decimal.Decimal):
        return format(value, "f")
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    if isinstance(value, set):
        return ",".join(sorted(value))
    return value


def normalize_row(row):
    return {k: normalize_value(v) for k, v in row.items()} if row else row


def normalize_rows(rows):
    return [normalize_row(r) for r in rows]


def like_escape(text):
    """Escape LIKE wildcards so user search text is matched literally."""
    return text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def humanize(name):
    """'HeadInstructorID' -> 'Head Instructor'."""
    name = re.sub(r"ID$", "", name or "")
    return re.sub(r"(?<!^)(?=[A-Z])", " ", name).strip() or "value"


def fmt_date(value, pattern="%d %b %Y"):
    if not value:
        return "—"
    if isinstance(value, str):
        try:
            value = datetime.date.fromisoformat(value[:10])
        except ValueError:
            return value
    return value.strftime(pattern)


def status_color(value):
    return {
        "present": "success", "absent": "danger", "late": "warning",
        "enrolled": "primary", "withdrawn": "secondary", "completed": "success",
        "admin": "danger", "instructor": "info", "student": "success",
        "current": "success", "upcoming": "info", "past": "secondary",
        "sha-256": "success", "plaintext": "warning",
        "midterm": "primary", "final": "danger", "quiz": "info",
        "assignment": "secondary", "project": "dark", "lab": "warning",
        "required": "primary", "elective": "secondary",
    }.get(str(value or "").strip().lower(), "light")


def initials(name):
    parts = [p for p in str(name or "").replace("-", " ").split() if p]
    if not parts:
        return "?"
    return (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()


def pct(part, whole):
    try:
        return round(100.0 * float(part) / float(whole), 1) if whole else 0.0
    except (TypeError, ValueError):
        return 0.0


# ---------------------------------------------------------------------------
# Friendly MySQL error messages
# ---------------------------------------------------------------------------
_KEY_MESSAGES = {
    "PRIMARY": "A record with this ID already exists. Leave the ID empty to auto-generate one.",
    "Email": "This email address is already used by another record or account.",
    "HeadInstructorID": "This instructor is already the head of another department.",
    "UserID": "This user account is already linked to another profile.",
    "Enrollment_index_0": "This student is already enrolled in that course for the selected semester.",
    "Grade_index_1": "A grade has already been recorded for this student in that exam.",
}

TABLE_LABELS = {
    "attendance": "attendance records", "enrollment": "enrollments", "grade": "grades",
    "exam": "exams", "schedule": "class schedules", "class": "classrooms", "course": "courses",
    "courseplan": "study plans", "courseplancourse": "study-plan course entries",
    "student": "students", "instructor": "instructors", "department": "departments",
    "users": "user accounts", "club": "clubs", "semester": "semesters", "building": "buildings",
}


def friendly_db_error(err):
    errno = getattr(err, "errno", None)
    msg = getattr(err, "msg", None) or str(err)
    if errno == 1062:
        m = re.search(r"Duplicate entry '(.*)' for key '(?:\w+\.)?(\w+)'", msg)
        if m:
            return _KEY_MESSAGES.get(m.group(2), f"The value '{m.group(1)}' already exists and must be unique.")
        return "This record already exists (duplicate value)."
    if errno in (1451, 1217):
        m = re.search(r"\(`[^`]+`\.`(\w+)`", msg)
        what = TABLE_LABELS.get(m.group(1), m.group(1)) if m else "other records"
        return f"This record cannot be deleted because existing {what} still reference it."
    if errno in (1452, 1216):
        m = re.search(r"FOREIGN KEY \(`(\w+)`\)", msg)
        return f"The selected {humanize(m.group(1)) if m else 'related record'} does not exist."
    if errno == 1406:
        m = re.search(r"column '(\w+)'", msg)
        return f"The value for {humanize(m.group(1)) if m else 'a field'} is too long."
    if errno in (1264, 1265, 1366):
        return "One of the values is invalid or out of range."
    if errno == 1048:
        m = re.search(r"Column '(\w+)'", msg)
        return f"{humanize(m.group(1)) if m else 'A required field'} is required."
    if errno in (2003, 2005, 2006, 2013, 2055):
        return "The database server is unreachable. Please try again shortly."
    return f"Database error: {msg}"


# ---------------------------------------------------------------------------
# Shared lookup queries (select options)
# ---------------------------------------------------------------------------
def departments_opts():
    return [(r["DepartmentID"], r["DepartmentName"])
            for r in query("SELECT DepartmentID, DepartmentName FROM department ORDER BY DepartmentName")]


def clubs_opts():
    return [(r["ClubID"], r["ClubName"]) for r in query("SELECT ClubID, ClubName FROM club ORDER BY ClubName")]


def semesters_opts():
    return [(r["SemesterID"], r["SemesterName"])
            for r in query("SELECT SemesterID, SemesterName FROM semester ORDER BY StartDate, SemesterID")]


def instructors_opts():
    return [(r["InstructorID"], r["Name"]) for r in query("SELECT InstructorID, Name FROM instructor ORDER BY Name")]


def courses_opts():
    return [(r["CourseID"], f"{r['CourseID']} - {r['CourseName']}")
            for r in query("SELECT CourseID, CourseName FROM course ORDER BY CourseID")]


def students_opts():
    return [(r["StudentID"], f"{r['Name']} ({r['StudentID']})")
            for r in query("SELECT StudentID, Name FROM student ORDER BY Name")]


def buildings_opts():
    return [(r["BuildingID"], r["BuildingName"])
            for r in query("SELECT BuildingID, BuildingName FROM building ORDER BY BuildingName")]


def classes_opts():
    rows = query(
        "SELECT c.ClassID, c.RoomNumber, c.Capacity, b.BuildingName FROM class c "
        "LEFT JOIN building b ON b.BuildingID = c.BuildingID ORDER BY c.RoomNumber"
    )
    return [(r["ClassID"], f"{r['RoomNumber']} - {r['BuildingName'] or 'No building'} (cap. {r['Capacity'] or '?'})")
            for r in rows]


def plans_opts():
    return [(r["PlanID"], r["PlanName"]) for r in query("SELECT PlanID, PlanName FROM courseplan ORDER BY PlanName")]


def current_semester_id():
    """Semester containing today; otherwise the next upcoming one; otherwise the latest."""
    row = query("SELECT SemesterID FROM semester WHERE CURDATE() BETWEEN StartDate AND EndDate "
                "ORDER BY StartDate LIMIT 1", one=True)
    if not row:
        row = query("SELECT SemesterID FROM semester WHERE StartDate > CURDATE() ORDER BY StartDate LIMIT 1", one=True)
    if not row:
        row = query("SELECT SemesterID FROM semester ORDER BY StartDate DESC LIMIT 1", one=True)
    return row["SemesterID"] if row else None


def group_by_day(sessions):
    """Group schedule rows (with a 'Day' key) into an ordered {day: [rows]} dict."""
    grouped = {d: [] for d in DAYS}
    for s in sessions:
        grouped.setdefault(s.get("Day") or "Unscheduled", []).append(s)
    return {d: v for d, v in grouped.items() if v or d in DAYS[:5]}

