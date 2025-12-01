# utils/llm_utils.py
import os
import torch

MODEL_PATH = os.environ.get("MODEL_PATH")

tokenizer = None
model = None
device = "cpu"

def load_model():
    """
    Attempts to load an offline model from MODEL_PATH.
    Falls back to simple text generator if not available.
    """
    global tokenizer, model, device

    if MODEL_PATH:
        try:
            from transformers import AutoTokenizer, AutoModelForCausalLM
            print(f"🔍 Loading offline model from: {MODEL_PATH}")

            tokenizer = AutoTokenizer.from_pretrained(
                MODEL_PATH,
                local_files_only=True
            )

            model = AutoModelForCausalLM.from_pretrained(
                MODEL_PATH,
                local_files_only=True
            )

            # Set device
            device = "cuda" if torch.cuda.is_available() else "cpu"
            model.to(device)
            model.eval()

            print(f"✔ Model loaded successfully (device={device})")
            return

        except Exception as e:
            print("⚠ Offline model load failed:", e)

    # ---- Fallback ----
    tokenizer = None
    model = None
    print("⚠ No offline LLM available — fallback responder enabled.")

def generate_text(prompt, max_new_tokens=120, temperature=0.0):
    """
    Generates text using the offline model.
    Falls back to simple deterministic reply if model unavailable.
    """
    if model and tokenizer:
        try:
            inputs = tokenizer(
                prompt,
                return_tensors="pt"
            ).to(device)

            with torch.no_grad():
                outputs = model.generate(
                    inputs["input_ids"],
                    max_new_tokens=max_new_tokens,
                    temperature=temperature,
                    do_sample=(temperature > 0),
                    pad_token_id=tokenizer.eos_token_id
                )

            reply = tokenizer.decode(outputs[0], skip_special_tokens=True)
            return reply.strip()

        except Exception as e:
            return f"[LLM Error: {str(e)}]"

    # ---- Fallback Mode ----
    short_prompt = (prompt[:600] + "...") if len(prompt) > 600 else prompt
    return (
        "⚠ Offline LLM not loaded. This is a fallback response.\n\n"
        "Based on your input:\n"
        f"{short_prompt}"
    )
    return "⚠ No response available. Please try again later."