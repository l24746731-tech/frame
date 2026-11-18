from pathlib import Path
import json, csv, hashlib, zipfile, time, xml.etree.ElementTree as ET, shutil
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
reports=root/"12_Reports"; exports=root/"09_Exports"/"FFmpeg_StudioEngine"
delivery=root/"00_Delivery";delivery.mkdir(parents=True,exist_ok=True)
qc=json.loads((reports/"v2_full_qc_summary.json").read_text(encoding="utf-8-sig"))
items=json.loads((reports/"v2_full_qc.json").read_text(encoding="utf-8-sig"))
photos=json.loads((root/"06_Photo_Stills"/"photo_grade_manifest.json").read_text(encoding="utf-8-sig"))
resolve=json.loads((reports/"resolve_projects_summary.json").read_text(encoding="utf-8-sig"))
prem=json.loads((reports/"premiere_launch_audit.json").read_text(encoding="utf-8-sig"))
integration=json.loads((reports/"local_editorial_integration_audit.json").read_text(encoding="utf-8-sig"))
vfx=json.loads((reports/"comfy_slowmo_run_v5.json").read_text(encoding="utf-8-sig"))
xml_dir=root/"03_Premiere_Project"/"Interchange_XMEML_Legacy"/"Morning_V2"
xml_files=sorted(xml_dir.glob("*.xml"))
xml_ok=[]
for f in xml_files:
 try: ET.parse(f);xml_ok.append(f.name)
 except Exception as e: xml_ok.append({"file":f.name,"error":repr(e)})
resolve_summary=[]
for p in resolve:
 resolve_summary.append({"project":p.get("project"),"group":p.get("group"),"fps":p.get("fps"),"canvas":p.get("canvas"),"timelines":len(p.get("timelines",[])),"verified_timelines":sum(bool(t.get("verified")) for t in p.get("timelines",[])),"drp":p.get("drp")})
premiere_status={"app_launched":bool(prem.get("startRequested")) and bool(prem.get("after")),"existing_project_copy_open_attempted":prem.get("project"),"mcp_bridge_server_present":integration.get("premiere_server_exists"),"bridge_telemetry":"healthy / idle","project_read_write":"failed: Unknown error exception","native_v2_prproj_created":False,"xml_import_packages":len(xml_ok),"xml_packages_well_formed":sum(isinstance(x,str) for x in xml_ok)}
tools={
 "host":{"os":"Windows 11","cpu":"AMD Ryzen 9 HX","gpu":"NVIDIA GeForce RTX 5070 Laptop GPU (8 GB VRAM)","ram_gb":24,"resolve":"DaVinci Resolve Studio 19.1.3.7","premiere":"Adobe Premiere Pro 2020 14.5.0.51"},
 "installed":{"ComfyUI":"0.45.0","PyTorch":"2.14.1+cu130","MakeMyClip_editor_CLI":"installed; doctor checks passed","Whisper_cpp":"installed; whisper-cli and ggml-base.bin present","ComfyUI_VideoHelperSuite":"installed and video nodes loaded","ComfyUI_NVIDIA_VFX_Nodes":"installed and nodes registered; runtime unavailable because NVVideoEffects.dll is missing","AI_Director":"installed; analysis pipeline completed with semantic-vision stage failure","Ollama_models":["qwen3-vl:8b","qwen3:8b","qwen3-vl-embedding-2b","qwen3.5:4b","qwen2.5-coder:7b","nemotron-3-nano:4b","nexus-2b-think:latest","NEXUS Qwen3.5 variants"]},
 "models":{"Wan_2.2_TI2V_5B":{"diffusion_bytes":9999658848,"vae_bytes":1409400960,"umt5_fp8_bytes":6735906897,"generation_test":"not run; no synthetic AI b-roll included"}}
}
tool_json=reports/"installed_tools_and_models.json";tool_json.write_text(json.dumps(tools,indent=2),encoding="utf-8")
longs=[x for x in items if x.get("folder")=="Longform_16x9"];shorts=[x for x in items if x.get("folder")=="Shorts_9x16"]
lines=[
"# Morning Studio — Production & QC Report","",
"Production date: 17 November 2026  ",
"Workspace: C:\\davinci ai\\_VideoProductionStudio\\Morning  ",
"Primary output: 09_Exports\\FFmpeg_StudioEngine","",
"## Executive result","",
f"- 20 finished MP4 masters: {len(longs)} long-form films and {len(shorts)} vertical Shorts.",
f"- Total runtime: {qc['total_duration_s']/60:.2f} minutes.",
f"- Total MP4 size: {qc['total_bytes']/1e9:.2f} GB (decimal).",
f"- Automated file QC: {qc['decode_pass']}/{qc['videos_found']} full decodes passed; {qc['audio_streams']}/{qc['videos_found']} have audio streams; {qc['flagged']} QC-flagged files.",
f"- Photo outputs: {photos['count']} graded aspect-ratio/style variants plus {photos['square_variants']} square alternates.",
f"- DaVinci Resolve: two native DRP projects, {sum(x['timelines'] for x in resolve_summary)} timelines created and readback-verified.",
f"- Premiere Pro: 20 XMEML interchange packages generated and XML-validated; no new native PRPROJ could be verified.","",
"## Video deliverables","",
"| # | Deliverable | Runtime | Frame rate | Resolution |","|---:|---|---:|---:|---:|"
]
for i,x in enumerate(items,1):
 v=x.get("video") or {}
 lines.append(f"| {i} | {x['file']} | {x.get('duration_s',0):.1f}s | {v.get('avg_frame_rate','?')} | {v.get('width','?')}x{v.get('height','?')} |")
