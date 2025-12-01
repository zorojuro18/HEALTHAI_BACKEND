from database1.db import db

# This gives access to the "users" collection inside your database
users_collection = db["users"]

class UserModel:
    def __init__(self, data):
        self.id = str(data["_id"])
        self.name = data["name"]
        self.email = data["email"]
