from pathlib import Path
import subprocess, json, re, math, time, os, sys, traceback
from PIL import Image, ImageOps, ImageDraw, ImageFont

ROOT=Path(r"C:\davinci ai")
WORK=ROOT/"_VideoProductionStudio"
AN=WORK/"01_Analysis"
PHOTO_DIR=AN/"photo_thumbs"
AUDIO_DIR=WORK/"02_Audio"
OUT_LONG=WORK/"Morning"/"09_Exports"/"FFmpeg_StudioEngine"/"Longform_16x9"
OUT_SHORT=WORK/"Morning"/"09_Exports"/"FFmpeg_StudioEngine"/"Shorts_9x16"
TITLES=WORK/"Morning"/"08_Captions_and_Graphics"/"titles"
LUTDIR=WORK/"Morning"/"05_VFX_and_Generative"/"Creative_LUTs"
LOGS=WORK/"Morning"/"12_Reports"/"ffmpeg_render_logs"
for p in [OUT_LONG,OUT_SHORT,TITLES,LUTDIR,LOGS,WORK/"03_DaVinci_Resolve",WORK/"04_Premiere_Pro"]: p.mkdir(parents=True,exist_ok=True)
FF=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe")
FP=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Local\Microsoft\WinGet\Links\ffprobe.exe")
NODE=Path(r"C:\Program Files\nodejs\node.exe")
CLIP=Path(r"C:\Users\AMITH REDDY YANALA\AppData\Roaming\npm\node_modules\@makemyclip\editor\dist\cli.js")
PYTHON=sys.executable

def V(file,start,duration,speed=1.0):
    return {"kind":"video","file":file,"start":float(start),"duration":float(duration),"speed":float(speed)}
def P(file,duration=4.0):
    return {"kind":"photo","file":file,"duration":float(duration)}

