"""Checked ready-made answers. Emergencies are matched first."""

import itertools
import json
import re
from dataclasses import dataclass
from pathlib import Path

from . import kashmiri
from .season import banner, season

_DATA = json.loads((Path(__file__).parents[1] / "data" / "answers.json").read_text(encoding="utf-8"))


_KASHMIR = json.loads((Path(__file__).parents[1] / "data" / "kashmir.json").read_text(encoding="utf-8"))


# more ways people report a danger, and dangers added later
_SAFETY = json.loads((Path(__file__).parents[1] / "data" / "safety.json").read_text(encoding="utf-8"))
for _entry in _KASHMIR["emergency"] + _DATA["emergency"] + _DATA["common"]:
    _more = _SAFETY["more_words"].get(_entry["id"])
    if _more:
        _match = _entry["match"]
        _entry["match"] = (_match if isinstance(_match[0][0], list) else [_match]) + _more
_DATA["emergency"] = _DATA["emergency"] + _SAFETY["emergency"]
for _entry in _SAFETY["emergency"]:
    _more = _SAFETY["more_words"].get(_entry["id"])
    if _more:
        _match = _entry["match"]
        _entry["match"] = (_match if isinstance(_match[0][0], list) else [_match]) + _more

# one reply for each kind of a complaint, tried before the general reply for that part of the body
_TYPES = json.loads((Path(__file__).parents[1] / "data" / "types.json").read_text(encoding="utf-8"))["types"]
_DATA["common"] = _TYPES + _DATA["common"]
# telling phrases: each names its answer outright, so a broader entry cannot take the question
_PHRASES = json.loads((Path(__file__).parents[1] / "data" / "phrases.json").read_text(encoding="utf-8"))


@dataclass
class Answer:
    display: str
    speech: str
    emergency: bool = False
    id: str = ""


def _clean(text: str) -> str:
    text = text.lower().replace("़", "").replace("ँ", "ं")
    return " " + " ".join(re.sub(r"[^a-z0-9ऀ-ॿ؀-ۿ]+", " ", text).split()) + " "


def _matches(query: str, groups: list[list[str]]) -> bool:
    """An entry matches when every group has at least one of its phrases as whole words."""
    return all(any(_clean(phrase) in query for phrase in group) for group in groups)


def _answer(entry: dict, style: str, emergency: bool) -> Answer:
    if style == "hi":
        return Answer(entry["hi"], entry["speech"], emergency, entry["id"])
    return Answer(entry["en"], entry["en"], emergency, entry["id"])


# Ordinary Hinglish and Urdu spellings and words, mapped to the ones the entries are written with.
_SAME = {
    "bukhaar": "bukhar", "bukhhar": "bukhar", "khaansee": "khansi", "nazla": "zukam", "nazle": "zukam",
    "shikam": "pet", "tummy hurts": "stomach pain", "stomach hurts": "stomach pain", "tummy": "stomach", "baraf": "barf",
    "joron mein takleef": "jodon mein dard", "joron": "jodon", "joro": "jodo",
    "chilai": "chillai", "chillay": "chillai", "kalaan": "kalan",
    "ziabetes": "diabetes", "zyabitis": "diabetes", "chhati": "chati", "kharaash": "gala kharab",
    "kharash": "gala kharab", "khoon ka dabao": "blood pressure", "khoon ka dabaav": "blood pressure",
    "me": "mein", "mai": "mein", "main dard": "mein dard", "head is hurting": "headache", "head hurts": "headache", "head is paining": "headache",
    "sar dukh": "sar dard", "sir dukh": "sir dard", "waking up at night": "cannot sleep",
    "temperature hai": "fever", "have temperature": "fever", "body feels hot": "fever", "harisa": "harissa", "shukria": "shukriya",
}
# Words that only say how much; dropping them lets "sar mein bahut tez dard" match "sar mein dard".
_HOW_MUCH = frozenset("""bahut bohot bohat boht bht shadeed shadid tez kaafi kafi zyada thoda halka very really
so too badly बहुत तेज तेज़ काफी ज्यादा थोड़ा""".split())


