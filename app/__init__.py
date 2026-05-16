"""Application factory."""

from flask import Flask

from config import Config

from . import db


def create_app(config_class: type[Config] = Config) -> Flask:
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(config_class)

    # Close the per-request DB connection at the end of every request.
    app.teardown_appcontext(db.close_db)

    # Initialise (or migrate-in-place) the schema on startup.
    with app.app_context():
        from . import schema

        try:
            schema.init_schema()
        except Exception as exc:  # pragma: no cover
            app.logger.error("Schema init failed: %s", exc)

    # Register blueprints.
    from . import admin, auth, donor, messages, profile, public, receiver, stats

    app.register_blueprint(public.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(donor.bp)
    app.register_blueprint(receiver.bp)
    app.register_blueprint(profile.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(messages.bp)
    app.register_blueprint(stats.bp)

    return app