EDITS=[
{
 "id":"01_The_Way_to_the_Clouds","type":"long","title":"THE WAY TO THE CLOUDS","subtitle":"A JOURNEY THROUGH GUWAHATI & MEGHALAYA",
 "tagline":"THE JOURNEY STAYS WITH YOU","style":"cinematic","music":"Vastness","music_volume":0.66,"ambient_volume":0.18,
 "width":1920,"height":1080,"fps":24,"crossfade":0.38,"transition":"fade",
 "segments":[
  V("VID_20260824_235223085.mp4",4,5.5),V("VID_20260825_170045871.mp4",1,5.5),
  V("IMG_3406.MOV",0.6,5.5),V("IMG_3407.MOV",0.6,6.5,speed=0.8),V("IMG_E3069.MOV",52,6.5),
  V("IMG_2983.MOV",8,5.5),V("IMG_3287.MOV",0,4.0),V("IMG_3044.MOV",0.5,5.8),
  P("IMG_3108.HEIC",4.2),P("IMG_3182.HEIC",4.2),P("IMG_3207.HEIC",4.2),
  P("IMG_3414.HEIC",4.0),P("IMG_3439.HEIC",4.3),P("IMG_3445.HEIC",4.2),
  P("IMG_3501.HEIC",4.3),V("IMG_3517.MOV",0.4,6.0),P("IMG_3258.HEIC",3.5),
  P("IMG_3565.HEIC",4.0),V("IMG_3580.MOV",2.5,6.0),P("IMG_3594.HEIC",4.4)
 ]},
{
 "id":"02_Shillong_After_Dark","type":"long","title":"SHILLONG AFTER DARK","subtitle":"CITY LIGHTS / LATE NIGHTS / NORTH EAST INDIA",
 "tagline":"WHEN THE CITY COMES ALIVE","style":"dark","music":"Fallen__Asper_","music_volume":0.70,"ambient_volume":0.10,
 "width":1920,"height":1080,"fps":24,"crossfade":0.30,"transition":"fadeblack",
 "segments":[
  V("IMG_2879 - Copy.MOV",0.2,5.6),V("IMG_2904 - Copy.MOV",0,4.3),V("IMG_2908 - Copy.MOV",0,2.25),
  V("IMG_2913.MOV",0.2,5.8),V("IMG_2914.MOV",1.0,7.2),V("IMG_3261.MOV",0.6,3.7),
  V("IMG_3267.MOV",0.2,9.5),V("IMG_3517.MOV",0.3,7.4),
  P("IMG_2877.HEIC",3.8),P("IMG_2895.HEIC",3.8),P("IMG_2900.HEIC",3.8),
  P("IMG_2905.HEIC",3.5),P("IMG_2910.HEIC",3.8),P("IMG_2928.HEIC",3.8),
  P("IMG_3516.HEIC",3.8),P("IMG_3518.HEIC",3.8),P("IMG_3525.HEIC",3.8),
  P("IMG_3535.HEIC",3.8),P("IMG_3542.HEIC",3.8),P("IMG_3552.HEIC",3.8),
  P("IMG_3561.HEIC",3.8),P("IMG_3563.HEIC",3.8),P("IMG_3565.HEIC",3.8)
 ]},
{
 "id":"03_Monsoon_Miles","type":"long","title":"MONSOON MILES","subtitle":"GREEN ROADS / MOUNTAIN AIR / MEGHALAYA",
 "tagline":"TAKE THE LONG WAY","style":"adventure","music":"Forest_Walk","music_volume":0.67,"ambient_volume":0.20,
 "width":1920,"height":1080,"fps":24,"crossfade":0.32,"transition":"smoothleft",
 "segments":[
  V("IMG_3045.MOV",86,8),V("IMG_3063.MOV",48,7),V("IMG_3329.MOV",55,7),
  V("IMG_3330.MOV",12,6),V("IMG_E3069.MOV",90,7),V("IMG_3406.MOV",0.2,7.0),
  V("IMG_3407.MOV",0.4,7.0),V("IMG_3409.MOV",2,6.5),V("IMG_3315.MOV",6.5,7),
  P("IMG_2985.HEIC",4.0),P("IMG_2986.HEIC",4.0),P("IMG_2987.HEIC",4.0),
  P("IMG_3332.HEIC",3.8),P("IMG_3408.HEIC",4.0),P("IMG_3414.HEIC",4.0),
  P("IMG_3421.HEIC",4.0),P("IMG_3485.HEIC",4.0),P("IMG_3508.HEIC",4.0),
  P("IMG_3509.HEIC",4.0),P("IMG_3511.HEIC",4.0)
 ]},
{
 "id":"04_People_Places_Memories","type":"long","title":"PEOPLE, PLACES, MEMORIES","subtitle":"THE LITTLE MOMENTS MADE THE TRIP",
 "tagline":"SOME DAYS STAY FOREVER","style":"warm","music":"Tears_of_Joy","music_volume":0.66,"ambient_volume":0.14,
 "width":1920,"height":1080,"fps":24,"crossfade":0.42,"transition":"fade",
 "segments":[
  V("IMG_3409.MOV",1.0,8),V("IMG_3267.MOV",0.5,11),V("IMG_3045.MOV",10,6.5),
  V("IMG_3517.MOV",2.0,5.2),P("IMG_2848 - Copy.HEIC",4.2),P("IMG_2928.HEIC",4.0),
  P("IMG_2945.HEIC",4.0),P("IMG_3108.HEIC",4.0),P("IMG_3120.HEIC",4.0),
  P("IMG_3132.HEIC",4.0),P("IMG_3135.HEIC",4.0),P("IMG_3139.HEIC",4.0),
  P("IMG_3182.HEIC",4.0),P("IMG_3184.HEIC",4.0),P("IMG_3235.HEIC",4.0),
  P("IMG_3246.HEIC",4.0),P("IMG_3248.HEIC",4.0),P("IMG_3257.HEIC",4.0),
  P("IMG_3285.HEIC",4.0),P("IMG_3365.HEIC",4.0),P("IMG_3367.HEIC",4.0),
  P("IMG_3369.HEIC",4.0),P("IMG_3371.HEIC",4.0),P("IMG_3379.HEIC",4.0),
  P("IMG_3381.HEIC",4.0),P("IMG_3391.HEIC",4.0),P("IMG_3542.HEIC",4.0)
 ]},
{
 "id":"05_The_Quieter_Side","type":"long","title":"THE QUIETER SIDE","subtitle":"A SLOWER LOOK AT THE JOURNEY",
 "tagline":"TAKE A BREATH","style":"scenic","music":"Serene_View","music_volume":0.62,"ambient_volume":0.22,
 "width":1920,"height":1080,"fps":24,"crossfade":0.52,"transition":"fade",
 "segments":[
  V("IMG_3287.MOV",0,4.1,speed=0.8),V("IMG_2983.MOV",9,6),V("IMG_2984.MOV",12,6),
  V("IMG_3044.MOV",0.8,6),V("IMG_3063.MOV",48,7),V("IMG_3063.MOV",95,7),
  V("IMG_3315.MOV",7.5,7),V("IMG_3432.MOV",0.6,7),
  P("IMG_3207.HEIC",4.5),P("IMG_3414.HEIC",4.5),P("IMG_3421.HEIC",4.5),
  P("IMG_3433.HEIC",4.5),P("IMG_3434.HEIC",4.5),P("IMG_3439.HEIC",4.5),
  P("IMG_3445.HEIC",4.5),P("IMG_3446.HEIC",4.5),P("IMG_3455.HEIC",4.5),
  P("IMG_3461.HEIC",4.5),P("IMG_3481.HEIC",4.5),P("IMG_3485.HEIC",4.5),
  P("IMG_3501.HEIC",4.5),P("IMG_3508.HEIC",4.5),P("IMG_3509.HEIC",4.5),
  P("IMG_3511.HEIC",4.5),P("IMG_3518.HEIC",4.5),P("IMG_3552.HEIC",4.5)
 ]},
# 12 vertical shorts, deliberately distinct in edit rhythm, tone and music
{
 "id":"S01_Meghalaya_in_Motion","type":"short","title":"MEGHALAYA IN MOTION","subtitle":"A LITTLE NORTH EAST MAGIC",
 "tagline":"GO WHERE THE ROAD TAKES YOU","style":"social","music":"The_Duel","music_volume":0.72,"ambient_volume":0.12,
 "width":1080,"height":1920,"fps":30,"crossfade":0.20,"transition":"smoothleft",
 "segments":[V("IMG_3407.MOV",0.5,4),V("IMG_3406.MOV",0.2,3.6),V("IMG_E3069.MOV",51,4),
 V("IMG_3409.MOV",2,3.5),V("IMG_3044.MOV",0.5,3.8),P("IMG_3108.HEIC",3.2),P("IMG_3439.HEIC",3.2),P("IMG_3501.HEIC",3.2)]
},
{
 "id":"S02_Shillong_After_Dark","type":"short","title":"SHILLONG AFTER DARK","subtitle":"LIGHTS ON / CITY WIDE",
 "tagline":"AFTER HOURS IN SHILLONG","style":"dark","music":"Cyberpunk_City","music_volume":0.76,"ambient_volume":0.07,
 "width":1080,"height":1920,"fps":30,"crossfade":0.18,"transition":"fadeblack",
 "segments":[V("IMG_3517.MOV",0,4.0),V("IMG_3261.MOV",0.8,4.0),V("IMG_2879 - Copy.MOV",0.1,4.3),
 P("IMG_2877.HEIC",3.0),P("IMG_2900.HEIC",3.0),P("IMG_3516.HEIC",3.0),P("IMG_3525.HEIC",3.0),P("IMG_3565.HEIC",3.0)]
},
{
 "id":"S03_The_Road_to_the_Hills","type":"short","title":"THE ROAD TO THE HILLS","subtitle":"RAIN / ROCK / GREEN",
 "tagline":"TAKE THE SCENIC ROUTE","style":"adventure","music":"Epical_Drums_01","music_volume":0.72,"ambient_volume":0.16,
 "width":1080,"height":1920,"fps":30,"crossfade":0.18,"transition":"smoothleft",
 "segments":[V("IMG_3406.MOV",0.4,3.7),V("IMG_3407.MOV",0.4,4.0),V("IMG_3063.MOV",48,4.0),
 V("IMG_3329.MOV",56,4.0),V("IMG_E3069.MOV",90,4.0),V("IMG_3315.MOV",6,4.0),P("IMG_3408.HEIC",3.0)]
},
{
 "id":"S04_Golden_Hour","type":"short","title":"GOLDEN HOUR","subtitle":"SLOW DOWN BY THE WATER",
 "tagline":"A MOMENT TO KEEP","style":"scenic","music":"Valley_Sunset","music_volume":0.70,"ambient_volume":0.10,
 "width":1080,"height":1920,"fps":30,"crossfade":0.34,"transition":"fade",
 "segments":[V("IMG_3287.MOV",0.1,3.5),V("IMG_3432.MOV",0.6,3.5),P("IMG_3439.HEIC",3.5),P("IMG_3445.HEIC",3.5),P("IMG_3446.HEIC",3.5),
 P("IMG_3455.HEIC",3.5),P("IMG_3461.HEIC",3.5),P("IMG_3481.HEIC",3.5),P("IMG_3501.HEIC",3.5)]
},
{
 "id":"S05_Friends_on_the_Road","type":"short","title":"FRIENDS ON THE ROAD","subtitle":"THE BEST PART OF THE TRIP",
 "tagline":"GOOD PEOPLE / GOOD PLACES","style":"warm","music":"Tears_of_Joy","music_volume":0.72,"ambient_volume":0.10,
 "width":1080,"height":1920,"fps":30,"crossfade":0.22,"transition":"fade",
 "segments":[P("IMG_2848 - Copy.HEIC",3.0),P("IMG_2928.HEIC",3.0),P("IMG_2945.HEIC",3.0),P("IMG_3108.HEIC",3.0),
 P("IMG_3120.HEIC",3.0),P("IMG_3132.HEIC",3.0),P("IMG_3182.HEIC",3.0),V("IMG_3409.MOV",2.0,4.0),P("IMG_3542.HEIC",3.0)]
},
{
 "id":"S06_Guwahati_City_Pulse","type":"short","title":"GUWAHATI CITY PULSE","subtitle":"STREETS / STATIONS / STORIES",
 "tagline":"A CITY IN MOTION","style":"social","music":"C_B_P_D","music_volume":0.72,"ambient_volume":0.14,
 "width":1080,"height":1920,"fps":30,"crossfade":0.18,"transition":"smoothleft",
 "segments":[V("VID_20260824_235223085.mp4",23,4),V("VID_20260825_170045871.mp4",4,4),V("IMG_3261.MOV",2,4),
 V("IMG_3267.MOV",2,4),V("IMG_3045.MOV",90,4),V("IMG_3517.MOV",1,4),P("IMG_2905.HEIC",2.8),P("IMG_3257.HEIC",2.8)]
},
{
 "id":"S07_Monsoon_Mood","type":"short","title":"MONSOON MOOD","subtitle":"MEGHALAYA, AFTER THE RAIN",
 "tagline":"LET THE CLOUDS ROLL IN","style":"dreamy","music":"Forest_Mist_Whispers","music_volume":0.70,"ambient_volume":0.13,
 "width":1080,"height":1920,"fps":30,"crossfade":0.30,"transition":"fade",
 "segments":[V("IMG_3063.MOV",52,4),V("IMG_3329.MOV",110,4),V("IMG_3330.MOV",36,4),
 V("IMG_3406.MOV",0,4),V("IMG_3407.MOV",4,4),V("IMG_3315.MOV",8,4),P("IMG_2985.HEIC",3.5),P("IMG_3485.HEIC",3.5)]
},
{
 "id":"S08_Culture_in_Colour","type":"short","title":"CULTURE IN COLOUR","subtitle":"ART / CRAFT / EVERYDAY LIFE",
 "tagline":"LOOK CLOSER","style":"warm","music":"Discover","music_volume":0.72,"ambient_volume":0.10,
 "width":1080,"height":1920,"fps":30,"crossfade":0.26,"transition":"fade",
 "segments":[V("IMG_3267.MOV",4,4.0),P("IMG_3235.HEIC",3.0),P("IMG_3246.HEIC",3.0),P("IMG_3248.HEIC",3.0),
 P("IMG_3257.HEIC",3.0),P("IMG_3365.HEIC",3.0),P("IMG_3367.HEIC",3.0),P("IMG_3369.HEIC",3.0),P("IMG_3371.HEIC",3.0)]
},
{
 "id":"S09_River_Reset","type":"short","title":"RIVER RESET","subtitle":"FIND YOUR QUIET PLACE",
 "tagline":"BREATHE IT IN","style":"scenic","music":"Serene_View","music_volume":0.68,"ambient_volume":0.20,
 "width":1080,"height":1920,"fps":30,"crossfade":0.36,"transition":"fade",
 "segments":[V("IMG_3287.MOV",0,4.0),V("IMG_2983.MOV",10,4.0),V("IMG_3044.MOV",1.0,4.0),
 P("IMG_3207.HEIC",3.5),P("IMG_3414.HEIC",3.5),P("IMG_3421.HEIC",3.5),P("IMG_3433.HEIC",3.5),P("IMG_3501.HEIC",3.5)]
},
{
 "id":"S10_The_Journey_Home","type":"short","title":"THE JOURNEY HOME","subtitle":"ONE LAST LOOK OUT THE WINDOW",
 "tagline":"SEE YOU ON THE NEXT ONE","style":"dreamy","music":"Feedback_Dreams","music_volume":0.70,"ambient_volume":0.09,
 "width":1080,"height":1920,"fps":30,"crossfade":0.28,"transition":"fade",
 "segments":[V("IMG_3580.MOV",1,4.0),V("IMG_3581.MOV",2,4.0),V("IMG_3583.MOV",1,3.5),
 V("IMG_3584.MOV",3,4.0),V("IMG_3588.MOV",0.2,3.5),V("IMG_3593.MOV",8,4.0),
 P("IMG_3577.HEIC",3.0),P("IMG_3594.HEIC",3.0),P("IMG_3595.HEIC",3.0)]
},
{
 "id":"S11_Memories_in_Monochrome","type":"short","title":"MEMORIES IN MONOCHROME","subtitle":"SOME MOMENTS NEED NO COLOUR",
 "tagline":"THE FEELING REMAINS","style":"noir","music":"Silent_Descent","music_volume":0.70,"ambient_volume":0.08,
 "width":1080,"height":1920,"fps":30,"crossfade":0.34,"transition":"fadeblack",
 "segments":[P("IMG_2848 - Copy.HEIC",3.4),P("IMG_2928.HEIC",3.4),P("IMG_3108.HEIC",3.4),P("IMG_3182.HEIC",3.4),
 P("IMG_3207.HEIC",3.4),P("IMG_3439.HEIC",3.4),P("IMG_3525.HEIC",3.4),P("IMG_3542.HEIC",3.4),P("IMG_3565.HEIC",3.4)]
},
{
 "id":"S12_The_Trip_in_Frames","type":"short","title":"THE TRIP IN FRAMES","subtitle":"GUWAHATI TO MEGHALAYA",
 "tagline":"A FEW FRAMES / A THOUSAND MEMORIES","style":"vintage","music":"Just_Keep_Walking","music_volume":0.70,"ambient_volume":0.08,
 "width":1080,"height":1920,"fps":30,"crossfade":0.18,"transition":"smoothleft",
 "segments":[P("IMG_2847 - Copy.HEIC",2.2),P("IMG_2877.HEIC",2.2),P("IMG_2928.HEIC",2.2),
 P("IMG_2985.HEIC",2.2),P("IMG_3108.HEIC",2.2),P("IMG_3182.HEIC",2.2),
 P("IMG_3246.HEIC",2.2),P("IMG_3258.HEIC",2.2),P("IMG_3365.HEIC",2.2),
 P("IMG_3439.HEIC",2.2),P("IMG_3501.HEIC",2.2),P("IMG_3516.HEIC",2.2),
 P("IMG_3565.HEIC",2.2),P("IMG_3594.HEIC",2.2)]
}
]

