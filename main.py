"""Entry point for the OrganLink Flask app.

Run with:
    ./venv/bin/python main.py
The app reads configuration from .env (see .env.example) and bootstraps the
database schema on first start.
"""

from app import create_app

app = create_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=app.config.get("DEBUG", True))
 