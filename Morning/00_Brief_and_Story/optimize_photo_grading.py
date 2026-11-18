from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\00_Brief_and_Story\grade_morning_photos.py")
s=p.read_text(encoding="utf-8")
old="""        w,h=im.size
        mask=Image.new("L",(w,h),0)
        px=mask.load()
        cx=(w-1)/2; cy=(h-1)/2
        maxd=math.sqrt(cx*cx+cy*cy)
        for y in range(h):
            dy=(y-cy)/max(1,cy)
            for x in range(w):
                dx=(x-cx)/max(1,cx)
                d=min(1.0, math.sqrt(dx*dx+dy*dy)/math.sqrt(2))
                px[x,y]=int(255*v*(d**2))
        mask=mask.filter(ImageFilter.GaussianBlur(radius=max(2,min(w,h)*0.025)))
"""
new="""        w,h=im.size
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
"""
if old not in s: raise SystemExit("vignette block not found")
s=s.replace(old,new,1)
s=s.replace("rows=[]\nthumbs=[]","rows=[]\nthumbs=[]",1)
s=s.replace("        target=outdir/name\n        crop.save(target,quality=94,optimize=True,subsampling=0)","        target=outdir/name\n        crop.save(target,quality=92,optimize=True,subsampling=0)",1)
p.write_text(s,encoding="utf-8")
print("Optimized photo vignette mask with low-resolution radial gradient.")
