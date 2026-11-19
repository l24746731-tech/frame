import asyncio
import os
import sys
from pathlib import Path

ENGINE = Path(r"C:\davinci ai\_VideoProductionStudio\_StudioEngine")
AI_DIR = ENGINE / "AI_Director"
AI_SRC = AI_DIR / "src"

os.chdir(AI_DIR)
if str(AI_SRC) not in sys.path:
    sys.path.insert(0, str(AI_SRC))

from aidirector.ai.runtime import ModelRuntimeManager
from aidirector.ai.services import AIServices
from aidirector.config import load_config
from aidirector.director.profile import load_director_profile
from aidirector.director.story_planner import plan_story
from aidirector.memory.database import connect
from aidirector.memory.repository import MediaMemory

async def test():
    config = load_config(AI_DIR / "config" / "local.yaml")
    config.models.director.model = "qwen2.5-coder:7b"
    config.models.director.extra["request_timeout"] = 180
    
    ai = AIServices(ModelRuntimeManager(config.models))
    profile = load_director_profile(AI_DIR / "config" / "director_profiles", "cinematic_travel")
    
    conn = connect(ENGINE / "workspace" / "AI_Director" / "media_memory.sqlite3")
    memory = MediaMemory(conn)
    
    print("Testing plan_story with qwen2.5-coder:7b...")
    story = await plan_story(
        ai,
        user_prompt="Create a cinematic travel film called THE LONG WAY HOME",
        target_duration=300.0,
        profile=profile,
        project_summary="A journey through Meghalaya and Shillong with roads, weather, and candid moments."
    )
    print("SUCCESS: StoryPlan generated!")
    print("Title:", story.title)
    print("Premise:", story.premise)
    print("Tone:", story.tone)
    conn.close()

asyncio.run(test())
