# OrganLink &middot; DBMS Project (Windows)

Flask web app that connects organ donors, receivers (patients), doctors and
organizations, plus an admin dashboard for full CRUD on every table.

---

## 1. Prerequisites

Install once:

1. **Python 3.10 or newer** &mdash; download from <https://www.python.org/downloads/windows/>.
   During the installer, tick **"Add python.exe to PATH"**.
2. (Optional) **MySQL** &mdash; if you want to use MySQL instead of the
   built-in SQLite. XAMPP or the MySQL Community installer both work.

Verify Python from a Command Prompt:

```
python --version
```

It should print `Python 3.10.x` or higher.

---

## 2. First-time setup

Open **Command Prompt** in the project folder (Shift + right-click in the
folder, "Open in Terminal" or "Open Command window here") and run:

```
setup.bat
```

This will:

- create a Python virtual environment in `venv\`
- upgrade `pip`
- install Flask, mysql-connector-python, matplotlib, numpy, python-dotenv

You only need to do this once.

---

## 3. Running the app

```
run.bat
```

You'll see:

```
Starting OrganLink on http://127.0.0.1:5000
```

Open <http://127.0.0.1:5000> in your browser.

The first run automatically creates `organ_link.sqlite3` next to `main.py`
and seeds:

- admin login &mdash; username `admin`, password `admin`
- a default Organization (`General Hospital`)
- a default Doctor

Press `Ctrl+C` in the Command Prompt to stop the server.

---

## 4. Using MySQL instead of SQLite

1. Make sure MySQL is running.
2. Copy the env file:

   ```
   copy .env.example .env
   ```

3. Open `.env` in Notepad and change:

   ```env
   DB_BACKEND=mysql
   MYSQL_USER=root
   MYSQL_PASSWORD=your-mysql-password
   MYSQL_DATABASE=organ_link
   ```

4. Create the database once (in MySQL Workbench or `mysql.exe`):

   ```sql
   CREATE DATABASE IF NOT EXISTS organ_link;
   ```

5. `run.bat` &mdash; the schema bootstraps itself in MySQL too.

---

## 5. Project layout

```
DBMS Project\
+-- main.py                  entry point
+-- config.py                reads .env and exposes settings
+-- requirements.txt
+-- setup.bat                first-time setup (Windows)
+-- run.bat                  launches the Flask server (Windows)
+-- .env.example             template for DB credentials
+-- app\                     application package
|   +-- __init__.py          Flask app factory + blueprint registration
|   +-- db.py                unified MySQL / SQLite connection layer
|   +-- schema.py            auto-creates tables and seeds reference rows
|   +-- helpers.py           session + auth helpers (login_required, etc.)
|   +-- public.py            landing + role-aware home
|   +-- auth.py              login, logout, register donor / receiver
|   +-- donor.py             pledge an organ, view my donations
|   +-- receiver.py          submit a request, see available organs
|   +-- profile.py           view/update profile
|   +-- admin.py             admin add / update / search / delete
|   +-- messages.py          contact-admin messaging
|   +-- stats.py             admin statistics (matplotlib charts)
+-- templates\               Jinja templates (all extend base.html)
+-- static\css\style.css     modernised UI
+-- create_tables.sql        legacy MySQL schema (kept for reference)
```

---

## 6. Troubleshooting

**"python is not recognized as an internal or external command"**
Python isn't on your PATH. Re-run the Python installer and tick
"Add python.exe to PATH", or use the full path
(e.g. `C:\Users\you\AppData\Local\Programs\Python\Python311\python.exe`).

**"Access denied for user 'root'@'localhost'"**
The MySQL password in `.env` is wrong, or MySQL is not running. Reset
the password in MySQL Workbench, then update `.env`.

**Port 5000 already in use**
Edit the last line of `main.py` and change `port=5000` to another port
(e.g. `5050`).

**Want to start from a clean database?**
Stop the server (`Ctrl+C`), delete `organ_link.sqlite3`, then run `run.bat`
again. The schema and admin login will be recreated.