# Additional editorial treatments requested for the Morning production batch.
_extra = [
 (4, 'L06_Luxury_The_Quiet_Luxury', 'THE QUIET LUXURY', 'SLOW ROADS / OPEN VIEWS / TIME TO BREATHE', 'MAKE ROOM FOR THE MOMENT', 'Serene_View', 'luxury'),
 (2, 'L07_Documentary_Road_Journal', 'THE ROAD JOURNAL', 'A FIELD NOTE FROM GUWAHATI TO MEGHALAYA', 'THE JOURNEY, AS IT HAPPENED', 'Forest_Walk', 'documentary'),
 (3, 'L08_Nostalgic_The_Days_We_Carry', 'THE DAYS WE CARRY', 'PEOPLE / PLACES / SMALL MOMENTS', 'SOME MEMORIES STAY', 'Tears_of_Joy', 'nostalgic')
]
for _idx, _id, _title, _sub, _tag, _music, _style in _extra:
    _e=json.loads(json.dumps(EDITS[_idx]))
    _e.update({'id':_id,'title':_title,'subtitle':_sub,'tagline':_tag,'style':_style,'music':_music,'music_volume':0.62,'ambient_volume':0.18,'crossfade':0.22})
    EDITS.append(_e)

STYLE={
 "cinematic":"eq=contrast=1.055:brightness=0.008:saturation=1.045,colorbalance=rs=0.012:gs=0.004:bs=-0.012:rm=0.008:gm=0.003:bm=-0.005",
 "dark":"eq=contrast=1.14:brightness=-0.025:saturation=0.88,colorbalance=rs=0.018:gs=0.0:bs=0.035:rm=-0.008:gm=0.0:bm=0.018,vignette=PI/5",
 "adventure":"eq=contrast=1.08:brightness=0.008:saturation=1.13,colorbalance=rs=-0.012:gs=0.014:bs=0.028:rm=0.018:gm=0.005:bm=-0.014",
 "warm":"eq=contrast=1.05:brightness=0.014:saturation=1.00,colorbalance=rs=0.028:gs=0.012:bs=-0.02:rm=0.02:gm=0.008:bm=-0.012",
 "scenic":"eq=contrast=1.035:brightness=0.018:saturation=1.04,colorbalance=rs=0.008:gs=0.006:bs=-0.008",
 "social":"eq=contrast=1.11:brightness=0.014:saturation=1.17,colorbalance=rs=0.008:gs=0.008:bs=-0.008",
 "dreamy":"eq=contrast=1.015:brightness=0.018:saturation=0.95,colorbalance=rs=0.006:gs=0.004:bs=0.012",
 "noir":"hue=s=0,eq=contrast=1.16:brightness=-0.012,colorbalance=rs=0.006:gs=0.0:bs=-0.008,vignette=PI/5",
 "vintage":"eq=contrast=1.04:brightness=0.012:saturation=0.82,colorbalance=rs=0.026:gs=0.008:bs=-0.025,curves=all='0/0.025 0.25/0.23 0.70/0.73 1/0.97',vignette=PI/5"
}
TRANSITIONS={
 "fade":["fade","fade","fade"],
 "fadeblack":["fadeblack","fade","fadeblack"],
 "smoothleft":["smoothleft","fade","smoothleft","fade"],
}

