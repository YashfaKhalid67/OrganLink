"""Schema bootstrap. Creates tables and seeds reference data on first run.

The schema is written in a flavour that works for both SQLite and MySQL so the
same file can initialise either backend.
"""

from __future__ import annotations

from flask import current_app

from . import db


SQLITE_DDL = [
    """CREATE TABLE IF NOT EXISTS User (
        User_ID INTEGER PRIMARY KEY,
        Name VARCHAR(60) NOT NULL,
        Date_of_Birth DATE NOT NULL,
        Medical_insurance INTEGER,
        Medical_history VARCHAR(255),
        Street VARCHAR(60),
        City VARCHAR(60),
        State VARCHAR(60)
    )""",
    """CREATE TABLE IF NOT EXISTS User_phone_no (
        User_ID INTEGER NOT NULL,
        phone_no VARCHAR(20),
        FOREIGN KEY(User_ID) REFERENCES User(User_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Organization (
        Organization_ID INTEGER PRIMARY KEY,
        Organization_name VARCHAR(60) NOT NULL,
        Location VARCHAR(60),
        Government_approved INTEGER
    )""",
    """CREATE TABLE IF NOT EXISTS Organization_phone_no (
        Organization_ID INTEGER NOT NULL,
        Phone_no VARCHAR(20),
        FOREIGN KEY(Organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Doctor (
        Doctor_ID INTEGER PRIMARY KEY,
        Doctor_Name VARCHAR(60) NOT NULL,
        Department_Name VARCHAR(60) NOT NULL,
        organization_ID INTEGER NOT NULL,
        FOREIGN KEY(organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Doctor_phone_no (
        Doctor_ID INTEGER NOT NULL,
        Phone_no VARCHAR(20),
        FOREIGN KEY(Doctor_ID) REFERENCES Doctor(Doctor_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Patient (
        Patient_ID INTEGER PRIMARY KEY,
        organ_req VARCHAR(40) NOT NULL,
        reason_of_procurement VARCHAR(255),
        Doctor_ID INTEGER NOT NULL,
        User_ID INTEGER NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        FOREIGN KEY(User_ID) REFERENCES User(User_ID) ON DELETE CASCADE,
        FOREIGN KEY(Doctor_ID) REFERENCES Doctor(Doctor_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Donor (
        Donor_ID INTEGER PRIMARY KEY,
        organ_donated VARCHAR(40) NOT NULL,
        reason_of_donation VARCHAR(255),
        Organization_ID INTEGER NOT NULL,
        User_ID INTEGER NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        FOREIGN KEY(User_ID) REFERENCES User(User_ID) ON DELETE CASCADE,
        FOREIGN KEY(Organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Organ_available (
        Organ_ID INTEGER PRIMARY KEY AUTOINCREMENT,
        Organ_name VARCHAR(40) NOT NULL,
        Donor_ID INTEGER NOT NULL,
        FOREIGN KEY(Donor_ID) REFERENCES Donor(Donor_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Transactions (
        Patient_ID INTEGER NOT NULL,
        Organ_ID INTEGER NOT NULL,
        Donor_ID INTEGER NOT NULL,
        Date_of_transaction DATE NOT NULL,
        Status INTEGER NOT NULL,
        PRIMARY KEY(Patient_ID, Organ_ID)
    )""",
    """CREATE TABLE IF NOT EXISTS Organization_head (
        Organization_ID INTEGER NOT NULL,
        Employee_ID INTEGER NOT NULL,
        Name VARCHAR(60) NOT NULL,
        Date_of_joining DATE NOT NULL,
        Term_length INTEGER NOT NULL,
        PRIMARY KEY(Organization_ID, Employee_ID),
        FOREIGN KEY(Organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS login (
        username VARCHAR(40) PRIMARY KEY,
        password VARCHAR(80) NOT NULL,
        role VARCHAR(20) NOT NULL DEFAULT 'donor',
        user_id INTEGER
    )""",
    """CREATE TABLE IF NOT EXISTS Messages (
        message_id INTEGER PRIMARY KEY AUTOINCREMENT,
        username VARCHAR(40) NOT NULL,
        message VARCHAR(500) NOT NULL
    )""",
    """CREATE TABLE IF NOT EXISTS log (
        querytime DATETIME,
        comment VARCHAR(255)
    )""",
]


