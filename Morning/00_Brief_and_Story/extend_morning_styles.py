from pathlib import Path

p = Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\render_morning_v2.py")
s = p.read_text(encoding="utf-8")

insert = """# Additional editorial treatments requested for the Morning production batch.
_extra = [
 (4, 'L06_Luxury_The_Quiet_Luxury', 'THE QUIET LUXURY', 'SLOW ROADS / OPEN VIEWS / TIME TO BREATHE', 'MAKE ROOM FOR THE MOMENT', 'Serene_View', 'luxury'),
 (2, 'L07_Documentary_Road_Journal', 'THE ROAD JOURNAL', 'A FIELD NOTE FROM GUWAHATI TO MEGHALAYA', 'THE JOURNEY, AS IT HAPPENED', 'Forest_Walk', 'documentary'),
 (3, 'L08_Nostalgic_The_Days_We_Carry', 'THE DAYS WE CARRY', 'PEOPLE / PLACES / SMALL MOMENTS', 'SOME MEMORIES STAY', 'Tears_of_Joy', 'nostalgic')
]
for _idx, _id, _title, _sub, _tag, _music, _style in _extra:
    _e=json.loads(json.dumps(EDITS[_idx]))
    _e.update({'id':_id,'title':_title,'subtitle':_sub,'tagline':_tag,'style':_style,'music':_music,'music_volume':0.62,'ambient_volume':0.18,'crossfade':0.22})
    EDITS.append(_e)

"""
if "STYLE={" not in s:
    raise SystemExit("STYLE anchor missing")
s = s.replace("STYLE={", insert + "STYLE={", 1)

style_update = """STYLE.update({
 "luxury":"eq=contrast=1.045:brightness=0.006:saturation=0.92,colorbalance=rs=0.020:gs=0.010:bs=-0.018:rm=0.010:gm=0.004:bm=-0.006,vignette=PI/6",
 "documentary":"eq=contrast=1.025:brightness=0.006:saturation=1.00,colorbalance=rs=0.004:gs=0.003:bs=-0.002",
 "nostalgic":"eq=contrast=0.98:brightness=0.018:saturation=0.86,colorbalance=rs=0.024:gs=0.008:bs=-0.020,curves=all='0/0.035 0.20/0.21 0.50/0.53 0.80/0.84 1/0.97',vignette=PI/7,noise=alls=2:allf=t"
})

"""
anchor = "def run(cmd, timeout=3600, capture=True):"
if anchor not in s:
    raise SystemExit("render helper anchor missing")
s = s.replace(anchor, style_update + anchor, 1)
p.write_text(s, encoding="utf-8")
print("Added three editorial looks: luxury, documentary, nostalgic.")
