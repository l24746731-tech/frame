import json,subprocess,hashlib,zipfile,shutil
from pathlib import Path
from PIL import Image,ImageOps,ImageDraw,ImageFont
ROOT=Path(r"C:\davinci ai")
BASE=ROOT/"_VideoProductionStudio"/"Morning"/"15_VFX_Showcase"
VID=BASE/"Videos";LUTS=BASE/"LUTs";TMP=BASE/"_post"
TMP.mkdir(parents=True,exist_ok=True)
FF=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
FP=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
def run(cmd,timeout=1800):
 p=subprocess.run([str(x) for x in cmd],capture_output=True,text=True,encoding="utf-8",errors="replace",timeout=timeout)
 if p.returncode: raise RuntimeError(p.stderr[-2500:])
 return p
def probe(p):
 d=json.loads(run([FP,"-v","error","-show_streams","-show_format","-of","json",p],90).stdout)
 v=next(x for x in d["streams"] if x["codec_type"]=="video")
 a=next((x for x in d["streams"] if x["codec_type"]=="audio"),{})
 return {"duration_s":float(d["format"]["duration"]),"width":v.get("width"),"height":v.get("height"),
 "fps":v.get("avg_frame_rate"),"codec":v.get("codec_name"),"audio_codec":a.get("codec_name"),
 "has_audio":bool(a),"color_primaries":v.get("color_primaries"),"color_transfer":v.get("color_transfer"),
 "color_space":v.get("color_space")}
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(4*1024*1024),b""):h.update(b)
 return h.hexdigest()
report_path=BASE/"VFX_Showcase_Report.json"
report=json.loads(report_path.read_text(encoding="utf-8"))
qc=[]
for row in report["outputs"]:
 p=Path(row["file"])
 backup=TMP/(p.stem+"_before_bt709_tags.mp4")
 if not backup.exists():shutil.copy2(p,backup)
 temp=TMP/(p.stem+"_tagged.mp4")
 # Change H.264 VUI colour metadata only; video and audio essence are stream-copied.
 run([FF,"-y","-hide_banner","-loglevel","error","-i",p,"-map","0:v:0","-map","0:a?",
      "-c","copy","-bsf:v","h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1",
      "-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-movflags","+faststart",temp],300)
 meta=probe(temp)
 if meta["color_primaries"]!="bt709" or meta["color_transfer"]!="bt709" or meta["color_space"]!="bt709":
  raise RuntimeError(f"BT.709 metadata tag failed on {p.name}: {meta}")
 # Full file decode (stream copy and VUI-only edit).
 run([FF,"-hide_banner","-v","error","-i",temp,"-f","null","-"],1200)
 shutil.move(temp,p)
 meta=probe(p)
 row["metadata"]={**row["metadata"],"duration_s":meta["duration_s"],"width":meta["width"],"height":meta["height"],
    "fps":meta["fps"],"video_codec":meta["codec"],"audio_codec":meta["audio_codec"],"has_audio":meta["has_audio"],
    "color_primaries":meta["color_primaries"],"color_transfer":meta["color_transfer"],"color_space":meta["color_space"]}
 row["full_decode_pass"]=True;row["bytes"]=p.stat().st_size;row["sha256"]=sha(p)
 qc.append({"file":str(p),"metadata":meta,"full_decode_pass":True,"bytes":p.stat().st_size,"sha256":sha(p)})
 print("BT709_TAG_PASS",p.name,meta,flush=True)
# Create selected-frame QC contact sheet at 60% runtime.
font_path=r"C:\Windows\Fonts\arial.ttf"
try: font=ImageFont.truetype(font_path,22)
except: font=ImageFont.load_default()
tiles=[]
for row in report["outputs"]:
 p=Path(row["file"]); meta=probe(p); t=meta["duration_s"]*.56
 jpg=TMP/(p.stem+"_review.jpg")
 run([FF,"-y","-hide_banner","-loglevel","error","-ss",f"{t:.3f}","-i",p,"-frames:v","1",
      "-vf","scale=800:450:force_original_aspect_ratio=decrease,pad=800:450:(ow-iw)/2:(oh-ih)/2","-q:v","3",jpg],120)
 with Image.open(jpg) as im: tiles.append((im.convert("RGB").copy(),p.name))
sheet=Image.new("RGB",(1600,980),(14,19,27));d=ImageDraw.Draw(sheet)
for i,(im,label) in enumerate(tiles):
 x=(i%2)*800;y=(i//2)*490
 sheet.paste(im,(x,y));d.rectangle((x,y+450,x+800,y+490),fill=(9,15,24));d.text((x+14,y+458),label,font=font,fill=(242,240,232))
sheet_path=BASE/"VFX_Showcase_Review_Contact_Sheet.jpg";sheet.save(sheet_path,quality=94)
report["technical_qc"]={"all_full_decodes_pass":all(x["full_decode_pass"] for x in qc),
 "all_have_audio":all(x["metadata"]["has_audio"] for x in qc),
 "all_rec709":all(x["metadata"]["color_primaries"]=="bt709" and x["metadata"]["color_transfer"]=="bt709" and x["metadata"]["color_space"]=="bt709" for x in qc),
 "files":qc,"metadata_fix":"H.264 VUI colour primaries/transfer/matrix set to BT.709 using stream-copy bitstream metadata; audio/video essence not re-encoded."}
package=BASE/"FRAME_Studio_VFX_Showcase.zip"
with zipfile.ZipFile(package,"w",zipfile.ZIP_DEFLATED,compresslevel=3,allowZip64=True) as z:
 for folder in (VID,LUTS):
  for p in folder.rglob("*"):
   if p.is_file():z.write(p,p.relative_to(BASE))
 for p in (report_path,BASE/"README_VFX_SHOWCASE.txt",BASE/"vfx_production_log.txt",sheet_path):
  if p.exists():z.write(p,p.relative_to(BASE))
with zipfile.ZipFile(package) as z:bad=z.testzip();count=len(z.infolist())
report["package"]={"file":str(package),"bytes":package.stat().st_size,"sha256":sha(package),"entries":count,
 "crc_test":"PASS" if bad is None else "FAIL","bad_entry":bad}
report_path.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps({"qc":report["technical_qc"],"package":report["package"],"contact_sheet":str(sheet_path)},indent=2),flush=True)
