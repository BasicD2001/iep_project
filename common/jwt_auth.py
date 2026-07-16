from functools import wraps

from flask import current_app, jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def role_required(role_config_key):
    """Requires a valid JWT whose role claim matches `current_app.config[role_config_key]`.

    A role mismatch returns the exact same 401 payload as a missing/invalid
    token -- the spec never distinguishes "wrong role" from "no token" with a
    separate error shape.
    """

    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            expected_role = current_app.config[role_config_key]
            if claims.get(current_app.config["ROLES_FIELD"]) != expected_role:
                return jsonify(msg="Missing Authorization Header"), 401
            return fn(*args, **kwargs)

        return wrapper

    return decorator
