import os

MODEL_PATH = os.path.join("models", "mistral-7b-instruct-v0.2.Q4_K_M.gguf")
print("Checking path:", os.path.abspath(MODEL_PATH))
print("Exists:", os.path.exists(MODEL_PATH))
