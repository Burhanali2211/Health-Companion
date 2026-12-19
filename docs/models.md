# The models

None of these are trained here. They are public models, run as they are.

| Model | Job | Size on disk (about) |
|---|---|---|
| IndicConformer Kashmiri, int8 ONNX | Kashmiri speech to text | 130 MB |
| Vosk small Hindi 0.22 | Hindi speech to text | 80 MB |
| Vosk small Indian English 0.4 | English speech to text | 55 MB |
| Gemma 2 2B (Ollama `gemma2:2b`) | Answers questions with no ready reply | 1.6 GB |
| Piper priyamvada, ljspeech (medium) | Hindi and English speech | 60 MB each |
| Bolbosh, speaker 423 | Kashmiri speech, **on the laptop only** | 300 MB |

## Kashmiri voice

Running a Kashmiri voice model live on a 4 GB Pi next to the rest was not practical, so every Kashmiri
reply is turned into a sound clip ahead of time on a laptop. Several takes of each line were made, each
was played back to the Kashmiri recogniser, and the closest take was kept. That check catches skipped
words; it does not replace a Kashmiri speaker's ear.

`tools/kashmiri_voice.py` records a real person reading the lines, to replace the computer voice.

## "Fine tuning"

The model weights are unchanged. What has been tuned is around them: the written replies, the
instructions and examples given to Gemma (`brain/llm.py`), the spelling and phrasing rules for
Kashmiri (`brain/kashmiri.py`), and corrections learned from recordings (`data/koshur_voice.json`).
