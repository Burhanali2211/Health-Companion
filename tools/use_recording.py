"""Turn a recording into the start screen's background music.

python tools/use_recording.py SONG.mp3 [seconds]   writes assistant/data/music_intro.wav: the opening of the
recording, mono, at a soft even level, faded at both ends so it loops gently. Needs PyQt6 to read the file.
"""

import sys
import wave
from pathlib import Path

import numpy as np
from PyQt6.QtCore import QCoreApplication, QTimer, QUrl
from PyQt6.QtMultimedia import QAudioDecoder, QAudioFormat

RATE = 22050
TUNE = Path(__file__).resolve().parents[1] / "assistant" / "data" / "music_intro.wav"
LEVEL = .2  # loudness (rms); the player turns it down further


def read(path: str, seconds: float) -> np.ndarray:
    """The first part of the recording as mono at RATE. The decoder keeps its own format; asked to convert,
    it gives nothing back."""
    app = QCoreApplication.instance() or QCoreApplication([])
    decoder, parts, got = QAudioDecoder(), [], [0, 0]  # frames read, sample rate
    kinds = {QAudioFormat.SampleFormat.Float: (np.float32, 1.0), QAudioFormat.SampleFormat.Int16: (np.int16, 32768.0),
             QAudioFormat.SampleFormat.Int32: (np.int32, 2147483648.0)}

    def take():
        buffer = decoder.read()
        if not buffer.isValid():
            return
        form = buffer.format()
        kind, scale = kinds[form.sampleFormat()]
        sound = np.frombuffer(buffer.constData().asstring(buffer.byteCount()), kind).astype(np.float32) / scale
        parts.append(sound.reshape(-1, form.channelCount()).mean(axis=1))
        got[0] += len(parts[-1])
        got[1] = form.sampleRate()
        if got[0] >= (seconds + 10) * got[1]:
            app.quit()

    decoder.bufferReady.connect(take)
    decoder.finished.connect(app.quit)
    decoder.error.connect(lambda _: (print("could not read:", decoder.errorString()), app.quit()))
    decoder.setSource(QUrl.fromLocalFile(str(Path(path).resolve())))
    decoder.start()
    QTimer.singleShot(50_000, app.quit)
    app.exec()
    decoder.stop()
    if not parts:
        raise SystemExit("nothing was read")
    sound = np.concatenate(parts)
    return np.interp(np.arange(0, len(sound), got[1] / RATE), np.arange(len(sound)), sound).astype(np.float32)


def loop(sound: np.ndarray, seconds: float) -> np.ndarray:
    heard = np.flatnonzero(np.abs(sound) > .02)  # skip the silence before the music
    sound = sound[heard[0]:][:int(seconds * RATE)] if len(heard) else sound[:int(seconds * RATE)]
    sound = sound * (LEVEL / max(1e-6, float(np.sqrt(np.mean(sound ** 2)))))
    sound = np.tanh(sound)  # rounds off any peak the louder level pushed too far
    fade = min(len(sound) // 4, int(2.5 * RATE))
    sound[:fade // 3] *= np.linspace(0, 1, fade // 3)
    sound[-fade:] *= np.linspace(1, 0, fade)
    return sound


if __name__ == "__main__":
    length = float(sys.argv[2]) if len(sys.argv) > 2 else 120
    made = loop(read(sys.argv[1], length), length)
    with wave.open(str(TUNE), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((made * 32767).astype(np.int16).tobytes())
    print(f"{len(made) / RATE:.1f}s, {TUNE.stat().st_size // 1024} KB, rms {np.sqrt(np.mean(made ** 2)):.3f}")
