"""Contact-admin messaging."""

from flask import Blueprint, redirect, render_template, request, session, url_for

from . import db
from .helpers import current_role, is_logged_in, role_required

bp = Blueprint("messages", __name__)


@bp.route("/contact_admin_page", methods=["GET", "POST"])
def contact_admin_page():
    if not is_logged_in() or current_role() == "admin":
        return redirect(url_for("public.home"))
    return render_template("contact_admin_page.html")


@bp.route("/contact_admin", methods=["POST"])
def contact_admin():
    if not is_logged_in() or current_role() == "admin":
        return redirect(url_for("public.home"))
    username = session.get("username")
    message = request.form["message"]
    success, error = True, False
    try:
        db.execute(
            "INSERT INTO Messages (username, message) VALUES (?, ?)",
            (username, message),
        )
    except Exception:
        db.rollback()
        success, error = False, True
    return render_template("contact_admin_page.html", error=error, success=success)


@bp.route("/see_messages", methods=["GET", "POST"])
@role_required("admin")
def see_messages():
    msg = db.query_all("SELECT * FROM Messages")
    return render_template("see_messages.html", msg=msg)


@bp.route("/seen_message", methods=["POST"])
@role_required("admin")
def seen_message():
    msg_id = request.form["id"]
    try:
        db.execute("DELETE FROM Messages WHERE message_id = ?", (int(msg_id),))
    except Exception:
        db.rollback()
    return redirect(url_for("messages.see_messages"))
