
import asyncio,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\src")))
from aidirector.config import load_config
from aidirector.ai.providers.vision import OpenAICompatibleVisionProvider
from aidirector.ai.schemas import ImageInput,VisionContext
async def main():
 root=Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director")
 cfg=load_config(project_root=root)
 provider=OpenAICompatibleVisionProvider(cfg.models.vision)
 await provider.load()
 try:
  analysis=await provider.analyze_segment(
   [ImageInput(path=Path(sys.argv[1]),timestamp=0.0)],
   VisionContext(segment_id=sys.argv[2],asset_name=sys.argv[3],duration=float(sys.argv[4]))
  )
  print("VISION_RESULT_JSON="+analysis.model_dump_json())
 finally:
  await provider.unload()
asyncio.run(main())
