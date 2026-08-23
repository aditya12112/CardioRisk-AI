# auth.py
#
# Registration, login, logout, and the login_required decorator that gates
# every prediction/dashboard/history route. Passwords are hashed with
# Werkzeug's generate_password_hash/check_password_hash — the plaintext
# password is never stored and never leaves this function.

import functools
from flask import (
    Blueprint, render_template, request, redirect, url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
import mysql.connector

import db

bp = Blueprint("auth", __name__)


def login_required(view):
    @functools.wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        error = None
        if not name or not email or not password:
            error = "Name, email, and password are all required."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        elif db.get_user_by_email(email):
            error = "An account with that email already exists."

        if error is None:
            password_hash = generate_password_hash(password)
            try:
                user_id = db.create_user(name, email, password_hash)
            except mysql.connector.IntegrityError:
                # Handles a race where two requests register the same email
                # at once — the UNIQUE constraint on users.email is the real
                # guarantee, this is just a friendly message for that case.
                flash("An account with that email already exists.", "error")
                return render_template("register.html")

            session.clear()
            session["user_id"] = user_id
            session["user_name"] = name
            return redirect(url_for("dashboard"))

        flash(error, "error")

    return render_template("register.html")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = db.get_user_by_email(email)
        error = None
        if user is None or not check_password_hash(user["password_hash"], password):
            error = "Incorrect email or password."

        if error is None:
            session.clear()
            session["user_id"] = user["id"]
            session["user_name"] = user["name"]
            next_url = request.args.get("next") or url_for("dashboard")
            return redirect(next_url)

        flash(error, "error")

    return render_template("login.html")


@bp.route("/logout")
def logout():
    session.clear()
    flash("You've been logged out.", "success")
    return redirect(url_for("landing"))