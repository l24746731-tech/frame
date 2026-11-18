from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\finalize_cinematic_v3_studio.py")
s=p.read_text(encoding="utf-8")
s=s.replace('all_decode_and_audio_passed"','all_decode_and_audio_pass"')
p.write_text(s,encoding="utf-8")
print("FINALIZER_QC_GATE_FIXED")
