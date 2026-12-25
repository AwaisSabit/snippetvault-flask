from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from ..extensions import db
from ..forms import validate_login, validate_registration
from ..models import User
from ..security import login_required, login_user, logout_user

auth_bp = Blueprint("auth", __name__)


def _safe_next(value):
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return url_for("main.home")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("main.home"))
    errors = []
    form = {"username": "", "email": ""}
    if request.method == "POST":
        form["username"] = request.form.get("username", "").strip()
        form["email"] = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm_password", "")
        errors = validate_registration(form["username"], form["email"], password, confirm)
        if not errors:
            if User.query.filter_by(username=form["username"]).first():
                errors.append("That username is already taken.")
            if User.query.filter_by(email=form["email"]).first():
                errors.append("An account with that email already exists.")
        if not errors:
            user = User(username=form["username"], email=form["email"])
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            login_user(user)
            flash("Welcome to SnippetVault. Your account is ready.", "success")
            return redirect(url_for("snippets.my_snippets"))
    return render_template("auth/register.html", errors=errors, form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("main.home"))
    errors = []
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        errors = validate_login(email, password)
        user = User.query.filter_by(email=email).first() if not errors else None
        if not errors and (user is None or not user.check_password(password)):
            errors.append("Email or password is incorrect.")
        if not errors:
            login_user(user)
            flash(f"Welcome back, {user.username}.", "success")
            return redirect(_safe_next(request.args.get("next") or request.form.get("next")))
    return render_template("auth/login.html", errors=errors, email=email)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("You have been logged out.", "success")
    return redirect(url_for("main.home"))
