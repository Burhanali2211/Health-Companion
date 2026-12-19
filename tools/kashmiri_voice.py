"""Record the Kashmiri replies in a real person's voice, in place of the computer voice.

    python tools/kashmiri_voice.py          record what is missing
    python tools/kashmiri_voice.py --again  record everything again

Say each line the way it should really be said; your words matter more than the ones on screen.
Clips go to assistant/voice_ks and reach the Pi with update-pi.cmd. Press q to stop at any point.
"""

import json
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.voice import kspeech, tts  # noqa: E402
from tools.kashmiri_listen import mci  # noqa: E402

# the ones most likely to be heard in a demo come first
FIRST = [*kspeech.TOPICS, "pheran_day", "saffron", "wular", "haakh_batta", "koshur_language", "abilities",
         "offline", "not_doctor", "winter", "koshur_unknown"]


def machine_made() -> set[str]:
    """Clips made by the computer voice: still to be recorded by a person."""
    try:
        return set(json.loads((tts.CLIPS / "machine.json").read_text(encoding="utf-8")))
    except (OSError, ValueError):
        return set()


def lines() -> list[tuple[str, str, str]]:
    """(answer id, the app's Kashmiri line, what it means)."""
    replies = json.loads((ROOT / "assistant/data/koshur.json").read_text(encoding="utf-8"))["replies"]
    meanings = {}
    sheet = ROOT / "docs/kashmiri-review.md"
    if sheet.exists():
        for row in sheet.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in row.split("|")]
            if len(cells) > 3:
                meanings[cells[1]] = cells[2]
    ids = [i for i in dict.fromkeys([*FIRST, *replies]) if i in replies and i != "_other"]
    return [(i, replies[i], meanings.get(i, "")) for i in ids]


def trim(samples: np.ndarray, rate: int) -> np.ndarray:
    """Cut the silence and the key clicks' dead air at both ends, and even out the loudness."""
    step = rate // 50
    loud = [i for i in range(0, len(samples), step) if np.abs(samples[i:i + step]).max() > 0.03]
    if not loud:
        return samples[:0]
    cut = samples[max(0, loud[0] - 5 * step):loud[-1] + 10 * step]
    return cut * (0.9 / np.abs(cut).max())


def save(path: Path, samples: np.ndarray, rate: int) -> None:
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes((samples * 32767).astype(np.int16).tobytes())


def record(path: Path) -> bool:
    raw = path.with_suffix(".raw.wav")
    mci("open new type waveaudio alias clip")
    try:
        mci("set clip bitspersample 16 channels 1 samplespersec 22050 bytespersec 44100 alignment 2")
        mci("record clip")
        input("  Speaking... press Enter when done. ")
        mci("stop clip")
        mci(f'save clip "{raw}"')
    finally:
        mci("close clip")
    with wave.open(str(raw)) as clip:
        rate = clip.getframerate()
        samples = np.frombuffer(clip.readframes(clip.getnframes()), np.int16).astype(np.float32) / 32768
    raw.unlink()
    kept = trim(samples, rate)
    if len(kept) < rate // 2:
        return False
    save(path, kept, rate)
    return True


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    again = "--again" in sys.argv
    tts.CLIPS.mkdir(exist_ok=True)
    machine = machine_made()
    wanted = [row for row in lines() if again or not tts.has_clip(row[0]) or row[0] in machine]
    for n, (answer_id, line, meaning) in enumerate(wanted, 1):
        print(f"\n{n}/{len(wanted)}  [{answer_id}]  {meaning}\n  Say in Kashmiri:  {line}")
        while True:
            choice = input("  Enter to record, s to skip, q to stop: ").strip().lower()
            if choice in ("q", "s"):
                break
            if record(tts.CLIPS / f"{answer_id}.wav"):
                machine.discard(answer_id)  # a person's voice now
                (tts.CLIPS / "machine.json").write_text(json.dumps(sorted(machine)), encoding="utf-8")
                break
            print("  I heard nothing. Try again, closer to the microphone.")
        if choice == "q":
            break
    print(f"\n{len(list(tts.CLIPS.glob('*.wav')))} replies have a voice. Now run update-pi.cmd.")


if __name__ == "__main__":
    main()
