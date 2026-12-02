"""
app.py - University Management System (Flask + MySQL + Bootstrap 5).

Local:    venv\\Scripts\\python.exe app.py   ->  http://127.0.0.1:5000
Railway:  Procfile -> `web: gunicorn app:app` (gunicorn binds 0.0.0.0:$PORT automatically)
"""
import secrets
import logging
import os
from datetime import timedelta

import mysql.connector
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.middleware.proxy_fix import ProxyFix

from db import DB_CONFIG, check_connection, ensure_schema
from helpers import fmt_date, initials, pct, status_color
from security import csrf_protect, csrf_token, home_url_for_role

NAVIGATION = {
    "Admin": [
        ("Overview", [("admin.dashboard", "Dashboard", "speedometer2")]),
        ("People", [
            ("admin.students_list", "Students", "mortarboard"),
            ("admin.instructors_list", "Instructors", "person-badge"),
            ("admin.users_list", "User Accounts", "shield-lock"),
        ]),
        ("Academics", [
            ("admin.departments_list", "Departments", "diagram-3"),
            ("admin.courses_list", "Courses", "journal-bookmark"),
            ("admin.plans_list", "Study Plans", "list-check"),
            ("admin.plancourses_list", "Plan Courses", "card-checklist"),
            ("admin.enrollments_list", "Enrollments", "person-check"),
        ]),
        ("Operations", [
            ("admin.schedules_list", "Schedules", "calendar-week"),
            ("admin.buildings_list", "Buildings", "building"),
            ("admin.classes_list", "Classrooms", "door-open"),
            ("admin.semesters_list", "Semesters", "calendar3"),
            ("admin.clubs_list", "Clubs", "people"),
        ]),
    ],
    "Instructor": [
        ("Overview", [("instructor.dashboard", "Dashboard", "speedometer2")]),
        ("Teaching", [
            ("instructor.roster", "My Students", "people"),
            ("instructor.exams_list", "Exams", "file-earmark-text"),
            ("instructor.grades_list", "Grades", "award"),
            ("instructor.attendance_list", "Attendance", "calendar-check"),
        ]),
    ],
    "Student": [
        ("Overview", [("student.dashboard", "Dashboard", "speedometer2")]),
        ("Academics", [
            ("student.register", "Course Registration", "journal-plus"),
            ("student.schedule", "My Schedule", "calendar-week"),
            ("student.grades", "My Grades", "award"),
            ("student.attendance", "My Attendance", "calendar-check"),
        ]),
    ],
}


def _secret_key():
    key = os.getenv("SECRET_KEY")
    if key and key != "replace-with-a-long-random-string":
        return key
    logging.getLogger("university").warning("Set SECRET_KEY for persistent sessions.")
    return secrets.token_hex(32)


def create_app():
    logging.basicConfig(level=logging.INFO, format="[%(asctime)s] %(levelname)s %(name)s: %(message)s")
    logging.getLogger("mysql.connector").setLevel(logging.WARNING)
    app = Flask(__name__)
    on_railway = bool(os.getenv("RAILWAY_ENVIRONMENT") or os.getenv("RAILWAY_PROJECT_ID"))
    app.config.update(
        SECRET_KEY=_secret_key(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "1" if on_railway else "0") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        TEMPLATES_AUTO_RELOAD=True,
    )
    # Behind Railway's (or any) reverse proxy: trust X-Forwarded-For / -Proto for correct scheme & client IP.
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    # Zero-touch bootstrap: create tables + sample data from the SQL dump if `users` is missing.
    ok, message = ensure_schema()
    app.logger.log(logging.INFO if ok else logging.ERROR, "[schema] %s", message)
    app.config["SCHEMA_STATUS"] = message

    from blueprints.admin import bp as admin_bp
    from blueprints.auth import bp as auth_bp
    from blueprints.instructor import bp as instructor_bp
    from blueprints.student import bp as student_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(instructor_bp)
    app.register_blueprint(student_bp)

    app.before_request(csrf_protect)

    @app.before_request
    def check_account():
        if session.get("user_id"):
            from db import query
            user = query("SELECT Role, Email FROM users WHERE UserID = %s",
                         (session["user_id"],), one=True)
            if not user or user["Role"] != session.get("role") or user["Email"] != session.get("email"):
                session.clear()
                return redirect(url_for("auth.login"))

    # ---------------------------------------------------------------- template helpers
    app.jinja_env.globals.update(csrf_token=csrf_token)
    app.jinja_env.filters.update(fmt_date=fmt_date, status_color=status_color, initials=initials)
    app.jinja_env.globals.update(pct=pct)

    def page_url(page):
        args = request.args.to_dict()
        args["page"] = page
        return url_for(request.endpoint, **(request.view_args or {}), **args)

    app.jinja_env.globals.update(page_url=page_url)  # global so imported macros can use it

    @app.context_processor
    def inject_globals():
        role = session.get("role")
        return {
            "nav_sections": NAVIGATION.get(role, []),
            "current_user": {
                "id": session.get("user_id"), "email": session.get("email"),
                "name": session.get("name"), "role": role, "profile_id": session.get("profile_id"),
            } if session.get("user_id") else None,
        }

    # ---------------------------------------------------------------- core routes
    @app.route("/")
    def index():
        if session.get("user_id"):
            return redirect(home_url_for_role(session.get("role")))
        return redirect(url_for("auth.login"))

    @app.route("/health")
    def health():
        ok, message = check_connection()
        return jsonify(status="ok" if ok else "error", database="connected" if ok else "unavailable"), (200 if ok else 503)

    @app.after_request
    def security_headers(resp):
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Referrer-Policy", "same-origin")
        if session.get("user_id") or request.endpoint == "auth.login":
            resp.headers["Cache-Control"] = "no-store"
        return resp

    # ---------------------------------------------------------------- error pages
    @app.errorhandler(400)
    def bad_request(_e):
        return render_template("error.html", code=400, title="Bad request",
                               message="The request could not be understood."), 400

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403, title="Access denied",
                               message="You do not have permission to perform this action."), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, title="Page not found",
                               message="The page you are looking for does not exist."), 404

    @app.errorhandler(mysql.connector.Error)
    def database_error(e):
        app.logger.exception("Database error: %s", e)
        return render_template("error.html", code=503, title="Database unavailable",
                               message="We could not reach the database. Please check that MySQL is "
                                       "running and the .env settings are correct."), 503

    @app.errorhandler(500)
    def server_error(_e):
        return render_template("error.html", code=500, title="Something went wrong",
                               message="An unexpected error occurred. Please try again."), 500

    return app


app = create_app()

if __name__ == "__main__":
    ok, msg = check_connection()
    print(("[OK] " if ok else "[WARN] ") + msg)
    app.run(
        host=os.getenv("FLASK_HOST", "0.0.0.0" if os.getenv("PORT") else "127.0.0.1"),
        port=int(os.getenv("PORT") or os.getenv("FLASK_PORT", "5000")),
        debug=os.getenv("FLASK_DEBUG", "0") == "1",
    )
