# Chillai Kalan Health & Wellness Companion

A talking health companion for Kashmir's winter that runs entirely on a Raspberry Pi 5.
Ask by voice or touch in Kashmiri, Hinglish or English, and it answers on screen and out loud.
No internet, no account, nothing leaves the device.

It is a guide, not a doctor. In an emergency call **108**.

![Home screen in Kashmiri](docs/screenshots/home.png)

## Why it exists

Chillai Kalan is the forty coldest days of the Kashmiri winter. Roads close, networks drop, and a
simple health question can be hard to get answered. So everything this app needs sits on the Pi,
and it speaks the language people speak at home.

## What it does

- **Understands Kashmiri.** It opens in Kashmiri, listens in Kashmiri and replies with generated
  Kashmiri clips. Hinglish and English work too.
- **Answers common problems at once** from a written set of replies, with warnings for emergencies
  that point to 108.
- **Uses a small AI model on the Pi** for other questions in Hinglish or English. It keeps about the
  last six exchanges in mind.
- **Knows who is asking.** A profile holds age and health problems for up to six people and adjusts
  advice and exercises.
- **Guides exercises** for 10, 15 or 20 minutes, with an animated figure, countdown and spoken steps.
- **Fits a small touch screen** (1024 x 600).

| Guided exercise | Profile and settings |
|---|---|
| ![Exercise coach](docs/screenshots/exercise.png) | ![Profile screen](docs/screenshots/profile.png) |

## How it works

```
 voice ──► speech recognition ──► ready answer? ──yes──► text + voice
 touch ──►                              │
                                        no (Hinglish / English only)
                                        ▼
                               Gemma 2 2B on the Pi ──► text + voice
```

| Job | What is used |
|---|---|
| Screen | Python, PyQt6, QtAwesome |
| Kashmiri listening | AI4Bharat IndicConformer (ONNX, int8) through onnx-asr |
| Hindi and English listening | Vosk small models |
| Kashmiri speaking | Clips generated ahead of time with Bolbosh (Matcha-TTS) |
| Hindi and English speaking | Piper |
| Other questions | Gemma 2 2B through Ollama |

More detail: [how it is built](docs/architecture.md) and [the models](docs/models.md).

## Running it

[docs/setup.md](docs/setup.md) covers a Raspberry Pi from scratch, updating it from a laptop, and a
preview on Windows. The speech and AI models are large and are **not** in this repository.

## What to know before relying on it

- The medical replies and the rules for leaving out exercises have **not** been checked by a doctor.
- The Kashmiri text and audio have **not** been reviewed by a native speaker.
  [docs/kashmiri-review.md](docs/kashmiri-review.md) is there for that; corrections are welcome.
- On a 4 GB Pi memory is tight, and AI answers take a few seconds to start (about 4 to 12 in our test).
- Use the official 27 W power supply and a cooler. Without them the Pi slows down or restarts.

## Folders

| Folder | What is in it |
|---|---|
| `assistant/brain/` | Answers, Kashmiri understanding, the AI model, exercises, profiles |
| `assistant/voice/` | Listening and speaking |
| `assistant/ui/` | The touch screen |
| `assistant/data/` | Replies, Kashmiri sound clips, font, icon |
| `assistant/tests/` | Automated tests |
| `tools/` | Pi update, laptop preview, Kashmiri recording, checks |
| `docs/` | Setup, design notes, demo script |

## Permission to use

This is **not** open source. The code is here to be read. To use, copy, change or share any of it you
need written permission first: [open an issue](https://github.com/Burhanali2211/Health-Companion/issues)
and ask. See [LICENSE](LICENSE). Parts made by others keep their own licences, listed in
[THIRD_PARTY.md](THIRD_PARTY.md).

Made by Burhan Ali.
