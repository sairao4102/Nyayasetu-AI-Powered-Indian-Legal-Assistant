# backend/app.py
from flask import Flask, request, jsonify, send_from_directory, session
from flask_cors import CORS
from retrieval import Retriever
from local_llm_helper import ask_local_model

app = Flask(__name__, static_folder="../frontend", static_url_path="")
CORS(app)
app.secret_key = "nyayasetu_secret"  # For session tracking

# ✅ Load retrievers for contextual search
primary = Retriever("data/law_structured.json", "models/faiss_primary.index", "models/meta_primary.json")
secondary = Retriever("data/indian_law_dataset.json", "models/faiss_secondary.index", "models/meta_secondary.json")

@app.route("/")
def index():
    return send_from_directory("../frontend", "index.html")


@app.route("/chat", methods=["POST"])
def chat():
    user_query = request.json.get("query", "")
    first_time = session.get("first_time", True)

    # 🔎 Retrieve context from vector store
    context = primary.search(user_query)
    if not context:
        context = secondary.search(user_query)

    # 🧠 Build prompt
    if first_time:
        prompt = f"""
You are Nyayasetu, a helpful and friendly AI chatbot designed to explain Indian law clearly and accurately.

The user will ask questions about various Indian laws, sections, and legal concepts. You must give **well-structured**, **concise**, and **English-only** explanations based on the provided context.

### ✍️ Instructions:
- Begin with a **1-line introduction** of the law or section being asked about.
- Give a **structured explanation** using headings and bullet points (e.g., Key Points, Important Provisions, Later Developments, etc.).
- **Avoid repetition** and filler text.
- Use clear, polished English.
- **Cite Article/Section/Act names** when relevant.
- If the context doesn't have an answer, say: "I don't know" or "I'm not sure".
- End with: "You might want to ask: ..." followed by a relevant follow-up question.
- Do not restate the instructions in the output.

### User Question:
{user_query}

### Relevant Legal Context:
{context}

Now write the final answer.
"""
        session["first_time"] = False
    else:
        prompt = f"""
You are Nyayasetu, a helpful Indian legal chatbot. Provide answers in **well-structured, clear English**.

- Begin with a short 1-line intro about the topic.
- Use headings (###) and bullet points (-) for structured explanation.
- Avoid repetition.
- Cite articles/sections when applicable.
- End with "You might want to ask: ..."

### User Question:
{user_query}

### Relevant Legal Context:
{context}

Write the final answer only.
"""

    # 🧠 Get response from the local LLM
    answer = ask_local_model(user_query, context, prompt)

    return jsonify({"answer": answer})


@app.route("/reset", methods=["POST"])
def reset():
    session.clear()
    return jsonify({"message": "Chat history cleared"}), 200


if __name__ == "__main__":
    app.run(debug=True)
