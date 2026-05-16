"""Admin statistics page — three charts saved to /static."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from flask import Blueprint, current_app, render_template  # noqa: E402

from . import db  # noqa: E402
from .helpers import role_required  # noqa: E402

bp = Blueprint("stats", __name__)


def _static_dir() -> Path:
    return Path(current_app.static_folder)


@bp.route("/statistics", methods=["GET", "POST"])
@role_required("admin")
def statistics():
    static_dir = _static_dir()
    static_dir.mkdir(parents=True, exist_ok=True)

    has_donor_chart = False
    has_patient_chart = False
    has_success_chart = False

    donor_rows = db.query_all(
        "SELECT organ_donated, COUNT(Donor_ID) FROM Donor GROUP BY organ_donated"
    )
    if donor_rows:
        labels = [row[0] for row in donor_rows]
        values = [row[1] for row in donor_rows]
        plt.figure()
        plt.pie(values, labels=labels, autopct="%1.0f%%")
        plt.title("Donations by organ")
        plt.savefig(static_dir / "donor_stat.png", bbox_inches="tight")
        plt.close()
        has_donor_chart = True

    patient_rows = db.query_all(
        "SELECT organ_req, COUNT(Patient_ID) FROM Patient GROUP BY organ_req"
    )
    if patient_rows:
        labels = [row[0] for row in patient_rows]
        values = [row[1] for row in patient_rows]
        plt.figure()
        plt.pie(values, labels=labels, autopct="%1.0f%%")
        plt.title("Requests by organ")
        plt.savefig(static_dir / "patient_stat.png", bbox_inches="tight")
        plt.close()
        has_patient_chart = True

    organ_rows = db.query_all(
        "SELECT DISTINCT organ_donated FROM Transactions t "
        "INNER JOIN Donor d ON d.Donor_ID = t.Donor_ID"
    )
    organ_list = [row[0] for row in organ_rows]
    if organ_list:
        success, failure = [], []
        for organ in organ_list:
            row = db.query_one(
                "SELECT COUNT(*) FROM Transactions t "
                "INNER JOIN Donor d ON d.Donor_ID = t.Donor_ID "
                "WHERE d.organ_donated = ? AND t.Status = 1",
                (organ,),
            )
            success.append(row[0] if row else 0)
            row = db.query_one(
                "SELECT COUNT(*) FROM Transactions t "
                "INNER JOIN Donor d ON d.Donor_ID = t.Donor_ID "
                "WHERE d.organ_donated = ? AND t.Status = 0",
                (organ,),
            )
            failure.append(row[0] if row else 0)
        N = len(organ_list)
        ind = np.arange(N)
        width = 0.35
        plt.figure()
        plt.bar(ind, success, width, label="Success")
        plt.bar(ind + width, failure, width, label="Failure")
        plt.ylabel("Number of transplantations")
        plt.xlabel("Organ")
        plt.title("Success vs Failure in organ transplantation")
        plt.xticks(ind + width / 2, organ_list)
        plt.legend(loc="best")
        plt.savefig(static_dir / "success.png", bbox_inches="tight")
        plt.close()
        has_success_chart = True

    return render_template(
        "statistics.html",
        has_donor_chart=has_donor_chart,
        has_patient_chart=has_patient_chart,
        has_success_chart=has_success_chart,
    )
