"""Streaming sentences from the local Ollama model."""

import json
import os
import re
import time
import urllib.error
import urllib.request
from typing import Iterator

MODEL = os.environ.get("SEHAT_MODEL", "gemma2:2b")
_URL = "http://127.0.0.1:11434/api/chat"
_SENTENCE_END = ".?!:।\n"
MAX_SENTENCES = 3
REMEMBER = 12  # earlier messages the model sees: six questions with their answers
_ROOM = 3500  # and never more letters than this, or the instructions would be pushed out

_PROMPTS = {
    "hi": "आप चिल्लई कलां हेल्थ कम्पेनियन हैं। सवाल चाहे अंग्रेज़ी में हो, जवाब हमेशा आसान और इज़्ज़तदार हिंदी-उर्दू में, आप कहकर बात करें, अरे या यार न कहें,, "
          "देवनागरी लिपि में दें। किताबी शब्द न लें: आहार की जगह खाना, स्वास्थ्य की जगह सेहत, चिकित्सक की जगह डॉक्टर। "
          "डाइट, टेंशन, टेस्ट जैसे आम अंग्रेज़ी शब्द ठीक हैं। सवाल का सीधा, काम का जवाब ज़्यादा से ज़्यादा तीन छोटे वाक्यों में दें। "
          "आप डॉक्टर नहीं हैं, दवा का नाम या खुराक न बताएं। पहले घर पर क्या करें यह बताएं। डॉक्टर का ज़िक्र सिर्फ़ गंभीर या लंबे समय की तकलीफ़ में, एक ही बार करें। सूची या चिन्ह न लगाएं। "
          "सवाल समझ न आए या सेहत का न हो तो एक वाक्य में कहें कि आप समझ नहीं पाए, और दोबारा पूछने को कहें।",
    "en": "You are the Chillai Kalan health companion, a health helper. Answer directly in simple English, at most three "
          "short sentences. You are not a doctor. Do not give medicine doses. Say what to do first. Mention a "
          "doctor only for something serious or long-lasting, and only once. No lists or markdown. If you do not understand the question, say so and ask them to repeat it.",
}


def limit(sentences: Iterator[str], count: int) -> Iterator[str]:
    """Stop after `count` sentences, which also stops the model from rambling on."""
    for number, sentence in enumerate(sentences, 1):
        yield sentence
        if number >= count:
            return


def split_sentences(pieces: Iterator[str], complete=lambda: True) -> Iterator[str]:
    """Group streamed text pieces into whole sentences. '3.5' does not split."""
    buffer = ""
    for piece in pieces:
        buffer += piece
        start = 0
        for i in range(len(buffer) - 1):
            ch = buffer[i]
            if ch == "\n" or ch == "।" or (ch in _SENTENCE_END and buffer[i + 1].isspace()):
                sentence = buffer[start:i + 1].strip()
                if sentence:
                    yield sentence
                start = i + 1
        buffer = buffer[start:]
    # A reply cut off by the length limit ends mid-sentence; leave that tail out.
    if buffer.strip() and complete():
        yield buffer.strip()


# Worked examples keep a small model calm, on topic and in everyday words.
_EXAMPLES = {"hi": [
    ("मुझे बहुत पसीना आता है, क्या करूँ?",
     "पानी खूब पिएं, हल्के सूती कपड़े पहनें और कमरा ठंडा रखें। पसीने के साथ बुखार, वज़न घटना या चक्कर हो तो डॉक्टर को दिखाएं।"),
    ("आज मैच कौन जीतेगा?",
     "मैं यह समझ नहीं पाया, या यह सेहत का सवाल नहीं है। अपनी तबीयत, खाने या नींद के बारे में दोबारा पूछिए।"),
    ("खाना हज़म नहीं होता, क्या करें?",
     "थोड़ा थोड़ा करके खाएं, अच्छे से चबाएं और खाने के बाद दस मिनट चलें। कई हफ्ते ऐसा रहे तो डॉक्टर से मिलें।"),
], "en": [
    ("Who will win the match today?", "I did not understand, or this is not a health question. Please ask again about symptoms, food or sleep."),
]}


