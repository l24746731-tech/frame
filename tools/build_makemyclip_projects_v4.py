from pathlib import Path
import importlib.util, subprocess, os, json, re, time, traceback

WORK=Path(r"C:\davinci ai\_VideoProductionStudio")
SCRIPT=WORK/"tools"/"render_travel_edits.py"
spec=importlib.util.spec_from_file_location("travel_edits",SCRIPT)
module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
EDITS=module.EDITS
NODE=Path(r"C:\Program Files\nodejs\node.exe")
CLI=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\@makemyclip\editor\dist\cli.js")
ROOT=Path(r"C:\davinci ai")
MROOT=WORK/"05_MakeMyClip_v4"; LOGS=WORK/"logs"
MROOT.mkdir(parents=True,exist_ok=True); LOGS.mkdir(parents=True,exist_ok=True)

def call(workspace,args):
    env=os.environ.copy(); env["MAKEMYCLIP_WORKSPACE"]=str(workspace)
    cmd=[str(NODE),str(CLI)]+args
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,encoding="utf-8",errors="replace",env=env,timeout=240)
        return r.returncode, (r.stdout or "")+(r.stderr or "")
    except subprocess.TimeoutExpired as e:
        return 124, "CLI_TIMEOUT after 240 seconds: " + str(e)

def parse_json(output):
    # MakeMyClip pretty-prints JSON across multiple lines; decode the first complete object.
    decoder=json.JSONDecoder()
    for i,ch in enumerate(output):
        if ch=='{':
            try:
                value,end=decoder.raw_decode(output[i:])
                if isinstance(value,dict): return value
            except Exception:
                continue
    return None

def main():
    results=[]
    requested={x.strip() for x in os.environ.get("MCP_PROJECT_IDS", "").split(",") if x.strip()}
    chosen=[edit for edit in EDITS if (not requested or edit["id"] in requested)]
    for edit in chosen:
        workspace=MROOT/edit["id"]
        workspace.mkdir(parents=True,exist_ok=True)
        log=[]
        size="--width",str(edit["width"]),"--height",str(edit["height"]),"--fps",str(edit["fps"])
        rc,out=call(workspace,["timeline","new",*size])
        log.append(("new",rc,out))
        if rc!=0: 
            results.append({"id":edit["id"],"ok":False,"error":out[-1200:]}); continue
        cursor=0.0
        rc,out=call(workspace,["timeline","add-text",edit["title"],"2.5","--start","0","--font","58","--color","#ffffff","--background","#0b1119"])
        title_data=parse_json(out); title_id=title_data.get("clipId") if title_data else None
        log.append(("title",rc,out))
        if rc!=0:
            results.append({"id":edit["id"],"ok":False,"error":"title: "+out[-1200:]}); continue
        cursor=2.5
        previous_id=title_id
        successful=0; dropped=[]
        for seg in edit["segments"]:
            if seg["kind"]=="video":
                src=ROOT/seg["file"]; start=float(seg["start"]); end=start+float(seg["duration"])
                if not src.exists(): dropped.append(seg["file"]); continue
                addargs=["timeline","add-media",str(src),f"{start:.4f}",f"{end:.4f}","--start",f"{cursor:.4f}"]
                expected=float(seg["duration"])
            else:
                stem=Path(seg["file"]).stem
                src=WORK/"01_Analysis"/"photo_thumbs"/(stem+".jpg")
                if not src.exists():
                    alt=WORK/"01_Analysis"/"photo_thumbs"/(stem+" - Copy.jpg")
                    if alt.exists(): src=alt
                if not src.exists(): dropped.append(seg["file"]); continue
                addargs=["timeline","add-media",str(src),"0",f"{float(seg['duration']):.4f}","--start",f"{cursor:.4f}"]
                expected=float(seg["duration"])
            rc,out=call(workspace,addargs); data=parse_json(out); log.append(("add",rc,out))
            if rc!=0 or not data or not data.get("clipId"):
                dropped.append({"file":seg["file"],"error":out[-400:]}); continue
            clip_id=data["clipId"]; successful+=1
            if previous_id:
                tr_kind="fade"
                rc2,out2=call(workspace,["timeline","transition",previous_id,tr_kind,"0.28"])
                log.append(("transition",rc2,out2))
            previous_id=clip_id
            cursor+=expected
        # End slate after all media.
        rc,out=call(workspace,["timeline","add-text",edit["tagline"],"2.4","--start",f"{cursor:.4f}","--font","30","--color","#ffffff","--background","#0b1119"])
        end_data=parse_json(out); log.append(("end",rc,out))
        if end_data and end_data.get("clipId") and previous_id:
            rc2,out2=call(workspace,["timeline","transition",previous_id,"fade","0.28"])
            log.append(("end_transition",rc2,out2))
        rc,show=call(workspace,["timeline","show"]); log.append(("show",rc,show))
        try: state=parse_json(show)
        except: state=None
        exportable=bool(state and state.get("exportable"))
        outputs=[]
        if exportable:
            # Still-image ingest reports one frame. Extend metadata so XML exporters can create planned holds.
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
                dest=WORK/"07_Project_Files"/("DaVinci" if fmt=="fcpxml" else "Premiere")/edit["id"]
                dest.mkdir(parents=True,exist_ok=True)
                outpath=dest/(edit["id"]+"."+ext)
                rc,txt=call(workspace,["timeline","export",str(outpath),"--format",fmt])
                log.append((fmt,rc,txt))
                if rc==0 and outpath.exists(): outputs.append(str(outpath))
            # Save a JSON state log and copy a human-readable text log.
        result={"id":edit["id"],"ok":exportable and bool(outputs),"segments_added":successful,"segments_dropped":dropped,
                "durationSec":state.get("durationSec") if state else None,"canvas":state.get("canvas") if state else None,
                "exportable":exportable,"outputs":outputs,"workspace":str(workspace)}
        (workspace/"build_log.txt").write_text("\n\n".join(f"## {k} rc={rc}\n{out}" for k,rc,out in log),encoding="utf-8")
        (workspace/"timeline_state.json").write_text(json.dumps(state,indent=2,ensure_ascii=False) if state else "null",encoding="utf-8")
        results.append(result); print("PROJECT_RESULT",json.dumps(result,ensure_ascii=False),flush=True)
    target=WORK/os.environ.get("MCP_RESULTS_NAME", "makemyclip_project_results_remaining.json")
    target.write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    print("PROJECT_BATCH_DONE",len(results),flush=True)

if __name__=="__main__":
    try: main()
    except Exception: traceback.print_exc()