lines += [
"","Long-form treatments: cinematic travel, night/city, adventure, people-and-memories, scenic, luxury, documentary and nostalgic.",
"Shorts: 12 distinct 9:16 edits with adventure, scenic, social, nostalgic, monochrome and travel treatments.","",
"## Photo deliverables","",
f"- {photos['count']} style/aspect-ratio variants and {photos['square_variants']} square alternates.",
"- Output folders: 06_Photo_Stills\\Graded_16x9, Graded_9x16, Graded_1x1.",
"- These are graded still variants derived from the photo analysis stills; they are not claimed as AI object removal, portrait retouch or generative fill.","",
"## DaVinci Resolve Studio 19","",
"| Project | Timeline canvas | Timelines | Verified |","|---|---:|---:|---:|"
]
for p in resolve_summary: lines.append(f"| {p['project']} | {p['canvas'][0]}x{p['canvas'][1]} @ {p['fps']} fps | {p['timelines']} | {p['verified_timelines']} |")
lines += [
"","Project files are in 02_Resolve_Project\\Morning_V2_Native. Each sequence contains its finished master on V1 and its embedded audio on A1. Timeline item counts were read back successfully. The MP4s themselves were authored by the FFmpeg Studio Engine; Resolve projects are native review/finishing containers, not source-footage multi-cut edits, and Resolve did not render these masters.","",
"## Adobe Premiere Pro 2020","",
"- Premiere Pro 2020 was launched with a safe copy of the existing working project.",
"- The installed Premiere MCP server is present and its bridge telemetry reported healthy/idle, but project operations (open_project, get_project_info, list_sequences) returned Unknown error exception.",
"- Twenty Final Cut Pro 7 XML interchange files were generated and parsed successfully. Import folder: 03_Premiere_Project\\Interchange_XMEML_Legacy\\Morning_V2.",
"- Media is staged in 09_Exports\\Adobe_Premiere_Pro_2020\\Import_Ready.",
"- No new native Premiere PRPROJ containing the 20 V2 sequences is claimed. The previous PRPROJ working copy and rollback copy remain preserved in 03_Premiere_Project\\Native_PRPROJ.","",
"## Automated QC performed","",
"- FFprobe stream/format inspection for every MP4.",
"- Full FFmpeg decode to null for every MP4.",
"- Sustained black detection: blackdetect=d=2:pix_th=0.10.",
"- Sustained silence detection: silencedetect=noise=-50dB:d=2.",
"- Four sampled frames per video extracted into the contact sheet for visual review.",
"- XML well-formedness validation for Premiere interchange files.",
"- Resolve timeline video/audio track readback verification.","",
"QC limitation: this is automated technical validation plus contact-sheet inspection, not a human real-time playback review of every complete film. Music licensing and usage rights have not been verified.","",
"## Open-source / local tools installed","",
"- ComfyUI and ComfyUI-VideoHelperSuite are installed; video loading, frame extraction and video combining nodes are registered.",
"- ComfyUI NVIDIA VFX Nodes are installed (Apache-2.0 code) and registered. The first frame-generation test reached the node but failed with NvVFX_CreateEffect failed: Error loading the dynamic library (code -11). The NVIDIA VFX SDK core runtime (NVVideoEffects.dll) is absent from the machine. NVIDIA distributes the SDK core/features through NGC and requires an NGC account/API key, so that proprietary runtime was not downloaded or bypassed.",
"- MakeMyClip editor CLI doctor passed Node.js, FFmpeg, drawtext, vidstab, workspace, font and Whisper checks. The MCP config was updated to point to the Morning workspace.",
"- Whisper.cpp binary and base model are present.",
"- Wan 2.2 TI2V 5B model files are present locally (about 17.8 GB combined); a generative clip was not run for this batch.","",
"## Critical limitations / not yet completed","",
"1. The AI Director analysis database contained 142 assets, 230 segments, 690 representative frames, 58 transcripts and 119 embeddings, but 0 semantic annotations. The vision phase failed JSON parsing. The raw Qwen3-VL 8B test was slow on CPU, so semantic vision was not used as a reliable per-shot director for these edits.",
"2. The video edit plans were built from the existing curated segment plans and deterministic render script; they are not a new fully AI-selected, semantic story edit.",
"3. The Resolve projects contain finished MP4s as single-clip sequences; they do not contain the original footage as a fully editable multi-shot timeline with individual source cuts, grading nodes, Fusion VFX, Fairlight mixes or subtitle tracks.",
"4. The Premiere bridge could not verify project operations; only XML import packages and media staging are provided.",
"5. NVIDIA VFX frame generation did not complete because the SDK runtime DLL is missing. No AI-generated B-roll or RTX interpolation is included in the masters.",
"6. The source originals were not overwritten. However, a pre-run SHA-256 baseline was not captured, so this report does not claim cryptographic proof of source immutability.","",
"## Main folders","",
"- 09_Exports\\FFmpeg_StudioEngine\\Longform_16x9 — 8 long-form MP4 masters.",
"- 09_Exports\\FFmpeg_StudioEngine\\Shorts_9x16 — 12 Shorts MP4 masters.",
"- 09_Exports\\DaVinci_Resolve_Studio19\\Final_Masters — app-specific handoff media (hardlinks to the masters).",
"- 09_Exports\\Adobe_Premiere_Pro_2020\\Import_Ready — app-specific handoff media (hardlinks to the masters).",
"- 06_Photo_Stills — 201 graded still outputs.",
"- 02_Resolve_Project\\Morning_V2_Native — two Resolve DRP projects.",
"- 03_Premiere_Project\\Interchange_XMEML_Legacy\\Morning_V2 — 20 Premiere XML imports.",
"- 11_Comparison_and_Review\\video_contact_sheet_4frames.jpg — four sampled frames from each video.",
"- 12_Reports — QC data, manifests, tool audits and project verification logs.","",
"## Official tool references","",
"- NVIDIA VFX Nodes for ComfyUI: https://github.com/Comfy-Org/ComfyUI_Nvidia_VFX_Nodes",
"- ComfyUI VideoHelperSuite: https://github.com/Kosinkadink/ComfyUI-VideoHelperSuite",
"- NVIDIA VFX SDK installation requirements: https://docs.nvidia.com/maxine/vfx/latest/WindowsVFXSDK/InstalltheVFXSDK.html","",
"---","",
"Status: the Morning V2 media deliverable set and Resolve handoff projects are built and technically checked. The complete AI-directed, native multi-cut finishing pipeline across both Resolve and Premiere is not complete; the blockers above are recorded rather than presented as finished work."
]
report_md=delivery/"Morning_Studio_Production_Report.md";report_md.write_text("\n".join(lines),encoding="utf-8")
tool_lines=[
"# Installed Studio Tools and Models","",
"## Verified local stack","",
"- Windows 11; Ryzen 9 HX; RTX 5070 Laptop GPU (8 GB VRAM); 24 GB RAM.",
"- DaVinci Resolve Studio 19.1.3.7; Adobe Premiere Pro 2020 14.5.0.51.",
"- ComfyUI 0.45.0; PyTorch 2.14.1+cu130; VideoHelperSuite.",
"- NVIDIA VFX Nodes registered; NVIDIA VFX SDK runtime missing (NVVideoEffects.dll).",
"- MakeMyClip CLI installed; doctor status: PASS.",
"- Whisper.cpp installed; whisper-cli and ggml-base.bin present.",
"- Ollama local models: qwen3-vl:8b, qwen3:8b, qwen3-vl-embedding-2b, qwen3.5:4b, qwen2.5-coder:7b, nemotron-3-nano:4b, nexus-2b-think and NEXUS Qwen3.5 variants.","",
"## Local video-generation weights","",
"- Wan 2.2 TI2V 5B diffusion: 9,999,658,848 bytes.",
"- Wan 2.2 VAE: 1,409,400,960 bytes.",
"- UMT5 FP8: 6,735,906,897 bytes.",
"- Model files are already in the local ComfyUI models directory; they are not duplicated into the deliverables ZIP.","",
"## Notes","",
"- The NVIDIA VFX custom-node source is open source, but the NVIDIA SDK runtime and feature packages are separately licensed and distributed through NGC.",
"- The MakeMyClip doctor passed its required local checks. This does not mean Premiere MCP host operations succeeded.",
"- No additional paid software or API subscriptions were purchased."
]
tool_md=delivery/"Installed_Studio_Tools_and_Models.md";tool_md.write_text("\n".join(tool_lines),encoding="utf-8")
shutil.copy2(report_md,root/"Production_Report.md");shutil.copy2(tool_md,root/"Installed_Studio_Tools_and_Models.md")
# Hash all generated deliverables.
hash_path=reports/"generated_asset_sha256.csv"
with hash_path.open("w",newline="",encoding="utf-8-sig") as h:
 w=csv.writer(h);w.writerow(["relative_path","bytes","sha256"])
 for f in sorted(list(exports.rglob("*.mp4"))+list((root/"06_Photo_Stills").rglob("*.jpg"))):
  dig=hashlib.sha256()
  with f.open("rb") as stream:
   for chunk in iter(lambda:stream.read(4*1024*1024),b""):dig.update(chunk)
  w.writerow([str(f.relative_to(root)),f.stat().st_size,dig.hexdigest()])
