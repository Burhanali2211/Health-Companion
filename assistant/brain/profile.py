"""Who is using the app and how they like it. Kept on this device only.

The exercise rules are deliberately cautious and have NOT been checked by a doctor or physiotherapist.
"""

import json
import os
from pathlib import Path

LANGUAGES = ("ks", "hi", "en", "auto")
CONDITIONS = ("knee", "back", "neck", "shoulder", "dizzy", "heart", "pregnant")
MAX_PEOPLE = 6
OLDER = 70

# exercises left out for each condition
AVOID = {
    "knee": ("Sit and stand", "Knee hug"),
    "back": ("Gentle forward bend", "Seated twist", "Knee hug"),
    "neck": ("Neck side stretch", "Neck turns"),
    "shoulder": ("Arm raises", "Overhead reach", "Side bend"),
    "dizzy": ("Sit and stand", "Gentle forward bend", "Neck turns"),
    "heart": ("Sit and stand", "Gentle forward bend", "Overhead reach"),
    "pregnant": ("Seated twist", "Gentle forward bend", "Knee hug"),
}
AVOID_WHEN_OLDER = ("Sit and stand", "Gentle forward bend")
ASK_A_DOCTOR = ("heart", "pregnant")


def path() -> Path:
    return Path(os.environ.get("CHILLAI_PROFILE") or Path.home() / ".chillai-kalan" / "profile.json")


def person(name: str = "", age: int | None = None, conditions=()) -> dict:
    return {"name": name, "age": age, "conditions": [c for c in CONDITIONS if c in conditions]}


def load() -> dict:
    """The saved settings; anything missing or damaged falls back to the default."""
    settings = {"language": "ks", "guide": True, "music": True, "current": 0, "people": [person()]}
    try:
        saved = json.loads(path().read_text(encoding="utf-8"))
        if saved.get("language") in LANGUAGES:
            settings["language"] = saved["language"]
        for key in ("guide", "music"):
            settings[key] = bool(saved.get(key, True))
        people = [person(str(p.get("name", ""))[:24],
                         p["age"] if isinstance(p.get("age"), int) and 1 <= p["age"] <= 120 else None,
                         p.get("conditions", ())) for p in saved.get("people", [])][:MAX_PEOPLE]
        if people:
            settings["people"] = people
            settings["current"] = min(max(int(saved.get("current", 0)), 0), len(people) - 1)
    except (OSError, ValueError, TypeError, AttributeError):
        pass
    return settings


def save(settings: dict) -> None:
    target = path()
    target.parent.mkdir(parents=True, exist_ok=True)
    draft = target.with_suffix(".tmp")
    draft.write_text(json.dumps(settings, ensure_ascii=False), encoding="utf-8")
    draft.replace(target)  # a power cut cannot leave half a file


def current(settings: dict) -> dict:
    return settings["people"][settings["current"]]


def left_out(who: dict) -> set[str]:
    names = {move for condition in who["conditions"] for move in AVOID[condition]}
    if who["age"] and who["age"] >= OLDER:
        names.update(AVOID_WHEN_OLDER)
    return names


def should_ask_a_doctor(who: dict) -> bool:
    return any(c in who["conditions"] for c in ASK_A_DOCTOR)
