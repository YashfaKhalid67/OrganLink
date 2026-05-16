"""Routes available to receiver (patient) accounts."""

from flask import Blueprint, redirect, render_template, request, url_for

from . import db
from .helpers import current_user_id, role_required

bp = Blueprint("receiver", __name__, url_prefix="/receiver")


def _doctors():
    return db.query_all(
        "SELECT d.Doctor_ID, d.Doctor_Name, o.Organization_name "
        "FROM Doctor d LEFT JOIN Organization o ON d.organization_ID = o.Organization_ID "
        "ORDER BY d.Doctor_Name"
    )


@bp.route("/request", methods=["GET", "POST"])
@role_required("receiver")
def make_request():
    doctors = _doctors()
    user_id = current_user_id()

    if request.method == "POST":
        try:
            patient_id = db.next_id("Patient", "Patient_ID")
            db.execute(
                "INSERT INTO Patient (Patient_ID, organ_req, reason_of_procurement, "
                "Doctor_ID, User_ID) VALUES (?, ?, ?, ?, ?)",
                (
                    patient_id,
                    request.form["organ"].strip(),
                    request.form.get("reason") or None,
                    int(request.form["doctor_id"]),
                    user_id,
                ),
            )
        except Exception as exc:
            db.rollback()
            return render_template(
                "receiver_request.html",
                doctors=doctors,
                error=f"Could not record request: {exc}",
            )
        return redirect(url_for("receiver.my_requests"))

    return render_template("receiver_request.html", doctors=doctors)


@bp.route("/my-requests", methods=["GET"])
@role_required("receiver")
def my_requests():
    user_id = current_user_id()
    requests_rows = db.query_all(
        "SELECT p.Patient_ID, p.organ_req, p.reason_of_procurement, d.Doctor_Name, p.status "
        "FROM Patient p LEFT JOIN Doctor d ON p.Doctor_ID = d.Doctor_ID "
        "WHERE p.User_ID = ?",
        (user_id,),
    )
    transactions = db.query_all(
        "SELECT t.Patient_ID, t.Donor_ID, t.Organ_ID, t.Date_of_transaction, t.Status "
        "FROM Transactions t INNER JOIN Patient p ON p.Patient_ID = t.Patient_ID "
        "WHERE p.User_ID = ?",
        (user_id,),
    )
    return render_template(
        "receiver_my_requests.html",
        requests=requests_rows,
        transactions=transactions,
    )


@bp.route("/available-organs", methods=["GET"])
@role_required("receiver")
def available_organs():
    organs = db.query_all(
        "SELECT oa.Organ_ID, oa.Organ_name, oa.Donor_ID, o.Organization_name "
        "FROM Organ_available oa "
        "INNER JOIN Donor d ON d.Donor_ID = oa.Donor_ID "
        "LEFT JOIN Organization o ON o.Organization_ID = d.Organization_ID "
        "WHERE d.status = 'approved' "
        "ORDER BY oa.Organ_name"
    )
    return render_template("receiver_available_organs.html", organs=organs)
