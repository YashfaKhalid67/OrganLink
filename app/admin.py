"""Admin-only routes: add, update, search, delete across every table.

The ``add`` and ``update`` flows are table-driven: a generic helper reads the
column list for a table and inserts/updates whatever the form supplies, using
parameterised SQL.
"""

from flask import Blueprint, redirect, render_template, request, url_for

from . import db
from .helpers import role_required

bp = Blueprint("admin", __name__)


# ---------------- Approvals ----------------


@bp.route("/admin/approvals", methods=["GET"])
@role_required("admin")
def approvals():
    """Show every pending donor pledge and patient request."""
    pending_donors = db.query_all(
        "SELECT d.Donor_ID, u.Name, d.organ_donated, d.reason_of_donation, "
        "o.Organization_name, d.User_ID "
        "FROM Donor d "
        "LEFT JOIN User u ON u.User_ID = d.User_ID "
        "LEFT JOIN Organization o ON o.Organization_ID = d.Organization_ID "
        "WHERE d.status = 'pending' "
        "ORDER BY d.Donor_ID"
    )
    pending_patients = db.query_all(
        "SELECT p.Patient_ID, u.Name, p.organ_req, p.reason_of_procurement, "
        "doc.Doctor_Name, p.User_ID "
        "FROM Patient p "
        "LEFT JOIN User u ON u.User_ID = p.User_ID "
        "LEFT JOIN Doctor doc ON doc.Doctor_ID = p.Doctor_ID "
        "WHERE p.status = 'pending' "
        "ORDER BY p.Patient_ID"
    )
    return render_template(
        "admin_approvals.html",
        pending_donors=pending_donors,
        pending_patients=pending_patients,
    )


def _decision(form_key: str) -> str | None:
    """Return 'approved' or 'rejected' based on which submit button was used."""
    if "approve" in request.form:
        return "approved"
    if "reject" in request.form:
        return "rejected"
    return None


@bp.route("/admin/donor_decision", methods=["POST"])
@role_required("admin")
def donor_decision():
    decision = _decision("donor")
    if decision is None:
        return redirect(url_for("admin.approvals"))
    try:
        donor_id = int(request.form["Donor_ID"])
    except (KeyError, ValueError):
        return redirect(url_for("admin.approvals"))

    row = db.query_one(
        "SELECT organ_donated, status FROM Donor WHERE Donor_ID = ?", (donor_id,)
    )
    if not row:
        return redirect(url_for("admin.approvals"))
    organ, current_status = row[0], row[1]

    try:
        if decision == "approved":
            db.execute(
                "UPDATE Donor SET status = ? WHERE Donor_ID = ?",
                ("approved", donor_id),
            )
            # Only insert into Organ_available if it's not already there.
            existing = db.query_one(
                "SELECT 1 FROM Organ_available WHERE Donor_ID = ?", (donor_id,)
            )
            if not existing:
                db.execute(
                    "INSERT INTO Organ_available (Organ_name, Donor_ID) VALUES (?, ?)",
                    (organ, donor_id),
                )
        else:
            db.execute(
                "UPDATE Donor SET status = ? WHERE Donor_ID = ?",
                ("rejected", donor_id),
            )
            db.execute(
                "DELETE FROM Organ_available WHERE Donor_ID = ?", (donor_id,)
            )
    except Exception:
        db.rollback()
    return redirect(url_for("admin.approvals"))


@bp.route("/admin/patient_decision", methods=["POST"])
@role_required("admin")
def patient_decision():
    decision = _decision("patient")
    if decision is None:
        return redirect(url_for("admin.approvals"))
    try:
        patient_id = int(request.form["Patient_ID"])
    except (KeyError, ValueError):
        return redirect(url_for("admin.approvals"))

    try:
        db.execute(
            "UPDATE Patient SET status = ? WHERE Patient_ID = ?",
            (decision, patient_id),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("admin.approvals"))


def pending_counts():
    """Helper used by the admin home tile."""
    donor_row = db.query_one("SELECT COUNT(*) FROM Donor WHERE status = 'pending'")
    patient_row = db.query_one(
        "SELECT COUNT(*) FROM Patient WHERE status = 'pending'"
    )
    return {
        "donors": donor_row[0] if donor_row else 0,
        "patients": patient_row[0] if patient_row else 0,
    }


# Allowlist of table names the admin UI is allowed to operate on. Any value
# coming from the request is checked against this set before being plugged
# into a query — protects the identifier substitution paths.
ADMIN_TABLES = {
    "User",
    "User_phone_no",
    "Patient",
    "Donor",
    "Doctor",
    "Doctor_phone_no",
    "Organ_available",
    "Organization",
    "Organization_phone_no",
    "Organization_head",
    "Transactions",
}

