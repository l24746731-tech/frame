from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess,json,math
root=Path(r"C:\davinci ai\_VideoProductionStudio")
ff=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
files=[
root/"06_Exports"/"Long_Films"/"01_The_Way_to_the_Clouds.mp4",
root/"06_Exports"/"Shorts"/"S01_Meghalaya_in_Motion.mp4"]
thumbs=[]
for f in files:
 r=subprocess.run([str(ff),"-v","error","-i",str(f),"-show_entries","format=duration","-of","json"],capture_output=True,text=True) if False else None
 p=subprocess.run([r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe","-v","error","-show_entries","format=duration","-of","json",str(f)],capture_output=True,text=True)
 dur=float(json.loads(p.stdout)["format"]["duration"])
 times=[0.7,3.5,dur*0.15,dur*0.28,dur*0.42,dur*0.58,dur*0.75,dur-2]
 for i,t in enumerate(times):
  img=root/"01_Analysis"/f"{f.stem}_review_{i+1}.jpg"
  subprocess.run([str(ff),"-y","-hide_banner","-loglevel","error","-ss",str(t),"-i",str(f),"-frames:v","1","-vf","scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:(ow-iw)/2:(oh-ih)/2","-q:v","3",str(img)],capture_output=True)
  thumbs.append((img,f"{f.stem}  {t:.1f}s"))
W=960; th=190; rows=math.ceil(len(thumbs)/2)
out=Image.new("RGB",(W,rows*th),(20,20,24)); d=ImageDraw.Draw(out)
try: font=ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf",15)
except: font=ImageFont.load_default()
for j,(p,label) in enumerate(thumbs):
 x=(j%2)*480;y=(j//2)*th
 with Image.open(p) as im:
  im=im.convert("RGB"); im.thumbnail((480,160)); out.paste(im,(x,y))
 d.rectangle((x,y+160,x+480,y+th),fill=(12,14,18)); d.text((x+8,y+165),label,font=font,fill=(240,240,240))
dst=root/"01_Analysis"/"initial_render_review.jpg"; out.save(dst,quality=92); print(dst)
