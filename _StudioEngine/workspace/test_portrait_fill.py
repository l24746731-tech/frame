import importlib.util
from pathlib import Path
p=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\workspace\build_vfx_showcase.py")
spec=importlib.util.spec_from_file_location("vfxbuild",p)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
profile={"lut":"01_Natural_Cinematic.cube","look":"cinematic"}
seg={"kind":"video","file":r"C:\davinci ai\IMG_E3069.MOV","start":52.0,"duration":4.5}
out=Path(r"C:\davinci ai\_VideoProductionStudio\Morning\15_VFX_Showcase\_render_work\test_portrait_fill.mp4")
out.parent.mkdir(parents=True,exist_ok=True)
r=m.prepare_shot(seg,profile,1,1920,1080,24,out.parent)
print(r)