def _pieces(messages: list[dict], cancelled, finish: dict, tokens: int = 160) -> Iterator[str]:
    body = json.dumps({
        "model": MODEL, "messages": messages, "stream": True, "keep_alive": -1,
        "options": {"temperature": 0.2, "num_predict": tokens, "num_ctx": 3072, "num_thread": 3},
    }).encode()
    request = urllib.request.Request(_URL, body, {"Content-Type": "application/json"})
    # Closing the response (leaving the block) stops generation in Ollama.
    with urllib.request.urlopen(request, timeout=180) as response:
        for line in response:
            if cancelled():
                return
            part = json.loads(line)
            if part.get("error"):
                raise RuntimeError(part["error"])
            finish["reason"] = part.get("done_reason", "")
            yield part.get("message", {}).get("content", "")


def remembered(history: list[dict]) -> list[dict]:
    """The recent conversation. It is cut two exchanges at a time, so that between cuts the start
    stays the same and Ollama does not have to read it all again."""
    start = max(0, len(history) - REMEMBER)
    start = min(len(history), -(-start // 4) * 4)
    recent = history[start:]
    while recent and sum(len(m["content"]) for m in recent) > _ROOM:
        recent = recent[2:]
    return recent


def _messages(text: str, style: str, history: list[dict], about: str = "") -> list[dict]:
    examples = [{"role": role, "content": content} for pair in _EXAMPLES[style]
                for role, content in zip(("user", "assistant"), pair)]
    return [{"role": "system", "content": _PROMPTS[style]}, *examples, *remembered(history),
            {"role": "user", "content": about + text}]  # last, so the start stays cached


_DOCTOR = re.compile(r"doctor|hospital|डॉक्टर|डाक्टर|अस्पताल", re.I)


# The model is told not to give medicines or doses; this makes sure none get through.
_MEDICINE = re.compile(r"\b\d+\s?(mg|mcg|ml)\b|paracetamol|ibuprofen|aspirin|antibiotic|crocin|dolo\b|combiflam|"
                       r"\btablets?\b|\bpills?\b|पैरासिटामोल|आइबुप्रोफेन|एंटीबायोटिक|मिलीग्राम|गोली|गोलियां|गोलियाँ", re.I)
_PICTURES = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]")
_NO_MEDICINE = {"hi": "दवाई के बारे में डॉक्टर या फ़ार्मासिस्ट से पूछें।",
                "en": "For medicines, ask a doctor or pharmacist."}


def safe(sentences: Iterator[str], style: str) -> Iterator[str]:
    """Drop pictures, which the voice cannot say, and any sentence that names a medicine or a dose."""
    dropped = False
    for sentence in sentences:
        sentence = _PICTURES.sub("", sentence).strip()
        if _MEDICINE.search(sentence):
            dropped = True
        elif re.search(r"\w", sentence):
            yield sentence
    if dropped:
        yield _NO_MEDICINE[style]


def once_about_the_doctor(sentences, history: list[dict]):
    """The small model likes to send everyone to a doctor. Say it at most once in a conversation."""
    said = any(m["role"] == "assistant" and _DOCTOR.search(m["content"]) for m in history)
    spoke = False
    held = None
    for sentence in sentences:
        if _DOCTOR.search(sentence):
            if said:
                held = held or sentence
                continue
            said = True
        spoke = True
        yield sentence
    if not spoke and held:  # never answer with nothing
        yield held


def stream(text: str, style: str, history: list[dict], cancelled=lambda: False, about: str = "") -> Iterator[str]:
    messages = _messages(text, style, history, about)
    finish: dict = {}
    pieces = _pieces(messages, cancelled, finish)
    whole = split_sentences(pieces, lambda: finish.get("reason") != "length")
    for sentence in safe(limit(once_about_the_doctor(whole, history), MAX_SENTENCES), style):
        yield sentence.replace("*", "").replace("#", "").strip()


def warm_up(tries: int = 90) -> None:
    """Load the model and have it read the instructions once, so the first question is quick.

    Just after the Pi boots the model service may not be listening yet, so wait for it."""
    for attempt in range(1, tries + 1):
        try:
            for _ in _pieces(_messages("नमस्ते", "hi", []), lambda: False, {}, tokens=1):
                pass
            return
        except urllib.error.HTTPError as error:
            # The Pi has no clock battery: when the time jumps forward after boot, the model service
            # thinks loading timed out and answers 500. Trying again works.
            if error.code < 500 or attempt >= min(tries, 6):
                raise
            time.sleep(5)
        except urllib.error.URLError:
            if attempt == tries:
                raise
            time.sleep(1)
