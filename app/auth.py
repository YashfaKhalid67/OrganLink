"""Login, logout, donor/receiver registration."""

from flask import Blueprint, redirect, render_template, request, url_for

from . import db
from .helpers import clear_session, is_logged_in, set_session

bp = Blueprint("auth", __name__)


def _fetch_organizations():
    return db.query_all(
        "SELECT Organization_ID, Organization_name FROM Organization "
        "ORDER BY Organization_name"
    )


def _fetch_doctors():
    return db.query_all(
        "SELECT d.Doctor_ID, d.Doctor_Name, o.Organization_name "
        "FROM Doctor d LEFT JOIN Organization o ON d.organization_ID = o.Organization_ID "
        "ORDER BY d.Doctor_Name"
    )


# --------------- Login / Logout ---------------


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        row = db.query_one(
            "SELECT password, role, user_id FROM login WHERE username = ?",
            (username,),
        )
        if not row or row[0] != password:
            return render_template("login.html", error="Invalid username or password.")

        role = row[1] or ("admin" if username == "admin" else "donor")
        set_session(username, role, row[2])
        return redirect(url_for("public.home"))

    if is_logged_in():
        return redirect(url_for("public.home"))
    return render_template("login.html")


@bp.route("/logout", methods=["POST", "GET"])
def logout():
    clear_session()
    return redirect(url_for("public.landing"))


# --------------- Registration ---------------


@bp.route("/register", methods=["GET"])
def register_choice():
    if is_logged_in():
        return redirect(url_for("public.home"))
    return render_template("register_choice.html")


@bp.route("/register/donor", methods=["GET", "POST"])
def register_donor():
    if is_logged_in():
        return redirect(url_for("public.home"))

    organizations = _fetch_organizations()

    if request.method == "POST":
        form = request.form
        username = form["username"].strip()
        password = form["password"]

        if db.query_one("SELECT 1 FROM login WHERE username = ?", (username,)):
            return render_template(
                "register_donor.html",
                organizations=organizations,
                error="Username already taken.",
                form=form,
            )

        try:
            user_id = db.next_id("User", "User_ID")
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO User (User_ID, Name, Date_of_Birth, Medical_insurance, "
                    "Medical_history, Street, City, State) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        user_id,
                        form["name"].strip(),
                        form["dob"],
                        int(form["medical_insurance"])
                        if form.get("medical_insurance")
                        else None,
                        form.get("medical_history") or None,
                        form.get("street") or None,
                        form.get("city") or None,
                        form.get("state") or None,
                    ),
                )
                if form.get("phone"):
                    cur.execute(
                        "INSERT INTO User_phone_no (User_ID, phone_no) VALUES (?, ?)",
                        (user_id, form["phone"]),
                    )

                donor_id = db.next_id("Donor", "Donor_ID")
                organization_id = int(form["organization_id"])
                organ = form["organ"].strip()
                cur.execute(
                    "INSERT INTO Donor (Donor_ID, organ_donated, reason_of_donation, "
                    "Organization_ID, User_ID, status) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        donor_id,
                        organ,
                        form.get("reason") or None,
                        organization_id,
                        user_id,
                        "pending",
                    ),
                )
                # Organ_available is created when the admin approves the pledge.
                cur.execute(
                    "INSERT INTO login (username, password, role, user_id) "
                    "VALUES (?, ?, ?, ?)",
                    (username, password, "donor", user_id),
                )
            db.commit()
        except Exception as exc:
            db.rollback()
            return render_template(
                "register_donor.html",
                organizations=organizations,
                error=f"Could not create account: {exc}",
                form=form,
            )

        set_session(username, "donor", user_id)
        return redirect(url_for("public.home"))

    return render_template("register_donor.html", organizations=organizations, form={})


@bp.route("/register/receiver", methods=["GET", "POST"])
def register_receiver():
    if is_logged_in():
        return redirect(url_for("public.home"))

    doctors = _fetch_doctors()

    if request.method == "POST":
        form = request.form
        username = form["username"].strip()
        password = form["password"]

        if db.query_one("SELECT 1 FROM login WHERE username = ?", (username,)):
            return render_template(
                "register_receiver.html",
                doctors=doctors,
                error="Username already taken.",
                form=form,
            )

        try:
            user_id = db.next_id("User", "User_ID")
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO User (User_ID, Name, Date_of_Birth, Medical_insurance, "
                    "Medical_history, Street, City, State) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        user_id,
                        form["name"].strip(),
                        form["dob"],
                        int(form["medical_insurance"])
                        if form.get("medical_insurance")
                        else None,
                        form.get("medical_history") or None,
                        form.get("street") or None,
                        form.get("city") or None,
                        form.get("state") or None,
                    ),
                )
                if form.get("phone"):
                    cur.execute(
                        "INSERT INTO User_phone_no (User_ID, phone_no) VALUES (?, ?)",
                        (user_id, form["phone"]),
                    )

                patient_id = db.next_id("Patient", "Patient_ID")
                cur.execute(
                    "INSERT INTO Patient (Patient_ID, organ_req, reason_of_procurement, "
                    "Doctor_ID, User_ID, status) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        patient_id,
                        form["organ"].strip(),
                        form.get("reason") or None,
                        int(form["doctor_id"]),
                        user_id,
                        "pending",
                    ),
                )
                cur.execute(
                    "INSERT INTO login (username, password, role, user_id) "
                    "VALUES (?, ?, ?, ?)",
                    (username, password, "receiver", user_id),
                )
            db.commit()
        except Exception as exc:
            db.rollback()
            return render_template(
                "register_receiver.html",
                doctors=doctors,
                error=f"Could not create account: {exc}",
                form=form,
            )

        set_session(username, "receiver", user_id)
        return redirect(url_for("public.home"))

    return render_template("register_receiver.html", doctors=doctors, form={})
