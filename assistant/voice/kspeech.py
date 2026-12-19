"""Spoken Kashmiri, for a short list of important questions only.

AI4Bharat's IndicConformer (MIT licence) writes what it hears in the Urdu-style script. It is often
wrong by a few letters, so the words are not trusted as a sentence: they are matched against the
key words of each important question, and against how earlier speakers' recordings were heard.
"""

import difflib
import importlib.util
import json
import re
import threading
import unicodedata
from pathlib import Path

from ..brain import answers
from .kswords import WORDS

# the kinds of each complaint bring their own words, so that they can be asked aloud too
_KINDS = json.loads((Path(__file__).parents[1] / "data" / "types.json").read_text(encoding="utf-8"))
KIND_IDS = frozenset(kind["id"] for kind in _KINDS["types"])
_known = {form for forms in WORDS.values() for form in forms.split()}
for _words in _KINDS["concepts"].values():
    _roman = next((w for w in _words if w.isascii()), "")
    _new = [w for w in _words if not w.isascii() and " " not in w and w not in _known]
    if _roman and _new:
        WORDS[_roman] = " ".join([*WORDS.get(_roman, "").split(), *_new])
        _known.update(_new)
# spellings the recogniser actually produced for spoken questions
for _roman, _forms in {"taph": "تف", "tsaas": "ژس", "seth": "سٹھاہ سیٮٹھاہ", "chawaan": "چیوان", "kun": "کن",
                       "khurel": "کھلۍ", "nam tsapaan": "نمژپان"}.items():
    WORDS[_roman] = " ".join([*WORDS.get(_roman, "").split(), _forms])

MODEL_DIR = Path.home() / "assistant-models" / "kashmiri-asr"
if not MODEL_DIR.exists():  # the laptop keeps its copy inside the project
    MODEL_DIR = Path(__file__).parents[2] / "models" / "kashmiri-asr"
LEARNED = Path(__file__).parents[1] / "data" / "koshur_voice.json"

# answer id: (the typed Kashmiri question it stands for, groups of words; one of each group must be heard)
PAIN = ["دود", "دگ", "درد"]
TOPICS = {
    "breathing": ("me chu ne shah yiwaan", [["شاہ", "شہہ", "ساہ"], ["نہ", "چھنہ", "چھسنہ", "مشکل", "بند", "یوان"]]),
    "chest": ("me chu seenas dod", [["سینس", "سینہ", "وچھس", "دلس"], PAIN]),
    "headache": ("me chu kalas dod", [["کلس", "کلہ", "کل"], PAIN]),
    "fever": ("me chu tap", [["تپھ", "تپ", "تاپھ"]]),
    "cough_cold": ("me chi tsaas", [["ژاس", "چاس", "زکام"]]),
    "stomach": ("me chu yad dod", [["یڈ", "یڈس", "یار", "یاٹھ", "یر", "یڑ"], PAIN]),
    "sleep": ("me chu ne nindir yivaan", [["نندر", "نیندر", "نیندٕر"]]),
    "joint_pain": ("me chu kothen dod", [["کوٹھین", "کوٹھس", "کوٹھ"], PAIN]),
    "back_pain": ("me chu thari dod", [["تھر", "تھرِ", "کمبر", "پشت"], PAIN]),
    "tooth": ("me chu dandas dod", [["دندس", "دند"]]),
    "dizziness": ("me chu kal pheraan", [["پھیران", "چکر"], ["کلس", "کلہ", "کل", "چکر"]]),
    "chillai_dates": ("chillai kalan kar shuru gatshi", [["کلان", "چلہکلان", "قلان"], ["کر", "تاریخ"]]),
    "chillai_what": ("chillai kalan kyah gov", [["کلان", "چلہکلان", "قلان"]]),
    "kangri": ("kangri kyah chi", [["کانگر", "کانگرِ", "کانگڑی"]]),
    "harissa": ("harissa kyah chu", [["ہریسہ", "ہریس", "رسہ"]]),
    "noon_chai": ("noon chai kyah chi", [["نون"], ["چای", "چاے", "چائے"]]),
    "pheran": ("pheran kyah gov", [["پھیرن", "فیرن", "پھن", "پیرن"]]),
    "wazwan": ("wazwan kyah chu", [["وازوان"]]),
    "greeting": ("waray chukha", [["وارے", "وارۍ", "وارہ", "سلام"]]),
    "thanks": ("meharbani, shukriya chu", [["شکریہ", "مہربانی"]]),
}
EMERGENCIES = ("breathing", "chest")
ENOUGH = 4  # fewer letters than this is a cough or a chair, not a question

