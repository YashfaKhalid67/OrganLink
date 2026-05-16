"""Session + auth helpers shared by every blueprint."""

from functools import wraps

from flask import redirect, session, url_for


def is_logged_in() -> bool:
    return bool(session.get("login"))


def current_role():
    return session.get("role")


def current_user_id():
    return session.get("user_id")


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not is_logged_in():
            return redirect(url_for("public.landing"))
        return view(*args, **kwargs)

    return wrapper


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if not is_logged_in():
                return redirect(url_for("public.landing"))
            if current_role() not in roles:
                return redirect(url_for("public.home"))
            return view(*args, **kwargs)

        return wrapper

    return decorator


def set_session(username: str, role: str, user_id):
    session["login"] = True
    session["username"] = username
    session["role"] = role
    session["user_id"] = user_id


def clear_session():
    session.clear()
