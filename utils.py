# Import Required Modules
from functools import wraps
from flask import session, jsonify


# Check User Authentication
def login_required(func):

    @wraps(func)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:
            return jsonify({"error": "Unauthorized"}), 401

        return func(*args, **kwargs)

    return wrapper


# Check User Role
def role_required(role):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return jsonify({"error": "Unauthorized"}), 401

            if session.get("role") != role:
                return jsonify({"error": "Forbidden"}), 403

            return func(*args, **kwargs)

        return wrapper

    return decorator