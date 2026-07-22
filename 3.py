# backend/local_llm_helper.py
import os
from ctransformers import AutoModelForCausalLM

# ✅ Set the path to your GGUF model (adjust if needed)
MODEL_PATH = r"C:\Users\kiran\Videos\movies\project-K\Nyayasetu\backend\models\mistral-7b-instruct-v0.2.Q4_K_M.gguf"

print(f"🧠 Loading Local Model from: {MODEL_PATH}")
try:
    llm = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        model_type="mistral",   # Change to 'phi', 'gemma', etc. if you're using a different model
        gpu_layers=0,           # Use CPU
        local_files_only=True
    )
    print("✅ Local model loaded successfully.")
except Exception as e:
    print(f"❌ Failed to load Local Model: {e}")
    llm = None


def ask_local_model(user_query: str, context: str, prompt: str) -> str:
    """
    Generate a structured legal explanation using the local model.
    """
    if llm is None:
        return "⚠️ Model not loaded. Please check the model path and try again."

    full_prompt = f"{prompt.strip()}\n\nUser: {user_query}\nNyayasetu:"
    try:
        response = llm(full_prompt, max_new_tokens=600, temperature=0.4, top_p=0.9)
        return response.strip()
    except Exception as e:
        return f"⚠️ Error while generating response: {e}"
