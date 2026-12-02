"""
security.py - password verification, session-based RBAC decorators and CSRF protection.
"""
import hashlib
import hmac
import secrets
from functools import wraps

from flask import abort, flash, redirect, render_template, request, session, url_for

ROLE_HOME = {
    "Admin": "admin.dashboard",
    "Instructor": "instructor.dashboard",
    "Student": "student.dashboard",
}
ROLE_PREFIX = {"Admin": "/admin", "Instructor": "/instructor", "Student": "/student"}


# ---------------------------------------------------------------------------
# Passwords
# ---------------------------------------------------------------------------
def hash_password(plain):
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", plain.encode(), salt.encode(), 600000).hex()
    return f"pbkdf2:sha256:600000${salt}${digest}"


def verify_password(stored, given):
    if not stored or not given:
        return False
    try:
        method, salt, digest = stored.split("$")
        if method != "pbkdf2:sha256:600000":
            return False
        actual = hashlib.pbkdf2_hmac("sha256", given.encode(), salt.encode(), 600000).hex()
        return hmac.compare_digest(actual, digest)
    except (ValueError, TypeError):
        return False


# ---------------------------------------------------------------------------
# Decorators
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please sign in to continue.", "warning")
            nxt = request.full_path if request.method == "GET" else None
            return redirect(url_for("auth.login", next=nxt))
        return view(*args, **kwargs)
    return wrapped


def role_required(*roles):
    """Allow the view only for sessions whose role is in `roles`."""
    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") not in roles:
                return render_template(
                    "error.html", code=403, title="Access denied",
                    message="Your account role does not have permission to open this page.",
                ), 403
            return view(*args, **kwargs)
        return login_required(wrapped)
    return decorator


def current_profile_id():
    pid = session.get("profile_id")
    if pid is None:
        abort(403)
    return pid


def home_url_for_role(role):
    return url_for(ROLE_HOME.get(role, "auth.login"))


def safe_next(target, role):
    """Only follow `next` if it is a local path inside the user's own portal."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return None
    prefix = ROLE_PREFIX.get(role)
    return target if prefix and (target == prefix or target.startswith(prefix + "/")) else None


# ---------------------------------------------------------------------------
# CSRF
# ---------------------------------------------------------------------------
def csrf_token():
    token = session.get("_csrf")
    if not token:
        token = session["_csrf"] = secrets.token_urlsafe(32)
    return token


def csrf_protect():
    """`before_request` hook: every state-changing request must carry the session token."""
    if request.method in ("POST", "PUT", "PATCH", "DELETE"):
        sent = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token") or ""
        expected = session.get("_csrf") or ""
        if not expected or not hmac.compare_digest(sent.encode(), expected.encode()):
            flash("Your session expired or the form was invalid. Please try again.", "warning")
            abort(400)
    return None

