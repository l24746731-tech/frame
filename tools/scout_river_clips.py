from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import subprocess,math
root=Path(r"C:\davinci ai"); work=root/"_VideoProductionStudio"; outdir=work/"01_Analysis"/"river_scout_frames";outdir.mkdir(parents=True,exist_ok=True)
ff=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
shots={"IMG_2983.MOV":[2,9,18,28,34],"IMG_2984.MOV":[3,12,24,38,52],"IMG_3432.MOV":[1,4,8],"IMG_3315.MOV":[2,8,14],"IMG_3063.MOV":[15,48,95,140]}
items=[]
for fn,times in shots.items():
 src=root/fn
 for t in times:
  dst=outdir/(Path(fn).stem+f"_{t:03}.jpg")
  if not dst.exists():
   subprocess.run([ff,"-y","-hide_banner","-loglevel","error","-ss",str(t),"-i",str(src),"-frames:v","1","-vf","scale=500:280:force_original_aspect_ratio=decrease,pad=500:280:(ow-iw)/2:(oh-ih)/2","-q:v","3",str(dst)],capture_output=True)
  items.append((dst,f"{fn} @ {t}s"))
cols=3; cellh=315; rows=math.ceil(len(items)/cols); out=Image.new("RGB",(1500,rows*cellh),(18,20,23));d=ImageDraw.Draw(out)
try: font=ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf",16)
except: font=ImageFont.load_default()
for i,(p,label) in enumerate(items):
 x=i%cols*500;y=i//cols*cellh
 with Image.open(p) as im:
  im=ImageOps.exif_transpose(im).convert("RGB");im.thumbnail((500,280));out.paste(im,(x+(500-im.width)//2,y+(280-im.height)//2))
 d.rectangle((x,y+280,x+500,y+cellh),fill=(9,11,14));d.text((x+6,y+287),label,font=font,fill=(235,235,235))
dst=work/"01_Analysis"/"river_scout.jpg";out.save(dst,quality=90);print(dst)
