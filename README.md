# University Management System

A Flask + MySQL (`universitydb`) + Bootstrap 5 web application with three role-based portals:
**Admin**, **Instructor** and **Student**.

## Quick start (Windows / PowerShell)

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
# edit .env if your MySQL credentials differ
.\venv\Scripts\python.exe app.py
```

Then open http://127.0.0.1:5000. A health check is available at http://127.0.0.1:5000/health.

### Demo accounts (local testing only)

| Role       | Email                  | Password      |
|------------|------------------------|---------------|
| Admin      | admin@university.edu   | `admin123`    |
| Instructor | mgzahrani@uqu.edu.sa   | `Murdi#4421!` |
| Student    | s4441594@uqu.edu.sa    | `123456`      |

## Project structure

```
app.py              Flask app factory, navigation, error handlers, security headers
db.py               MySQL connection pool + query/transaction/next_id helpers (.env driven)
security.py         Salted PBKDF2 password check, RBAC decorators, CSRF
crud.py             Declarative CRUD engine (list/search/filter/paginate + add/update/delete)
helpers.py          Formatting, friendly MySQL error messages, shared lookups
blueprints/
  auth.py           Login / logout
  admin.py          Dashboard + Students, Instructors, Users, Departments, Courses, Study Plans,
                    Plan Courses, Enrollments, Schedules, Buildings, Classrooms, Semesters, Clubs
  instructor.py     Dashboard, roster, Exams / Grades / Attendance (scoped to own courses)
  student.py        Dashboard + club, Course Registration, Schedule, Grades, Attendance
templates/          Jinja2 templates (base layout, generic crud.html, portal pages)
static/             CSS + JS (modal population, dependent selects, validation)
```

## Key behaviours

* **Passwords** - salted PBKDF2-HMAC-SHA256 (600,000 iterations). Legacy accounts require migration or a password reset.
* **RBAC** - `@role_required('Admin' | 'Instructor' | 'Student')` on every route; instructors
  only see/modify exams, grades and attendance of their own courses (row-level scope + option whitelists).
* **IDs** - tables without `AUTO_INCREMENT` accept a manual ID or compute `COALESCE(MAX(id),0)+1`
  inside the insert transaction.
* **Safe deletes** - foreign-key violations are caught and shown as friendly alerts. Where it makes sense
  the delete dialog offers an opt-in "also remove/unlink dependent records" checkbox executed in one transaction.
* **Security** - parameterised SQL everywhere, CSRF tokens on all POST forms, session fixation protection,
  HttpOnly/SameSite cookies, basic security headers.

For production, set a strong `SECRET_KEY` in `.env` and serve with a WSGI server (e.g. `waitress-serve app:app`).

## Deploying to Railway (zero-touch)

1. Push the repo to GitHub (the SQL dump is committed on purpose; `.env` and `venv/` are ignored).
2. In Railway: **New Project -> Deploy from GitHub repo**, then **+ New -> Database -> MySQL**.
3. In the web service's **Variables**, reference the MySQL plugin variables (`MYSQLHOST`, `MYSQLPORT`,
   `MYSQLUSER`, `MYSQLPASSWORD`, `MYSQLDATABASE`) and add a `SECRET_KEY`.
   `DB_*` variables take precedence over the `MYSQL*` ones if both are set.
4. Railway starts `web: gunicorn app:app` from the `Procfile` (gunicorn binds `0.0.0.0:$PORT`).

On startup the app checks for the `users` table. If it is missing, it runs every `CREATE TABLE` and
`INSERT INTO` statement from `universitydb_backup 2.sql` (or `universitydb_backup.sql`, or the file named in
`DB_INIT_SQL`) with `FOREIGN_KEY_CHECKS=0`, then restores `FOREIGN_KEY_CHECKS=1`. The check is serialised with a
MySQL `GET_LOCK`, so several gunicorn workers are safe, and it retries while the database is still booting.
Set `DB_AUTO_INIT=0` to disable it. `/health` reports the result.


## Security tools

For an existing database, configure `.env` and install `mysql` and `mysqldump` on PATH. Run:

```powershell
python security_tools.py backup
python security_tools.py migrate
python security_tools.py backup
python security_tools.py restore backups/<backup-filename>.sql
```

Migration converts plaintext passwords; accounts with legacy SHA-256 hashes need a password reset. The restore command creates a separate recovery database. Compare its record counts with the original database. Keep backups private and use HTTPS with Secure cookies in production.

For the security demo, check login, role restrictions, CSRF protection, password hashes, and backup/recovery with MySQL. Live database tests are still required.
