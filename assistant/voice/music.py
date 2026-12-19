"""Soft background music for the start screen, on its own audio stream so the voice plays over it."""

import logging
import os
import threading
import time
import wave
from pathlib import Path

import numpy as np

log = logging.getLogger("assistant")
TUNE = Path(__file__).resolve().parents[1] / "data" / "music_intro.wav"
RATE = 22050
LOUD, UNDER_VOICE = .08, .025  # a background only: the voice is what should be heard


def tone(go: bool = False, rate: int = RATE) -> np.ndarray:
    """A soft bell-like beep for counting down; higher and longer for "go"."""
    t = np.arange(int(rate * (.45 if go else .16))) / rate
    pitch = 1320.0 if go else 880.0
    wave_ = np.sin(2 * np.pi * pitch * t) + .25 * np.sin(4 * np.pi * pitch * t)
    fade = np.minimum(1, t / .005) * np.exp(-t * (6 if go else 16))
    return (.3 * wave_ * fade).astype(np.float32)


def beep(go: bool = False):
    """Play one tone on its own stream, over the voice and the music, without holding up the timer."""
    if os.environ.get("CHILLAI_SILENT"):
        return

    def play():
        try:
            import sounddevice as sd

            with sd.OutputStream(samplerate=RATE, channels=1, dtype="float32") as out:
                out.write(tone(go))
        except Exception:
            log.warning("beep", exc_info=True)

    threading.Thread(target=play, daemon=True).start()


class Music:
    def __init__(self, path: Path = TUNE):
        self.path = path
        self._stream = None
        self._quiet_until = 0.0

    @property
    def playing(self) -> bool:
        return self._stream is not None

    def duck(self, seconds: float):
        self._quiet_until = time.monotonic() + seconds

    def start(self):
        if self.playing or os.environ.get("CHILLAI_SILENT"):
            return
        try:
            import sounddevice as sd

            with wave.open(str(self.path)) as clip:  # 16-bit mono
                samples = np.frombuffer(clip.readframes(clip.getnframes()), np.int16).astype(np.float32) / 32768
                rate = clip.getframerate()
            at, gain = 0, 0.0

            def fill(out, frames, *_):
                nonlocal at, gain
                aim = UNDER_VOICE if time.monotonic() < self._quiet_until else LOUD
                end = gain + max(-.02, min(.01, aim - gain))  # slides, so it never clicks
                out[:, 0] = np.take(samples, np.arange(at, at + frames), mode="wrap") * np.linspace(gain, end, frames)
                at, gain = (at + frames) % len(samples), end

            self._stream = sd.OutputStream(samplerate=rate, channels=1, dtype="float32", blocksize=2048,
                                           callback=fill)
            self._stream.start()
        except Exception:  # no speaker, or no sound library: the screen works without it
            log.warning("no background music", exc_info=True)
            self._stream = None

    def stop(self):
        stream, self._stream = self._stream, None
        if stream:
            try:
                stream.close()
            except Exception:
                log.warning("closing music", exc_info=True)