STYLE.update({
 "luxury":"eq=contrast=1.045:brightness=0.006:saturation=0.92,colorbalance=rs=0.020:gs=0.010:bs=-0.018:rm=0.010:gm=0.004:bm=-0.006,vignette=PI/6",
 "documentary":"eq=contrast=1.025:brightness=0.006:saturation=1.00,colorbalance=rs=0.004:gs=0.003:bs=-0.002",
 "nostalgic":"eq=contrast=0.98:brightness=0.018:saturation=0.86,colorbalance=rs=0.024:gs=0.008:bs=-0.020,curves=all='0/0.035 0.20/0.21 0.50/0.53 0.80/0.84 1/0.97',vignette=PI/7,noise=alls=2:allf=t"
})

def run(cmd, timeout=3600, capture=True):
    r=subprocess.run(cmd,stdout=subprocess.PIPE if capture else None,stderr=subprocess.STDOUT if capture else None,
                     text=True,encoding="utf-8",errors="replace",timeout=timeout)
    return r

def probe_video(path):
    r=run([str(FP),"-v","error","-show_streams","-show_format","-of","json",str(path)],timeout=120)
    if r.returncode: raise RuntimeError("ffprobe failed: "+r.stdout[-1200:])
    d=json.loads(r.stdout); v=next((s for s in d.get("streams",[]) if s.get("codec_type")=="video"),{})
    a=next((s for s in d.get("streams",[]) if s.get("codec_type")=="audio"),{})
    rot=0
    for sd in v.get("side_data_list",[]):
        if "rotation" in sd: rot=sd["rotation"]
    w=int(v.get("width") or 0); h=int(v.get("height") or 0)
    if round(abs(float(rot))) in (90,270): w,h=h,w
    return {"width":w,"height":h,"rotation":rot,"duration":float(d.get("format",{}).get("duration") or 0),
            "transfer":v.get("color_transfer"),"primaries":v.get("color_primaries"),"matrix":v.get("color_space"),
            "audio":bool(a),"fps":v.get("avg_frame_rate"),"codec":v.get("codec_name")}

