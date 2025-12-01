# auth/auth_middleware.py
from flask import request, jsonify
from flask_jwt_extended import verify_jwt_in_request, get_jwt_identity
from functools import wraps

def token_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        try:
            verify_jwt_in_request()
        except Exception as e:
            return jsonify({"error":"Missing or invalid token", "msg": str(e)}), 401
        return fn(*args, **kwargs)
    return wrapper
