from pathlib import Path
import importlib.util, json, math, hashlib
from PIL import Image, ImageOps, ImageEnhance, ImageDraw, ImageFilter, ImageChops

root = Path(r"C:\davinci ai\_VideoProductionStudio")
morning = root / "Morning"
renderer = morning / "00_Brief_and_Story" / "render_morning_v2.py"
spec = importlib.util.spec_from_file_location("morning_renderer", renderer)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

out_land = morning / "06_Photo_Stills" / "Graded_16x9"
out_vert = morning / "06_Photo_Stills" / "Graded_9x16"
out_sq = morning / "06_Photo_Stills" / "Graded_1x1"
for p in (out_land, out_vert, out_sq):
    p.mkdir(parents=True, exist_ok=True)

looks = {
 "cinematic": {"contrast":1.06,"sat":1.05,"bright":1.00,"warm":0.010,"vignette":0.16,"grain":0.006},
 "luxury": {"contrast":1.035,"sat":0.94,"bright":1.005,"warm":0.027,"vignette":0.20,"grain":0.003},
 "documentary": {"contrast":1.025,"sat":1.00,"bright":1.00,"warm":0.002,"vignette":0.04,"grain":0.0},
 "adventure": {"contrast":1.09,"sat":1.13,"bright":1.005,"warm":0.006,"vignette":0.12,"grain":0.004},
 "warm": {"contrast":1.05,"sat":1.00,"bright":1.015,"warm":0.035,"vignette":0.12,"grain":0.009},
 "scenic": {"contrast":1.025,"sat":1.04,"bright":1.015,"warm":0.008,"vignette":0.10,"grain":0.002},
 "dreamy": {"contrast":1.01,"sat":0.95,"bright":1.02,"warm":0.01,"vignette":0.04,"grain":0.002},
 "noir": {"contrast":1.15,"sat":0.0,"bright":0.995,"warm":0.0,"vignette":0.22,"grain":0.014},
 "vintage": {"contrast":0.985,"sat":0.83,"bright":1.025,"warm":0.04,"vignette":0.18,"grain":0.018},
 "social": {"contrast":1.10,"sat":1.14,"bright":1.015,"warm":0.006,"vignette":0.08,"grain":0.002},
 "nostalgic": {"contrast":0.98,"sat":0.85,"bright":1.025,"warm":0.045,"vignette":0.18,"grain":0.02},
}
sizes = {"long": (1920,1080,out_land), "short": (1080,1920,out_vert)}
rows=[]
thumbs=[]
seen=set()

def grade(im, style):
    cfg=looks.get(style, looks["cinematic"])
    im=ImageOps.autocontrast(im, cutoff=0.15)
    im=ImageEnhance.Brightness(im).enhance(cfg["bright"])
    im=ImageEnhance.Contrast(im).enhance(cfg["contrast"])
    im=ImageEnhance.Color(im).enhance(cfg["sat"])
    if cfg["warm"] > 0:
        tint=Image.new("RGB",im.size,(255,222,184))
        im=Image.blend(im,tint,min(0.10,cfg["warm"]))
    elif cfg["warm"] < 0:
        tint=Image.new("RGB",im.size,(180,208,255))
        im=Image.blend(im,tint,min(0.10,-cfg["warm"]))
    if style=="noir":
        im=ImageOps.grayscale(im).convert("RGB")
    v=cfg["vignette"]
    if v>0:
        w,h=im.size
        # Build the radial falloff at low resolution then upscale: same subtle vignette,
        # without a Python per-pixel loop over every 2-megapixel still.
        mw,mh=96,96
        mask=Image.new("L",(mw,mh),0)
        px=mask.load()
        cx=(mw-1)/2; cy=(mh-1)/2
        for y in range(mh):
            dy=(y-cy)/max(1,cy)
            for x in range(mw):
                dx=(x-cx)/max(1,cx)
                d=min(1.0, math.sqrt(dx*dx+dy*dy)/math.sqrt(2))
                px[x,y]=int(255*v*(d**2))
        mask=mask.resize((w,h),Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(radius=max(2,min(w,h)*0.012)))
        black=Image.new("RGB",im.size,(0,0,0))
        im=Image.composite(black,im,mask)
    if cfg["grain"]>0:
        noise=Image.effect_noise(im.size, 16).convert("RGB")
        im=Image.blend(im,noise,cfg["grain"])
    return im

for edit in mod.EDITS:
    kind=edit["type"]
    if kind not in sizes: continue
    width,height,outdir=sizes[kind]
    style=edit["style"]
    for seg in edit["segments"]:
        if seg["kind"]!="photo": continue
        src=mod.find_asset(seg)
        if not src.exists(): continue
        key=(str(src),kind,style)
        if key in seen: continue
        seen.add(key)
        with Image.open(src) as im0:
            im=ImageOps.exif_transpose(im0).convert("RGB")
        orig_size=im.size
        centering=(0.5,0.46) if height>width else (0.5,0.50)
        crop=ImageOps.fit(im,(width,height),method=Image.Resampling.LANCZOS,centering=centering)
        crop=grade(crop,style)
        name=f"{src.stem}__{edit['id']}__{width}x{height}.jpg"
        target=outdir/name
        crop.save(target,quality=92,optimize=True,subsampling=0)
        rows.append({"source":str(src),"source_size":orig_size,"edit":edit["id"],"style":style,"aspect":kind,"output":str(target),"output_size":[width,height],"bytes":target.stat().st_size})
        thumb=crop.copy()
        thumb.thumbnail((180,260))
        thumbs.append((thumb,f"{src.stem[:20]} | {style} | {kind}"))

# add six square alternates from representative photos
sqdir=out_sq
square_candidates=[]
for edit in mod.EDITS:
    if edit["type"]!="long": continue
    for seg in edit["segments"]:
        if seg["kind"]=="photo":
            p=mod.find_asset(seg)
            if p.exists() and p not in square_candidates:
                square_candidates.append(p)
        if len(square_candidates)>=6: break
    if len(square_candidates)>=6: break
for src in square_candidates:
    with Image.open(src) as im0:
        im=ImageOps.exif_transpose(im0).convert("RGB")
    crop=ImageOps.fit(im,(1080,1080),method=Image.Resampling.LANCZOS,centering=(0.5,0.48))
    crop=grade(crop,"luxury")
    target=sqdir/(src.stem+"__luxury_square_1080.jpg")
    crop.save(target,quality=94,optimize=True,subsampling=0)

manifest=morning/"06_Photo_Stills"/"photo_grade_manifest.json"
manifest.write_text(json.dumps({"count":len(rows),"square_variants":len(square_candidates),"images":rows},indent=2),encoding="utf-8")
# Build review contact sheet, max 40 thumbs.
cols=4; cellw=220; cellh=300; items=thumbs[:40]
sheet=Image.new("RGB",(cols*cellw,math.ceil(len(items)/cols)*cellh),(22,24,28))
draw=ImageDraw.Draw(sheet)
for i,(im,label) in enumerate(items):
    x=(i%cols)*cellw; y=(i//cols)*cellh
    sheet.paste(im,(x+(cellw-im.width)//2,y+5))
    draw.text((x+5,y+270),label[:34],fill=(238,238,238))
sheet.save(morning/"11_Comparison_and_Review"/"photo_grade_contact.jpg",quality=90)
print(json.dumps({"photoVariants":len(rows),"squareAlternates":len(square_candidates),"manifest":str(manifest),"contact":str(morning/"11_Comparison_and_Review"/"photo_grade_contact.jpg")},indent=2))
