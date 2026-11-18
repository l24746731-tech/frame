from pathlib import Path
from urllib.request import Request, urlopen
import re,json,html,time
root=Path(r"C:\davinci ai\_VideoProductionStudio")
audio=root/"02_Audio"
audio.mkdir(exist_ok=True)
pages=[
"https://mixkit.co/free-stock-music/ambient/",
"https://mixkit.co/free-stock-music/tag/cinematic/",
"https://mixkit.co/free-stock-music/tag/travel/",
"https://mixkit.co/free-stock-music/mood/dark/",
"https://mixkit.co/free-stock-music/film-and-orchestral/",
"https://mixkit.co/free-stock-music/mood/reflective/",
"https://mixkit.co/free-stock-music/mood/upbeat/"
]
want={"Vastness","Forest Mist Whispers","Cyberpunk City","Fallen (Asper)","Discover","Serene View","Tears of Joy","Just Keep Walking","C.B.P.D","Epical Drums 01","Valley Sunset","Silent Descent","Kodama Night Town","Forest Walk","Feedback Dreams"}
found={}
def walk(x):
    if isinstance(x,dict):
        if x.get("@type")=="MusicRecording" or "MusicRecording" in x.get("@type",[] if isinstance(x.get("@type"),list) else []):
            name=x.get("name"); url=x.get("url")
            if name and url and (name in want): found[name]={"name":name,"artist":(x.get("byArtist") or {}).get("name",x.get("byArtist")),"duration":x.get("duration"),"url":url,"license":x.get("license"),"copyright":x.get("copyrightNotice")}
        for v in x.values(): walk(v)
    elif isinstance(x,list):
        for v in x: walk(v)
for u in pages:
    try:
        req=Request(u,headers={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/142.0 Safari/537.36"})
        data=urlopen(req,timeout=25).read().decode("utf-8","replace")
        blocks=re.findall(r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',data,re.S|re.I)
        for b in blocks:
            try: walk(json.loads(html.unescape(b)))
            except Exception: pass
        print("PAGE",u,"found",len(found),flush=True)
    except Exception as e: print("PAGE_ERROR",u,str(e),flush=True)
(audio/"mixkit_music_catalog.json").write_text(json.dumps(found,indent=2,ensure_ascii=False),encoding="utf-8")
for name in sorted(want):
    if name not in found: print("MISSING",name,flush=True); continue
    info=found[name]; ext=".mp3"; filename=re.sub(r"[^A-Za-z0-9_-]+","_",name).strip("_")+ext; dest=audio/filename
    try:
        if not dest.exists() or dest.stat().st_size<50000:
            req=Request(info["url"],headers={"User-Agent":"Mozilla/5.0"})
            raw=urlopen(req,timeout=60).read()
            dest.write_bytes(raw)
        info["local_path"]=str(dest);info["bytes"]=dest.stat().st_size
        print("DOWNLOADED",name,info["url"],dest.stat().st_size,flush=True)
    except Exception as e: print("DOWNLOAD_ERROR",name,str(e),flush=True)
(audio/"TRACKS_AND_LICENSES.txt").write_text(
"Downloaded from Mixkit and each MusicRecording metadata object lists copyrightNotice=Mixkit Stock Music Free License. "
"Permitted scope: commercial/non-commercial projects, YouTube videos, and social media videos. "
"Restricted: CDs/DVDs, TV/radio broadcast, video games, standalone music distribution/remixing or rights-management registration. "
"Check the current Mixkit license for your use and retain this record.\\n\\n"+
"\\n".join(f"{v['name']} — {v.get('artist')} — {v.get('duration')} — {v.get('url')} — {v.get('license')}" for v in found.values()),encoding="utf-8")
print("DONE",len(found),flush=True)
