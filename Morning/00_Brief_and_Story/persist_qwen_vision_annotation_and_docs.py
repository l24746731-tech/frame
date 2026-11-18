import json,sqlite3,sys,time
from pathlib import Path
from datetime import datetime,timezone
AI=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director")
DB=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\media_memory.sqlite3")
TEST=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\qwen3vl_provider_repair_test.json")
OUT=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\12_Reports\qwen3vl_persisted_annotation_verification.json")
VAULT=Path(r"C:\Tools\Obscura\VideoProductionStudio\vault")
sys.path.insert(0,str(AI/"src"))
from aidirector.ai.schemas import VisionAnalysis,Provenance
from aidirector.memory.repository import MediaMemory
test=json.loads(TEST.read_text(encoding="utf-8"))
p=test["provider_test"]
line=next((x.split("=",1)[1] for x in p["stdout"].splitlines() if x.startswith("VISION_RESULT_JSON=")),None)
if not line:raise SystemExit("No validated VisionAnalysis result in provider report.")
analysis=VisionAnalysis.model_validate_json(line)
sid=test["selected_sample"]["segment_id"]
conn=sqlite3.connect(DB);conn.row_factory=sqlite3.Row
memory=MediaMemory(conn)
segment=memory.get_segment(sid)
if not segment:raise SystemExit("Segment missing: "+sid)
asset=memory.get_asset(segment.asset_id)
if not asset:raise SystemExit("Asset missing: "+segment.asset_id)
provider=Provenance(provider="openai-compatible:qwen3-vl:8b",model="qwen3-vl:8b",
 prompt_version="vision-v1",analysis_color_transform=memory.get_color_transform_id(asset.id,"analysis"),
 created_at=datetime.now(timezone.utc).isoformat())
memory.save_semantic_annotation(sid,analysis,provider)
reloaded=memory.get_semantic_annotation(sid)
if reloaded is None or reloaded.model_dump()!=analysis.model_dump():raise RuntimeError("Semantic annotation read-back mismatch.")
count=conn.execute("select count(*) from semantic_annotations").fetchone()[0]
dbcols=[r[1] for r in conn.execute("pragma table_info(semantic_annotations)")]
conn.close()
result={"status":"PASS","provider_test_seconds":p.get("seconds"),"segment_id":sid,"asset_id":asset.id,
 "asset_name":asset.file_name,"analysis":analysis.model_dump(),"provenance":provider.model_dump(),
 "semantic_annotations_total":count,"semantic_annotations_columns":dbcols,"readback_verified":True,
 "timestamp":datetime.now().astimezone().isoformat(),
 "provider_config":{"model":"qwen3-vl:8b","json_mode":False,"think":False,"response_format":None}}
OUT.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
n1=VAULT/"04-Workflow-SOPs"/"AI Director Vision Provider — Ollama Qwen3-VL.md";n1.parent.mkdir(parents=True,exist_ok=True)
n1.write_text("""# AI Director Vision Provider — Ollama Qwen3-VL

Updated: 2026-11-17

## Root cause

The AI Director's OpenAI-compatible vision provider forced a JSON response_format and consumed only choices[0].message.content. Ollama issue #12831 documents Qwen3-VL JSON-mode output being placed in the thinking channel rather than the final response. Issue #14798 documents the thinking variant ignoring think:false because its prompt template lacks the standard think switch; an Ollama collaborator advised using the dedicated instruct tag for a non-thinking model.

## Working configuration verified on this machine

The real AI Director provider was tested on an existing extracted color-managed frame from 0003_IMG_2828 - Copy.MOV.

- Model: qwen3-vl:8b
- Endpoint: Ollama OpenAI-compatible /v1/chat/completions
- Temperature: 0.0
- response_format: not sent (json_mode=false)
- think:false is sent as a hint, but do not assume this model honors it.
- Only final message content is read. Never promote message.thinking or reasoning into an editorial annotation.
- VisionAnalysis Pydantic validation succeeded.
- One-frame provider runtime: 162.4 seconds.
- Result: urban street establishing-shot description, with subjects, actions, mood, camera motion, story role and narrative value.
- The annotation was saved and read back through MediaMemory.save_semantic_annotation().

## Production behaviour

Keep the descriptive JSON instruction in the system prompt and omit forced JSON response_format for qwen3-vl:8b. Valid JSON is extracted only from final answer content and Pydantic validated. Pipeline catches provider errors per segment and should continue rather than abandon the whole vision stage.

A dedicated qwen3-vl:8b-instruct 6.2GB model tag is available in Ollama's public model library. It is a better non-thinking candidate if the thinking variant again returns empty final content. It has not been installed or tested here; do not claim it is active.

## Performance constraint

One frame/provider test took 162.4s. Do not launch the entire 230-segment vision batch on CPU until GPU inference or a smaller instruct VLM has been benchmarked. Process serially; one GPU model at a time. A small high-value segment batch can be sampled first.

## References

- https://github.com/ollama/ollama/issues/12831
- https://github.com/ollama/ollama/issues/14798
- https://github.com/ollama/ollama/issues/16945
- https://ollama.com/library/qwen3-vl/tags
""",encoding="utf-8")
n2=VAULT/"06-Test-Reports"/"Qwen3-VL AI Director Provider Repair.md";n2.parent.mkdir(parents=True,exist_ok=True)
n2.write_text("# Qwen3-VL AI Director Provider Repair\n\nDate: 2026-11-17\n\nStatus: PASS for one real segment.\n\n- Removed forced Ollama JSON response format from the Qwen3-VL 8B vision provider.\n- think:false is sent but treated as best-effort because model/template issues have been reported.\n- Kept final answer content as the only acceptable response source; reasoning/thinking fields are not parsed or stored.\n- Real provider call completed in 162.4 seconds and passed VisionAnalysis Pydantic validation.\n- Used MediaMemory repository method to save the sample annotation and confirmed read-back.\n- Total annotations in DB: "+str(count)+". The rest of the media library still requires a controlled serial vision pass.\n- Full verification JSON: Morning/12_Reports/qwen3vl_persisted_annotation_verification.json\n",encoding="utf-8")
readme=VAULT.parent.parent/"README.md"
if readme.exists():
 txt=readme.read_text(encoding="utf-8")
 if "AI Director Qwen3-VL vision fix" not in txt:
  txt+="\n## AI Director Qwen3-VL vision fix\n- qwen3-vl:8b now runs with json_mode=false; explicit JSON prompt and Pydantic schema validation remain.\n- Only final message.content is parsed. The reasoning/thinking field is never persisted.\n- One real provider call succeeded in 162.4 sec and one semantic annotation was saved/read back through MediaMemory.\n- Do not launch the full 230-segment CPU vision batch until performance and quality are assessed; use serial batches.\n"
  readme.write_text(txt,encoding="utf-8")
print(json.dumps(result,indent=2,ensure_ascii=False))