def find_asset(seg):
    if seg["kind"]=="video": return ROOT/seg["file"]
    stem=Path(seg["file"]).stem
    primary=PHOTO_DIR/(stem+".jpg")
    if primary.exists(): return primary
    copied=PHOTO_DIR/(stem+" - Copy.jpg")
    return copied if copied.exists() else primary

def font_path(bold=True):
    candidates=[r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
                r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf"]
    for p in candidates:
        if Path(p).exists(): return p
    return candidates[-1]

def write_title_text(edit):
    name=edit["id"]
    title_path=TITLES/(name+"_title.txt"); sub_path=TITLES/(name+"_subtitle.txt"); end_path=TITLES/(name+"_tagline.txt")
    title_path.write_text(edit["title"],encoding="utf-8")
    sub_path.write_text(edit["subtitle"],encoding="utf-8")
    end_path.write_text(edit["tagline"],encoding="utf-8")
    return title_path,sub_path,end_path

def fpath(p):
    return str(p.resolve()).replace("\\","/").replace(":","\\:")

def title_filter(edit,seg_index,seg_dur,first=False,last=False):
    title_path,sub_path,end_path=write_title_text(edit)
    w,h=edit["width"],edit["height"]
    if edit["type"]=="short":
        title_size=58 if len(edit["title"])>20 else 68
        title_y="h*0.13"
        sub_size=27; sub_y="h*0.13+text_h+28"
        x="(w-text_w)/2"
        box="box=1:boxcolor=black@0.16:boxborderw=18"
    else:
        title_size=57
        title_y="h-260"
        sub_size=26; sub_y="h-176"
        x="110"
        box="box=1:boxcolor=black@0.22:boxborderw=18"
    parts=[]
    if first:
        parts.append(f"drawtext=fontfile='{fpath(Path(font_path(True)))}':textfile='{fpath(title_path)}':fontcolor=white:fontsize={title_size}:borderw=2:bordercolor=black@0.42:shadowcolor=black@0.72:shadowx=2:shadowy=3:{box}:x={x}:y={title_y}:enable='between(t,0.55,{min(seg_dur-0.2,4.5):.3f})'")
        parts.append(f"drawtext=fontfile='{fpath(Path(font_path(False)))}':textfile='{fpath(sub_path)}':fontcolor=white@0.90:fontsize={sub_size}:borderw=1:bordercolor=black@0.35:x={x}:y={sub_y}:enable='between(t,0.75,{min(seg_dur-0.1,4.6):.3f})'")
    if last:
        end_y="h-86" if edit["type"]=="long" else "h*0.84"
        parts.append(f"drawtext=fontfile='{fpath(Path(font_path(False)))}':textfile='{fpath(end_path)}':fontcolor=white@0.88:fontsize={22 if edit['type']=='long' else 25}:borderw=1:bordercolor=black@0.5:x=(w-text_w)/2:y={end_y}:enable='between(t,{max(0,seg_dur-2.7):.3f},{seg_dur:.3f})'")
    return ",".join(parts)

def make_luts():
    N=33
    specs={
     "01_Natural_Cinematic":{"contrast":1.055,"sat":1.045,"gamma":1.00,"warm":0.007,"lift":0.002,"teal":0.0},
     "02_Dark_Cinematic":{"contrast":1.14,"sat":0.88,"gamma":1.045,"warm":-0.006,"lift":-0.012,"teal":0.014},
     "03_Adventure_TealWarm":{"contrast":1.085,"sat":1.15,"gamma":0.99,"warm":0.002,"lift":0.0,"teal":0.018},
     "04_Warm_Memories":{"contrast":1.045,"sat":1.00,"gamma":1.01,"warm":0.025,"lift":0.008,"teal":-0.003},
     "05_Soft_River":{"contrast":1.015,"sat":0.96,"gamma":0.985,"warm":0.006,"lift":0.012,"teal":0.006},
     "06_Monochrome_Film":{"contrast":1.16,"sat":0.0,"gamma":1.01,"warm":0.003,"lift":0.0,"teal":0.0},
     "07_Vintage_Fade":{"contrast":1.035,"sat":0.84,"gamma":0.985,"warm":0.018,"lift":0.016,"teal":0.0},
     "08_Social_Vivid":{"contrast":1.11,"sat":1.18,"gamma":0.99,"warm":0.0,"lift":0.0,"teal":0.003}
    }
    for name,cfg in specs.items():
        path=LUTDIR/(name+".cube")
        lines=[f'TITLE "{name}"',"LUT_3D_SIZE 33","DOMAIN_MIN 0.0 0.0 0.0","DOMAIN_MAX 1.0 1.0 1.0"]
        for b in range(N):
            for g in range(N):
                for r in range(N):
                    R=r/(N-1); G=g/(N-1); B=b/(N-1)
                    lum=0.2126*R+0.7152*G+0.0722*B
                    sat=cfg["sat"]
                    R=lum+(R-lum)*sat; G=lum+(G-lum)*sat; B=lum+(B-lum)*sat
                    R=(R-0.5)*cfg["contrast"]+0.5+cfg["lift"]
                    G=(G-0.5)*cfg["contrast"]+0.5+cfg["lift"]
                    B=(B-0.5)*cfg["contrast"]+0.5+cfg["lift"]
                    # gentle cool shadow / warm highlight split tone
                    sh=max(0.0,1.0-lum*2.0); hi=max(0.0,(lum-0.45)/0.55)
                    t=cfg["teal"]
                    R+=cfg["warm"]*hi - t*sh*0.30
                    G+=cfg["warm"]*hi*0.45 + t*sh*0.08
                    B-=cfg["warm"]*hi*0.65; B+=t*sh
                    gam=cfg["gamma"]
                    R=max(0,min(1,R))**gam; G=max(0,min(1,G))**gam; B=max(0,min(1,B))**gam
                    lines.append(f"{R:.6f} {G:.6f} {B:.6f}")
        path.write_text("\n".join(lines)+"\n",encoding="ascii")
    readme=LUTDIR/"README_Apply_LUTs.txt"
    readme.write_text(
"CREATIVE LUTS â€” GUWAHATI / MEGHALAYA EDIT SUITE\n\n"
"These are display-referred creative looks. First convert iPhone HLG / BT.2020 footage to Rec.709 (Gamma 2.4) using a proper input transform or Resolve Color Management. Then apply one creative LUT as the final look, with strength reduced as needed. Do not apply these LUTs directly to untransformed HLG originals.\n\n"
"DaVinci Resolve: Project Settings > Color Management; set timeline/output to Rec.709 Gamma 2.4 and correctly tag/transform HLG clips (Rec.2020 HLG input). In the Color page add a node after the transform, right-click node > 3D LUT > Open LUT Folder, copy these .cube files to a LUT folder, refresh LUT list, choose one.\n\n"
"Premiere Pro: use Lumetri Color > Basic Correction input LUT / Color Space Override for HLG-to-Rec.709 as appropriate, then Creative > Look > Browse and choose a .cube file. Reduce intensity; check highlights/skin.\n\n"
"Looks: Natural Cinematic; Dark Cinematic; Adventure Teal/Warm; Warm Memories; Soft River; Monochrome Film; Vintage Fade; Social Vivid.\n",encoding="utf-8")

def segment_filter(seg,idx,edit,meta,first,last,output_dur):
    W,H,FPS=edit["width"],edit["height"],edit["fps"]
    # Stage input color transform. Most iPhone MOV clips use HLG/BT.2020.
    if seg["kind"]=="video" and meta.get("transfer")=="arib-std-b67":
        color=("zscale=transferin=arib-std-b67:primariesin=bt2020:matrixin=bt2020nc:rangein=tv:transfer=linear:npl=203,"
               "format=gbrpf32le,zscale=primaries=bt709,tonemap=hable:desat=2,"
               "zscale=transfer=bt709:primaries=bt709:matrix=bt709:range=tv,format=yuv420p")
    else:
        color="format=yuv420p"
    aspect=(meta["width"]/meta["height"]) if meta["height"] else 16/9
    base=f"[{idx}:v]{color},"
    # Full-bleed V2 crop: no blurred duplicate background or undersized inset.
    layout=f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    if seg["kind"]=="photo":
        # gentle Ken Burns movement: keep faces and landscape, zoom around centre.
        motion=f",zoompan=z='min(zoom+0.00045,1.055)':d=1:s={W}x{H}:fps={FPS}"
    else:
        motion=""
    speed=float(seg.get("speed",1.0)) if seg["kind"]=="video" else 1.0
    filters=base+layout+motion+f",setsar=1,fps={FPS},format=yuv420p,{STYLE[edit['style']]},settb=AVTB,setpts=(PTS-STARTPTS)/{speed:.6f},trim=duration={output_dur:.4f}"
    title=title_filter(edit,idx,output_dur,first=first,last=last)
    if title:
        filters+=","+title
    return filters+"[v"+str(idx)+"]"

def render_edit(edit,preflight,force=False):
    t0=time.time()
    outdir=OUT_LONG if edit["type"]=="long" else OUT_SHORT
    out=outdir/(edit["id"]+".mp4")
    segments=[]; dropped=[]
    for raw in edit["segments"]:
        s=dict(raw); src=find_asset(s)
        if not src.exists():
            dropped.append({"segment":s,"reason":"missing source"}); continue
        if s["kind"]=="video":
            m=preflight[str(src)]
            s["meta"]=m
            if edit["type"]=="long" and (m["width"]/max(1,m["height"])) < 1.0:
                dropped.append({"segment":s,"reason":"portrait video reserved for vertical/social edits"}); continue
            if s["start"]<0 or s["start"]>=m["duration"]-0.1:
                dropped.append({"segment":s,"reason":"start outside media"}); continue
            s["speed"]=max(0.5,min(2.0,float(s.get("speed",1.0))))
            # Duration in the storyboard is timeline duration; at 0.8x, read only 80% as much source.
            max_output=(m["duration"]-s["start"])/s["speed"]
            s["duration"]=min(s["duration"],max_output)
            s["source_duration"]=s["duration"]*s["speed"]
            if s["duration"]<1.0:
                dropped.append({"segment":s,"reason":"less than 1 sec after source bounds"}); continue
        else:
            im=Image.open(src); iw,ih=im.size; im.close()
            s["meta"]={"width":iw,"height":ih,"rotation":0,"duration":s["duration"],"transfer":"sRGB","audio":False}
        s["src"]=src; segments.append(s)
    if len(segments)<3: return {"id":edit["id"],"ok":False,"error":"fewer than 3 valid segments","dropped":dropped}
    if out.exists() and out.stat().st_size>100000 and not force:
        return {"id":edit["id"],"ok":True,"skipped":"output already exists","path":str(out)}
    cross=min(float(edit["crossfade"]),min(s["duration"] for s in segments)*0.28)
    total_raw=sum(s["duration"] for s in segments)
    final_dur=total_raw-cross*(len(segments)-1)
    music=AUDIO_DIR/(edit["music"]+".mp3")
    if not music.exists(): return {"id":edit["id"],"ok":False,"error":f"music missing {music}"}
    title_filter(edit,0,segments[0]["duration"],first=True,last=False) # write title text
    # Write end tag line.
    write_title_text(edit)
    # Compose input list and graph.
    cmd=[str(FF),"-y","-hide_banner","-loglevel","warning"]
    for s in segments:
        if s["kind"]=="video":
            cmd += ["-ss",f"{s['start']:.4f}","-t",f"{s['source_duration']:.4f}","-i",str(s["src"])]
        else:
            cmd += ["-loop","1","-framerate",str(edit["fps"]),"-t",f"{s['duration']:.4f}","-i",str(s["src"])]
    music_idx=len(segments)
    cmd += ["-stream_loop","-1","-i",str(music)]
    fc=[]; xfade_video=None; xfade_audio=None; accumulated=0.0
    for i,s in enumerate(segments):
        vf=segment_filter(s,i,edit,s["meta"],first=(i==0),last=(i==len(segments)-1),output_dur=s["duration"])
        # for image source it loops at project fps. video audio gets retained as ambient layer.
        fc.append(vf)
        if s["kind"]=="video" and s["meta"].get("audio"):
            speed=float(s.get("speed",1.0))
            fc.append(f"[{i}:a]atrim=duration={s['source_duration']:.4f},asetpts=PTS-STARTPTS,atempo={speed:.4f},aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={edit['ambient_volume']:.3f},apad,atrim=duration={s['duration']:.4f}[a{i}]")
        else:
            fc.append(f"anullsrc=r=48000:cl=stereo,atrim=duration={s['duration']:.4f},asetpts=PTS-STARTPTS[a{i}]")
        if i==0:
            xfade_video="v0"; xfade_audio="a0"; accumulated=s["duration"]
        else:
            transition=(TRANSITIONS.get(edit["transition"],["fade"])[(i-1)%len(TRANSITIONS.get(edit["transition"],["fade"]))])
            vnext=f"vx{i}"; anext=f"ax{i}"
            offset=accumulated-cross
            fc.append(f"[{xfade_video}][v{i}]xfade=transition={transition}:duration={cross:.4f}:offset={offset:.4f},settb=AVTB,setpts=PTS-STARTPTS[{vnext}]")
            fc.append(f"[{xfade_audio}][a{i}]acrossfade=d={cross:.4f}:c1=tri:c2=tri[{anext}]")
            xfade_video=vnext; xfade_audio=anext
            accumulated += s["duration"]-cross
    # final music bed, gentle fade-in/out, duck ambience is already quiet
    fadeout_start=max(0,final_dur-2.8)
    fc.append(f"[{music_idx}:a]atrim=duration={final_dur:.4f},asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={edit['music_volume']:.3f},afade=t=in:st=0:d=1.2,afade=t=out:st={fadeout_start:.4f}:d={final_dur-fadeout_start:.4f}[music]")
    fc.append(f"[{xfade_audio}][music]amix=inputs=2:duration=first:dropout_transition=1,loudnorm=I=-14:TP=-1.5:LRA=10,alimiter=limit=0.95[aout]")
    graph=";".join(fc)
    cmd += ["-filter_complex",graph,"-map",f"[{xfade_video}]","-map","[aout]","-t",f"{final_dur:.4f}",
            "-c:v","h264_nvenc","-preset","p5","-rc","vbr","-cq","19","-b:v","0","-pix_fmt","yuv420p",
            "-c:a","aac","-b:a","256k","-ar","48000","-ac","2",
            "-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709",
            "-movflags","+faststart",str(out)]
    r=run(cmd,timeout=7200)
    if r.returncode!=0:
        # CPU fallback for cases NVENC is temporarily occupied/unavailable.
        fallback=cmd.copy(); pos=fallback.index("-c:v"); fallback[pos:pos+10]=["-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p"]
        r2=run(fallback,timeout=7200)
        rtext=(r.stdout[-5000:]+"\nNVENC fallback:\n"+r2.stdout[-5000:])
        if r2.returncode!=0:
            (LOGS/(edit["id"]+"_render_error.txt")).write_text(rtext,encoding="utf-8")
            return {"id":edit["id"],"ok":False,"error":rtext[-1800:],"dropped":dropped}
    else: rtext=r.stdout[-3000:]
    if not out.exists() or out.stat().st_size<100000:
        return {"id":edit["id"],"ok":False,"error":"render output missing or too small"}
    meta=probe_video(out)
    result={"id":edit["id"],"ok":True,"path":str(out),"duration_s":round(meta["duration"],2),"width":meta["width"],"height":meta["height"],
            "bytes":out.stat().st_size,"segments":len(segments),"style":edit["style"],"music":edit["music"],
            "dropped":dropped,"runtime_s":round(time.time()-t0,1)}
    (LOGS/(edit["id"]+"_render_log.txt")).write_text(
        f"Output: {out}\nSegments: {len(segments)}\nDuration: {meta['duration']:.3f}s\nStyle: {edit['style']}\nMusic: {music.name}\n\n{rtext}",encoding="utf-8")
    return result

def main():
    print("Preflight: loading manifests and validating source assets",flush=True)
    manifest=json.loads((AN/"asset_manifest.json").read_text(encoding="utf-8"))
    meta_by_path={}
    for row in manifest:
        if row["type"]=="video":
            p=Path(row["path"])
            # use stored metadata unless we need audio stream truth from ffprobe
            try: meta_by_path[str(p)]=probe_video(p)
            except Exception as e: print("PROBE_ERROR",p,e,flush=True)
    make_luts()
    for e in EDITS: e["crossfade"] = 0.22 if e["type"] == "long" else 0.14
    (WORK/"Morning"/"00_Brief_and_Story"/"morning_edit_plan_v2.json").write_text(json.dumps(EDITS,indent=2,ensure_ascii=False),encoding="utf-8")
    preflight={str(k):v for k,v in meta_by_path.items()}
    results=[]
    # Render 1st landscape and first portrait as the colour/layout pipeline check.
    selected=EDITS if "--all" in sys.argv else [EDITS[0],EDITS[5]]
    force="--force" in sys.argv
    for edit in selected:
        print(f"RENDER_START {edit['id']} [{len(edit['segments'])} planned segments]",flush=True)
        result=render_edit(edit,preflight,force=force)
        results.append(result)
        print("RENDER_RESULT",json.dumps(result,ensure_ascii=False),flush=True)
    (WORK/"Morning"/"12_Reports"/"render_results_partial_v2.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    if "--all" in sys.argv:
        (WORK/"Morning"/"12_Reports"/"render_results_v2.json").write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding="utf-8")
    print("RENDER_BATCH_DONE",len(results),flush=True)

if __name__=="__main__":
    try: main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)


