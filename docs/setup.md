# Setup

## You need

- Raspberry Pi 5 with 4 GB or more, 64-bit Raspberry Pi OS with desktop
- Official 27 W power supply and a cooler
- 1024 x 600 touch screen, USB microphone, speaker

Internet is needed once, to download. After that it runs offline.

## On the Pi

```bash
git clone https://github.com/Burhanali2211/Health-Companion.git ~/Documents/Health-Companion
cd ~/Documents/Health-Companion
sudo apt install libportaudio2 unzip
python3 -m venv backend/venv
backend/venv/bin/pip install -r requirements.txt
```

The speech models:

```bash
mkdir -p ~/assistant-models/piper ~/assistant-models/kashmiri-asr
cd ~/assistant-models
for m in vosk-model-small-hi-0.22 vosk-model-small-en-in-0.4; do
  wget https://alphacephei.com/vosk/models/$m.zip && unzip $m.zip && rm $m.zip
done
cd kashmiri-asr
for f in config.json vocab.txt model.int8.onnx; do
  wget https://huggingface.co/OpenVoiceOS-Model-Exports/ai4bharat-indicconformer-ks-onnx/resolve/main/$f
done
cd ~/Documents/Health-Companion
backend/venv/bin/python -m piper.download_voices --data-dir ~/assistant-models/piper \
  hi_IN-priyamvada-medium en_US-ljspeech-medium
```

The AI model (install Ollama from [ollama.com](https://ollama.com) first):

```bash
ollama pull gemma2:2b
```

Start it:

```bash
backend/venv/bin/python -m assistant --fullscreen
```

To start it at login, put a `.desktop` file in `~/.config/autostart/` that runs the line above from the
project folder.

## Updating from a Windows laptop

Set the Pi's user and address at the top of `tools/update_pi.ps1`, set up SSH key login, then
double-click `update-pi.cmd`. It backs up the version on the Pi, copies the new one, runs the tests,
and puts the old one back if they fail.

## Preview on a Windows laptop

```powershell
pip install PyQt6 QtAwesome numpy sounddevice vosk onnx-asr onnxruntime
python tools/run_laptop.py
```

There is no AI model in the preview, and Hindi and English use the Windows voice.

## Background music

The tune used on the start screen is someone else's recording, so it is not included. The app runs
without it. To add your own, save a 16-bit mono WAV as `assistant/data/music_intro.wav`.
