# ROOT CAUSE INVESTIGATION: PROBLEM 1 (VISION RESPONSE PARSING FAILURES)
**File Location:** `C:\davinci ai\_VideoProductionStudio\_Audit_Reports\PROBLEM_1_VISION_JSON_FAILURES.md`  
**Related Components:**  
- `AI_Director\src\aidirector\ai\providers\vision.py`  
- `AI_Director\src\aidirector\ai\providers\_http.py`  
- `AI_Director\src\aidirector\pipeline.py`  
- `AI_Director\config\local.yaml`  
- Ollama endpoint `http://127.0.0.1:11434/v1` (`qwen3-vl:8b`)

---

## 1. Summary of Confirmed Symptoms
In the AI Director production log, approximately 242 vision failure entries were recorded across multiple attempts, characterized by:
- `invalid VisionAnalysis: no JSON object found in model output: None`
- `invalid VisionAnalysis: no JSON object found in model output: Unterminated string starting at: line 1 column X`
- `invalid VisionAnalysis: no JSON object found in model output: Expecting property name enclosed in double quotes`
- `pipeline: vision analysis failed for IMG_3593.MOV: database or disk is full`

---

## 2. In-Depth Technical Investigation

### Point 1: AI Director's Vision Prompt
Located in `AI_Director\src\aidirector\ai\providers\vision.py` lines 26–38:
```python
_SYSTEM_PROMPT = """You are a video analysis assistant for an AI film editor.
You see representative frames from ONE video segment.
Describe what is actually visible; do not invent details.
Respond with a single JSON object with these fields:
- description: 1-3 sentence factual description of the segment
- subjects: main visible subjects (people, objects, places)
- actions: what is happening
- mood: atmosphere words (e.g. calm, lively, rainy, warm)
- camera_motion: one of static/pan/tilt/handheld/walking/gimbal/unknown
- notable_events: anything noteworthy for an editor (arrival, food served, ...)
- story_roles: possible roles in a story (establishing, detail, transition, action, ending, b-roll)
- narrative_values: why this segment could matter in a travel/vlog story
Return ONLY the JSON object."""
```
**Assessment:** The prompt asks for 8 complex fields including 1–3 descriptive sentences and multiple arrays. While semantically clear, it lacks explicit syntax formatting delimiters, schema anchors, or concise output constraints.

### Point 2: Ollama's Actual Raw Responses
Inspection of Ollama's model catalogue via `/api/tags` revealed the exact model tag:
`dhiltgen/qwen3-vl:8b-thinking-q4_K_M-llamacpp`
Capabilities: `["completion", "vision", "tools", "thinking"]`.
This model is a **Thinking / Reasoning VLM**. When queried, it automatically prepends an internal `<think> ... </think>` block analyzing the visual scene, shot composition, and prospective answers. This reasoning section regularly consumes 400 to 600 tokens before any JSON syntax is emitted.

### Point 3: OpenAI-Compatible API Response Handling
Located in `AI_Director\src\aidirector\ai\providers\_http.py` lines 74–81:
```python
data = response.json()
try:
    content = data["choices"][0]["message"]["content"]
except (KeyError, IndexError, TypeError) as exc:
    raise ProviderError(f"malformed chat completion response: {data}") from exc
if content is None:
    raise ProviderError("chat completion returned empty content")
```
**Assessment:** If Ollama encounters an empty response, or strips output when thinking tokens exhaust the quota, `content` is either `None` or an empty string, triggering immediate provider rejection.

### Point 4: JSON-Mode and Structured-Output Support
In `AI_Director\config\local.yaml`:
```yaml
models:
  vision:
    extra:
      json_mode: false
      think: false
```
Because `json_mode` is explicitly `false`, no grammar-based decoding constraint is passed to Ollama (`response_format` is `None`). When JSON-mode was enabled in earlier releases without disabling thinking, Ollama routed constrained JSON into the private reasoning channel. Disabling `json_mode` without increasing token headroom left the generation completely unconstrained and susceptible to truncation.

