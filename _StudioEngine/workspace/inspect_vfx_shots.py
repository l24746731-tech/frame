import json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\15_VFX_Showcase")
ff=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
fp=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
reports=json.loads((root/"VFX_Showcase_Report.json").read_text(encoding="utf-8"))
tiles=[]
for out in reports["outputs"]:
 for i,row in enumerate(out["shots"],1):
  p=Path(row["path"]); src=Path(row["source"])
  d=json.loads(subprocess.run([str(fp),"-v","error","-show_streams","-show_format","-of","json",str(src)],capture_output=True,text=True).stdout)
  v=next(x for x in d["streams"] if x["codec_type"]=="video")
  rot=0
  for side in v.get("side_data_list",[]):
   if "rotation" in side: rot=side["rotation"]
  jpg=root/"_post"/(p.stem+"_shotframe.jpg")
  subprocess.run([str(ff),"-y","-hide_banner","-loglevel","error","-ss",str(float(row["duration"])*.5),"-i",str(p),"-frames:v","1","-vf","scale=360:202:force_original_aspect_ratio=decrease,pad=360:202:(ow-iw)/2:(oh-ih)/2","-q:v","3",str(jpg)],capture_output=True)
  if jpg.exists():
   im=Image.open(jpg).convert("RGB")
   label=out["file"].split("\\")[-1][:20]+" | "+str(i)+" "+src.name[:24]+f" ({v.get('width')}x{v.get('height')} rot={rot})"
   tiles.append((im,label))
font=ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf",12)
cols=3;cw=360;ch=232;rows=(len(tiles)+cols-1)//cols
sheet=Image.new("RGB",(cols*cw,rows*ch),(12,16,24));draw=ImageDraw.Draw(sheet)
for i,(im,label) in enumerate(tiles):
 x=(i%cols)*cw;y=(i//cols)*ch;sheet.paste(im,(x,y));draw.rectangle((x,y+202,x+cw,y+ch),fill=(8,13,21));draw.text((x+5,y+207),label,font=font,fill="#f2f0e8")
dest=root/"VFX_Source_Shot_Inspection.jpg";sheet.save(dest,quality=91)
print("tiles",len(tiles),"sheet",dest)