# Numeric columns per table (rest are quoted as strings on the way in).
NUMERIC_COLUMNS = {
    "User": {"User_ID", "Medical_insurance"},
    "User_phone_no": {"User_ID"},
    "Patient": {"Patient_ID", "Doctor_ID", "User_ID"},
    "Donor": {"Donor_ID", "Organization_ID", "User_ID"},
    "Doctor": {"Doctor_ID", "organization_ID"},
    "Doctor_phone_no": {"Doctor_ID"},
    "Organ_available": {"Organ_ID", "Donor_ID"},
    "Organization": {"Organization_ID", "Government_approved"},
    "Organization_phone_no": {"Organization_ID"},
    "Organization_head": {"Organization_ID", "Employee_ID", "Term_length"},
    "Transactions": {"Patient_ID", "Organ_ID", "Donor_ID", "Status"},
}


def _column_names(table: str) -> list[str]:
    with db.cursor() as cur:
        cur.execute(f"SELECT * FROM {table} WHERE 1=0")
        return list(cur.column_names)


def _coerce(table: str, field: str, raw):
    if raw is None or raw == "":
        return None
    if field in NUMERIC_COLUMNS.get(table, set()):
        try:
            return int(raw)
        except (TypeError, ValueError):
            return None
    return raw


# ---------------- Lookup ----------------


@bp.route("/search_detail", methods=["POST", "GET"])
@role_required("admin")
def search_detail():
    return render_template("search_detail.html")


@bp.route("/show_update_detail", methods=["POST", "GET"])
@role_required("admin")
def show_update_detail():
    if request.method != "POST" or not request.form.get("User_ID"):
        return render_template("search_detail.html")

    try:
        user_id = int(request.form["User_ID"])
    except ValueError:
        return render_template("search_detail.html")

    with db.cursor() as cur:
        cur.execute("SELECT * FROM User WHERE User_ID = ?", (user_id,))
        res = cur.fetchone()
        fields = cur.column_names
    not_found = res is None

    phone_no = db.query_all(
        "SELECT * FROM User_phone_no WHERE User_ID = ?", (user_id,)
    )

    with db.cursor() as cur:
        cur.execute(
            "SELECT Patient_ID, organ_req, reason_of_procurement, Doctor_Name "
            "FROM Patient INNER JOIN Doctor ON Doctor.Doctor_ID = Patient.Doctor_ID "
            "WHERE Patient.User_ID = ?",
            (user_id,),
        )
        res_pat = cur.fetchall()
        fields_pat = cur.column_names

    with db.cursor() as cur:
        cur.execute(
            "SELECT Donor_ID, organ_donated, reason_of_donation, Organization_name "
            "FROM Donor INNER JOIN Organization ON Organization.Organization_ID = Donor.Organization_ID "
            "WHERE Donor.User_ID = ?",
            (user_id,),
        )
        res_dnr = cur.fetchall()
        fields_dnr = cur.column_names

    with db.cursor() as cur:
        cur.execute(
            "SELECT DISTINCT t.Patient_ID, t.Donor_ID, t.Organ_ID, t.Date_of_transaction, t.Status "
            "FROM Transactions t "
            "LEFT JOIN Patient p ON p.Patient_ID = t.Patient_ID "
            "LEFT JOIN Donor d ON d.Donor_ID = t.Donor_ID "
            "WHERE p.User_ID = ? OR d.User_ID = ?",
            (user_id, user_id),
        )
        res_trans = cur.fetchall()
        fields_trans = cur.column_names

    if "show" in request.form:
        return render_template(
            "show_detail_2.html",
            res=res,
            fields=fields,
            not_found=not_found,
            phone_no=phone_no,
            res_dnr=res_dnr,
            res_pat=res_pat,
            res_trans=res_trans,
            fields_trans=fields_trans,
            fields_dnr=fields_dnr,
            fields_pat=fields_pat,
        )
    if "update" in request.form:
        return render_template(
            "update_detail.html",
            res=res,
            fields=fields,
            not_found=not_found,
        )
    if "delete" in request.form:
        if not_found:
            return render_template(
                "show_detail_2.html",
                res=res,
                fields=fields,
                not_found=not_found,
                phone_no=phone_no,
                res_dnr=res_dnr,
                res_pat=res_pat,
                res_trans=res_trans,
                fields_trans=fields_trans,
                fields_dnr=fields_dnr,
                fields_pat=fields_pat,
            )
        db.execute("DELETE FROM User WHERE User_ID = ?", (user_id,))
        return redirect(url_for("public.home"))

    return redirect(url_for("public.home"))