MYSQL_DDL = [
    """CREATE TABLE IF NOT EXISTS User (
        User_ID INT NOT NULL,
        Name VARCHAR(60) NOT NULL,
        Date_of_Birth DATE NOT NULL,
        Medical_insurance INT,
        Medical_history VARCHAR(255),
        Street VARCHAR(60),
        City VARCHAR(60),
        State VARCHAR(60),
        PRIMARY KEY(User_ID)
    )""",
    """CREATE TABLE IF NOT EXISTS User_phone_no (
        User_ID INT NOT NULL,
        phone_no VARCHAR(20),
        FOREIGN KEY(User_ID) REFERENCES User(User_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Organization (
        Organization_ID INT NOT NULL,
        Organization_name VARCHAR(60) NOT NULL,
        Location VARCHAR(60),
        Government_approved INT,
        PRIMARY KEY(Organization_ID)
    )""",
    """CREATE TABLE IF NOT EXISTS Organization_phone_no (
        Organization_ID INT NOT NULL,
        Phone_no VARCHAR(20),
        FOREIGN KEY(Organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Doctor (
        Doctor_ID INT NOT NULL,
        Doctor_Name VARCHAR(60) NOT NULL,
        Department_Name VARCHAR(60) NOT NULL,
        organization_ID INT NOT NULL,
        FOREIGN KEY(organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE,
        PRIMARY KEY(Doctor_ID)
    )""",
    """CREATE TABLE IF NOT EXISTS Doctor_phone_no (
        Doctor_ID INT NOT NULL,
        Phone_no VARCHAR(20),
        FOREIGN KEY(Doctor_ID) REFERENCES Doctor(Doctor_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Patient (
        Patient_ID INT NOT NULL,
        organ_req VARCHAR(40) NOT NULL,
        reason_of_procurement VARCHAR(255),
        Doctor_ID INT NOT NULL,
        User_ID INT NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        PRIMARY KEY(Patient_ID),
        FOREIGN KEY(User_ID) REFERENCES User(User_ID) ON DELETE CASCADE,
        FOREIGN KEY(Doctor_ID) REFERENCES Doctor(Doctor_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Donor (
        Donor_ID INT NOT NULL,
        organ_donated VARCHAR(40) NOT NULL,
        reason_of_donation VARCHAR(255),
        Organization_ID INT NOT NULL,
        User_ID INT NOT NULL,
        status VARCHAR(20) NOT NULL DEFAULT 'pending',
        PRIMARY KEY(Donor_ID),
        FOREIGN KEY(User_ID) REFERENCES User(User_ID) ON DELETE CASCADE,
        FOREIGN KEY(Organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Organ_available (
        Organ_ID INT NOT NULL AUTO_INCREMENT,
        Organ_name VARCHAR(40) NOT NULL,
        Donor_ID INT NOT NULL,
        PRIMARY KEY(Organ_ID),
        FOREIGN KEY(Donor_ID) REFERENCES Donor(Donor_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS Transactions (
        Patient_ID INT NOT NULL,
        Organ_ID INT NOT NULL,
        Donor_ID INT NOT NULL,
        Date_of_transaction DATE NOT NULL,
        Status INT NOT NULL,
        PRIMARY KEY(Patient_ID, Organ_ID)
    )""",
    """CREATE TABLE IF NOT EXISTS Organization_head (
        Organization_ID INT NOT NULL,
        Employee_ID INT NOT NULL,
        Name VARCHAR(60) NOT NULL,
        Date_of_joining DATE NOT NULL,
        Term_length INT NOT NULL,
        PRIMARY KEY(Organization_ID, Employee_ID),
        FOREIGN KEY(Organization_ID) REFERENCES Organization(Organization_ID) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS login (
        username VARCHAR(40) NOT NULL,
        password VARCHAR(80) NOT NULL,
        role VARCHAR(20) NOT NULL DEFAULT 'donor',
        user_id INT,
        PRIMARY KEY(username)
    )""",
    """CREATE TABLE IF NOT EXISTS Messages (
        message_id INT NOT NULL AUTO_INCREMENT,
        username VARCHAR(40) NOT NULL,
        message VARCHAR(500) NOT NULL,
        PRIMARY KEY(message_id)
    )""",
    """CREATE TABLE IF NOT EXISTS log (
        querytime DATETIME,
        comment VARCHAR(255)
    )""",
]


def init_schema():
    """Create tables (if missing) and seed reference rows."""
    backend = current_app.config["DB_BACKEND"]
    statements = SQLITE_DDL if backend == "sqlite" else MYSQL_DDL

    with db.cursor() as cur:
        for stmt in statements:
            cur.execute(stmt)
    db.commit()

    _migrate_add_status_column()
    _seed_reference_data()


def _migrate_add_status_column():
    """Add the status column to Donor/Patient if it was created by an older
    version of the app. Existing rows default to 'approved' so the legacy
    behaviour is preserved.
    """
    for table in ("Donor", "Patient"):
        try:
            with db.cursor() as cur:
                cur.execute(
                    f"ALTER TABLE {table} ADD COLUMN status VARCHAR(20) "
                    f"NOT NULL DEFAULT 'approved'"
                )
            db.commit()
        except Exception:
            # Column already exists, or backend doesn't support IF NOT EXISTS
            db.rollback()


def _seed_reference_data():
    # default admin login
    row = db.query_one("SELECT 1 FROM login WHERE username = ?", ("admin",))
    if not row:
        db.execute(
            "INSERT INTO login (username, password, role, user_id) VALUES (?, ?, ?, ?)",
            ("admin", "admin", "admin", None),
        )

    # default organization
    row = db.query_one("SELECT 1 FROM Organization WHERE Organization_ID = ?", (1,))
    if not row:
        db.execute(
            "INSERT INTO Organization (Organization_ID, Organization_name, Location, Government_approved) "
            "VALUES (?, ?, ?, ?)",
            (1, "General Hospital", "Default City", 1),
        )

    # default doctor
    row = db.query_one("SELECT 1 FROM Doctor WHERE Doctor_ID = ?", (1,))
    if not row:
        db.execute(
            "INSERT INTO Doctor (Doctor_ID, Doctor_Name, Department_Name, organization_ID) "
            "VALUES (?, ?, ?, ?)",
            (1, "Default Doctor", "General", 1),
        )
