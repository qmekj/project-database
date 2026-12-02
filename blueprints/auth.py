"""Authentication: login / logout against the `users` table."""
from flask import Blueprint, flash, redirect, render_template, request, session, url_for

from db import query
from security import home_url_for_role, safe_next, verify_password

bp = Blueprint("auth", __name__)

def _load_profile(user):
    """Return (profile_id, display_name) for the user's role, or (None, None) if not linked."""
    role = user["Role"]
    if role == "Admin":
        return 0, "Administrator"
    table, pk = ("student", "StudentID") if role == "Student" else ("instructor", "InstructorID")
    row = query(f"SELECT {pk} AS id, Name FROM {table} WHERE UserID = %s", (user["UserID"],), one=True)
    if not row:  # fallback: match by e-mail if the UserID link is missing
        row = query(f"SELECT {pk} AS id, Name FROM {table} WHERE Email = %s", (user["Email"],), one=True)
    return (row["id"], row["Name"]) if row else (None, None)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id") and request.method == "GET":
        return redirect(home_url_for_role(session.get("role")))

    email = ""
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        user = query("SELECT UserID, Email, Password, Role FROM users WHERE LOWER(Email) = %s",
                     (email,), one=True) if email and password else None

        if not user or not verify_password(user["Password"], password):
            flash("Invalid email or password.", "danger")
        elif user["Role"] not in ("Admin", "Instructor", "Student"):
            flash("Your account role is not recognised. Please contact the administrator.", "danger")
        else:
            profile_id, name = _load_profile(user)
            if profile_id is None:
                flash(f"No {user['Role'].lower()} profile is linked to this account.", "danger")
            else:
                nxt = request.args.get("next")
                session.clear()  # prevent session fixation
                session.permanent = True
                session.update(user_id=user["UserID"], email=user["Email"], role=user["Role"],
                               profile_id=profile_id, name=name)
                flash(f"Welcome back, {name}!", "success")
                return redirect(safe_next(nxt, user["Role"]) or home_url_for_role(user["Role"]))

    return render_template("login.html", email=email)


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("You have been signed out.", "info")
    return redirect(url_for("auth.login"))

