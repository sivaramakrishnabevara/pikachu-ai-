"""
PIKACHU AI — Telugu AI Story Generator (Section 7 & 38)
Generates original 45-second Telugu kids stories with strict Pydantic JSON validation,
Ollama local LLM integration + bounded JSON auto-repair, and deterministic offline fallback
including the required sample story "చిన్న కుందేలు మరియు మంచి స్నేహితుడు".
"""
from __future__ import annotations

import json
import re
import uuid
from typing import Any

import httpx
from pydantic import ValidationError

from app.config import get_settings
from app.schemas.studio import StoryJSONSchema


SAMPLE_BUNNY_ELEPHANT_STORY: dict[str, Any] = {
    "story_id": "story_sample_bunny_friend",
    "title_telugu": "చిన్న కుందేలు మరియు మంచి స్నేహితుడు",
    "title_english": "The Little Bunny and the Good Friend",
    "category": "animal_stories",
    "language": "te-IN",
    "target_duration_seconds": 45,
    "story": (
        "ఒక అందమైన అడవిలో చింటూ అనే చిన్న కుందేలు ఉండేది. ఒకరోజు చింటూ ఆడుకుంటూ ఒక చిన్న వాగు దగ్గరకు వెళ్లింది. "
        "వాగు దాటాలని చూస్తుండగా దాని కాలు జారింది. అప్పుడే అటుగా వచ్చిన మంచి స్నేహితుడు గజ్జు ఏనుగు చింటూను చూసింది. "
        "గజ్జు తన తొండంతో చింటూను జాగ్రత్తగా పైకి ఎత్తి ఒడ్డుకు చేర్చింది. ఇద్దరూ నవ్వుకుంటూ ఆడుకున్నారు. "
        "ఆపదలో ఉన్నవారికి సహాయం చేయడమే నిజమైన స్నేహం."
    ),
    "moral": "ఆపదలో ఉన్నవారికి సహాయం చేయడమే నిజమైన స్నేహం.",
    "characters": ["Chintu Bunny", "Gajju Elephant"],
    "scenes": [
        {
            "scene_number": 1,
            "start_time": 0.0,
            "end_time": 3.0,
            "narration_telugu": "అందమైన అడవిలో ఒక చిన్ని కుందేలు గెంతుతూ ఆడుకుంటోంది.",
            "character_names": ["Chintu Bunny"],
            "background_description": "Sunny green forest meadow with soft clouds and butterflies",
            "background_style": "meadow",
            "character_actions": {"Chintu Bunny": "jumping"},
            "facial_expressions": {"Chintu Bunny": "happy"},
            "camera_movement": "gentle_zoom_in",
            "sound_effects": ["birds_chirp", "hop_boing"],
            "subtitle_text": "అందమైన అడవిలో చిన్ని కుందేలు ఆడుకుంటోంది.",
            "animation_instructions": {"Chintu Bunny": {"motion": "hop", "x_start": 0.3, "x_end": 0.5}},
        },
        {
            "scene_number": 2,
            "start_time": 3.0,
            "end_time": 9.0,
            "narration_telugu": "దాని పేరు చింటూ. చింటూకు ప్రకృతి అంటే చాలా ఇష్టం.",
            "character_names": ["Chintu Bunny"],
            "background_description": "Colorful flowers and tall trees in morning sunlight",
            "background_style": "forest_path",
            "character_actions": {"Chintu Bunny": "walking"},
            "facial_expressions": {"Chintu Bunny": "excited"},
            "camera_movement": "pan_right",
            "sound_effects": ["gentle_breeze"],
            "subtitle_text": "దాని పేరు చింటూ. చింటూకు ప్రకృతి అంటే ఎంతో ఇష్టం.",
            "animation_instructions": {"Chintu Bunny": {"motion": "walk", "x_start": 0.2, "x_end": 0.6}},
        },
        {
            "scene_number": 3,
            "start_time": 9.0,
            "end_time": 16.0,
            "narration_telugu": "ఆడుకుంటూ చింటూ ఒక చిన్న నీటి వాగు దగ్గరకు వెళ్లింది.",
            "character_names": ["Chintu Bunny"],
            "background_description": "Sparkling blue stream with smooth stepping stones",
            "background_style": "stream",
            "character_actions": {"Chintu Bunny": "walking"},
            "facial_expressions": {"Chintu Bunny": "surprised"},
            "camera_movement": "gentle_pan",
            "sound_effects": ["water_stream"],
            "subtitle_text": "చింటూ ఒక చిన్న నీటి వాగు దగ్గరకు వెళ్లింది.",
            "animation_instructions": {"Chintu Bunny": {"motion": "walk", "x_start": 0.35, "x_end": 0.55}},
        },
        {
            "scene_number": 4,
            "start_time": 16.0,
            "end_time": 24.0,
            "narration_telugu": "వాగు దాటాలని చూస్తుండగా చింటూ కాలు జారి భయపడింది.",
            "character_names": ["Chintu Bunny"],
            "background_description": "Stream bank with splashing water ripples",
            "background_style": "stream",
            "character_actions": {"Chintu Bunny": "waving_hands"},
            "facial_expressions": {"Chintu Bunny": "sad"},
            "camera_movement": "slow_zoom_in",
            "sound_effects": ["water_splash"],
            "subtitle_text": "వాగు దాటుతుండగా చింటూ కాలు జారి భయపడింది.",
            "animation_instructions": {"Chintu Bunny": {"motion": "wobble", "x_start": 0.5, "x_end": 0.5}},
        },
        {
            "scene_number": 5,
            "start_time": 24.0,
            "end_time": 32.0,
            "narration_telugu": "అప్పుడే గజ్జు ఏనుగు వచ్చి తన తొండంతో చింటూను రక్షించింది.",
            "character_names": ["Chintu Bunny", "Gajju Elephant"],
            "background_description": "Stream bank with warm golden sunlight",
            "background_style": "stream",
            "character_actions": {"Chintu Bunny": "talking", "Gajju Elephant": "helping"},
            "facial_expressions": {"Chintu Bunny": "surprised", "Gajju Elephant": "happy"},
            "camera_movement": "pan_left",
            "sound_effects": ["sparkle_chime"],
            "subtitle_text": "గజ్జు ఏనుగు తన తొండంతో చింటూను రక్షించింది.",
            "animation_instructions": {
                "Chintu Bunny": {"motion": "hop", "x_start": 0.6, "x_end": 0.45},
                "Gajju Elephant": {"motion": "walk", "x_start": 0.25, "x_end": 0.35},
            },
        },
        {
            "scene_number": 6,
            "start_time": 32.0,
            "end_time": 40.0,
            "narration_telugu": "చింటూ గజ్జుకు ధన్యవాదాలు చెప్పింది. ఇద్దరూ కలిసి ఆడుకున్నారు.",
            "character_names": ["Chintu Bunny", "Gajju Elephant"],
            "background_description": "Bright green meadow with floating sparkles and butterflies",
            "background_style": "meadow",
            "character_actions": {"Chintu Bunny": "jumping", "Gajju Elephant": "jumping"},
            "facial_expressions": {"Chintu Bunny": "happy", "Gajju Elephant": "excited"},
            "camera_movement": "gentle_zoom_out",
            "sound_effects": ["happy_chime"],
            "subtitle_text": "చింటూ గజ్జుకు ధన్యవాదాలు చెప్పి, ఇద్దరూ ఆడుకున్నారు.",
            "animation_instructions": {
                "Chintu Bunny": {"motion": "hop", "x_start": 0.62, "x_end": 0.65},
                "Gajju Elephant": {"motion": "hop", "x_start": 0.35, "x_end": 0.38},
            },
        },
        {
            "scene_number": 7,
            "start_time": 40.0,
            "end_time": 45.0,
            "narration_telugu": "నీతి: ఆపదలో ఉన్న స్నేహితులకు సహాయం చేయడమే నిజమైన స్నేహం.",
            "character_names": ["Chintu Bunny", "Gajju Elephant"],
            "background_description": "Warm sunset meadow with glowing stars and moral banner",
            "background_style": "sunset_meadow",
            "character_actions": {"Chintu Bunny": "waving", "Gajju Elephant": "waving"},
            "facial_expressions": {"Chintu Bunny": "happy", "Gajju Elephant": "happy"},
            "camera_movement": "static",
            "sound_effects": ["moral_bell"],
            "subtitle_text": "నీతి: ఆపదలో సహాయం చేయడమే నిజమైన స్నేహం!",
            "animation_instructions": {
                "Chintu Bunny": {"motion": "wave", "x_start": 0.62, "x_end": 0.62},
                "Gajju Elephant": {"motion": "wave", "x_start": 0.35, "x_end": 0.35},
            },
        },
    ],
    "youtube_title": "చిన్న కుందేలు మరియు మంచి స్నేహితుడు | Telugu Kids Moral Story #Shorts",
    "youtube_description": (
        "చింటూ కుందేలు మరియు గజ్జు ఏనుగుల అందమైన స్నేహ కథ! పిల్లల కోసం సరళమైన తెలుగులో నీతి కథ. "
        "Watch this original 2D animated Telugu kids story about friendship and helping others."
    ),
    "instagram_caption": (
        "చిన్న కుందేలు మరియు మంచి స్నేహితుడు 🐰🐘✨\n"
        "ఆపదలో ఉన్నవారికి సహాయం చేయడమే నిజమైన స్నేహం! మీ పిల్లలతో కలిసి ఈ తెలుగు కథను చూడండి.\n"
        "(Created with original AI-assisted 2D animation for families)"
    ),
    "hashtags": [
        "#TeluguKidsStories",
        "#TeluguCartoons",
        "#KidsStories",
        "#MoralStories",
        "#TeluguShorts",
        "#CartoonStories",
    ],
    "made_for_kids": True,
    "safety_status": "pending",
}


