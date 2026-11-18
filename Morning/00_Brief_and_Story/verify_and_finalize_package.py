from pathlib import Path
import zipfile,json
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning")
delivery=root/"00_Delivery"; reports=root/"12_Reports"
zip_path=delivery/"Morning_Studio_Deliverables_20261117.zip"
extras=[
 (delivery/"delivery_manifest.json","Reports/delivery_manifest.json"),
 (reports/"comfy_slowmo_run_v5.json","Reports/comfy_slowmo_run_v5.json"),
 (reports/"comfyui_nvidia_vfx_stderr.log","Reports/comfyui_nvidia_vfx_stderr.log"),
 (reports/"vfx_and_nle_host_audit.json","Reports/vfx_and_nle_host_audit.json"),
 (root/"05_VFX_and_Generative"/"RTXVideoFrameGeneration_Official_Workflow.json","VFX/RTXVideoFrameGeneration_Official_Workflow.json"),
 (Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\ComfyUI\user\default\workflows\Wan2.2-TI2V-5B-Official.json"),"VFX/Wan2.2-TI2V-5B-Official.json")
]
with zipfile.ZipFile(zip_path,"a",compression=zipfile.ZIP_STORED,allowZip64=True) as z:
 for f,arc in extras:
  if f.exists(): z.write(f,arc)
readme=delivery/"README.txt"
readme.write_text("""MORNING STUDIO V2 DELIVERY PACKAGE

Start with Reports/Morning_Studio_Production_Report.md.

Video_Masters contains 8 long-form films and 12 Shorts.
Photo_Stills contains graded aspect-ratio variants and square alternates.
Resolve_Projects contains two native DaVinci Resolve DRP projects.
Premiere_XML contains 20 Final Cut Pro 7 XML interchange packages for Premiere Pro 2020.
Premiere_Baseline contains safe copies of the pre-existing Premiere project and rollback copy.
Review contains sampled-frame contact sheets.
Scripts contains the render, photo-grade, QC and NLE handoff scripts.

The video masters were authored by the FFmpeg Studio Engine. Resolve projects contain each finished master as a single-clip sequence with audio on A1. Premiere XMLs are import packages, not a native V2 PRPROJ.

Original camera media and large model weights are intentionally excluded. They remain on the workstation in their existing locations. The NVIDIA VFX frame-generation test did not complete because the proprietary NVIDIA VFX SDK runtime DLL is missing; see the report.
""",encoding="utf-8")
with zipfile.ZipFile(zip_path,"a",compression=zipfile.ZIP_STORED,allowZip64=True) as z:z.write(readme,"README.txt")
pdf_path=delivery/"Morning_Studio_Production_Report.pdf"
pdf_status="reportlab unavailable"
try:
 from reportlab.lib.pagesizes import A4
 from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
 from reportlab.lib.enums import TA_CENTER
 from reportlab.lib.units import mm
 from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Preformatted
 from xml.sax.saxutils import escape
 md=(delivery/"Morning_Studio_Production_Report.md").read_text(encoding="utf-8")
 styles=getSampleStyleSheet()
 styles.add(ParagraphStyle(name="DocTitle",parent=styles["Title"],alignment=TA_CENTER,spaceAfter=10))
 styles.add(ParagraphStyle(name="H1x",parent=styles["Heading1"],spaceBefore=12,spaceAfter=6))
 styles.add(ParagraphStyle(name="Bodyx",parent=styles["BodyText"],leading=13,spaceAfter=4))
 styles.add(ParagraphStyle(name="Bulletx",parent=styles["BodyText"],leftIndent=14,firstLineIndent=-8,leading=12,spaceAfter=3))
 styles.add(ParagraphStyle(name="Tablex",parent=styles["Code"],fontSize=6.6,leading=8))
 story=[]; tablebuf=[]
 def flush_table():
  if tablebuf:
   story.append(Preformatted("\n".join(tablebuf),styles["Tablex"]));story.append(Spacer(1,5));tablebuf.clear()
 for line in md.splitlines():
  s=line.strip()
  if not s: flush_table();story.append(Spacer(1,2));continue
  if s.startswith("|"):tablebuf.append(s);continue
  flush_table()
  if s.startswith("# "):story.append(Paragraph(escape(s[2:]),styles["DocTitle"]))
  elif s.startswith("## "):story.append(Paragraph(escape(s[3:]),styles["H1x"]))
  elif s.startswith("- "):story.append(Paragraph("• "+escape(s[2:]),styles["Bulletx"]))
  elif s=="---":story.append(Spacer(1,6))
  else:
   cleaned=s.replace("**","")
   story.append(Paragraph(escape(cleaned),styles["Bodyx"]))
 flush_table()
 doc=SimpleDocTemplate(str(pdf_path),pagesize=A4,rightMargin=16*mm,leftMargin=16*mm,topMargin=15*mm,bottomMargin=15*mm,title="Morning Studio Production Report")
 doc.build(story);pdf_status="created"
except Exception as e:pdf_status="failed: "+repr(e)
if pdf_path.exists():
 with zipfile.ZipFile(zip_path,"a",compression=zipfile.ZIP_STORED,allowZip64=True) as z:z.write(pdf_path,"Reports/Morning_Studio_Production_Report.pdf")
with zipfile.ZipFile(zip_path,"r") as z:
 bad=z.testzip();entry_count=len(z.namelist());total_uncompressed=sum(i.file_size for i in z.infolist())
manifest=json.loads((delivery/"delivery_manifest.json").read_text(encoding="utf-8-sig"))
result={"zip":str(zip_path),"zip_bytes":zip_path.stat().st_size,"entries":entry_count,"uncompressed_bytes":total_uncompressed,"zip_integrity":"PASS" if bad is None else "FAIL "+str(bad),"pdf_status":pdf_status,"pdf":str(pdf_path) if pdf_path.exists() else None,"report":str(delivery/"Morning_Studio_Production_Report.md"),"readme":str(readme),"delivery_manifest":manifest}
(delivery/"final_package_verification.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print(json.dumps(result,indent=2))