# ---------------- Add (generic) ----------------


@bp.route("/add_<table>_page", methods=["POST", "GET"])
@role_required("admin")
def add_page(table):
    if table not in ADMIN_TABLES:
        return redirect(url_for("public.home"))
    fields = _column_names(table)
    return render_template(
        "add_page.html",
        success=request.args.get("success"),
        error=request.args.get("error"),
        fields=fields,
        id=table,
    )


@bp.route("/add_<table>", methods=["POST"])
@role_required("admin")
def add_record(table):
    if table not in ADMIN_TABLES:
        return redirect(url_for("public.home"))

    fields = _column_names(table)
    values = [_coerce(table, f, request.form.get(f)) for f in fields]
    placeholders = ", ".join(["?"] * len(fields))
    column_list = ", ".join(fields)

    success, error = True, False
    try:
        db.execute(
            f"INSERT INTO {table} ({column_list}) VALUES ({placeholders})",
            tuple(values),
        )
    except Exception:
        db.rollback()
        success, error = False, True

    # Donor insert should mirror to Organ_available; Transactions insert should
    # consume an Organ_available row. Best-effort, never blocks the response.
    if success and table == "Donor":
        try:
            donor_id = values[fields.index("Donor_ID")]
            organ = values[fields.index("organ_donated")]
            db.execute(
                "INSERT INTO Organ_available (Organ_name, Donor_ID) VALUES (?, ?)",
                (organ, donor_id),
            )
        except Exception:
            db.rollback()
    if success and table == "Transactions":
        try:
            organ_id = values[fields.index("Organ_ID")]
            db.execute("DELETE FROM Organ_available WHERE Organ_ID = ?", (organ_id,))
        except Exception:
            db.rollback()

    return redirect(url_for("admin.add_page", table=table, success=success, error=error))


# ---------------- Update (generic) ----------------

UPDATABLE_TABLES = {
    "User": ("update_user_page.html", "User_ID"),
    "Doctor": ("update_doctor_page.html", "Doctor_ID"),
    "Patient": ("update_patient_page.html", "Patient_ID"),
    "Donor": ("update_donor_page.html", "Donor_ID"),
    "Organization": ("update_organization_page.html", "Organization_ID"),
    "Organization_head": ("update_organization_head_page.html", "Employee_ID"),
}


def _render_update_page(table: str):
    template, _ = UPDATABLE_TABLES[table]
    fields = _column_names(table)
    return render_template(template, fields=fields, res=[None] * len(fields), table=table)


@bp.route("/update_user_page", methods=["POST", "GET"])
@role_required("admin")
def update_user_page():
    return _render_update_page("User")


@bp.route("/update_doctor_page", methods=["POST", "GET"])
@role_required("admin")
def update_doctor_page():
    return _render_update_page("Doctor")


@bp.route("/update_patient_page", methods=["POST", "GET"])
@role_required("admin")
def update_patient_page():
    return _render_update_page("Patient")


@bp.route("/update_donor_page", methods=["POST", "GET"])
@role_required("admin")
def update_donor_page():
    return _render_update_page("Donor")


@bp.route("/update_organization_page", methods=["POST", "GET"])
@role_required("admin")
def update_organization_page():
    return _render_update_page("Organization")


def _apply_update(table: str):
    if table not in UPDATABLE_TABLES:
        return redirect(url_for("public.home"))
    _, key_field = UPDATABLE_TABLES[table]
    fields = _column_names(table)
    key_val = _coerce(table, key_field, request.form.get(key_field))
    if key_val is None:
        return redirect(url_for("public.home"))

    set_clauses, params = [], []
    for f in fields:
        if f == key_field:
            continue
        raw = request.form.get(f)
        set_clauses.append(f"{f} = ?")
        params.append(_coerce(table, f, raw))
    if not set_clauses:
        return redirect(url_for("public.home"))
    params.append(key_val)
    try:
        db.execute(
            f"UPDATE {table} SET {', '.join(set_clauses)} WHERE {key_field} = ?",
            tuple(params),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))


@bp.route("/update_user_details", methods=["GET", "POST"])
@role_required("admin")
def update_user_details():
    return _apply_update("User")


@bp.route("/update_doctor_details", methods=["GET", "POST"])
@role_required("admin")
def update_doctor_details():
    return _apply_update("Doctor")


