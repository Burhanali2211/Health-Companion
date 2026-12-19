"""Benchmark hearing and answering on the Pi with computer-spoken questions.

Run from the project folder: backend/venv/bin/python -m tools.bench [--no-model]
"""

import os
import sys
import time

import numpy as np
from scipy.signal import resample_poly

from assistant.brain import answers, engine, llm
from assistant.voice import stt, tts

# (language, spoken question, a word that must be heard, expected kind of answer)
CASES = [
    ("hi", "मुझे दो दिन से सर में दर्द है", "सर", "ready"),
    ("hi", "मुझे बुखार है क्या करूँ", "बुखार", "ready"),
    ("hi", "बच्चे को खांसी और ज़ुकाम है", "खांसी", "ready"),
    ("hi", "मेरे पेट में दर्द हो रहा है", "दर्द", "ready"),
    ("hi", "रात को नींद नहीं आती है", "नींद", "ready"),
    ("hi", "मेरे घुटनों में दर्द है", "घुटन", "ready"),
    ("hi", "मुझे सांस नहीं आ रही", "सांस", "emergency"),
    ("hi", "सीने में बहुत तेज़ दर्द हो रहा है", "सीने", "emergency"),
    ("hi", "नमस्ते", "नमस्ते", "ready"),
    ("hi", "शुक्रिया", "शुक्रिया", "ready"),
    ("hi", "सेब खाने से क्या फायदा होता है", "सेब", "ready"),
    ("hi", "हमें हिचकी क्यों आती है", "हिचकी", "model"),
    ("hi", "चिल्लई कलां क्या होता है", "कलां", "ready"),
    ("hi", "कांगड़ी से क्या ख़तरा है", "कांगड़ी", "ready"),
    ("hi", "हरीसा क्या होता है", "हरीसा", "ready"),
    ("hi", "नून चाय के बारे में बताइए", "चाय", "ready"),
    ("hi", "फेरन क्या है", "फेरन", "ready"),
    ("en", "what is chillai kalan", "kalan", "ready"),
    ("en", "what is a kangri", "kangri", "ready"),
    ("en", "I have a headache", "headache", "ready"),
    ("en", "I have had a fever since yesterday", "fever", "ready"),
    ("en", "my stomach pain is bad", "stomach", "ready"),
    ("en", "I cannot sleep at night", "sleep", "ready"),
    ("en", "what helps a sore throat", "throat", "ready"),
    ("en", "I have chest pain", "chest", "emergency"),
    ("en", "hello", "hello", "ready"),
    ("en", "how can I keep my heart healthy", "heart", "ready"),
]


def main():
    use_model = "--no-model" not in sys.argv
    speaker = tts.Speaker()
    stt.load()
    if use_model:
        llm.warm_up()
    passed, hear_times, first_times = 0, [], []
    for language, question, word, kind in CASES:
        parts = list(speaker.synthesize(question, language))
        audio = resample_poly(np.concatenate([p[0] for p in parts]), 16000, parts[0][1]).astype(np.float32)
        start = time.time()
        text, style = stt.transcribe(audio)
        hear_times.append(time.time() - start)
        ready = answers.find(text, style) if text else None
        got = "model" if not ready else "emergency" if ready.emergency else "ready"
        ok = style == language and word in text and got == kind
        passed += ok
        reply = ""
        if use_model and kind == "model" and text:
            chunks, first = [], None
            for chunk in engine.reply(text, style, []):
                first = first or time.time() - start
                chunks.append(chunk.display)
            first_times.append(first or 0)
            reply = f"\n      first {first or 0:.1f}s: {' '.join(chunks)}"
        print(f"{'PASS' if ok else 'FAIL'} [{language}>{style}] {got:9} {question} -> {text}{reply}", flush=True)
        os.sync()
    print(f"\n{passed}/{len(CASES)} correct; hearing avg {np.mean(hear_times):.1f}s max {max(hear_times):.1f}s")
    if first_times:
        print(f"model first sentence avg {np.mean(first_times):.1f}s")


if __name__ == "__main__":
    main()
