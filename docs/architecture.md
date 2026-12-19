# How it is built

## One question, start to finish

1. **Input.** A tap on the microphone records until you tap again or stop speaking
   (`voice/recorder.py`). Typed questions skip to step 3.
2. **Listening.** In Kashmiri mode the Kashmiri recogniser is used (`voice/kspeech.py`). Otherwise a
   Hindi and an Indian-English recogniser both listen and the surer one wins (`voice/stt.py`).
3. **Ready answers first** (`brain/answers.py`). Emergencies are matched before anything else. Then
   everyday problems. These are instant and written by hand in `data/answers.json` and `data/kashmir.json`.
4. **Kashmiri** (`brain/kashmiri.py`) is understood by turning it into the same meanings the ready
   answers use. It never goes to the AI model: if nothing matches, it says it did not understand and
   names the emergency number.
5. **AI model** (`brain/llm.py`), for Hinglish and English only. It is asked for three short sentences,
   with no medicine doses, and sentences are spoken as they arrive.
6. **Speaking** (`voice/tts.py`). Kashmiri plays a clip from `data/voice_ks/`; Hindi and English use Piper.

## Memory

The model sees up to the last 12 messages (six questions and answers), capped at 3,500 letters, inside
a 3,072-token window. Older turns are dropped two exchanges at a time so the model does not have to
re-read everything on each question. A new chat starts empty. Saved chats can be reopened; they are not
used for training.

## Personal advice

`brain/profile.py` keeps name, age and health problems. `brain/care.py` adds at most one caution under a
ready answer, once per chat, and tells the AI model the age and problems (never the name).
`brain/exercise.py` leaves out moves that do not suit the person.

## What is stored, and where

| Data | Place on the device |
|---|---|
| Profile and settings | `~/.chillai-kalan/profile.json` |
| Saved chats | `~/.chillai-kalan/chats/` |
| Models | `~/assistant-models/` and Ollama's own store |

Nothing is sent anywhere. The only network address the app calls is `127.0.0.1`, where Ollama listens.

## The screen

`app.py` is the main window. `ui/` holds the exercise coach, the drawn figure, the start screen and
tour, the settings page and the winter scene. Everything is drawn in code, so there are few image files.

## Tests

```
python -m unittest discover -s assistant -t .
python -m tools.evalset
```

Set `QT_QPA_PLATFORM=offscreen` to run without a screen. Some tests are skipped when a model is missing.