_LETTERS = str.maketrans({"ك": "ک", "ي": "ی", "ے": "ی", "ۍ": "ی", "ؠ": "ی", "ێ": "ی", "ھ": "ہ", "ه": "ہ",
                          "ة": "ہ", "أ": "ا", "إ": "ا", "آ": "ا", "ٲ": "ا", "ٳ": "ا", "ۆ": "و", "ۄ": "و",
                          "ؤ": "و", "ں": "ن"})


_SOUND_ALIKE = str.maketrans({"ذ": "ز", "ض": "ز", "ظ": "ز", "ث": "س", "ص": "س", "ط": "ت", "ح": "ہ", "ق": "ک"})


def skeleton(text: str) -> str:
    """One way of writing each word: vowel marks dropped, look-alike letters joined."""
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn").translate(_LETTERS).translate(_SOUND_ALIKE)
    return " ".join(re.findall(r"[؀-ۿ]+", text))


def _near(word: str, key: str) -> bool:
    if word == key:
        return True
    if len(key) < 3:  # two-letter words are too easy to hit by chance
        return False
    return word.startswith(key) or (len(key) >= 4 and difflib.SequenceMatcher(None, word, key).ratio() >= 0.8)


def _by_words(words: list[str]) -> str:
    for wanted, (_, groups) in TOPICS.items():  # emergencies come first in the table
        if all(any(_near(w, skeleton(k)) for w in words for k in group) for group in groups):
            return wanted
    return ""


