"""Offline speech recognition: a Hindi and an Indian-English recogniser, best one wins."""

import json
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

_DIR = Path.home() / "assistant-models"
_NAMES = {"hi": "vosk-model-small-hi-0.22", "en": "vosk-model-small-en-in-0.4"}
_models = {}
# The small Hindi model often misses a lone greeting, so short speech gets a second, narrow pass.
_SHORT_WORDS = ["नमस्ते", "सलाम", "शुक्रिया", "धन्यवाद", "[unk]"]
_lock = threading.Lock()


def load():
    with _lock:
        if not _models:
            import vosk

            vosk.SetLogLevel(-1)
            for style, name in _NAMES.items():
                _models[style] = vosk.Model(str(_DIR / name))
    return _models


def confidence(result: dict) -> float:
    words = [w["conf"] for w in result.get("result", [])]
    return sum(words) / len(words) if words else 0.0


def pick(results: dict[str, dict]) -> tuple[str, str]:
    """Choose by sureness and length, so one sure word cannot beat a whole sentence."""
    def score(result):
        return confidence(result) * len(result.get("result", [])) ** 0.5

    style = max(results, key=lambda s: score(results[s]))
    text = results[style].get("text", "").strip() if confidence(results[style]) >= 0.45 else ""
    return fix_mishearing(text), style


# Kashmiri words the small recognisers do not know, as they were heard on the Pi.
# Whole phrases where the misheard word is an ordinary one on its own.
_MISHEARD = {
    "मेरी मन को": "मेरी माँ को",  # "maa" is often heard as "man" before "ko"
    "मेरी मन का": "मेरी माँ का",
    "चिल्ली कला": "चिल्लई कलां",
    "चिली कला": "चिल्लई कलां",
    "कांग्रेस से क्या खतरा": "कांगड़ी से क्या खतरा",
    "हरी सा क्या": "हरीसा क्या",
    "मून चाय": "नून चाय",
    "सीरियन क्या है": "फेरन क्या है",
    "still i cullen": "chillai kalan",
}


def fix_mishearing(text: str) -> str:
    for heard, meant in _MISHEARD.items():
        text = text.replace(heard, meant)
    return text


def lone_greeting(result: dict) -> str:
    words = result.get("result", [])
    if len(words) == 1 and words[0]["word"] != "[unk]" and words[0]["conf"] >= 0.8:
        return words[0]["word"]
    return ""


def transcribe(samples) -> tuple[str, str]:
    """samples: 16 kHz float32 mono. Returns (text, style); text is '' if nothing was understood."""
    import vosk

    models = load()
    peak = float(np.max(np.abs(samples))) if len(samples) else 0.0
    if 0.01 < peak < 0.5:  # bring a soft voice up to a level the recognisers like
        samples = samples * (0.5 / peak)
    pcm = (np.clip(samples, -1, 1) * 32767).astype(np.int16).tobytes()

    def run(style):
        recognizer = vosk.KaldiRecognizer(models[style], 16000)
        recognizer.SetWords(True)
        recognizer.AcceptWaveform(pcm)
        return style, json.loads(recognizer.FinalResult())

    with ThreadPoolExecutor(2) as pool:
        results = dict(pool.map(run, models))
    text, style = pick(results)
    if len(text.split()) <= 2 and (not text or confidence(results[style]) < 0.8):
        narrow = vosk.KaldiRecognizer(models["hi"], 16000, json.dumps(_SHORT_WORDS, ensure_ascii=False))
        narrow.SetWords(True)
        narrow.AcceptWaveform(pcm)
        greeting = lone_greeting(json.loads(narrow.FinalResult()))
        if greeting:
            return greeting, "hi"
    return text, style
