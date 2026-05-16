"""Landing page + role-aware home dispatcher."""

from flask import Blueprint, redirect, render_template, session, url_for

from . import db
from .helpers import current_role, current_user_id, is_logged_in

bp = Blueprint("public", __name__)


@bp.route("/", methods=["GET"])
def landing():
    if is_logged_in():
        return redirect(url_for("public.home"))
    return render_template("landing.html")


@bp.route("/home", methods=["GET", "POST"])
def home():
    if not is_logged_in():
        return redirect(url_for("public.landing"))

    role = current_role()
    if role == "admin":
        from .admin import pending_counts
        return render_template(
            "home.html",
            username=session.get("username"),
            pending=pending_counts(),
        )
    if role == "donor":
        return _donor_home()
    if role == "receiver":
        return _receiver_home()
    return redirect(url_for("auth.logout"))


def _donor_home():
    user_id = current_user_id()
    donations = db.query_all(
        "SELECT d.Donor_ID, d.organ_donated, d.reason_of_donation, o.Organization_name, d.status "
        "FROM Donor d LEFT JOIN Organization o ON d.Organization_ID = o.Organization_ID "
        "WHERE d.User_ID = ?",
        (user_id,),
    )
    return render_template(
        "home_donor.html",
        username=session.get("username"),
        donations=donations,
    )


def _receiver_home():
    user_id = current_user_id()
    requests_rows = db.query_all(
        "SELECT p.Patient_ID, p.organ_req, p.reason_of_procurement, d.Doctor_Name, p.status "
        "FROM Patient p LEFT JOIN Doctor d ON p.Doctor_ID = d.Doctor_ID "
        "WHERE p.User_ID = ?",
        (user_id,),
    )
    return render_template(
        "home_receiver.html",
        username=session.get("username"),
        requests=requests_rows,
    )
