from pathlib import Path
import subprocess,json,math
from PIL import Image,ImageDraw
base=Path(r'C:\davinci ai\_VideoProductionStudio\Morning')
root=base/'09_Exports'/'FFmpeg_StudioEngine'
files=sorted(root.rglob('*.mp4'))
ffprobe=r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe'
ffmpeg=r'C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe'
dest=base/'11_Comparison_and_Review'; dest.mkdir(parents=True,exist_ok=True)
cards=[]; rows=[]
for f in files:
 data=json.loads(subprocess.check_output([ffprobe,'-v','error','-show_entries','format=duration:stream=codec_name,width,height,avg_frame_rate,pix_fmt,sample_rate,channels','-of','json',str(f)],text=True))
 v=next(x for x in data['streams'] if x.get('width')); dur=float(data['format']['duration']); a=next((x for x in data['streams'] if x.get('sample_rate')), {})
 thumb=dest/(f.stem+'_mid.jpg')
 subprocess.run([ffmpeg,'-hide_banner','-loglevel','error','-ss',str(dur*0.5),'-i',str(f),'-frames:v','1','-vf','scale=360:640:force_original_aspect_ratio=decrease,pad=360:640:(ow-iw)/2:(oh-ih)/2','-q:v','3','-y',str(thumb)],check=True)
im=Image.new('RGB',(2*380,math.ceil(len(files)/2)*690),(20,22,26)); d=ImageDraw.Draw(im)
for i,f in enumerate(files):
 x=(i%2)*380; y=(i//2)*690; t=Image.open(dest/(f.stem+'_mid.jpg')).convert('RGB'); im.paste(t,(x,y)); d.text((x+6,y+646),f'{f.name} | {dur if False else ""}',fill='white')
im.save(dest/'v2_test_contact.jpg',quality=92)
for f in files:
 data=json.loads(subprocess.check_output([ffprobe,'-v','error','-show_entries','format=duration:stream=codec_name,width,height,avg_frame_rate,pix_fmt,sample_rate,channels','-of','json',str(f)],text=True))
 v=next(x for x in data['streams'] if x.get('width')); dur=float(data['format']['duration']); a=next((x for x in data['streams'] if x.get('sample_rate')), {})
 rows.append({'file':f.name,'duration_s':round(dur,3),'size_bytes':f.stat().st_size,'width':v['width'],'height':v['height'],'fps':v.get('avg_frame_rate'),'video_codec':v['codec_name'],'pixel_format':v.get('pix_fmt'),'audio_codec':a.get('codec_name'),'audio_rate':a.get('sample_rate'),'channels':a.get('channels')})
(base/'10_QC_and_Playback'/'v2_test_ffprobe.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
print('FILES',len(files),'CONTACT',dest/'v2_test_contact.jpg')
print(json.dumps(rows,indent=2))