# Package all masters once, photo variants, NLE projects, interchange XML, review, scripts and reports.
zip_path=delivery/"Morning_Studio_Deliverables_20261117.zip"
include=[]
for folder in [exports,root/"06_Photo_Stills",root/"02_Resolve_Project"/"Morning_V2_Native",xml_dir,root/"11_Comparison_and_Review"]:
 if folder.exists(): include.extend(f for f in folder.rglob("*") if f.is_file() and f.suffix.lower() in {".mp4",".jpg",".drp",".xml",".json",".csv",".md",".png"})
for f in [report_md,tool_md,hash_path,reports/"v2_full_qc.json",reports/"v2_full_qc.csv",reports/"v2_full_qc_summary.json",reports/"resolve_projects_summary.json",reports/"premiere_xml_manifest.json",reports/"local_editorial_integration_audit.json",reports/"nle_integration_audit.json",reports/"vfx_and_nle_host_audit.json",reports/"installed_tools_and_models.json"]:
 if f.exists():include.append(f)
include.extend(f for f in (root/"03_Premiere_Project"/"Native_PRPROJ").glob("*.prproj") if f.exists())
script_dir=root/"00_Brief_and_Story"
for name in ["render_morning_v2.py","grade_morning_photos.py","full_video_qc.py","build_morning_resolve_projects.py","prepare_app_handoffs.py","run_comfy_slowmo_v5.py"]:
 f=script_dir/name
 if f.exists():include.append(f)
