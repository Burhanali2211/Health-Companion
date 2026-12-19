"""Offline speech output with Piper voices."""

import threading
import wave
from pathlib import Path

import numpy as np

_VOICES = {"hi": "hi_IN-priyamvada-medium", "en": "en_US-ljspeech-medium"}
_DIR = Path.home() / "assistant-models" / "piper"
# Kashmiri has no Piper voice: each Kashmiri reply is a ready sound file, named after its answer.
CLIPS = Path(__file__).parents[1] / "data" / "voice_ks"


def has_clip(answer_id: str) -> bool:
    return bool(answer_id) and (CLIPS / f"{answer_id}.wav").exists()


class Speaker:
    def __init__(self):
        self._loaded = {}
        self._lock = threading.Lock()
        self._awake = None

    def keep_awake(self):
        """A Bluetooth speaker sleeps in silence and swallows the first words while it wakes.
        A hiss far too faint to hear, played for as long as the app is open, stops that."""
        with self._lock:
            if self._awake is not None and self._awake.active:
                return
            import sounddevice as sd

            hiss = (np.random.default_rng(0).standard_normal((16000, 1)) * 2e-4).astype(np.float32)

            def fill(out, frames, when, status):
                out[:] = hiss[:frames] if frames <= len(hiss) else 0

            self._awake = sd.OutputStream(samplerate=16000, channels=1, dtype="float32",
                                          blocksize=1600, callback=fill)
            self._awake.start()

    def load(self, style: str):
        with self._lock:
            if style not in self._loaded:
                from piper import PiperVoice

                self._loaded[style] = PiperVoice.load(str(_DIR / f"{_VOICES[style]}.onnx"))
            return self._loaded[style]

    def synthesize(self, text: str, style: str):
        """Yield (float32 samples, sample rate) for the text. In style "ks" the text is an answer id."""
        if style == "ks":
            with wave.open(str(CLIPS / f"{text}.wav")) as clip:  # 16-bit mono
                pcm = np.frombuffer(clip.readframes(clip.getnframes()), np.int16)
                yield pcm.astype(np.float32) / 32768, clip.getframerate()
            return
        for chunk in self.load(style).synthesize(text):
            yield chunk.audio_float_array.astype(np.float32), chunk.sample_rate

    def say(self, text: str, style: str, cancelled=lambda: False, on_progress=lambda fraction: None):
        import sounddevice as sd

        chunks = list(self.synthesize(text, style))
        if not chunks or cancelled():
            return
        samples = np.concatenate([c[0] for c in chunks])
        rate = chunks[0][1]
        try:
            self.keep_awake()  # starts it again if the speaker was reconnected
        except Exception:
            pass  # speaking matters more
        with sd.OutputStream(samplerate=rate, channels=1, dtype="float32") as out:
            # Short writes so Stop takes effect quickly and the words keep pace.
            for start in range(0, len(samples), rate // 10):
                if cancelled():
                    return
                on_progress(start / len(samples))
                out.write(samples[start:start + rate // 10])