@bp.route("/update_organization_details", methods=["GET", "POST"])
@role_required("admin")
def update_organization_details():
    return _apply_update("Organization")


# ---------------- Search ----------------


def _search(table: str):
    if table not in ADMIN_TABLES and table != "log":
        return redirect(url_for("public.home"))
    with db.cursor() as cur:
        cur.execute(f"SELECT * FROM {table}")
        res = cur.fetchall()
        fields = cur.column_names
    return render_template("search_and_show_list.html", res=res, fields=fields, table=table)


@bp.route("/search_User_details", methods=["GET", "POST"])
@role_required("admin")
def search_user_details():
    return _search("User")


@bp.route("/search_Patient_details", methods=["GET", "POST"])
@role_required("admin")
def search_patient_details():
    return _search("Patient")


@bp.route("/search_Donor_details", methods=["GET", "POST"])
@role_required("admin")
def search_donor_details():
    return _search("Donor")


@bp.route("/search_Organ_details", methods=["GET", "POST"])
@role_required("admin")
def search_organ_details():
    return _search("Organ_available")


@bp.route("/search_Organization_details", methods=["GET", "POST"])
@role_required("admin")
def search_organization_details():
    return _search("Organization")


@bp.route("/search_Organization_head_details", methods=["GET", "POST"])
@role_required("admin")
def search_organization_head_details():
    return _search("Organization_head")


@bp.route("/search_Doctor_details", methods=["GET", "POST"])
@role_required("admin")
def search_doctor_details():
    return _search("Doctor")


@bp.route("/search_Transaction", methods=["GET", "POST"])
@role_required("admin")
def search_transaction():
    return _search("Transactions")


@bp.route("/search_log", methods=["GET", "POST"])
@role_required("admin")
def search_log():
    return _search("log")


# ---------------- Remove (forms + actions) ----------------


@bp.route("/remove_user", methods=["GET", "POST"])
@role_required("admin")
def remove_user_page():
    return render_template("remove_user.html")


@bp.route("/remove_patient", methods=["GET", "POST"])
@role_required("admin")
def remove_patient_page():
    return render_template("remove_patient.html")


@bp.route("/remove_donor", methods=["GET", "POST"])
@role_required("admin")
def remove_donor_page():
    return render_template("remove_donor.html")


@bp.route("/remove_doctor", methods=["GET", "POST"])
@role_required("admin")
def remove_doctor_page():
    return render_template("remove_doctor.html")


@bp.route("/remove_organization", methods=["GET", "POST"])
@role_required("admin")
def remove_organization_page():
    return render_template("remove_organization.html")


@bp.route("/remove_organization_head", methods=["GET", "POST"])
@role_required("admin")
def remove_organization_head_page():
    return render_template("remove_organization_head.html")


@bp.route("/del_user", methods=["POST"])
@role_required("admin")
def del_user():
    try:
        db.execute("DELETE FROM User WHERE User_ID = ?", (int(request.form["User_ID"]),))
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))


@bp.route("/del_patient", methods=["POST"])
@role_required("admin")
def del_patient():
    try:
        db.execute(
            "DELETE FROM Patient WHERE Patient_ID = ? AND organ_req = ?",
            (int(request.form["Patient_ID"]), request.form["organ_req"]),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))


@bp.route("/del_donor", methods=["POST"])
@role_required("admin")
def del_donor():
    try:
        db.execute(
            "DELETE FROM Donor WHERE Donor_ID = ? AND organ_donated = ?",
            (int(request.form["Donor_ID"]), request.form["organ_donated"]),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))


@bp.route("/del_doctor", methods=["POST"])
@role_required("admin")
def del_doctor():
    try:
        db.execute(
            "DELETE FROM Doctor WHERE Doctor_ID = ?",
            (int(request.form["Doctor_ID"]),),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))


@bp.route("/del_organization", methods=["POST"])
@role_required("admin")
def del_organization():
    try:
        db.execute(
            "DELETE FROM Organization WHERE Organization_ID = ?",
            (int(request.form["Organization_ID"]),),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))


@bp.route("/del_organization_head", methods=["POST"])
@role_required("admin")
def del_organization_head():
    try:
        db.execute(
            "DELETE FROM Organization_head WHERE Organization_ID = ? AND Employee_ID = ?",
            (
                int(request.form["Organization_ID"]),
                int(request.form["Employee_ID"]),
            ),
        )
    except Exception:
        db.rollback()
    return redirect(url_for("public.home"))
