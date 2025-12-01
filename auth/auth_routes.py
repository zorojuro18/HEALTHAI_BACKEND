# auth/auth_routes.py
from flask import Blueprint, request, jsonify
from database1.db import users_collection
from werkzeug.security import generate_password_hash, check_password_hash
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import timedelta, datetime
import os

auth_bp = Blueprint("auth", __name__)

JWT_EXP_HOURS = int(os.environ.get("JWT_EXP_HOURS", "6"))


# --------------------------------------------------
# REGISTER
# --------------------------------------------------
@auth_bp.post("/register")
def register():
    data = request.get_json() or {}
    name = data.get("name")
    email = data.get("email")
    password = data.get("password")

    if not (email and password):
        return {"error": "Email and password required"}, 400

    if users_collection.find_one({"email": email}):
        return {"error": "Email already exists"}, 400

    hashed = generate_password_hash(password)

    doc = {
        "name": name,
        "email": email,
        "password_hash": hashed,
        "age": None,
        "gender": None,
        "height": None,
        "weight": None,
        "lifestyle": None,
        "medical_history": None,
        "created_at": datetime.utcnow()
    }

    res = users_collection.insert_one(doc)

    token = create_access_token(
        identity=str(res.inserted_id),
        expires_delta=timedelta(hours=JWT_EXP_HOURS)
    )

    return {"message": "User registered successfully", "token": token}, 201


# --------------------------------------------------
# LOGIN
# --------------------------------------------------
@auth_bp.post("/login")
def login():
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    if not (email and password):
        return {"error": "Email and password required"}, 400

    user = users_collection.find_one({"email": email})
    if not user or not check_password_hash(user.get("password_hash", ""), password):
        return {"error": "Invalid credentials"}, 401

    token = create_access_token(
        identity=str(user["_id"]),
        expires_delta=timedelta(hours=JWT_EXP_HOURS)
    )

    user["_id"] = str(user["_id"])
    user.pop("password_hash", None)

    return {"token": token, "user": user}, 200


# --------------------------------------------------
# HELPERS
# --------------------------------------------------
def convert_numeric(field, value):
    try:
        if field == "age":
            return int(value)
        if field in ["height", "weight"]:
            return float(value)
    except:
        return value
    return value


# --------------------------------------------------
# GET PROFILE
# --------------------------------------------------
@auth_bp.get("/me")
@jwt_required()
def me():
    user_id = get_jwt_identity()
    user = users_collection.find_one({"_id": ObjectId(user_id)})
    if not user:
        return {"error": "User not found"}, 404

    user["_id"] = str(user["_id"])
    user.pop("password_hash", None)

    return user


# --------------------------------------------------
# UPDATE PROFILE
# --------------------------------------------------
@auth_bp.put("/update-profile")
@jwt_required()
def update_profile():
    user_id = get_jwt_identity()
    data = request.get_json() or {}

    allowed = ["name", "age", "gender", "height", "weight",
               "lifestyle", "medical_history", "email"]

    update = {}

    for k in data:
        if k in allowed:
            update[k] = convert_numeric(k, data[k])

    if not update:
        return {"error": "No valid fields provided"}, 400

    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": update}
    )

    user = users_collection.find_one({"_id": ObjectId(user_id)})
    user["_id"] = str(user["_id"])
    user.pop("password_hash", None)

    return {"message": "Profile updated successfully", "user": user}


# --------------------------------------------------
# DELETE ACCOUNT
# --------------------------------------------------
@auth_bp.delete("/delete-account")
@jwt_required()
def delete_account():
    user_id = get_jwt_identity()

    result = users_collection.delete_one({"_id": ObjectId(user_id)})

    if result.deleted_count == 0:
        return {"error": "User not found"}, 404

    return {"message": "Account deleted successfully"}, 200
# --------------------------------------------------
# END OF AUTH ROUTES