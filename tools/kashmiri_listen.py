"""Record a Kashmiri speaker on Windows, score what the app understands, and teach it their voice.

    python tools/kashmiri_listen.py            record one round of 20 questions, then score it

Run it again for another round. Each round is scored using only the earlier rounds, so the score is
honest, and is then learned from. Recordings stay in the recordings folder on this computer; only the
text the model heard is saved with the app (assistant/data/koshur_voice.json).

Needs onnx-asr and onnxruntime.
"""

import ctypes
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from assistant.voice import kspeech  # noqa: E402

CLIPS = ROOT / "recordings"

# (what to say, what it means, the answer it should reach)
QUESTIONS = [
    ("me chu kalas dod", "I have a headache", "headache"),
    ("me chu tap", "I have a fever", "fever"),
    ("me chi tsaas", "I have a cough", "cough_cold"),
    ("me chu yad dod", "my stomach hurts", "stomach"),
    ("me cha na nindir yivaan", "I cannot sleep", "sleep"),
    ("me chu kothen dod", "my knees hurt", "joint_pain"),
    ("me chu thari dod", "my back hurts", "back_pain"),
    ("me chu dandas dod", "my tooth hurts", "tooth"),
    ("me chu kal pheraan", "I feel dizzy", "dizziness"),
    ("me chu ne shah yiwaan", "I cannot breathe", "breathing"),
    ("me chu seenas dod", "my chest hurts", "chest"),
    ("chillai kalan kyah gov", "what is Chillai Kalan", "chillai_what"),
    ("chillai kalan kar shuru gatshi", "when does Chillai Kalan start", "chillai_dates"),
    ("kangri kyah chi", "what is a kangri", "kangri"),
    ("harissa kyah chu", "what is harissa", "harissa"),
    ("noon chai kyah chi", "what is noon chai", "noon_chai"),
    ("pheran kyah gov", "what is a pheran", "pheran"),
    ("wazwan kyah chu", "what is wazwan", "wazwan"),
    ("waray chukha", "how are you", "greeting"),
    ("meharbani", "thank you", "thanks"),
]


def mci(command: str) -> None:
    """Windows' own recorder, so nothing extra has to be installed."""
    error = ctypes.windll.winmm.mciSendStringW(command, None, 0, None)
    if error:
        raise OSError(f"Windows could not do '{command}' (error {error}). Check the microphone.")


def record(path: Path) -> None:
    mci("open new type waveaudio alias clip")
    try:
        mci("set clip bitspersample 16 channels 1 samplespersec 16000 bytespersec 32000 alignment 2")
        input("  Press Enter, then speak. ")
        mci("record clip")
        input("  Speaking... press Enter when done. ")
        mci("stop clip")
        mci(f'save clip "{path}"')
    finally:
        mci("close clip")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    model_folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "models" / "kashmiri-asr"
    CLIPS.mkdir(exist_ok=True)
    round_number = 1
    while (CLIPS / f"round{round_number}" / "report.txt").exists():
        round_number += 1
    folder = CLIPS / f"round{round_number}"
    folder.mkdir(exist_ok=True)
    print(f"Round {round_number}. Speak naturally, close to the microphone.")

    clips = [folder / f"{i:02d}-{wanted}.wav" for i, (_, _, wanted) in enumerate(QUESTIONS, 1)]
    for i, ((say, meaning, _), clip) in enumerate(zip(QUESTIONS, clips), 1):
        if not clip.exists():
            print(f"\n{i}/{len(QUESTIONS)}  Say in Kashmiri: {meaning}\n  For example: {say}")
            record(clip)

    examples = kspeech.learned_examples()
    lines, passed, heard_now = [], 0, {}
    for (say, meaning, wanted), clip in zip(QUESTIONS, clips):
        heard = kspeech.load(model_folder).recognize(str(clip))
        got = kspeech.understand(heard, examples) or "not sure"
        passed += got == wanted
        heard_now[wanted] = heard
        lines.append(f"{'PASS' if got == wanted else 'FAIL'} {meaning:28} wanted {wanted:14} got {got:14} heard: {heard}")
    lines.append(f"\n{passed}/{len(QUESTIONS)} reached the right answer in round {round_number}")
    report = "\n".join(lines)
    (folder / "report.txt").write_text(report + "\n", encoding="utf-8")

    for wanted, heard in heard_now.items():
        usable = len(kspeech.skeleton(heard).replace(" ", "")) >= kspeech.ENOUGH
        if usable and heard not in examples.setdefault(wanted, []):
            examples[wanted].append(heard)
    kspeech.LEARNED.write_text(json.dumps(examples, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n" + report + "\n\nLearned from this round. Run again for another round, then run update-pi.cmd.")


if __name__ == "__main__":
    main()
