import secrets
from functools import wraps

from flask import abort, current_app, flash, g, redirect, request, session, url_for

from .extensions import db
from .models import User


def load_current_user():
    user_id = session.get("user_id")
    g.user = db.session.get(User, user_id) if user_id else None


def login_user(user):
    session.clear()
    session["user_id"] = user.id
    session.permanent = True


def logout_user():
    session.clear()
    g.user = None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if getattr(g, "user", None) is None:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def generate_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def csrf_protect():
    """Small built-in CSRF guard for every state-changing request."""
    if not current_app.config.get("WTF_CSRF_ENABLED", True):
        return None
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return None
    sent = request.form.get("csrf_token") or request.headers.get("X-CSRFToken", "")
    expected = session.get("_csrf_token", "")
    if not expected or not secrets.compare_digest(sent, expected):
        abort(400, description="Invalid or missing CSRF token.")
    return None