unique=[];seen=set()
for f in include:
 key=str(f.resolve()).casefold()
 if key not in seen:seen.add(key);unique.append(f)
with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 for f in unique:
  if not f.is_file():continue
  if f in [report_md,tool_md]: arc="Reports/"+f.name
  elif f.is_relative_to(exports): arc="Video_Masters/"+str(f.relative_to(exports))
  elif f.is_relative_to(root/"06_Photo_Stills"): arc="Photo_Stills/"+str(f.relative_to(root/"06_Photo_Stills"))
  elif f.is_relative_to(root/"02_Resolve_Project"/"Morning_V2_Native"): arc="Resolve_Projects/"+f.name
  elif f.is_relative_to(xml_dir): arc="Premiere_XML/"+f.name
  elif f.is_relative_to(root/"11_Comparison_and_Review"): arc="Review/"+f.name
  elif f.is_relative_to(script_dir): arc="Scripts/"+f.name
  elif f.suffix.lower()==".prproj": arc="Premiere_Baseline/"+f.name
  else: arc="Reports/"+f.name
  z.write(f,arc)
bundle={"report":str(report_md),"tools_report":str(tool_md),"zip":str(zip_path),"zip_bytes":zip_path.stat().st_size,"zip_entries":len(unique),"videos":qc["videos_found"],"longform":len(longs),"shorts":len(shorts),"full_decode_pass":qc["decode_pass"],"audio_streams":qc["audio_streams"],"qc_flags":qc["flagged"],"photo_variants":photos["count"],"square_variants":photos["square_variants"],"resolve_projects":resolve_summary,"premiere":premiere_status,"premiere_xml_valid":sum(isinstance(x,str) for x in xml_ok),"vfx_status":vfx.get("status"),"completed_at":time.strftime("%Y-%m-%dT%H:%M:%S")}
(delivery/"delivery_manifest.json").write_text(json.dumps(bundle,indent=2),encoding="utf-8")
print(json.dumps(bundle,indent=2))
