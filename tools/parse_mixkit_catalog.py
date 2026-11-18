from pathlib import Path
import re,json,html
root=Path(r"C:\davinci ai\_VideoProductionStudio")
pages=root/"02_Audio"/"pages"
found={}
pat=re.compile(r'"@type"\s*:\s*"MusicRecording"\s*,\s*"name"\s*:\s*"([^"]+)".*?"url"\s*:\s*"(https://assets\.mixkit\.co/music/\d+/\d+\.mp3)"',re.S)
for f in pages.glob("*.html"):
    s=f.read_text(encoding="utf-8-sig",errors="replace")
    for name,url in pat.findall(s):
        found[name]={"name":name,"url":url,"source_page":f.stem,"license":"Mixkit Stock Music Free License"}
want={"Vastness","Forest Mist Whispers","Cyberpunk City","Fallen (Asper)","Discover","Serene View","Tears of Joy","Just Keep Walking","C.B.P.D","Epical Drums 01","Valley Sunset","Silent Descent","Kodama Night Town","Forest Walk","Feedback Dreams","Echoes","The Duel","For Larry"}
selected={k:v for k,v in found.items() if k in want}
(root/"02_Audio"/"mixkit_music_catalog.json").write_text(json.dumps(selected,indent=2,ensure_ascii=False),encoding="utf-8")
print("FOUND_NAMES",sorted(found))
print("SELECTED",json.dumps(selected,ensure_ascii=False))
