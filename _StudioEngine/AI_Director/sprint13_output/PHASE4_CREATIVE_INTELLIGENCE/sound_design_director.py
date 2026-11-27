#!/usr/bin/env python3
"""Sound Design Director for FRAME Studio AI Director.

Provides story-aware sound planning including background music, environmental
ambience, Foley, cinematic impacts, risers, whooshes, audio transitions,
music progression, audio fades, and sound synchronization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import sys
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director')
sys.path.insert(0, r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint13_output/PHASE4_CREATIVE_INTELLIGENCE')

from cinematic_direction_engine import CinematicDecision, DecisionType


class SoundCategory(Enum):
    """Categories of sound design elements."""
    BACKGROUND_MUSIC = "background_music"
    ENVIRONMENTAL_AMBIENCE = "environmental_ambience"
    FOLEY = "foley"
    CINEMATIC_IMPACTS = "cinematic_impacts"
    RISERS = "risers"
    WHOOSHES = "whooshes"
    AUDIO_TRANSITIONS = "audio_transitions"
    MUSIC_PROGRESSION = "music_progression"
    AUDIO_FADES = "audio_fades"
    SOUND_SYNCHRONIZATION = "sound_synchronization"


@dataclass
class MusicTrack:
    """A background music track specification."""
    id: str = field(default_factory=lambda: "music_track_generic")
    title: str = ""
    mood: str = "neutral"
    genre: str = "cinematic"
    intensity: float = 0.5  # 0.0 to 1.0
    start_time: float = 0.0
    end_time: float = -1  # -1 = entire clip
    volume: float = 0.5  # 0.0 to 1.0
    fade_in: float = 0.0
    fade_out: float = 0.0
    loop: bool = False


@dataclass
class EnvironmentalAmbience:
    """Environmental ambience specification."""
    id: str = field(default_factory=lambda: "ambience_generic")
    scene_type: str = "outdoor"  # "outdoor", "indoor", "studio", "wild"
    time_of_day: str = "day"  # "day", "night", "dusk", "dawn"
    ambient_level: float = 0.3  # 0.0 to 1.0
    specific_sounds: List[str] = field(default_factory=list)
    spatial_blend: float = 0.5  # 0.0 to 1.0


@dataclass
class FoleyEffect:
    """A Foley sound effect."""
    id: str = field(default_factory=lambda: "foley_generic")
    sound_type: str = "footstep"  # "footstep", "handling", "prop", "clothing"
    source_material: str = "ground"  # "ground", "wood", "metal", "fabric"
    timing: str = "onscreen"  # "onscreen", "offscreen", "beat_sync"
    volume: float = 0.5
    pitch_variation: float = 0.1  # -0.1 to 0.1


@dataclass
class CinematicImpact:
    """A cinematic impact sound."""
    id: str = field(default_factory=lambda: "impact_generic")
    trigger: str = "cut"  # "cut", "hit", "event", "transition"
    sound_type: str = "whoosh"  # "whoosh", "bang", "crash", "rumble"
    intensity: float = 0.5  # 0.0 to 1.0
    pitch: float = 0.5  # 0.5 = normal, < 0.5 = lower, > 0.5 = higher
    stereo_width: float = 0.5  # 0.0 to 1.0
    reverb: float = 0.2  # 0.0 to 1.0


@dataclass
class Riser:
    """A riser sound effect building tension."""
    id: str = field(default_factory=lambda: "riser_generic")
    start_time: float = 0.0
    duration: float = 0.0
    curve: str = "exponential"  # "linear", "exponential", "s-curve", "log"
    target_pitch: float = 1.0  # relative pitch shift
    target_volume: float = 1.0  # relative volume increase
    texture: str = "sweep"  # "sweep", "white_noise", "brown_noise"
    sync_to_beat: bool = False


@dataclass
class Whoosh:
    """A whoosh transition sound effect."""
    id: str = field(default_factory=lambda: "whoosh_generic")
    trigger: str = "transition"  # "transition", "move", "change", "sweep"
    direction: str = "left_to_right"  # "left_to_right", "right_to_left", "up_to_down", "down_to_up"
    intensity: float = 0.5  # 0.0 to 1.0
    pitch: float = 0.5  # 0.5 = normal
    stereo_width: float = 0.8
    sync_to_beat: bool = False


@dataclass
class AudioTransition:
    """An audio transition between segments."""
    id: str = field(default_factory=lambda: "audio_transition_generic")
    type: str = "fade"  # "fade", "crossfade", "morph", "stinger"
    from_segment: str = ""
    to_segment: str = ""
    duration: float = 1.0
    fade_direction: str = "both"  # "both", "out", "in"
    curve: str = "linear"  # "linear", "exponential", "s-curve"
    sound_type: str = "whoosh"  # "whoosh", "swell", "stinger", "click"


@dataclass
class MusicProgression:
    """Music progression across sections."""
    id: str = field(default_factory=lambda: "music_progression_generic")
    sections: List[str] = field(default_factory=list)  # section names
    intensity_curve: List[float] = field(default_factory=list)  # 0.0 to 1.0 per section
    instrument_changes: List[str] = field(default_factory=list)
    mood_evolution: str = "subtle"  # "subtle", "moderate", "dramatic"
    transition_type: str = "crossfade"  # "crossfade", "stutter", "sting", "segue"


@dataclass
class AudioFade:
    """An audio fade specification."""
    id: str = field(default_factory=lambda: "audio_fade_generic")
    track_id: str = ""
    start_time: float = 0.0
    end_time: float = 0.0
    direction: str = "in"  # "in", "out"
    duration: float = 0.5
    curve: str = "linear"  # "linear", "exponential", "s-curve"


@dataclass
class SoundSyncPoint:
    """A point where sound syncs to visual action."""
    id: str = field(default_factory=lambda: "sync_point_generic")
    time: float = 0.0
    action: str = ""  # description of visual action
    sound_type: str = "impact"  # "impact", "footstep", "dialogue", "music_cue"
    sync_tolerance: float = 0.04  # 40ms tolerance


@dataclass
class SoundDesignDirectorOutput:
    """Complete output from the Sound Design Director."""
    background_music: Optional[MusicTrack] = None
    environmental_ambience: Optional[EnvironmentalAmbience] = None
    foley: List[FoleyEffect] = field(default_factory=list)
    cinematic_impacts: List[CinematicImpact] = field(default_factory=list)
    risers: List[Riser] = field(default_factory=list)
    whooshes: List[Whoosh] = field(default_factory=list)
    audio_transitions: List[AudioTransition] = field(default_factory=list)
    music_progression: Optional[MusicProgression] = None
    audio_fades: List[AudioFade] = field(default_factory=list)
    sound_sync_points: List[SoundSyncPoint] = field(default_factory=list)
    overall_rationale: str = ""
    model_analysis_available: bool = False


class SoundDesignDirector:
    """Director responsible for story-aware sound planning."""
    
    # Sound presets per project type
    SOUND_PRESETS: Dict[str, Dict[str, Any]] = {
        "travel_film": {
            "background_music": MusicTrack(
                id="music_001",
                title="Journey Music",
                mood="inspiring",
                genre="cinematic folk",
                intensity=0.6,
                volume=0.7,
                fade_in=5.0,
                fade_out=5.0,
                loop=True,
            ),
            "environmental_ambience": EnvironmentalAmbience(
                id="ambience_001",
                scene_type="outdoor",
                time_of_day="golden_hour",
                ambient_level=0.4,
                specific_sounds=["birds", "wind", "distant_water"],
                spatial_blend=0.6,
            ),
            "foley": [
                FoleyEffect(
                    id="foley_001",
                    sound_type="footstep",
                    source_material="ground",
                    timing="onscreen",
                    volume=0.5,
                    pitch_variation=0.1,
                ),
                FoleyEffect(
                    id="foley_002",
                    sound_type="handling",
                    source_material="gear",
                    timing="onscreen",
                    volume=0.3,
                    pitch_variation=0.1,
                ),
            ],
            "cinematic_impacts": [
                CinematicImpact(
                    id="impact_001",
                    trigger="cut",
                    sound_type="whoosh",
                    intensity=0.5,
                    pitch=0.5,
                    stereo_width=0.7,
                    reverb=0.2,
                ),
            ],
            "risers": [
                Riser(
                    id="riser_001",
                    start_time=0.0,
                    duration=3.0,
                    curve="exponential",
                    target_pitch=1.2,
                    target_volume=1.3,
                    texture="sweep",
                    sync_to_beat=True,
                ),
            ],
            "whooshes": [
                Whoosh(
                    id="whoosh_001",
                    trigger="transition",
                    direction="left_to_right",
                    intensity=0.5,
                    pitch=0.5,
                    stereo_width=0.8,
                    sync_to_beat=True,
                ),
            ],
            "audio_transitions": [
                AudioTransition(
                    id="trans_001",
                    type="crossfade",
                    duration=2.0,
                    fade_direction="both",
                    curve="exponential",
                    sound_type="whoosh",
                ),
            ],
            "music_progression": MusicProgression(
                id="prog_001",
                sections=["introduction", "development", "climax", "resolution"],
                intensity_curve=[0.3, 0.6, 0.9, 0.5],
                instrument_changes=["acoustic_guitar", "piano", "orchestra", "full_band"],
                mood_evolution="from_reflective_to_epic",
                transition_type="crossfade",
            ),
            "audio_fades": [
                AudioFade(
                    id="fade_001",
                    track_id="music_001",
                    start_time=0.0,
                    direction="in",
                    duration=5.0,
                    curve="exponential",
                ),
                AudioFade(
                    id="fade_002",
                    track_id="music_001",
                    start_time=-5.0,
                    direction="out",
                    duration=5.0,
                    curve="exponential",
                ),
            ],
            "sound_sync_points": [
                SoundSyncPoint(
                    id="sync_001",
                    time=0.0,
                    action="opening scene",
                    sound_type="music_cue",
                    sync_tolerance=0.04,
                ),
                SoundSyncPoint(
                    id="sync_002",
                    time=15.0,
                    action="mountain arrival",
                    sound_type="cinematic_impact",
                    sync_tolerance=0.04,
                ),
            ],
            "overall_rationale": "Travel film sound: inspiring cinematic folk music, outdoor ambient sounds (birds, wind), footstep and gear Foley, whoosh impacts on cuts, tension-building risers, whoosh transitions, crossfade audio transitions, progressive music structure, proper fade-ins/outs, and sync points for key story moments."
        },
        "documentary": {
            "background_music": MusicTrack(
                id="music_001",
                title="Documentary Theme",
                mood="contemplative",
                genre="documentary score",
                intensity=0.3,
                volume=0.5,
                loop=True,
            ),
            "environmental_ambience": EnvironmentalAmbience(
                id="ambience_001",
                scene_type="varies",
                time_of_day="varies",
                ambient_level=0.5,
                specific_sounds=[],
                spatial_blend=0.5,
            ),
            "foley": [
                FoleyEffect(
                    id="foley_001",
                    sound_type="footstep",
                    source_material="varies",
                    timing="onscreen",
                    volume=0.5,
                ),
            ],
            "cinematic_impacts": [],
            "risers": [],
            "whooshes": [],
            "audio_transitions": [],
            "music_progression": MusicProgression(
                id="prog_001",
                sections=["setup", "development", "revelation", "conclusion"],
                intensity_curve=[0.2, 0.4, 0.6, 0.3],
                instrument_changes=["interview", "footage", "narration", "summary"],
                mood_evolution="gradual",
                transition_type="segue",
            ),
            "audio_fades": [
                AudioFade(
                    id="fade_001",
                    track_id="music_001",
                    start_time=0.0,
                    direction="in",
                    duration=3.0,
                ),
            ],
            "sound_sync_points": [
                SoundSyncPoint(
                    id="sync_001",
                    time=0.0,
                    action="opening narration",
                    sound_type="dialogue",
                    sync_tolerance=0.04,
                ),
            ],
            "overall_rationale": "Documentary sound: subtle contemplative music, variable ambience, footstep Foley, no dramatic impacts or whooshes, gradual music progression,Segue transitions, and sync points for narration."
        },
    }
    
    def __init__(self, enable_model_analysis: bool = False):
        self.enable_model_analysis = enable_model_analysis
    
    def analyze_sound(self,
                     brief: Any,
                     story_intel: Any,
                     shot_selection: Any,
                     visual_analysis: Any) -> SoundDesignDirectorOutput:
        """Analyze and generate sound design recommendations.
        
        Args:
            brief: The creative brief
            story_intel: Story intelligence from the coordinator
            shot_selection: Shot selection results
            visual_analysis: Visual analysis results
            
        Returns:
            SoundDesignDirectorOutput with all sound design recommendations
        """
        # Determine project type
        project_type = getattr(brief, 'project_type', 'travel_film') if brief else 'travel_film'
        
        # Initialize output
        output = SoundDesignDirectorOutput(
            model_analysis_available=self.enable_model_analysis or (visual_analysis is not None and visual_analysis.model_analysis_available if visual_analysis else False)
        )
        
        # Apply sound preset or generate custom sound design
        if project_type in self.SOUND_PRESETS:
            preset = self.SOUND_PRESETS[project_type]
            output.background_music = preset.get("background_music")
            output.environmental_ambience = preset.get("environmental_ambience")
            output.foley = preset.get("foley", [])
            output.cinematic_impacts = preset.get("cinematic_impacts", [])
            output.risers = preset.get("risers", [])
            output.whooshes = preset.get("whooshes", [])
            output.audio_transitions = preset.get("audio_transitions", [])
            output.music_progression = preset.get("music_progression")
            output.audio_fades = preset.get("audio_fades", [])
            output.sound_sync_points = preset.get("sound_sync_points", [])
            output.overall_rationale = preset.get(
                "overall_rationale", 
                f"Sound design for {project_type} project"
            )
        else:
            # Generate custom sound design based on brief and story
            output = self._generate_custom_sound(brief, story_intel, project_type, output)
        
        # Shot-specific sound recommendations
        output.foley = self._generate_shot_foley(shot_selection, output)
        output.audio_transitions = self._generate_shot_transitions(shot_selection, output)
        
        return output
    
    def _generate_custom_sound(self, brief: Any, story_intel: Any,
                               project_type: str, output: SoundDesignDirectorOutput) -> SoundDesignDirectorOutput:
        """Generate custom sound design based on brief and story intelligence."""
        emotional_direction = getattr(brief, 'emotional_direction', None) or "neutral"
        
        # Background music
        output.background_music = MusicTrack(
            id="music_001",
            title=getattr(brief, 'titles', 'Soundtrack')[0:30] if getattr(brief, 'titles', None) else " Soundtrack",
            mood=emotional_direction,
            genre="cinematic",
            intensity=0.5,
            volume=0.6,
            fade_in=5.0,
            fade_out=5.0,
            loop=True,
        )
        
        # Environmental ambience based on scene type
        scene_type = getattr(brief, 'subject', '') or ''
        if 'mountain' in scene_type.lower() or 'journey' in scene_type.lower():
            output.environmental_ambience = EnvironmentalAmbience(
                id="ambience_001",
                scene_type="outdoor",
                time_of_day="golden_hour",
                ambient_level=0.4,
                specific_sounds=["wind", "distant_water"],
                spatial_blend=0.6,
            )
        elif 'city' in scene_type.lower() or 'urban' in scene_type.lower():
            output.environmental_ambience = EnvironmentalAmbience(
                id="ambience_001",
                scene_type="urban",
                time_of_day="evening",
                ambient_level=0.7,
                specific_sounds=["city_hum", "traffic", "distant_police"],
                spatial_blend=0.8,
            )
        else:
            output.environmental_ambience = EnvironmentalAmbience(
                id="ambience_001",
                scene_type="outdoor",
                time_of_day="day",
                ambient_level=0.3,
            )
        
        # Foley effects
        output.foley = [
            FoleyEffect(
                id="foley_001",
                sound_type="footstep",
                source_material="ground",
                timing="onscreen",
                volume=0.5,
                pitch_variation=0.1,
            ),
        ]
        
        # Cinematic impacts for key moments
        output.cinematic_impacts = [
            CinematicImpact(
                id="impact_001",
                trigger="cut",
                sound_type="whoosh",
                intensity=0.5,
                pitch=0.5,
                stereo_width=0.7,
                reverb=0.2,
            ),
        ]
        
        # Riser for build-up moments
        output.risers = [
            Riser(
                id="riser_001",
                start_time=0.0,
                duration=3.0,
                curve="exponential",
                target_pitch=1.2,
                target_volume=1.3,
                texture="sweep",
                sync_to_beat=True,
            ),
        ]
        
        # Whoosh transitions
        output.whooshes = [
            Whoosh(
                id="whoosh_001",
                trigger="transition",
                direction="left_to_right",
                intensity=0.5,
                pitch=0.5,
                stereo_width=0.8,
                sync_to_beat=True,
            ),
        ]
        
        # Audio transitions
        output.audio_transitions = [
            AudioTransition(
                id="trans_001",
                type="crossfade",
                duration=2.0,
                fade_direction="both",
                curve="exponential",
                sound_type="whoosh",
            ),
        ]
        
        # Music progression
        output.music_progression = MusicProgression(
            id="prog_001",
            sections=["introduction", "development", "climax", "resolution"],
            intensity_curve=[0.3, 0.6, 0.8, 0.4],
            instrument_changes=["synth", "orchestra", "full_band", ""],
            mood_evolution="from_subtle_to_dramatic",
            transition_type="crossfade",
        )
        
        # Audio fades
        output.audio_fades = [
            AudioFade(
                id="fade_001",
                track_id="music_001",
                start_time=0.0,
                direction="in",
                duration=5.0,
                curve="exponential",
            ),
            AudioFade(
                id="fade_002",
                track_id="music_001",
                start_time=-5.0,
                direction="out",
                duration=5.0,
                curve="exponential",
            ),
        ]
        
        # Sync points for key story moments
        output.sound_sync_points = [
            SoundSyncPoint(
                id="sync_001",
                time=0.0,
                action="opening scene",
                sound_type="music_cue",
                sync_tolerance=0.04,
            ),
            SoundSyncPoint(
                id="sync_002",
                time=15.0,
                action="key narrative moment",
                sound_type="cinematic_impact",
                sync_tolerance=0.04,
            ),
        ]
        
        # Rationale
        output.overall_rationale = f"Custom sound design for {project_type} project with {emotional_direction} emotional direction"
        
        return output
    
    def _generate_shot_foley(self, shot_selection: Any, output: SoundDesignDirectorOutput) -> List[FoleyEffect]:
        """Generate shot-specific Foley recommendations."""
        foleys = []
        
        shots = getattr(shot_selection, 'shots', []) if shot_selection else []
        
        for shot in shots:
            shot_id = getattr(shot, 'scene_id', f'shot_{id(shot)}')
            quality = getattr(shot, 'quality', 'fair')
            
            # Add footstep Foley for all shots
            foleys.append(FoleyEffect(
                id=f"foley_{shot_id}",
                sound_type="footstep",
                source_material="ground",
                timing="onscreen",
                volume=0.5 if quality in ['good', 'excellent'] else 0.3,
                pitch_variation=0.1,
            ))
        
        return foleys
    
    def _generate_shot_transitions(self, shot_selection: Any, output: SoundDesignDirectorOutput) -> List[AudioTransition]:
        """Generate shot-specific audio transition recommendations."""
        transitions = []
        
        shots = getattr(shot_selection, 'shots', []) if shot_selection else []
        
        for i, shot in enumerate(shots):
            shot_id = getattr(shot, 'scene_id', f'shot_{i}')
            
            # Add audio transition to next shot
            if i < len(shots) - 1:
                next_shot_id = getattr(shots[i + 1], 'scene_id', f'shot_{i + 1}')
                transitions.append(AudioTransition(
                    id=f"trans_{shot_id}_{next_shot_id}",
                    type="crossfade",
                    duration=2.0,
                    fade_direction="both",
                    curve="exponential",
                    sound_type="whoosh",
                ))
        
        return transitions


# Example usage
if __name__ == "__main__":
    import asyncio
    
    async def test():
        from creative_intelligence_coordinator import CreativeIntelligenceCoordinator
        
        director = SoundDesignDirector(enable_model_analysis=False)
        
        coordinator = CreativeIntelligenceCoordinator(enable_model_analysis=False)
        brief_text = 'Create a cinematic travel film showing my journey through the mountains. Start mysteriously, slowly build the energy, use beautiful transitions, atmospheric effects, emotional music, cinematic colour grading and a powerful ending.'
        video_path = r'C:\davinci ai\_VideoProductionStudio\_StudioEngine\AI_Director\sprint9_output\clip_0.mp4'
        output = await coordinator.process(brief_text, video_path, 30.0)
        
        # Extract components for sound analysis
        brief = output.creative_brief
        story_intel = output.story_intelligence
        shot_sel = output.shot_selection
        visual_analysis = output.visual_analysis
        
        # Analyze sound design
        sound_output = director.analyze_sound(brief, story_intel, shot_sel, visual_analysis)
        
        print("=== Sound Design Director Output ===")
        print("Background music:")
        if sound_output.background_music:
            bm = sound_output.background_music
            print(f'  Title: {bm.title}')
            print(f'  Mood: {bm.mood}')
            print(f'  Genre: {bm.genre}')
            print(f'  Intensity: {bm.intensity}')
            print(f'  Volume: {bm.volume}')
            print(f'  Loop: {bm.loop}')
        else:
            print('  None')
        
        print()
        print('Environmental ambience:')
        if sound_output.environmental_ambience:
            ea = sound_output.environmental_ambience
            print(f'  Scene type: {ea.scene_type}')
            sounds = ', '.join(ea.specific_sounds) if ea.specific_sounds else 'none'
            print(f'  Sounds: {sounds}')
            print(f'  Spatial blend: {ea.spatial_blend}')
        else:
            print('  None')
        
        print()
        print('Foley effects:')
        if sound_output.foley:
            for f in sound_output.foley:
                print(f'  {f.sound_type} from {f.source_material} (volume: {f.volume})')
        else:
            print('  None')
        
        print()
        print('Cinematic impacts:')
        if sound_output.cinematic_impacts:
            for imp in sound_output.cinematic_impacts:
                print(f'  {imp.sound_type} on {imp.trigger} (intensity: {imp.intensity})')
        else:
            print('  None')
        
        print()
        print('Risers:')
        if sound_output.risers:
            for r in sound_output.risers:
                print(f'  Duration: {r.duration}s, Curve: {r.curve}')
        else:
            print('  None')
        
        print()
        print('Whooshes:')
        if sound_output.whooshes:
            for w in sound_output.whooshes:
                print(f'  Direction: {w.direction}, Intensity: {w.intensity}')
        else:
            print('  None')
        
        print()
        print('Audio transitions:')
        if sound_output.audio_transitions:
            for t in sound_output.audio_transitions:
                print(f'  Type: {t.type}, Duration: {t.duration}s')
        else:
            print('  None')
        
        print()
        print('Music progression:')
        if sound_output.music_progression:
            prog = sound_output.music_progression
            print(f'  Sections: {prog.sections}')
            print(f'  Intensity curve: {prog.intensity_curve}')
            print(f'  Mood evolution: {prog.mood_evolution}')
        else:
            print('  None')
        
        print()
        print('Audio fades:')
        if sound_output.audio_fades:
            for fade in sound_output.audio_fades:
                print(f'  {fade.direction} fade, {fade.duration}s, curve: {fade.curve}')
        else:
            print('  None')
        
        print()
        print('Sound sync points:')
        if sound_output.sound_sync_points:
            for sp in sound_output.sound_sync_points:
                print(f'  Time: {sp.time}s, Action: {sp.action}, Type: {sp.sound_type}')
        else:
            print('  None')
        
        print()
        print('Overall rationale:', sound_output.overall_rationale)
        print('Model analysis available:', sound_output.model_analysis_available)

    asyncio.run(test())