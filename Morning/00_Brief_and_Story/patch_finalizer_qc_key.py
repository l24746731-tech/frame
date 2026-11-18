from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\finalize_cinematic_v3_studio.py")
s=p.read_text(encoding="utf-8")
old='all_decode_and_audio_pass"'
new='all_decode_and_audio_passed"'
if old not in s:raise SystemExit("Expected QC key mismatch not found")
p.write_text(s.replace(old,new),encoding="utf-8")
print("FIXED QC report field name")
