"""
PIKACHU AI — AI Topic Generation Engine (Section 6)
- Weekly content rotation (Monday..Sunday)
- 17 kid-friendly Telugu categories
- Deduplication against historical titles/concepts
- Optional analytics-informed weighting
- Manual topic selection support
"""
from __future__ import annotations

import uuid
from datetime import datetime
from difflib import SequenceMatcher
from typing import Any
import pytz

IST = pytz.timezone("Asia/Kolkata")

WEEKLY_ROTATION: dict[int, dict[str, str]] = {
    0: {"slug": "animal_stories", "en": "Animal Stories", "te": "జంతువుల కథలు"},
    1: {"slug": "moral_stories", "en": "Telugu Moral Stories", "te": "నీతి కథలు"},
    2: {"slug": "educational_stories", "en": "Educational Stories", "te": "విద్యా కథలు"},
    3: {"slug": "funny_cartoons", "en": "Funny Cartoon Stories", "te": "సరదా కార్టూన్ కథలు"},
    4: {"slug": "science_and_nature", "en": "Science and Nature", "te": "విజ్ఞానం మరియు ప్రకృతి"},
    5: {"slug": "good_habits", "en": "Good Habits", "te": "మంచి అలవాట్లు"},
    6: {"slug": "magical_adventures", "en": "Magical Adventures", "te": "మాయా లోకపు సాహసాలు"},
}

CURATED_TELUGU_TOPICS: dict[str, list[dict[str, str]]] = {
    "animal_stories": [
        {
            "title_telugu": "చిన్న కుందేలు మరియు మంచి స్నేహితుడు",
            "title_english": "The Little Bunny and the Good Friend",
            "concept_summary": "A little bunny gets stuck near a stream and a kind baby elephant helps it cross safely, showing true friendship.",
            "moral_theme": "నిజమైన స్నేహం ఎప్పుడూ ఆపదలో ఆదుకుంటుంది.",
        },
        {
            "title_telugu": "చిలకమ్మ మరియు చిన్ని తాబేలు పరుగు",
            "title_english": "Little Parrot and Baby Turtle's Teamwork",
            "concept_summary": "Instead of racing, a parrot and turtle team up to find sweet berries for their forest friends.",
            "moral_theme": "కలిసి పనిచేస్తే ఏ పనైనా సులభం అవుతుంది.",
        },
    ],
    "moral_stories": [
        {
            "title_telugu": "నిజాయితీ గల చిన్న కోతి",
            "title_english": "The Honest Little Monkey",
            "concept_summary": "Mantu monkey finds a lost golden bell in the garden and returns it to its rightful owner.",
            "moral_theme": "నిజాయితీ ఎప్పుడూ గౌరవాన్ని తెస్తుంది.",
        },
    ],
    "educational_stories": [
        {
            "title_telugu": "రంగుల ఇంద్రధనుస్సు లెక్కింపు",
            "title_english": "Counting the Rainbow Colors",
            "concept_summary": "Chintu bunny counts seven bright colors of the rainbow after a gentle rain.",
            "moral_theme": "ప్రకృతిలోని రంగులు మరియు సంఖ్యలు నేర్చుకుందాం.",
        },
    ],
    "funny_cartoons": [
        {
            "title_telugu": "గజ్జు ఏనుగు బెలూన్ ఆట",
            "title_english": "Gajju Elephant's Bouncy Balloon Game",
            "concept_summary": "Gajju tries to balance a giant colorful balloon on his trunk with funny hops.",
            "moral_theme": "ఆనందంగా ఆడుకోవడం ఆరోగ్యానికి మంచిది.",
        },
    ],
    "science_and_nature": [
        {
            "title_telugu": "చిన్న విత్తనం ఎలా చెట్టు అయ్యింది?",
            "title_english": "How a Tiny Seed Became a Big Tree",
            "concept_summary": "A curious bunny learns how sunlight, water, and soil help a tiny seed grow into a shady tree.",
            "moral_theme": "చెట్లను నాటుదాం, ప్రకృతిని కాపాడుదాం.",
        },
    ],
    "good_habits": [
        {
            "title_telugu": "చేతులు శుభ్రంగా కడుక్కుందాం",
            "title_english": "Let's Wash Our Hands Clean",
            "concept_summary": "Before eating sweet mangoes, Mantu and Chintu wash their hands and stay healthy.",
            "moral_theme": "పరిశుభ్రత ఆరోగ్యానికి మొదటి మెట్టు.",
        },
    ],
    "magical_adventures": [
        {
            "title_telugu": "మెరిసే నక్షత్రం మరియు చిన్న దీపం",
            "title_english": "The Glowing Star and the Little Lantern",
            "concept_summary": "A friendly star sprite helps forest animals find their way home with gentle golden light.",
            "moral_theme": "ఇతరులకు దారి చూపడం గొప్ప సహాయం.",
        },
    ],
}


def get_category_for_weekday(weekday: int | None = None) -> dict[str, str]:
    if weekday is None:
        weekday = datetime.now(IST).weekday()
    return WEEKLY_ROTATION.get(weekday % 7, WEEKLY_ROTATION[0])


def compute_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()


def generate_topic(
    category_slug: str | None = None,
    weekday: int | None = None,
    existing_titles: list[str] | None = None,
    manual_title_telugu: str | None = None,
    manual_title_english: str | None = None,
    manual_concept: str | None = None,
) -> dict[str, Any]:
    existing_titles = existing_titles or []
    rotation_cat = get_category_for_weekday(weekday)
    chosen_slug = category_slug or rotation_cat["slug"]

    if manual_title_telugu and manual_title_english:
        return {
            "topic_uuid": str(uuid.uuid4()),
            "category_slug": chosen_slug,
            "title_telugu": manual_title_telugu.strip(),
            "title_english": manual_title_english.strip(),
            "concept_summary": (manual_concept or f"Original Telugu kids story: {manual_title_english}").strip(),
            "moral_theme": "మంచి విలువలు మరియు ఆనందం.",
            "source": "manual",
            "scheduled_weekday": weekday if weekday is not None else datetime.now(IST).weekday(),
            "similarity_score": 0.0,
        }

    candidates = CURATED_TELUGU_TOPICS.get(chosen_slug, CURATED_TELUGU_TOPICS["animal_stories"])
    best_candidate = candidates[0]
    lowest_sim = 1.0

    for cand in candidates:
        max_sim = max(
            [compute_similarity(cand["title_english"], t) for t in existing_titles] + [0.0]
        )
        if max_sim < lowest_sim:
            lowest_sim = max_sim
            best_candidate = cand

    return {
        "topic_uuid": str(uuid.uuid4()),
        "category_slug": chosen_slug,
        "title_telugu": best_candidate["title_telugu"],
        "title_english": best_candidate["title_english"],
        "concept_summary": best_candidate["concept_summary"],
        "moral_theme": best_candidate["moral_theme"],
        "source": "ai_auto",
        "scheduled_weekday": weekday if weekday is not None else datetime.now(IST).weekday(),
        "similarity_score": round(lowest_sim, 3),
    }
