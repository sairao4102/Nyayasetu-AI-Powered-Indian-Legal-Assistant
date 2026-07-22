# backend/local_llm_helper.py
from ctransformers import AutoModelForCausalLM

# ✅ Set the path to your GGUF model
MODEL_PATH = (
    r"C:\Nyayasetu\backend\models"
    r"\mistral-7b-instruct-v0.2.Q4_K_M-001.gguf"
)

print(f"🧠 Loading Local Model from: {MODEL_PATH}")
try:
    llm = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH,
        model_type="mistral",
        gpu_layers=0,
        local_files_only=True
    )
    print("✅ Local model loaded successfully.")
except Exception as e:
    print(f"❌ Failed to load Local Model: {e}")
    llm = None


def ask_local_model(user_query: str, context: str, prompt: str) -> str:
    """Generate professional legal explanations using local model."""
    if llm is None:
        return "⚠️ Model not loaded. Check model path."

    if context:
        full_prompt = f"{prompt.strip()}\n\nContext:\n{context}"
    else:
        full_prompt = prompt.strip()
    
    try:
        response = llm(
            full_prompt,
            max_new_tokens=380,
            temperature=0.15,
            top_p=0.75,
            top_k=25
        )
        response = response.strip()

        # Remove ALL markdown symbols
        response = (
            response.replace("###", "")
            .replace("##", "")
            .replace("#", "")
        )
        response = response.replace("**", "").replace("*", "")
        response = response.replace("__", "").replace("_", "")
        
        # Clean excessive blank lines - keep only single line breaks
        lines = [line.strip() for line in response.split("\n") if line.strip()]
        response = "\n".join(lines)
        
        # Stop at first complete follow-up question (professional cutoff)
        if "You might want to ask:" in response:
            parts = response.split("You might want to ask:")
            if len(parts) >= 2:
                remaining = parts[1]
                # Find the first complete sentence after the question marker
                for i, char in enumerate(remaining):
                    if char in ".?":
                        response = (
                            parts[0]
                            + "You might want to ask:"
                            + remaining[:i+1]
                        )
                        break
        
        # Remove any text after "You might want to ask:" sentence
        final_response = response.strip()

        # Ensure professional formatting
        final_response = final_response.replace("\n\n\n", "\n\n")
        
        return final_response.strip()
    except Exception as e:
        return f"⚠️ Error generating response: {e}"
