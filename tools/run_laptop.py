"""Try the app on a Windows laptop: the Pi's screen size, typed questions and the exercise coach.

There is no offline model here. The microphone needs sounddevice and vosk. Kashmiri plays from its sound clips; English and Urdu
use the Windows voice.
"""

import logging
import os
import re
import subprocess
import sys
import time
import wave
import winsound
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import QApplication

from assistant import app
from assistant.brain import llm, profile
from assistant.voice import kspeech, stt, tts

_SAY = ("Add-Type -AssemblyName System.Speech; [Console]::InputEncoding=[Text.Encoding]::UTF8; "
        "(New-Object System.Speech.Synthesis.SpeechSynthesizer).Speak([Console]::In.ReadToEnd())")


# The laptop has no Hindi voice and an English one is silent on Hindi letters, so spell them in Roman.
_VOWELS = dict(zip("अआइईउऊएऐओऔऋ", "a aa i ee u oo e ai o au ri".split()))
_SIGNS = dict(zip("ािीुूेैोौृ", "aa i ee u oo e ai o au ri".split()))
_LETTERS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसह",
                    "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h".split()))


def roman(text):
    out, vowel_due = [], False
    for letter in text.replace("\u093c", ""):
        if letter in _LETTERS:
            out += ["a" if vowel_due else "", _LETTERS[letter]]
            vowel_due = True
            continue
        if letter in _SIGNS:
            out.append(_SIGNS[letter])
        elif letter == "\u094d":
            pass
        else:
            if vowel_due and letter in "\u0902\u0901":
                out.append("a")
            out.append(_VOWELS.get(letter, {"\u0902": "n", "\u0901": "n", "\u0964": "."}.get(letter, letter)))
        vowel_due = False
    return re.sub(r"\bn\b", "na", "".join(out))  # the one-letter word for "not"


def say(self, text, style, cancelled=lambda: False, on_progress=lambda fraction: None):
    if cancelled():
        return
    if style == "ks":
        path = str(tts.CLIPS / f"{text}.wav")
        with wave.open(path) as clip:
            seconds = clip.getnframes() / clip.getframerate()
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        stop = lambda: winsound.PlaySound(None, 0)
        running = lambda elapsed: elapsed < seconds
    else:
        voice = subprocess.Popen(["powershell", "-NoProfile", "-Command", _SAY], stdin=subprocess.PIPE,
                                 creationflags=subprocess.CREATE_NO_WINDOW,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)  # started without a console,
                                 # there is no handle to hand on (WinError 50)
        voice.stdin.write(roman(text).encode("utf-8"))
        voice.stdin.close()
        seconds = max(2.0, len(text) / 14)  # only to pace the words on screen
        stop = voice.kill
        running = lambda elapsed: voice.poll() is None
    start = time.monotonic()
    while running(time.monotonic() - start):
        if cancelled():
            stop()
            return
        on_progress(min(1.0, (time.monotonic() - start) / seconds))
        time.sleep(0.05)


def ready(self):
    """Load only the listening models; there is no Hindi voice or offline model to load here."""
    for name, load in (("speech recognition", stt.load),
                       ("Kashmiri listening", lambda: kspeech.available() and kspeech.load())):
        try:
            load()
        except Exception:
            logging.exception("could not load %s", name)
    self.ready = True
    self.signals.state.emit(self.turn, "idle")


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    tts.Speaker.say = say
    app.Window._warm_up = ready
    llm.stream = lambda text, style, *a, **k: iter([
        "This one needs the AI model on the Raspberry Pi. Try asking about fever, stomach pain, headache, cold or sleep."
        if style == "en" else
        "Yeh sawal Raspberry Pi ke AI model ke liye hai. Bukhar, pet dard, sar dard, zukam ya neend ke baare mein poochein."])
    stt._DIR = Path(os.environ.get("CHILLAI_MODELS", stt._DIR))  # where the Hindi and English models are
    qt = QApplication(sys.argv)
    qt.setStyleSheet(app.STYLE)
    qt.setWindowIcon(QIcon(str(Path(app.__file__).parent / "data" / "icon.svg")))
    window = app.Window()
    window.setWindowTitle("Chillai Kalan (laptop preview)")
    window.setFixedSize(1024, 600)
    window.show()
    if profile.load()["guide"]:
        window.intro.open()
    code = qt.exec()
    window.cancel.set()
    sys.exit(code)


if __name__ == "__main__":
    main()
