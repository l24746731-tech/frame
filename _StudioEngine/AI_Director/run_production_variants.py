from __future__ import annotations
import json, os, re, shutil, subprocess, sys, time
from datetime import datetime
from pathlib import Path

APP = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director")
UV = APP / "desktop" / "bin" / "uv.exe"
SOURCE = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director\source_media")
WORK = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\AI_Director")
VARIANTS = WORK / "production_variants.json"
OUTPUT = WORK / "deliverables"
REPORT = WORK / "variant_execution_report.json"
LOGDIR = WORK / "logs" / "variant_runs"

def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write_json(path: Path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)

def cli(args, log_path: Path):
    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["HF_HUB_DISABLE_TELEMETRY"] = "1"
    cmd = [str(UV), "run", "--directory", str(APP), "--no-sync", "aidirector", *map(str,args)]
    result = subprocess.run(cmd, cwd=APP, env=env, text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding="utf-8", errors="replace", check=False)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    log_path.write_text("$ " + subprocess.list2cmdline(cmd) + "\n\n" + result.stdout,
                        encoding="utf-8")
    if result.returncode:
        raise RuntimeError(f"AI Director exited {result.returncode}; see {log_path}\n{result.stdout[-3000:]}")
    return result.stdout

def main():
    if not UV.is_file() or not SOURCE.is_dir():
        raise SystemExit("AI Director installation or curated source-media folder is missing.")
    variants = read_json(VARIANTS)
    report = read_json(REPORT) if REPORT.exists() else {
        "created_at":datetime.now().isoformat(timespec="seconds"),
        "source":str(SOURCE),"variants":{}
    }
    for i, spec in enumerate(variants, 1):
        vid = spec["id"]
        record = report["variants"].get(vid, {})
        if record.get("status") == "complete" and record.get("fcpxml") and Path(record["fcpxml"]).exists():
            print(f"[{i}/{len(variants)}] SKIP {vid} already complete", flush=True)
            continue
        dest = OUTPUT / vid
        dest.mkdir(parents=True, exist_ok=True)
        logbase = LOGDIR / vid
        record.update({"title":spec["title"],"status":"running",
                       "started_at":datetime.now().isoformat(timespec="seconds"),
                       "profile":spec["profile"],"duration_seconds":spec["duration_seconds"],
                       "canvas":spec["format"]})
        report["variants"][vid] = record
        write_json(REPORT, report)
        print(f"[{i}/{len(variants)}] EDIT {vid}: {spec['title']} ({spec['profile']})", flush=True)
        try:
            args = [
                "edit", str(SOURCE),
                "--duration", str(spec["duration_seconds"]),
                "--profile", spec["profile"],
                "--prompt", spec["prompt"],
                "--flow", spec["flow"],
                "--canvas", spec["format"],
                "--captions", "none"
            ]
            if spec.get("subtitles"): args.append("--subtitles")
            if spec.get("music_dir"): args += ["--music-dir", spec["music_dir"]]
            output = cli(args, logbase.with_suffix(".edit.log"))
            match = re.search(r"edit plan:\s*([^\s]+)", output)
            if not match:
                raise RuntimeError("Could not parse the new plan ID from CLI output.")
            plan_id = match.group(1)
            record["plan_id"] = plan_id
            record["plan_json"] = str(WORK / "plans" / f"{plan_id}.json")
            preview_match = re.search(r"preview:\s*(.+)", output)
            if preview_match:
                preview = Path(preview_match.group(1).strip())
                if preview.exists():
                    preview_dest = dest / f"{vid}_AI_Director_Preview.mp4"
                    shutil.copy2(preview, preview_dest)
                    record["preview"] = str(preview_dest)
            for fmt, suffix in (("fcpxml",".fcpxml"),("otio",".otio"),("edl",".edl"),("srt",".srt")):
                outpath = dest / f"{vid}{suffix}"
                exp = cli(["export", plan_id, "--format", fmt, "--output", str(outpath)],
                          logbase.with_suffix(f".{fmt}.log"))
                if not outpath.exists():
                    raise RuntimeError(f"{fmt} export did not create {outpath}. Output: {exp[-1000:]}")
                record[fmt] = str(outpath)
            record["status"] = "complete"
            record["finished_at"] = datetime.now().isoformat(timespec="seconds")
            record["title"] = spec["title"]
            print(f"[{i}/{len(variants)}] COMPLETE {vid} plan={plan_id}", flush=True)
        except Exception as exc:
            record["status"] = "failed"
            record["error"] = f"{type(exc).__name__}: {exc}"
            record["failed_at"] = datetime.now().isoformat(timespec="seconds")
            print(f"[{i}/{len(variants)}] FAILED {vid}: {record['error']}", flush=True)
        finally:
            report["variants"][vid] = record
            write_json(REPORT, report)
    counts = {}
    for item in report["variants"].values():
        counts[item["status"]] = counts.get(item["status"],0) + 1
    report["summary"] = {"total":len(variants),"counts":counts,
                         "updated_at":datetime.now().isoformat(timespec="seconds")}
    write_json(REPORT, report)
    print(json.dumps(report["summary"],indent=2),flush=True)

if __name__ == "__main__":
    main()
