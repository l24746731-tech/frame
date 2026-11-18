from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps
import subprocess,math
root=Path(r"C:\davinci ai"); work=root/"_VideoProductionStudio"; outdir=work/"01_Analysis"/"extra_frames"; outdir.mkdir(parents=True,exist_ok=True)
ff=r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"
shots={
"IMG_3330.MOV":[12,36,65],
"IMG_3336.MOV":[3,15,30,40],
"IMG_3337.MOV":[5,12,20],
"IMG_2993.MOV":[2,10,20,28],
"IMG_3406.MOV":[1,6,11],
"IMG_3407.MOV":[1,6,11],
"IMG_3044.MOV":[2,22,36],
"IMG_3503.MOV":[1,8,16]
}
items=[]
for fn,times in shots.items():
 src=root/fn
 for t in times:
  if not src.exists(): continue
  dst=outdir/(Path(fn).stem+f"_{t:02}.jpg")
  subprocess.run([ff,"-y","-hide_banner","-loglevel","error","-ss",str(t),"-i",str(src),"-frames:v","1","-vf","scale=500:280:force_original_aspect_ratio=decrease,pad=500:280:(ow-iw)/2:(oh-ih)/2","-q:v","4",str(dst)],capture_output=True)
  items.append((dst,f"{fn} @ {t}s"))
cols=3; cellh=315; rows=math.ceil(len(items)/cols); imout=Image.new("RGB",(1500,rows*cellh),(18,20,23)); draw=ImageDraw.Draw(imout)
try: font=ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf",16)
except: font=ImageFont.load_default()
for i,(p,label) in enumerate(items):
 x=(i%cols)*500; y=(i//cols)*cellh
 with Image.open(p) as im:
  im=ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((500,280)); imout.paste(im,(x+(500-im.width)//2,y+(280-im.height)//2))
 draw.rectangle((x,y+280,x+500,y+cellh),fill=(9,11,14)); draw.text((x+6,y+287),label,font=font,fill=(235,235,235))
dst=work/"01_Analysis"/"extra_video_scout.jpg"; imout.save(dst,quality=90);print(dst)
