from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\pipeline\studio_pipeline.py")
s=p.read_text(encoding="utf-8")
if "def transcribe(args):" not in s:
    add=r'''
def transcribe(args):
    from faster_whisper import WhisperModel
    source = Path(args.source).resolve()
    if not inside(source):
        raise ValueError("Source must be inside C:\\davinci ai.")
    if not source.is_dir():
        raise ValueError("Source folder does not exist.")
    extensions = VIDEO_EXT | {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}
    paths = sorted((x for x in source.rglob("*") if x.is_file() and x.suffix.lower() in extensions
                    and "_VideoProductionStudio" not in x.parts and not any(y.startswith(".") for y in x.relative_to(ROOT).parts)),
                   key=lambda x: str(x).lower())
    if not paths:
        raise RuntimeError("No supported video/audio sources found.")
    threads = max(2, (os.cpu_count() or 4) // 2)
    print(f"Loading faster-whisper {args.model} on CPU int8 ({threads} threads)", flush=True)
    model = WhisperModel(args.model, device="cpu", compute_type="int8", cpu_threads=threads)
    output = WORK / "transcripts" / nowstamp()
    output.mkdir(parents=True, exist_ok=True)
    results = []
    for index, path in enumerate(paths, 1):
        try:
            segments, info = model.transcribe(str(path), beam_size=5, vad_filter=True,
                                               word_timestamps=True,
                                               language=None if args.language == "auto" else args.language)
            rows = []
            for segment in segments:
                words = []
                for word in (segment.words or []):
                    words.append({"start_s": round(float(word.start), 3),
                                  "end_s": round(float(word.end), 3),
                                  "word": word.word,
                                  "probability": round(float(word.probability), 4)})
                rows.append({"start_s": round(float(segment.start), 3),
                             "end_s": round(float(segment.end), 3),
                             "text": segment.text.strip(),
                             "words": words,
                             "no_speech_probability": round(float(segment.no_speech_prob), 4)})
            results.append({"source": str(path), "language": info.language,
                            "language_probability": round(float(info.language_probability), 4),
                            "duration_s": round(float(info.duration), 3),
                            "segments": rows, "status": "complete"})
            print(f"[{index}/{len(paths)}] {path.name}: {len(rows)} transcript segments", flush=True)
        except Exception as exc:
            results.append({"source": str(path), "status": "error",
                            "error": f"{type(exc).__name__}: {exc}"})
            print(f"[{index}/{len(paths)}] {path.name}: ERROR {exc}", flush=True)
    target = output / "transcripts.json"
    target.write_text(json.dumps({"created_at": datetime.now().isoformat(timespec="seconds"),
                                  "model": args.model, "device": "cpu", "compute_type": "int8",
                                  "language_requested": args.language, "files": results}, indent=2,
                                 ensure_ascii=False), encoding="utf-8")
    print(json.dumps({"path": str(target), "files": len(results),
                      "completed": sum(x.get("status") == "complete" for x in results),
                      "errors": sum(x.get("status") == "error" for x in results)}, indent=2), flush=True)

'''
    s=s.replace("def main():",add+"def main():")
    s=s.replace('    q=sub.add_parser("qc"); q.add_argument("--source",required=True); q.add_argument("--deep",action="store_true"); q.set_defaults(func=qc)',
'''    t=sub.add_parser("transcribe"); t.add_argument("--source",default=str(ROOT)); t.add_argument("--model",default="base"); t.add_argument("--language",default="auto"); t.set_defaults(func=transcribe)
    q=sub.add_parser("qc"); q.add_argument("--source",required=True); q.add_argument("--deep",action="store_true"); q.set_defaults(func=qc)''')
p.write_text(s,encoding="utf-8")
print("Transcription command added:", "def transcribe(args)" in s, 'parser:', 'sub.add_parser("transcribe")' in s)
