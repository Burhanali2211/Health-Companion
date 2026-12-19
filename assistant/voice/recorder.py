"""Record one utterance and stop by itself when the speaker pauses."""

import os
import sys
from pathlib import Path

import numpy as np

RATE = 16000
BLOCK = 1600  # 0.1 s
_PAUSE_BLOCKS = 20      # 2 s of quiet ends the utterance
_WAIT_BLOCKS = 70       # give up if nobody speaks for 7 s
_MAX_BLOCKS = 250       # 25 s
_MIN_LEVEL = 0.008


def endpoint(blocks, stop=lambda: False, on_level=lambda level: None):
    """Consume float32 blocks; return the utterance, or None if nobody spoke.

    When the user says they are done, what was recorded is kept even if it was quiet:
    the recogniser is a better judge than a loudness threshold."""
    kept, levels, voiced, quiet = [], [], 0, 0
    for block in blocks:
        # a microphone that is still waking up sends pure silence: it is not the room, and it would
        # set the noise floor to nothing, so that every real sound afterwards counted as speech
        if not kept and not np.any(block):
            if stop():
                return None
            continue
        level = float(np.sqrt(np.mean(block ** 2)))
        on_level(level)
        kept.append(block)
        levels.append(level)
        noise = min(min(levels), 0.02)  # someone may be talking from the first block
        if level > max(_MIN_LEVEL, noise * 2):
            voiced, quiet = voiced + 1, 0
        else:
            quiet += 1
        if stop():
            return np.concatenate(kept) if len(kept) >= 5 else None
        if voiced >= 2 and quiet >= _PAUSE_BLOCKS:
            break
        if (voiced < 2 and len(kept) >= _WAIT_BLOCKS) or len(kept) >= _MAX_BLOCKS:
            break
    return np.concatenate(kept) if voiced >= 2 else None


def _blocks(mic):
    while True:
        yield mic.read(BLOCK)[0][:, 0].copy()


def record(stop=lambda: False, on_level=lambda level: None):
    import sounddevice as sd

    with sd.InputStream(samplerate=RATE, channels=1, dtype="float32", blocksize=BLOCK) as mic:
        return endpoint(_blocks(mic), stop, on_level)


def connected(cards: str = "/proc/asound") -> bool:
    """Is a microphone plugged in? Cheap enough to ask every couple of seconds.

    The sound server offers a "default" input even with nothing plugged in, so ask the system."""
    forced = os.environ.get("CHILLAI_MIC")  # for tests, and for a microphone this cannot see
    if forced:
        return forced == "1"
    if sys.platform == "win32":
        import ctypes

        return ctypes.windll.winmm.waveInGetNumDevs() > 0
    if Path(cards).is_dir():
        return any(Path(cards).glob("card*/pcm*c"))  # a "c" at the end means it can capture
    return True
