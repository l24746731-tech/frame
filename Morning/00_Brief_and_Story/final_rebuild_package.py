from pathlib import Path
import zipfile,json,xml.etree.ElementTree as ET,urllib.parse,time
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
delivery=root/"00_Delivery";reports=root/"12_Reports";exports=root/"09_Exports"/"FFmpeg_StudioEngine"
prem_media=root/"09_Exports"/"Adobe_Premiere_Pro_2020"/"Import_Ready"
xml_dir=root/"03_Premiere_Project"/"Interchange_XMEML_Legacy"/"Morning_V2"
# Relink XML packages to the app-specific media staging folder.
for xf in xml_dir.glob("*.xml"):
 typ="Longform" if (prem_media/"Longform"/(xf.stem+".mp4")).exists() else "Shorts"
 media=prem_media/typ/(xf.stem+".mp4")
 if not media.exists():continue
 tree=ET.parse(xf);rt=tree.getroot()
 for p in rt.findall(".//pathurl"):p.text=urllib.parse.quote(media.resolve().as_uri(),safe=":/")
 ET.indent(rt,space="  ");tree.write(xf,encoding="utf-8",xml_declaration=True)
# Rebuild clean archive to avoid duplicate member names.
zip_path=delivery/"Morning_Studio_Deliverables_20261117.zip"
if zip_path.exists():zip_path.unlink()
members={}
def add(f,arc):
 if f and f.exists() and f.is_file():members[arc]=f
# Master videos.
for f in exports.rglob("*.mp4"):add(f,"Video_Masters/"+str(f.relative_to(exports)))
# Graded stills.
for f in (root/"06_Photo_Stills").rglob("*.jpg"):add(f,"Photo_Stills/"+str(f.relative_to(root/"06_Photo_Stills")))
# Resolve native projects.
for f in (root/"02_Resolve_Project"/"Morning_V2_Native").glob("*.drp"):add(f,"Resolve_Projects/"+f.name)
# Premiere import packages and baseline native projects.
for f in xml_dir.glob("*.xml"):add(f,"Premiere_XML/"+f.name)
for f in (root/"03_Premiere_Project"/"Native_PRPROJ").glob("*.prproj"):add(f,"Premiere_Baseline/"+f.name)
# Review contact sheets and photo grade contact.
for f in (root/"11_Comparison_and_Review").glob("*"):
 if f.is_file():add(f,"Review/"+f.name)
# Reports, QC, manifests, audit evidence.
for f in reports.iterdir():
 if f.is_file() and f.suffix.lower() in {".json",".csv",".log",".txt"}:add(f,"Reports/"+f.name)
for f in [delivery/"Morning_Studio_Production_Report.md",delivery/"Installed_Studio_Tools_and_Models.md",delivery/"delivery_manifest.json"]:
 add(f,"Reports/"+f.name)
# Tool scripts.
scripts=root/"00_Brief_and_Story"
for name in ["render_morning_v2.py","grade_morning_photos.py","full_video_qc.py","build_morning_resolve_projects.py","prepare_app_handoffs.py","run_comfy_slowmo_v5.py","build_final_report_and_package.py","verify_and_finalize_package.py"]:
 add(scripts/name,"Scripts/"+name)
# VFX workflow files and Wan template.
add(root/"05_VFX_and_Generative"/"RTXVideoFrameGeneration_Official_Workflow.json","VFX/RTXVideoFrameGeneration_Official_Workflow.json")
add(Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\user\default\workflows\Wan2.2-TI2V-5B-Official.json"),"VFX/Wan2.2-TI2V-5B-Official.json")
readme=delivery/"README.txt"
readme.write_text("""MORNING STUDIO V2 DELIVERY PACKAGE

Start with Reports/Morning_Studio_Production_Report.md.

Video_Masters: 8 long-form films and 12 Shorts.
Photo_Stills: graded aspect-ratio variants and square alternates.
Resolve_Projects: two native DaVinci Resolve DRP projects.
Premiere_XML: 20 Final Cut Pro 7 XML interchange packages for Premiere Pro 2020. XML media references point to the app-specific Import_Ready media folder on the production workstation.
Premiere_Baseline: safe copies of the pre-existing Premiere project and rollback copy.
Review: sampled-frame contact sheets.
Scripts: render, photo-grade, QC and NLE handoff scripts.
VFX: RTX frame-generation workflow and Wan 2.2 workflow template.

The video masters were authored by the FFmpeg Studio Engine. Resolve projects contain each finished master as a single-clip sequence with audio on A1. Premiere XMLs are import packages, not a native V2 PRPROJ.

Original camera media and large model weights are intentionally excluded. They remain on the workstation in their existing locations. The NVIDIA VFX frame-generation test did not complete because the proprietary NVIDIA VFX SDK runtime DLL is missing; see the report.
""",encoding="utf-8")
add(readme,"README.txt")
with zipfile.ZipFile(zip_path,"w",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 for arc,f in members.items():z.write(f,arc)
with zipfile.ZipFile(zip_path,"r") as z:
 bad=z.testzip();entries=len(z.namelist());total=sum(x.file_size for x in z.infolist())
result={"zip":str(zip_path),"zip_bytes":zip_path.stat().st_size,"entries":entries,"uncompressed_bytes":total,"integrity":"PASS" if bad is None else "FAIL "+str(bad),"premiere_xmls_relinked":len(list(xml_dir.glob("*.xml"))),"completed":time.strftime("%Y-%m-%dT%H:%M:%S")}
(delivery/"final_package_verification.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result,indent=2))
