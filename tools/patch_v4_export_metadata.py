from pathlib import Path
p=Path(r'C:\davinci ai\_VideoProductionStudio\tools\build_makemyclip_projects_v4.py')
s=p.read_text(encoding='utf-8-sig')
needle='''        outputs=[]\n        if exportable:\n            for fmt,ext in [("fcpxml","fcpxml"),("xmeml","xml")]:\n'''
replacement='''        outputs=[]\n        if exportable:\n            # Still-image ingest reports one frame. Extend metadata so XML exporters can create planned holds.
            session_path=workspace/"session.json"
            still_count=0
            if session_path.exists():
                session=json.loads(session_path.read_text(encoding="utf-8"))
                for entry in session.get("entries", []):
                    ref=entry.get("result", {}).get("ref", {})
                    if Path(ref.get("path", "")).suffix.lower() in {".jpg", ".jpeg", ".png", ".heic"}:
                        ref["durationSec"]=6.0
                        still_count+=1
                session_path.write_text(json.dumps(session,indent=2,ensure_ascii=False),encoding="utf-8")
            log.append(("still_duration_patch",0,f"Extended {still_count} still-image source references to 6 seconds"))
            for fmt,ext in [("fcpxml","fcpxml"),("xmeml","xml")]:
'''
if needle not in s: raise SystemExit('EXPORT_INSERT_ANCHOR_NOT_FOUND')
s=s.replace(needle,replacement,1)
p.write_text(s,encoding='utf-8')
print('INSERTED STILL DURATION PATCH')
