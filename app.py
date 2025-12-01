# app.py
import os
from pymongo import MongoClient
from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager, jwt_required, get_jwt_identity
from bson import ObjectId
from datetime import timedelta
from bson.son import SON   
from utils.llm_utils import generate_text
from werkzeug.security import generate_password_hash, check_password_hash
# local modules
from database1.db import users_collection, chat_collection
from auth.auth_routes import auth_bp
from auth.auth_middleware import token_required
from rag.rag_retriever import get_rag_context
from utils.llm_utils import load_model

# configure
app = Flask(__name__)
app.config["JWT_SECRET_KEY"] = os.environ.get("JWT_SECRET_KEY","healthai-secret-key123")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=int(os.environ.get("JWT_EXP_HOURS", "6")))
jwt = JWTManager(app)

# register auth blueprint
app.register_blueprint(auth_bp, url_prefix="/auth")

# load LLM (attempt offline)
load_model()

# ---------- CHAT + RAG ----------
@app.post("/chat")
@jwt_required()
def chat():
    data = request.get_json() or {}
    msg = data.get("message")
    if not msg:
        return {"error":"Message is required"}, 400

    # fetch RAG context
    try:
        context = get_rag_context(msg, top_k=2)
    except Exception as e:
        context = ""  # continue even if RAG fails

    prompt = f"""You are HealthAI, a medical assistant.\nUse ONLY the provided context.\n\nContext:\n{context}\n\nUser question: {msg}"""

    reply = generate_text(prompt, max_new_tokens=120)

    # save to chat_history
    user_id = get_jwt_identity()
    chat_collection.insert_one({
        "user_id": str(user_id),
        "message": msg,
        "response": reply
    })

    return {"response": reply}

@app.get("/chat_history")
@jwt_required()
def view_chat_history():
    user_id = get_jwt_identity()
    chats = list(chat_collection.find({"user_id": str(user_id)}).sort("_id", -1))
    for c in chats:
        c["_id"] = str(c["_id"])
    return {"history": chats}

# ---------- HEALTH endpoints ----------
@app.post("/health/advice")
@jwt_required()
def health_advice():
    data = request.get_json() or {}
    query = data.get("query")
    if not query:
        return {"error":"Query is required"}, 400

    try:
        context = get_rag_context(query, top_k=2)
    except Exception:
        context = ""

    prompt = f"You are HealthAI, a medical assistant. Use ONLY the context.\nContext:\n{context}\n\nQuestion: {query}"
    reply = generate_text(prompt, max_new_tokens=200)
    return {"advice": reply}

@app.post("/health/diet-plan")
@jwt_required()
def diet_plan():
    data = request.get_json() or {}
    # gather user profile if token present
    user_id = get_jwt_identity()
    user = users_collection.find_one({"_id": ObjectId(user_id)}) if user_id else None
    user_info = {
        "age": data.get("age") or (user.get("age") if user else None),
        "weight": data.get("weight") or (user.get("weight") if user else None),
        "height": data.get("height") or (user.get("height") if user else None),
        "goal": data.get("goal") or "general health"
    }
    prompt = f"Create 1-day diet plan for: {user_info}"
    plan = generate_text(prompt, max_new_tokens=300)
    return {"diet_plan": plan}

@app.post("/health/predict-disease")
@jwt_required()
def predict_disease():
    data = request.get_json() or {}
    symptoms = data.get("symptoms")
    if not symptoms:
        return {"error":"Symptoms required"}, 400
    prompt = f"User symptoms: {symptoms}\nPredict likely disease and short reasoning in JSON."
    out = generate_text(prompt, max_new_tokens=250)
    return {"prediction": out}

###---------- HEALTH ANALYSIS ----------###
@app.post("/health/analyze")
@jwt_required(optional=True)
def analyze_health():
    try:
        data = request.json

        # Convert user responses into a single text prompt
        user_summary = f"""
        Symptoms: {data.get('symptoms')}
        Severity: {data.get('severity')}
        Duration: {data.get('duration')}
        Medical History: {data.get('medicalHistory')}
        Medications: {data.get('medications')}
        Travel: {data.get('travel')}
        Lifestyle: {data.get('lifestyle')}
        """

        prompt = f"""
        You are HealthAI, a medical assistant.
        Analyze this patient's information and provide:

        1. Most likely medical conditions  
        2. Risk level  
        3. Recommended immediate steps  
        4. Whether the user needs professional medical attention  
        5. Lifestyle suggestions  

        Patient Information:
        {user_summary}
        """

        # LLM call (offline or online)
        response = generate_text(prompt)

        return {"analysis": response}

    except Exception as e:
        print("Error:", e)
        return {"error": "Server error processing analysis"}, 500

   

# ---------- DASHBOARD ----------
@app.get("/health/dashboard")
@jwt_required()
def dashboard():
    user_id = get_jwt_identity()
    # recent chats
    chats_cursor = chat_collection.find({"user_id": str(user_id)}).sort("_id", -1).limit(5)
    recent_chats = []
    for c in chats_cursor:
        recent_chats.append({
            "message": c.get("message"),
            "response": c.get("response"),
            "id": str(c.get("_id"))
        })

    user = users_collection.find_one({"_id": ObjectId(user_id)})
    if not user:
        return {"error":"User not found"}, 404
    user["_id"] = str(user["_id"])
    user.pop("password_hash", None)

    insights = []
    if user.get("height") and user.get("weight"):
        try:
            h = float(user["height"]) / 100
            w = float(user["weight"])
            bmi = w / (h*h)
            insights.append({"bmi": round(bmi,2)})
            if bmi < 18.5:
                insights.append("Underweight")
            elif bmi < 25:
                insights.append("Normal")
            else:
                insights.append("Overweight")
        except Exception:
            pass

    return {
        "profile": user,
        "recent_chats": recent_chats,
        "insights": insights
    }

# health check
@app.get("/")
def home():
    return {"message":"HealthAI backend running"}

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))  # always fallback to port 5000
    app.run(debug=True, port=port)

