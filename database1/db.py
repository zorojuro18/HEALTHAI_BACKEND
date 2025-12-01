# database1/db.py
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure

try:
    client = MongoClient("mongodb://127.0.0.1:27017/", serverSelectionTimeoutMS=3000)
    client.server_info()
    print("✔ MongoDB connected")
except ConnectionFailure:
    print("❌ ERROR: Cannot connect to MongoDB")
    client = None

# IMPORTANT: Never do "if db" → it crashes
db = client["healthai_db"] if client is not None else None

users_collection = db["users"] if db is not None else None
chat_collection = db["chats"] if db is not None else None
reports_collection = db["reports"] if db is not None else None