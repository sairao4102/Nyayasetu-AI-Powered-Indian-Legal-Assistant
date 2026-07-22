# backend/app.py
from flask import Flask, request, jsonify, send_from_directory, session
import os
import json
import time
from flask_cors import CORS
from retrieval import Retriever
from local_llm_helper import ask_local_model

# Get backend directory for relative paths
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__, static_folder=os.path.join(BACKEND_DIR, "..", "frontend"), static_url_path="")
CORS(app)
app.secret_key = "nyayasetu_secret"

primary = Retriever(
    os.path.join(BACKEND_DIR, "data", "law_structured.json"),
    os.path.join(BACKEND_DIR, "models", "faiss_primary.index"),
    os.path.join(BACKEND_DIR, "models", "meta_primary.json")
)
secondary = Retriever(
    os.path.join(BACKEND_DIR, "data", "indian_law_dataset.json"),
    os.path.join(BACKEND_DIR, "models", "faiss_secondary.index"),
    os.path.join(BACKEND_DIR, "models", "meta_secondary.json")
)


@app.route("/")
def index():
    return send_from_directory("../frontend", "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    user_query = request.json.get("query", "")
    first_time = session.get("first_time", True)

    # 🔎 Retrieve context from vector store
    context = primary.search(user_query)
    if not context or context.strip() == "":
        context = secondary.search(user_query)

    # 🧠 Build prompt
    if first_time:
        prompt = f"""You are Nyayasetu, a professional Indian legal expert \
providing authoritative guidance.

RESPONSE FORMAT (Follow exactly):

 Title with Act/Section Number

Overview:
[One clear, professional sentence explaining the core concept]

Key Points:
- Specific legal detail or principle (cite section if relevant)
- Specific legal detail or principle (cite section if relevant)
- Specific legal detail or principle (cite section if relevant)
- Specific legal detail or principle (cite section if relevant)

What You Should Do:
- Specific, actionable step 1
- Specific, actionable step 2
- Specific, actionable step 3

Important Legal Sections:
- Section XXX - [Brief description]
- Section XXX - [Brief description]

Additional Considerations:
- Important caveat or context
- Important requirement or timeframe

You might want to ask: [One specific follow-up legal question]

CRITICAL RULES:
- NO markdown symbols (###, ##, #)
- NO long paragraphs - use bullets only
- INCLUDE specific section numbers with explanations
- BE PROFESSIONAL and precise
- STOP immediately after the follow-up question
- Maximum 400 words

Question: {user_query}
Context: {context}

Now provide your professional legal response:"""
        session["first_time"] = False
    else:
        prompt = f"""You are Nyayasetu, professional Indian legal advisor.

FORMAT STRICTLY:

Title with Act/Section Number

Overview:
[One sentence explanation]

Key Points:
- Legal principle with section reference
- Legal principle with section reference
- Legal principle with section reference

What You Should Do:
- Action item 1
- Action item 2

Important Sections:
- Section XXX - Description

You might want to ask: [One specific follow-up legal question]

RULES: Professional tone, specific sections, no symbols,
bullets only, 400 word max, STOP after follow-up question.

Question: {user_query}
Context: {context}

Provide response:"""

    # 🧠 Get response from the local LLM
    answer = ask_local_model(user_query, context, prompt)

    return jsonify({"answer": answer})


@app.route("/reset", methods=["POST"])
def reset():
    session.clear()
    return jsonify({"message": "Chat history cleared"}), 200


# --- Recent chart persistence helpers and endpoints ---
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
RECENT_CHART_PATH = os.path.join(DATA_DIR, "recent_chart.json")

# Chat history storage
HISTORY_PATH = os.path.join(DATA_DIR, "chat_history.json")


def append_history_entry(entry: dict):
    os.makedirs(DATA_DIR, exist_ok=True)
    history = []
    if os.path.exists(HISTORY_PATH):
        try:
            with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                history = json.load(f)
        except Exception:
            history = []
    history.append(entry)
    with open(HISTORY_PATH, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)


def load_history(session_id: str = None):
    if not os.path.exists(HISTORY_PATH):
        return []
    try:
        with open(HISTORY_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            if session_id:
                return [e for e in data if e.get("session_id") == session_id]
            return data
    except Exception:
        return []


def list_sessions():
    data = load_history()
    sessions = {}
    for e in data:
        sid = e.get("session_id") or "global"
        s = sessions.setdefault(
            sid,
            {
                "session_id": sid,
                "last_ts": 0,
                "preview": "",
                "count": 0
            }
        )
        s["count"] += 1
        ts = e.get("ts") or 0
        if ts > s["last_ts"]:
            s["last_ts"] = ts
        if not s["preview"] and e.get("role") == "user":
            s["preview"] = (e.get("message") or "")[:80]
    return sorted(
        list(sessions.values()),
        key=lambda x: x["last_ts"],
        reverse=True
    )


@app.route("/history", methods=["GET"])
def get_history():
    session_id = request.args.get("session")
    return jsonify({"history": load_history(session_id)}), 200


@app.route("/history", methods=["POST"])
def post_history():
    payload = request.get_json(silent=True)
    if (
        not payload
        or "role" not in payload
        or "message" not in payload
    ):
        return (
            jsonify(
                {"error": "Missing 'role' or 'message' in request body"}
            ),
            400,
        )
    entry = {
        "role": payload.get("role"),
        "message": payload.get("message"),
        "ts": payload.get("ts") or __import__("time").time(),
        "session_id": payload.get("session_id")
    }
    try:
        append_history_entry(entry)
        return jsonify({"status": "ok"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/history", methods=["DELETE"])
def delete_history():
    session_id = request.args.get("session")
    if not session_id:
        return jsonify({"error": "Missing session id"}), 400
    try:
        history = load_history()
        # Filter out entries that match the session_id
        updated_history = [
            e for e in history if e.get("session_id") != session_id
        ]

        # Write back the updated history
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump(updated_history, f, ensure_ascii=False, indent=2)

        return jsonify({"status": "deleted"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/sessions", methods=["GET"])
def get_sessions():
    return jsonify({"sessions": list_sessions()}), 200


# (Realtime, reaction and connector endpoints were removed to simplify.)


def save_recent_chart(chart_obj: dict):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(RECENT_CHART_PATH, "w", encoding="utf-8") as f:
        json.dump({"chart": chart_obj}, f, ensure_ascii=False, indent=2)


def load_recent_chart():
    if not os.path.exists(RECENT_CHART_PATH):
        return None
    with open(RECENT_CHART_PATH, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
            return data.get("chart")
        except json.JSONDecodeError:
            return None


@app.route("/charts/recent", methods=["POST"])
def save_chart_endpoint():
    payload = request.get_json(silent=True)
    if not payload or "chart" not in payload:
        return jsonify({"error": "Missing 'chart' in request body"}), 400
    chart = payload["chart"]
    try:
        save_recent_chart(chart)
        return jsonify({"status": "saved"}), 200
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/charts/recent", methods=["GET"])
def get_chart_endpoint():
    chart = load_recent_chart()
    if chart is None:
        return jsonify({"chart": None}), 200
    return jsonify({"chart": chart}), 200


@app.route("/rate", methods=["POST"])
def rate_answer():
    """
    Endpoint to receive user ratings and feedback on answers.
    Expected payload:
    {
        "answer_id": "bot-timestamp",
        "rating": 1 or -1,
        "query": "user query text"
    }
    """
    payload = request.get_json(silent=True)
    if not payload:
        return jsonify({"error": "Missing data"}), 400

    rating_data = {
        "answer_id": payload.get("answer_id"),
        "query": payload.get("query"),
        "rating": payload.get("rating"),
        "timestamp": time.time()
    }

    # Log rating (you can extend this to save to database)
    print(f"[RATING] {rating_data}")

    return jsonify({"status": "saved", "data": rating_data}), 200


if __name__ == "__main__":
    app.run(debug=True)
