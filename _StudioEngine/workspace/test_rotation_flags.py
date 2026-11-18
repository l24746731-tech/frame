import subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
root=Path(r"C:\davinci ai"); ff=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
files=["IMG_E3069.MOV","VID_20260824_235223085.mp4","IMG_3406.MOV","IMG_3287.MOV"]
tiles=[]
for name in files:
 for mode in ("auto","noauto"):
  out=root/"_VideoProductionStudio"/"_StudioEngine"/"workspace"/(Path(name).stem+"_"+mode+".jpg")
  cmd=[ff,"-y","-hide_banner","-loglevel","error","-ss","5"]
  if mode=="noauto":cmd.append("-noautorotate")
  cmd += ["-i",str(root/name),"-frames:v","1","-vf","scale=360:202:force_original_aspect_ratio=decrease,pad=360:202:(ow-iw)/2:(oh-ih)/2","-q:v","3",str(out)]
  subprocess.run(cmd,capture_output=True)
  if out.exists():tiles.append((Image.open(out).convert("RGB").copy(),name+" "+mode))
font=ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf",16)
sheet=Image.new("RGB",(720,len(tiles)//2*238),(10,14,22));d=ImageDraw.Draw(sheet)
for i,(im,label) in enumerate(tiles):
 x=(i%2)*360;y=(i//2)*238;sheet.paste(im,(x,y));d.text((x+7,y+207),label,font=font,fill="white")
dest=root/"_VideoProductionStudio"/"_StudioEngine"/"workspace"/"rotation_flag_comparison.jpg"
sheet.save(dest,quality=92);print(dest)
