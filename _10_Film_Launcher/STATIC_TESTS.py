from __future__ import annotations
import importlib.util
import json
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).with_name("FRAME_STUDIO_10_FILMS_5_SHORTS.py")
spec = importlib.util.spec_from_file_location("frame_studio_10film", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

assert len(module.FILMS) == 10
assert sum(1 for x in module.FILMS if x["kind"] == "longform") == 5
assert sum(1 for x in module.FILMS if x["kind"] == "short") == 5
assert len({x["slug"] for x in module.FILMS}) == 10
assert all(210 <= x["duration"] <= 330 for x in module.FILMS if x["kind"] == "longform")
assert all(x["duration"] == 35 for x in module.FILMS if x["kind"] == "short")
assert module.SDXL_MIN_BYTES == 6_800_000_000
assert callable(module.ensure_sdxl_checkpoint)
assert module.resolve_profile_choice("documentary", [{"name": "documentary"}], "travel_vlog") == "documentary"
assert module.resolve_profile_choice("missing_profile", [{"name": "travel_vlog"}], "travel_vlog") == "travel_vlog"
assert module.resolve_profile_choice("missing_profile", [], None) is None

with tempfile.TemporaryDirectory() as td:
    root = Path(td) / "20_Five_Films_Five_Shorts_STATIC_TEST"
    root.mkdir()
    (root / "production_state.json").write_text(json.dumps({"films": {}, "resolve": {}}), encoding="utf-8")
    module.configure_output_root(root)
    assert module.STATE_FILE == root / "production_state.json"
    assert module.DIRS["longforms"] == root / "04_Final_Masters" / "Longform_16x9"
    assert module.find_resume_root(root) == root

assert module.ffmpeg_escape_text("A:B % C") == "A\\:B \\% C"
print("STATIC TESTS PASS: ten unique edits, five longforms, five shorts, output folder rebinding, resume root, and title escaping.")
