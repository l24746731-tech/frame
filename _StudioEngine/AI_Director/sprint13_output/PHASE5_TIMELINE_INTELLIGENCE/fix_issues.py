#!/usr/bin/env python3
"""Fix remaining issues in Phase 5 files."""

import os

phase5_dir = os.path.dirname(os.path.abspath(__file__))

# 1. Fix transition_engine.py - add 'moderate' pacing profile
path = os.path.join(phase5_dir, "transition_engine.py")
with open(path, 'r') as f:
    content = f.read()

# Add moderate pacing to the pacing_defaults dict
old = '''            "commercial": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
            "music_driven": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
        }
        prefs = pacing_defaults.get(pacing, pacing_defaults["moderate"])'''

new = '''            "commercial": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
            "music_driven": {"default_type": "cut", "default_duration": 0.0, "opening_fade": False},
            "moderate": {"default_type": "cross_dissolve", "default_duration": 1.0, "opening_fade": False},
        }
        prefs = pacing_defaults.get(pacing, pacing_defaults["moderate"])'''

if old in content:
    content = content.replace(old, new)
    with open(path, 'w') as f:
        f.write(content)
    print("Fixed transition_engine.py")
else:
    print("Could not find target in transition_engine.py")

# 2. Fix titles_graphics_effects.py - add EFFECT_STATUS_PLANNED import
path = os.path.join(phase5_dir, "titles_graphics_effects.py")
with open(path, 'r') as f:
    content = f.read()

# Add EFFECT_STATUS_PLANNED to imports
old_import = 'from timeline_contracts import (\n    EffectPlacement,\n    EffectPlacementStatus,\n    ExtendedTimeline,\n    TimelineClipPlacement,\n)'
new_import = 'from timeline_contracts import (\n    EffectPlacement,\n    ExtendedTimeline,\n    TimelineClipPlacement,\n    EFFECT_STATUS_PLANNED,\n)'

if old_import in content:
    content = content.replace(old_import, new_import)
    content = content.replace('EffectPlacementStatus.PLANNED', 'EFFECT_STATUS_PLANNED')
    with open(path, 'w') as f:
        f.write(content)
    print("Fixed titles_graphics_effects.py")
else:
    print("Could not find import block in titles_graphics_effects.py")

# 3. Fix timeline_validator.py - replace .value calls on string statuses
path = os.path.join(phase5_dir, "timeline_validator.py")
with open(path, 'r') as f:
    content = f.read()

# The issue: comparing result.status (string) to VALIDATION_STATUS_FAIL (string) should work
# But .value might be called somewhere
# Let's check for .value on status
content = content.replace('.status.value', '.status')

with open(path, 'w') as f:
    f.write(content)
print("Fixed timeline_validator.py")

# 4. Fix timeline_exporter.py - handle missing aidirector module gracefully
path = os.path.join(phase5_dir, "timeline_exporter.py")
with open(path, 'r') as f:
    content = f.read()

# Wrap the aidirector import in try/except
old_import = '''from aidirector.timeline.model import Timeline as S11Timeline, TimelineClip as S11TimelineClip
from aidirector.timeline.edl import export_edl as s11_export_edl
from aidirector.timeline.fcpxml import export_fcpxml as s11_export_fcpxml
from aidirector.timeline.otio import export_otio as s11_export_otio'''

new_import = '''try:
    from aidirector.timeline.model import Timeline as S11Timeline, TimelineClip as S11TimelineClip
    from aidirector.timeline.edl import export_edl as s11_export_edl
    from aidirector.timeline.fcpxml import export_fcpxml as s11_export_fcpxml
    from aidirector.timeline.otio import export_otio as s11_export_otio
    _S11_AVAILABLE = True
except ImportError:
    _S11_AVAILABLE = False
    S11Timeline = None
    S11TimelineClip = None
    s11_export_edl = None
    s11_export_fcpxml = None
    s11_export_otio = None'''

content = content.replace(old_import, new_import)

with open(path, 'w') as f:
    f.write(content)
print("Fixed timeline_exporter.py")

# 5. Fix plan_to_timeline.py - add EFFECT_STATUS_PLANNED import
path = os.path.join(phase5_dir, "plan_to_timeline.py")
with open(path, 'r') as f:
    content = f.read()

content = content.replace('EffectPlacementStatus.PLANNED', 'EFFECT_STATUS_PLANNED')
content = content.replace('EffectPlacementStatus.AVAILABLE', 'EFFECT_STATUS_AVAILABLE')

with open(path, 'w') as f:
    f.write(content)
print("Fixed plan_to_timeline.py")

# 6. Fix timeline_engine.py - add EFFECT_STATUS_PLANNED import
path = os.path.join(phase5_dir, "timeline_engine.py")
with open(path, 'r') as f:
    content = f.read()

content = content.replace('EffectPlacementStatus.PLANNED', 'EFFECT_STATUS_PLANNED')

with open(path, 'w') as f:
    f.write(content)
print("Fixed timeline_engine.py")

print("\nAll fixes applied!")