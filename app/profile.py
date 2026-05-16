"""User profile view + update for donor/receiver accounts."""

from flask import Blueprint, render_template, request

from . import db
from .helpers import current_user_id, role_required

bp = Blueprint("profile", __name__)


@bp.route("/profile", methods=["GET", "POST"])
@role_required("donor", "receiver")
def profile():
    user_id = current_user_id()
    error = None

    if request.method == "POST":
        try:
            db.execute(
                "UPDATE User SET Name=?, Date_of_Birth=?, Medical_insurance=?, "
                "Medical_history=?, Street=?, City=?, State=? WHERE User_ID=?",
                (
                    request.form["name"].strip(),
                    request.form["dob"],
                    int(request.form["medical_insurance"])
                    if request.form.get("medical_insurance")
                    else None,
                    request.form.get("medical_history") or None,
                    request.form.get("street") or None,
                    request.form.get("city") or None,
                    request.form.get("state") or None,
                    user_id,
                ),
            )
        except Exception as exc:
            db.rollback()
            error = f"Update failed: {exc}"

    with db.cursor() as cur:
        cur.execute("SELECT * FROM User WHERE User_ID = ?", (user_id,))
        user_row = cur.fetchone()
        fields = cur.column_names

    phones = [
        row[0]
        for row in db.query_all(
            "SELECT phone_no FROM User_phone_no WHERE User_ID = ?", (user_id,)
        )
    ]

    user_dict = dict(zip(fields, user_row)) if user_row else None
    return render_template(
        "profile.html",
        user=user_dict,
        phones=phones,
        error=error,
    )