### Point 5: Generation Token Limits (PRIMARY MECHANISM)
In `config\local.yaml` line 11:
`max_new_tokens: 768`
**This is the mathematical root cause of the JSON truncation.**
- Average `<think>` chain: 450–600 tokens
- Average VisionAnalysis JSON: 250–350 tokens
- Total required: **700–950 tokens**
With `max_new_tokens: 768`, whenever scene complexity pushes the combined token count past 768, Ollama abruptly truncates generation mid-stream.

### Point 6: Context Limits
Ollama's active instance exposes `context_length: 4096`. With 2 to 4 high-resolution JPEG frames encoded into base64 data URLs, visual patch tokens consume 1,800 to 2,800 tokens of the context window. While within 4096 tokens, it leaves limited remaining space for extended generation.

### Point 7: Timeout and Retry Behaviour
In `vision.py` and `pipeline.py`:
- Each request has `request_timeout: 900` (15 minutes).
- There is **no per-segment retry loop** inside `OpenAICompatibleVisionProvider.analyze_segment`.
- When an exception (`StructuredOutputError`) is thrown, `pipeline.py` catches it, issues `log.warning("vision analysis failed for %s (%s): %s", ...)` and immediately skips to the next segment.

### Point 8: JSON Extraction and Schema Validation
In `_http.py` lines 93–119:
```python
def extract_json_object(text: str) -> dict[str, Any]:
    candidates: list[str] = []
    stripped = text.strip()
    if stripped.startswith("{"):
        candidates.append(stripped)
    candidates.extend(m.group(1) for m in _JSON_BLOCK.finditer(text))
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start : end + 1])

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            obj = json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
            continue
        if isinstance(obj, dict):
            return obj
    raise ProviderError(f"no JSON object found in model output: {last_error}")
```
**Mechanism of the "None" Error:**
When the generation is truncated before the model outputs the final closing brace `}`, `text.find("{")` is found (e.g., index 412), but `text.rfind("}")` is `-1` (no closing brace exists).
Consequently, `start != -1 and end > start` evaluates to **False**.
`candidates` remains an empty list (`[]`).
The loop `for candidate in candidates` never executes.
`last_error` remains `None`.
Line 119 raises `ProviderError("no JSON object found in model output: None")`.
When a closing brace was present from an earlier sub-object (e.g. `"subjects": [...]`), `candidates` receives the malformed substring, causing `Unterminated string` or `Expecting property name`.

### Point 9: Model Compatibility
The installed model is a thinking quantization (`dhiltgen/qwen3-vl:8b-thinking-q4_K_M-llamacpp`). In vision analysis pipelines where strict JSON is expected, thinking tokens must be accounted for by:
- Expanding `max_new_tokens` to at least 2048.
- Adding a prompt instruction to suppress thinking or keep reasoning under 100 words.
- Implementing robust partial-JSON healing.

### Point 10: Can Failed Segments be Selectively Retried?
**YES, unequivocally.**
In `AI_Director\src\aidirector\perception\vision.py` lines 28–32:
```python
if not force:
    cached = memory.get_semantic_annotation(segment.id)
    if cached is not None:
        return cached
```
- Successful segments are permanently recorded in `media_memory.sqlite3` under `semantic_annotations`.
- As of this audit, **77 segments are successfully stored and cached**.
- Any rerun with `force=False` automatically skips all 77 already-annotated segments and executes ONLY for the missing or failed segments.

---

## 3. Recommended Fixes

1. **Increase `max_new_tokens` in `config\local.yaml`:**
   Change `max_new_tokens: 768` -> `max_new_tokens: 2048`.
2. **Add Robust JSON Auto-Repair in `_http.py`:**
   Enhance `extract_json_object()` to strip `<think>...</think>` tags cleanly and auto-close open quotes/brackets if truncated.
3. **Execute Selective Retry:**
   Invoke an incremental analysis pass (`force=False`) once the current run finishes and disk space is relieved.