# However a hurting body part is put ("pain in my stomach", "my knee is paining", "pet me dard"), it is
# also tried in the words the entries are written with. The original wording is always tried too.
_PARTS = {
    "stomach": "stomach pain", "tummy": "stomach pain", "belly": "stomach pain", "abdomen": "stomach pain",
    "pet": "pet dard", "पेट": "पेट दर्द",
    "head": "headache", "forehead": "headache", "sar": "sar dard", "sir": "sir dard", "सिर": "सिर दर्द", "सर": "सर दर्द",
    "back": "back pain", "waist": "back pain", "spine": "back pain", "kamar": "kamar dard", "peeth": "kamar dard",
    "tooth": "tooth pain", "teeth": "tooth pain", "gums": "tooth pain", "daant": "daant", "dant": "daant",
    "ear": "ear pain", "ears": "ear pain", "kaan": "ear pain",
    "throat": "sore throat", "gala": "gala kharab", "गला": "गला खराब",
    "neck": "neck pain", "shoulder": "neck pain", "shoulders": "neck pain", "gardan": "neck pain", "kandha": "neck pain",
    "eye": "eyes", "eyes": "eyes", "aankh": "eyes", "aankhon": "eyes",
    **{part: "knee pain" for part in ("knee", "knees", "leg", "legs", "foot", "feet", "ankle", "ankles", "hand", "hands",
                                      "wrist", "wrists", "elbow", "elbows", "hip", "hips", "finger", "fingers", "joints",
                                      "ghutne", "ghutna", "pair", "paon", "haath", "taang")},
    "chest": "chest pain", "seene": "chest pain", "seena": "chest pain",
}
_PART = "(lower back|" + "|".join(sorted(map(re.escape, _PARTS), key=len, reverse=True)) + ")"
_HURT = r"(?:pain|pains|paining|painful|hurt|hurts|hurting|ache|aches|aching|sore)"
_POSSESSIVE = r"(?:my |the |a |in |of )*"
_BODY = (
    # pain in my stomach, ache around the knee
    re.compile(rf" (?:pain|paining|ache|aching|hurting|soreness|discomfort) (?:in|on|around|near) {_POSSESSIVE}(?:left |right |lower |upper )?{_PART} "),
    # my stomach is paining, my left knee hurts a lot
    re.compile(rf" {_PART} (?:is |are |has been |have been |was )?(?:been )?(?:very |really |so |too )?{_HURT} "),
    # pet me dard, sar mein bahut dard
    re.compile(rf" {_PART} (?:me|mein|mai|main|में) (?:\S+ )?(?:dard|takleef|दर्द|तकलीफ) "),
)


def _hurting(query: str) -> str:
    for pattern in _BODY:
        found = pattern.search(query)
        if found:
            part = found.group(1)
            said = _PARTS.get(part, "back pain")
            return f"{query[:found.start()]} {said} {query[found.end():]}"
    return query


def _plain(query: str) -> str:
    """The same question in the entries' own words."""
    query = " " + " ".join(w for w in query.split() if w not in _HOW_MUCH) + " "
    for word, usual in _SAME.items():
        query = query.replace(f" {word} ", f" {usual} ")
    return query


def _hit(queries: tuple[str, ...], entry: dict) -> bool:
    # emergency entries hold several alternative group lists, the others a single one
    match = entry["match"]
    alternatives = match if isinstance(match[0][0], list) else [match]
    if entry.get("unless") and any(_matches(q, [entry["unless"]]) for q in queries):
        return False
    return any(_matches(q, groups) for q in queries for groups in alternatives)


_facts = itertools.cycle(_KASHMIR["facts"])


def _countdown(answer: Answer, style: str) -> Answer:
    """Before the season starts, the dates answer also says how far off it is."""
    name, number = season()
    if name == "before":
        more = banner(style)
        said = f"अभी {number} दिन बाक़ी हैं।" if style == "hi" else f"{more}."
        answer.display, answer.speech = f"{answer.display} {more}.", f"{answer.speech} {said}"
    return answer


def find(text: str, style: str, koshur: bool = False) -> Answer | None:
    """koshur: the user has chosen Kashmiri, so whatever they say or type is answered in Kashmiri."""
    return _koshur(text, style) if koshur or kashmiri.is_kashmiri(text) else _find(text, style)


def _koshur(text: str, style: str) -> Answer:
    """The Kashmiri reply, and nothing in another language. Never the model."""
    found = [a for a in (_find(q, style) for q in [*kashmiri.restate(text), text]) if a]
    answer = next((a for a in found if a.emergency), None)
    if not answer:
        answer = next((a for a in found if a.id != "kashmir_unknown"), None)
    if not answer:
        answer = _answer({**kashmiri.DATA["unknown"], "id": "koshur_unknown"}, style, False)
    line = kashmiri.reply_line(answer.id)
    if answer.id == "koshur_unknown":
        line = f"{line} {kashmiri.URGENT}"
    answer.display = answer.speech = line
    return answer


def _find(text: str, style: str) -> Answer | None:
    query = _clean(text)
    queries = (query, _plain(query), _hurting(query), _hurting(_plain(query)))
    short = len(query.split()) <= 20
    topics = _KASHMIR["topics"]
    for entry in topics:  # questions about a danger, asked calmly and naming no symptom
        if entry.get("before_emergency") and short and _hit(queries, entry):
            return _answer(entry, style, False)
    for entry in _KASHMIR["emergency"] + _DATA["emergency"]:
        if _hit(queries, entry):
            return _answer(entry, style, True)
    # Ready answers are for short, single questions; longer stories go to the model.
    if not short:
        return None
    if _hit(queries, {"match": _KASHMIR["fact_match"]}):
        return _answer({**next(_facts), "id": "fact"}, style, False)
    unknown = _KASHMIR["fallback"]
    for entry in _KASHMIR["topics"] + _DATA["common"]:
        if entry["id"] in _PHRASES and _hit(queries, {"match": [_PHRASES[entry["id"]]]}):
            return _answer(entry, style, False)
    # Kashmir topics first, then health topics; the general winter advice only if nothing else fits.
    for entry in topics + sorted(_DATA["common"], key=lambda e: e["id"] == "winter"):
        if entry["id"] == "winter" and _hit(queries, unknown):
            break
        if len(query.split()) <= entry.get("max_words", 20) and _hit(queries, entry):
            answer = _answer(entry, style, False)
            return _countdown(answer, style) if entry.get("countdown") else answer
    # A Kashmir question with no checked answer: say so; the small model invents things.
    return _answer(unknown, style, False) if _hit(queries, unknown) else None
