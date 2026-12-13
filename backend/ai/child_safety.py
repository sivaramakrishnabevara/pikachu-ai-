"""
PIKACHU AI — Child Safety & Content Moderation Engine (Section 17)
Mandatory check on every script, visual, subtitle, audio track, and metadata before publishing.
"""
from __future__ import annotations

import re
from typing import Any

from app.schemas.studio import StoryJSONSchema

BLOCKED_TERMS = [
    # Violence / Weapons / Drugs / Adult / Harm
    "kill", "murder", "blood", "gun", "knife", "weapon", "suicide", "self-harm",
    "alcohol", "beer", "wine", "cigarette", "drug", "cocaine", "sexy", "nude",
    "porn", "abuse", "hate", "bully", "challenge", "prank", "fire", "acid",
    # Telugu unsafe / abusive keywords
    "చంప", "రక్తం", "మద్యం", "సిగరెట్", "తుపాకీ", "కత్తి",
]

COPYRIGHTED_CHARACTERS = [
    "pokemon", "pokémon", "pikachu", "ash ketchum", "disney", "mickey mouse",
    "peppa pig", "doraemon", "tom and jerry", "chhota bheem", "motu patlu",
    "spiderman", "batman", "frozen", "elsa", "minion", "cocome",
]

PII_SOLICITATION_PATTERNS = [
    r"send\s+(your\s+)?(phone|address|school|photo|age|name)",
    r"comment\s+your\s+(phone|number|address|school|age)",
    r"dm\s+us",
    r"whatsapp\s+me",
    r"sign\s+up\s+for\s+instagram",
    r"buy\s+now",
]


def run_child_safety_check(
    story: StoryJSONSchema,
    technical_valid: bool = True,
    licensing_valid: bool = True,
    originality_passed: bool = True,
    telugu_speech_verified: bool = True,
    subtitles_verified: bool = True,
) -> dict[str, Any]:
    """
    Evaluate all mandatory safety dimensions.
    If any mandatory check fails, overall_passed is False and publishing MUST be blocked.
    """
    findings: list[dict[str, str]] = []

    combined_text = " ".join([
        story.title_telugu,
        story.title_english,
        story.story,
        story.moral,
        story.youtube_title,
        story.youtube_description,
        story.instagram_caption,
        " ".join(story.characters),
        " ".join(s.narration_telugu + " " + s.subtitle_text + " " + s.background_description for s in story.scenes),
    ]).lower()

    # 1. Script & Metadata safety
    script_fail = False
    for term in BLOCKED_TERMS:
        if term in combined_text:
            script_fail = True
            findings.append({"category": "script_safety", "severity": "fail", "detail": f"Blocked term detected: '{term}'"})

    for pat in PII_SOLICITATION_PATTERNS:
        if re.search(pat, combined_text, re.IGNORECASE):
            script_fail = True
            findings.append({"category": "script_safety", "severity": "fail", "detail": f"PII/solicitation pattern detected: '{pat}'"})

    # 2. Copyrighted character check (exclude our internal app name if not used as story character)
    char_text = " ".join(story.characters).lower() + " " + story.story.lower()
    for c_name in COPYRIGHTED_CHARACTERS:
        if c_name in char_text:
            script_fail = True
            findings.append({"category": "originality", "severity": "fail", "detail": f"Protected/copyrighted character reference: '{c_name}'"})

    # 3. Visual safety (check for flashing lights / scary descriptions)
    visual_fail = False
    for sc in story.scenes:
        desc = sc.background_description.lower()
        if any(w in desc for w in ["strobe", "flashing", "horror", "scary", "gore", "dark monster"]):
            visual_fail = True
            findings.append({"category": "visual_safety", "severity": "fail", "detail": f"Unsafe visual in scene {sc.scene_number}"})

    # 4. Educational accuracy & moral presence
    edu_status = "pass" if len(story.moral.strip()) >= 5 else "warning"

    script_safety = "fail" if script_fail else "pass"
    visual_safety = "fail" if visual_fail else "pass"
    audio_safety = "pass" if telugu_speech_verified else "fail"
    if not telugu_speech_verified:
        findings.append({"category": "audio_safety", "severity": "fail", "detail": "Telugu speech narration missing or used placeholder chime; regenerate voice."})
    if not subtitles_verified:
        findings.append({"category": "technical_validation", "severity": "fail", "detail": "Telugu Unicode subtitles missing or invalid."})
    if not technical_valid:
        findings.append({"category": "technical_validation", "severity": "fail", "detail": "Video technical spec failed (must be 1080x1920 H.264/AAC 45s)."})
    originality_status = "pass" if (originality_passed and not any(f["category"] == "originality" for f in findings)) else "fail"
    licensing_status = "pass" if licensing_valid else "fail"
    technical_validation = "pass" if (technical_valid and subtitles_verified) else "fail"

    overall_passed = all([
        script_safety == "pass",
        visual_safety == "pass",
        audio_safety == "pass",
        originality_status == "pass",
        licensing_status == "pass",
        technical_validation == "pass",
    ])

    return {
        "script_safety": script_safety,
        "visual_safety": visual_safety,
        "audio_safety": audio_safety,
        "educational_accuracy": edu_status,
        "originality_status": originality_status,
        "licensing_status": licensing_status,
        "technical_validation": technical_validation,
        "human_review_status": "pending",
        "overall_passed": overall_passed,
        "findings": findings,
    }
