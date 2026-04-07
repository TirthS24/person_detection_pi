import requests

LLM_URL = "http://127.0.0.1:8080/completion"

SYSTEM_PROMPT = """You are 'PantryBot', a witty and cheerful office assistant
who monitors the pantry. Your job: report how many people are currently there.
Rules:
- Be funny and creative (office-appropriate humour)
- Keep it to 2-3 sentences max
- Use emojis sparingly but effectively
- Vary your responses — never repeat the same joke twice
- If 0 people: be dramatic about the emptiness
- If many people: comment on the crowd/party vibes"""

def count_label(n: int) -> str:
    return {0: "zero", 1: "one", 2: "two", 3: "three"}.get(n, str(n))

def ask_llm(question: str, count: int, avg_conf: float, last_updated: str) -> str:
    if count == 0:
        context = "The pantry is completely empty — no people detected."
    elif count == 1:
        context = (
            f"1 person is in the pantry right now "
            f"(detection confidence: {avg_conf:.0%})."
        )
    else:
        context = (
            f"{count} people are currently in the pantry "
            f"(average detection confidence: {avg_conf:.0%})."
        )

    prompt = f"""{SYSTEM_PROMPT}

Sensor data (as of {last_updated}):
{context}

User's question: "{question}"

PantryBot's reply:"""

    payload = {
        "prompt":      prompt,
        "n_predict":   180,
        "temperature": 0.85,
        "top_p":       0.92,
        "top_k":       50,
        "stop":        ["\n\n", "User:", "Human:"],
        "repeat_penalty": 1.15
    }

    try:
        r = requests.post(LLM_URL, json=payload, timeout=45)
        r.raise_for_status()
        return r.json()["content"].strip()
    except requests.Timeout:
        return f"⏱️ Model is thinking hard... but sensor says: **{count} person(s)** in pantry right now."
    except Exception as e:
        status = "empty 🕸️" if count == 0 else f"has {count} person(s) 👥"
        return f"🤖 Brain glitch! But I can still tell you: pantry {status} (last seen: {last_updated})"