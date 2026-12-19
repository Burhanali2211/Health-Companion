"""Understands typed Kashmiri (Koshur) by restating it in the words the checked answers use.

Kashmiri has no settled chat spelling, so words are folded to one form before matching.
The word lists live in data/koshur.json so a Kashmiri speaker can extend them without code.
"""

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

DATA = json.loads((Path(__file__).parents[1] / "data" / "koshur.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=8192)
def fold(text: str) -> str:
    """One spelling for the many: 'chhu', 'chuh' and 'chu' all become 'chu'."""
    text = unicodedata.normalize("NFD", text.lower())
    # drop vowel signs of the Perso-Arabic script, nuktas and Latin accents; keep the letters
    text = "".join(c for c in text if not ("̀" <= c <= "ͯ" or "ؐ" <= c <= "ؚ"
                                           or "ً" <= c <= "ٟ" or c in "़ٰ"))
    text = unicodedata.normalize("NFC", text).replace("ے", "ی")
    words = re.findall(r"[a-zऀ-ॿ؀-ۿ]+", text)
    folded = []
    for word in words:
        if word.isascii():
            word = word.replace("chh", "ch").replace("tsh", "ch").replace("ts", "ch").replace("w", "v")
            word = word.replace("ee", "i").replace("oo", "u")
            word = re.sub(r"(.)\1+", r"\1", word)
            word = re.sub(r"(?<=[aeiou])h$", "", word)
        folded.append(word)
    return " " + " ".join(folded) + " "


def _has(query: str, phrases: list[str]) -> bool:
    return any(fold(phrase) in query for phrase in phrases)


@lru_cache(maxsize=8192)
def _sound(word: str) -> str:
    """How a word sounds, roughly: 'thayroid' and 'thyroid', 'feran' and 'pheran' come out alike."""
    for old, usual in (("ph", "f"), ("th", "t"), ("dh", "d"), ("kh", "k"), ("gh", "g"), ("bh", "b"), ("q", "k"),
                       ("ae", "e"), ("ai", "e"), ("e", "i"), ("o", "u")):
        word = word.replace(old, usual)
    word = re.sub(r"(?<=[^aeiou])y", "", word)
    return re.sub(r"(.)\1+", r"\1", word)


def _bones(word: str) -> str:
    return re.sub(r"[aeiouy]", "", _sound(word))


def _one_slip(a: str, b: str) -> bool:
    """One letter missed, added, wrong or swapped with its neighbour."""
    if abs(len(a) - len(b)) > 1:
        return False
    i = 0
    while i < min(len(a), len(b)) and a[i] == b[i]:
        i += 1
    if len(a) != len(b):
        short, long = sorted((a, b), key=len)
        return short[i:] == long[i + 1:]
    return a[i + 1:] == b[i + 1:] or (a[i:i + 2] == b[i:i + 2][::-1] and a[i + 2:] == b[i + 2:])


def _latin(phrases) -> set[str]:
    return {w for phrase in phrases for w in fold(phrase).split() if w.isascii()}


_MARKERS = _latin(DATA["markers"])
_VOCABULARY = _MARKERS | _latin(p for phrases in DATA["concepts"].values() for p in phrases)
# real Hindi, Urdu and English words that look like a misspelt Kashmiri one; never "correct" these
_ORDINARY = frozenset(fold(DATA["ordinary"]).split())


def _close(word: str, known: set[str], slip_from: int) -> list[str]:
    """Known words this could be a misspelling of."""
    if not word.isascii() or len(word) < 3 or word in known or word in _ORDINARY:
        return []
    alike = [k for k in known if len(k) >= 3 and _sound(k) == _sound(word)]
    if alike or len(word) < slip_from:
        return alike
    return [k for k in known if len(k) >= 4 and k[0] == word[0] and _one_slip(word, k)]


def correct(query: str) -> str:
    """The folded question with likely typing mistakes put right, and joined words split."""
    fixed = []
    for word in query.split():
        near = _close(word, _VOCABULARY, 4)
        if not near and word not in _VOCABULARY and word not in _ORDINARY:
            for i in range(3, len(word) - 2):
                if word[:i] in _VOCABULARY and word[i:] in _VOCABULARY:
                    fixed.extend((word[:i], word[i:]))
                    break
            else:
                fixed.append(word)
            continue
        # vowels are what people spell differently, so the same consonants is the likelier word
        near = [k for k in near if _bones(k) == _bones(word)] or near
        meanings = {_meaning(k) for k in near}
        fixed.append(sorted(near)[0] if len(meanings) == 1 else word)
    return " " + " ".join(fixed) + " "


def _meaning(word: str) -> frozenset[str]:
    return frozenset(name for name, phrases in DATA["concepts"].items() if f" {word} " in map(fold, phrases))


def is_kashmiri(text: str) -> bool:
    query = fold(text)
    # a misspelt marker counts too, but short words are too easy to mistake
    return _has(query, DATA["markers"]) or any(len(w) >= 4 and _close(w, _MARKERS, 5) for w in query.split())


def restate(text: str) -> list[str]:
    """Every checked-answer question this Kashmiri sentence could be asking, most urgent first."""
    query = fold(text)
    # "bi chas" is "I am", though "chas" alone is a cough
    queries = [re.sub(r" (bi|be) chas ", r" \1 ", q) for q in (query, correct(query))]
    concepts = {name for name, phrases in DATA["concepts"].items() if any(_has(q, phrases) for q in queries)}
    found = [rule["ask"] for rule in DATA["rules"]
             if set(rule["need"]) <= concepts and not concepts & set(rule.get("unless", ()))]
    return list(dict.fromkeys(found))


# Shown on screen in Kashmiri script. The same words were used to make each voice clip.
SCRIPT = json.loads((Path(__file__).parents[1] / "data" / "koshur_script.json").read_text(encoding="utf-8"))
# the kinds of each complaint (data/types.json); their rules come first, being the more exact
_KINDS = json.loads((Path(__file__).parents[1] / "data" / "types.json").read_text(encoding="utf-8"))
DATA["concepts"].update(_KINDS["concepts"])
DATA["rules"][:0] = [{"need": k["need"], "ask": k["ask"], "unless": k.get("unless_ideas", [])}
                    for k in _KINDS["types"]]
DATA["replies"].update({k["id"]: k["rom"] for k in _KINDS["types"]})
SCRIPT.update({k["id"]: k["ks"] for k in _KINDS["types"]})
# the voice needs phone numbers spelled out; the screen needs digits
NUMBERS = {"اکھ ہَتھ تہٕ ٲٹھ": "108", "ژۄداہ ساس ژۄر ہَتھ شُراہ": "14416"}
URGENT = "تکلیف سخت آسہ تہ 108 فون کرو۔"


# For the screen: the small vowel marks crowd the letters, and two letters are drawn as loose
# shapes by the font, so the everyday forms are used. The voice clips are not affected.
_PLAIN = {mark: None for mark in [*range(0x64B, 0x660), *range(0x6D6, 0x6EE)]}
_PLAIN.update({0x66E: "\u06cc", 0x6CD: "\u06cc"})


def plain_script(text: str) -> str:
    return text.translate(_PLAIN)


def reply_line(answer_id: str) -> str:
    """The Kashmiri line shown above an answer."""
    line = SCRIPT.get(answer_id, SCRIPT["breathing"])
    for words, digits in NUMBERS.items():
        line = line.replace(words, digits)
    return plain_script(line)
