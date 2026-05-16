"""Routes available to donor accounts."""

from flask import Blueprint, redirect, render_template, request, url_for

from . import db
from .helpers import current_user_id, role_required

bp = Blueprint("donor", __name__, url_prefix="/donor")


def _organizations():
    return db.query_all(
        "SELECT Organization_ID, Organization_name FROM Organization "
        "ORDER BY Organization_name"
    )


@bp.route("/donate", methods=["GET", "POST"])
@role_required("donor")
def donate():
    organizations = _organizations()
    user_id = current_user_id()

    if request.method == "POST":
        try:
            donor_id = db.next_id("Donor", "Donor_ID")
            organ = request.form["organ"].strip()
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO Donor (Donor_ID, organ_donated, reason_of_donation, "
                    "Organization_ID, User_ID, status) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        donor_id,
                        organ,
                        request.form.get("reason") or None,
                        int(request.form["organization_id"]),
                        user_id,
                        "pending",
                    ),
                )
            db.commit()
        except Exception as exc:
            db.rollback()
            return render_template(
                "donor_donate.html",
                organizations=organizations,
                error=f"Could not record donation: {exc}",
            )
        return redirect(url_for("donor.my_donations"))

    return render_template("donor_donate.html", organizations=organizations)


@bp.route("/my-donations", methods=["GET"])
@role_required("donor")
def my_donations():
    user_id = current_user_id()
    donations = db.query_all(
        "SELECT d.Donor_ID, d.organ_donated, d.reason_of_donation, o.Organization_name, d.status "
        "FROM Donor d LEFT JOIN Organization o ON d.Organization_ID = o.Organization_ID "
        "WHERE d.User_ID = ?",
        (user_id,),
    )
    transactions = db.query_all(
        "SELECT t.Patient_ID, t.Donor_ID, t.Organ_ID, t.Date_of_transaction, t.Status "
        "FROM Transactions t INNER JOIN Donor d ON d.Donor_ID = t.Donor_ID "
        "WHERE d.User_ID = ?",
        (user_id,),
    )
    return render_template(
        "donor_my_donations.html",
        donations=donations,
        transactions=transactions,
    )
