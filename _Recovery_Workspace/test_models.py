import urllib.request
import json

def test_model(model_name):
    print(f"\n--- Testing model: {model_name} ---")
    payload = {
        "model": model_name,
        "messages": [
            {"role": "system", "content": "You are a JSON generator. Respond ONLY with valid JSON. No explanation."},
            {"role": "user", "content": "Generate a JSON object with keys 'film_title' and 'runtime_minutes'."}
        ],
        "temperature": 0.1,
        "max_tokens": 150
    }
    req = urllib.request.Request(
        "http://127.0.0.1:11434/v1/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"}
    )
    try:
        res = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        content = res["choices"][0]["message"]["content"]
        print(f"Content received ({len(content)} chars):")
        print(repr(content[:200]))
    except Exception as e:
        print(f"Error: {e}")

test_model("qwen2.5-coder:7b")
test_model("nexus-friendly:qwen3.5-4b-v4")
test_model("qwen3:8b")
