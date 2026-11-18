import subprocess, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
root=Path(r'C:\davinci ai\_VideoProductionStudio')
ff=Path(r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe')
fp=Path(r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe')
outdir=root/'logs'/'review_frames'; outdir.mkdir(parents=True,exist_ok=True)
files=sorted((root/'06_Exports'/'Long_Films').glob('*.mp4'))
font=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',18)
rows=[]
for f in files:
    pr=subprocess.run([str(fp),'-v','error','-show_entries','format=duration','-of','json',str(f)],capture_output=True,text=True)
    d=float(json.loads(pr.stdout)['format']['duration'])
    frames=[]
    for label,t in [('opening',min(6,d*0.12)),('middle',d*0.53)]:
        dest=outdir/(f.stem+'_'+label+'.jpg')
        subprocess.run([str(ff),'-y','-hide_banner','-loglevel','error','-ss',str(t),'-i',str(f),'-frames:v','1','-vf','scale=480:270','-q:v','3',str(dest)],check=True)
        im=Image.open(dest).convert('RGB'); frames.append((label,t,im))
    rows.append((f.stem,d,frames))
canvas=Image.new('RGB',(1000,len(rows)*330),(18,20,24)); draw=ImageDraw.Draw(canvas)
for r,(name,d,frames) in enumerate(rows):
    y=r*330
    draw.text((12,y+5),f'{name}  |  {d:.1f}s',font=font,fill=(255,255,255))
    for j,(label,t,im) in enumerate(frames):
        x=12+j*490
        canvas.paste(im,(x,y+34))
        draw.text((x,y+307),f'{label} @ {t:.1f}s',font=font,fill=(220,220,220))
out=root/'logs'/'long_films_review.jpg'; canvas.save(out,quality=88)
print('SHEET',out,'FILMS',len(rows))