def _extract_json_block(text: str) -> str:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return match.group(0) if match else text.strip()


def generate_story(
    category: str = "animal_stories",
    title_telugu: str | None = None,
    title_english: str | None = None,
    concept: str | None = None,
    characters: list[str] | None = None,
    use_sample_if_matched: bool = True,
) -> tuple[StoryJSONSchema, str]:
    """
    Generate and validate a 45-second Telugu kids story.
    Returns (validated StoryJSONSchema, model_used).
    """
    if use_sample_if_matched and (
        not title_telugu or title_telugu.strip() == "చిన్న కుందేలు మరియు మంచి స్నేహితుడు"
    ) and category == "animal_stories" and not concept:
        sample = dict(SAMPLE_BUNNY_ELEPHANT_STORY)
        sample["story_id"] = f"story_{uuid.uuid4().hex[:10]}"
        return StoryJSONSchema.model_validate(sample), "curated_original_template"

    settings = get_settings()
    chars = characters or ["Chintu Bunny", "Gajju Elephant"]
    t_te = title_telugu or "చిన్న కుందేలు మరియు మంచి స్నేహితుడు"
    t_en = title_english or "The Little Bunny and the Good Friend"
    concept_text = concept or "A heartwarming 45-second Telugu story for 4-10 year old children."

    prompt = (
        "You are a Telugu children's story writer. Return ONLY valid JSON matching this exact structure.\n"
        "Write simple, grammatically correct Telugu suitable for children aged 4-10.\n"
        "Exactly 7 scenes covering 0-3, 3-9, 9-16, 16-24, 24-32, 32-40, 40-45 seconds.\n"
        f"Title Telugu: {t_te}\nTitle English: {t_en}\nCategory: {category}\n"
        f"Characters: {chars}\nConcept: {concept_text}\n"
        "Include fields: story_id, title_telugu, title_english, category, language ('te-IN'), "
        "target_duration_seconds (45), story, moral, characters, scenes (each with scene_number, start_time, "
        "end_time, narration_telugu, character_names, background_description, background_style, "
        "character_actions, facial_expressions, camera_movement, sound_effects, subtitle_text, "
        "animation_instructions), youtube_title, youtube_description, instagram_caption, hashtags, "
        "made_for_kids (true), safety_status ('pending')."
    )

    last_error = ""
    for attempt in range(2):
        try:
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    f"{settings.ollama_base_url}/api/generate",
                    json={
                        "model": settings.ollama_model,
                        "prompt": prompt if attempt == 0 else f"{prompt}\nFix previous JSON error: {last_error}",
                        "stream": False,
                        "format": "json",
                    },
                )
                if resp.status_code == 200:
                    raw = resp.json().get("response", "")
                    parsed = json.loads(_extract_json_block(raw))
                    parsed["story_id"] = parsed.get("story_id") or f"story_{uuid.uuid4().hex[:10]}"
                    parsed["language"] = "te-IN"
                    parsed["target_duration_seconds"] = 45
                    parsed["made_for_kids"] = True
                    parsed["safety_status"] = "pending"
                    validated = StoryJSONSchema.model_validate(parsed)
                    return validated, f"ollama:{settings.ollama_model}"
        except (httpx.HTTPError, json.JSONDecodeError, ValidationError) as exc:
            last_error = str(exc)

    # Reliable deterministic fallback if Ollama is unavailable or output invalid after bounded retries
    fallback = dict(SAMPLE_BUNNY_ELEPHANT_STORY)
    fallback["story_id"] = f"story_{uuid.uuid4().hex[:10]}"
    fallback["title_telugu"] = t_te
    fallback["title_english"] = t_en
    fallback["category"] = category
    fallback["youtube_title"] = f"{t_te} | Telugu Kids Story #Shorts"[:100]
    return StoryJSONSchema.model_validate(fallback), "deterministic_telugu_fallback"