def learned_examples() -> dict[str, list[str]]:
    try:
        return json.loads(LEARNED.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# Words that many questions share. Comparing them would make "my ear hurts" sound like "my head hurts".
SHARED = "مے چھ چھی دود درد کیاہ کیا کی گوو یوان"


def _telling(text: str) -> str:
    """The words that say which question it is, run together."""
    shared = set(skeleton(SHARED).split())
    return "".join(w for w in skeleton(text).split() if w not in shared)


def _alike(a: str, b: str) -> float:
    if min(len(a), len(b)) < 3:  # too short to be nearly right
        return float(a == b and bool(a))
    return difflib.SequenceMatcher(None, a, b).ratio()


def _by_example(heard: str, examples: dict[str, list[str]]) -> tuple[str, float]:
    if len(heard.replace(" ", "")) < ENOUGH:
        return "", 0.0
    telling = _telling(heard)
    scores = sorted(((max(_alike(telling, _telling(e)) for e in said), wanted)
                     for wanted, said in examples.items() if said and wanted in TOPICS), reverse=True)
    if not scores:
        return "", 0.0
    best, wanted = scores[0]
    if len(scores) > 1 and best - scores[1][0] < 0.08:  # two questions sound alike: do not guess
        return "", 0.0
    # one letter turns "ear" into "head" (kanas, kalas), so a short word has to be very close
    if len(telling) < 6 and best < 0.85:
        return "", 0.0
    return wanted, best


def understand(heard: str, examples: dict[str, list[str]] | None = None) -> str:
    """The answer id for what was heard, or '' when it is not sure enough."""
    heard = skeleton(heard)
    if not heard:
        return ""
    by_words = _by_words(heard.split())
    if by_words in EMERGENCIES:
        return by_words
    similar, score = _by_example(heard, learned_examples() if examples is None else examples)
    if score >= 0.72:
        return similar
    return by_words or (similar if score >= 0.6 else "")


def unknown_words(heard: str) -> list[str]:
    """Up to two words that belong to none of the questions, as they were heard."""
    known = set(skeleton(SHARED).split())
    known |= {skeleton(k) for _, groups in TOPICS.values() for group in groups for k in group}
    return [w for w in heard.split()
            if len(skeleton(w)) >= 3 and not any(_near(skeleton(w), k) for k in known)][:2]


# How the model writes Kashmiri's "is", and words it comes with. Each alone also turns up when Hindi
# or English is spoken ("में" comes out like "me", "दूध" like "pain"), so it takes both.
_IS = "چھ چھی چھس چھم چھنہ چھسنہ چھمنہ"
_WITH_IS = "مے کیاہ کی دود دگ یوان"
_ALONE = "گژھ گژھہ گوو چھکھ چھکھا"  # words no Hindi or English speech has produced


def sounds_kashmiri(heard: str) -> bool:
    said = set(skeleton(heard).split())
    has = lambda words: bool(said & set(skeleton(words).split()))
    return has(_ALONE) or (has(_IS) and has(_WITH_IS))


def as_typed(heard: str) -> str:
    """The heard words in the spellings typed questions use; words not known are dropped."""
    known = {form: roman for roman, forms in WORDS.items() for form in skeleton(forms).split()}
    said = []
    # "BP" is two words, and its first alone also means "I"
    for word in skeleton(heard).replace("بی پی", "بیپی").split():
        roman = known.get(word)
        if not roman and len(word) >= 4:  # a letter off; short words are too easy to hit by chance
            near = difflib.get_close_matches(word, known, 1, 0.8)
            roman = known[near[0]] if near else ""
        if roman:
            said.append(roman)
    return " ".join(said)


def question_from(heard: str, examples: dict[str, list[str]] | None = None) -> str:
    """The question to answer for what was heard, or '' when it is not understood.
    The important topics are tried first, then everything typed Kashmiri understands."""
    topic = understand(heard, examples)
    if topic in EMERGENCIES:
        return question_for(topic)
    typed = as_typed(heard)
    words = typed.split()
    answer = None
    if set(words) - {"me", "chu", "ne", "kyah", "kar", "pati"}:  # something was actually named
        typed = typed if "chu" in words else f"me chu {typed}"
        answer = answers.find(typed, "hi")
        if answer and answer.id in ("koshur_unknown", "kashmir_unknown"):
            answer = None
    if answer and (answer.emergency or answer.id in KIND_IDS):
        return typed  # the more exact answer, not the general one for that part of the body
    return question_for(topic) or (typed if answer else "")


def question_for(answer_id: str) -> str:
    return TOPICS[answer_id][0] if answer_id in TOPICS else ""


# ── the model ──
_model = None
_lock = threading.Lock()


def available(folder: Path = MODEL_DIR) -> bool:
    return (folder / "model.int8.onnx").exists() and bool(importlib.util.find_spec("onnx_asr"))


def load(folder: Path = MODEL_DIR):
    """About a second on a laptop; loaded only once somebody chooses Koshur."""
    global _model
    with _lock:
        if _model is None:
            import onnx_asr
            import onnxruntime

            options = onnxruntime.SessionOptions()
            options.intra_op_num_threads = 3  # leave a core for the screen
            options.enable_cpu_mem_arena = False  # memory is short beside the answer model
            _model = onnx_asr.load_model("nemo-conformer-ctc", str(folder), quantization="int8",
                                         sess_options=options)
    return _model


def transcribe(samples, folder: Path = MODEL_DIR) -> str:
    """samples: 16 kHz float32 mono."""
    return load(folder).recognize(samples, sample_rate=16000)
