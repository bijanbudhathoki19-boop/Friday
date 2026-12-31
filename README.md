# FRIDAY

FRIDAY is a local voice assistant for Windows with a browser interface. It can
talk to you, listen through your microphone, search the web, open allowed
Windows apps and websites, control media playback, remember facts, set
reminders, read and write notes, check laptop status, and inspect the screen
with a local vision model.

The browser interface is an original cinematic red/gold holographic command
center inspired by the Iron Man film aesthetic. It has quick actions,
hands-free voice mode, conversation controls, and selectable Iron, Arc Blue,
Green, and Purple color matrices.
It also includes saved conversation history, conversation switching and export,
profile settings, selectable Kokoro voices, a health diagnostic endpoint,
server-side conversation context, atomic data saves, and schema migration.

## Requirements

- Windows 10 or 11
- Python 3.10 or newer
- [Ollama](https://ollama.com/) running locally
- Microphone access in your browser
- Internet access for initial model downloads and web search

The app uses Ollama models for chat and screen vision. Pull the default models:

```powershell
ollama pull qwen3:8b
ollama pull qwen3-vl:4b
```

On the first run, `faster-whisper` downloads the `small` speech model and
Kokoro downloads its voice model. This can take several minutes.

## Project structure

```text
friday.py       Tiny launcher
core.py         Configuration and local JSON storage
tools.py        Assistant skills and Windows actions
assistant.py    Ollama chat, Whisper, Kokoro, and conversation memory
web.py          FastAPI routes and health/profile/session APIs
static/         HTML, CSS, and JavaScript interface
```

The project is split so the UI, storage, tools, assistant engine, and web
server can be read or changed independently.

## Installation

```powershell
cd "C:\path\to\FRIDAY"
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, use:

```powershell
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Then run the app with the virtual environment Python:

```powershell
.venv\Scripts\python.exe friday.py
```

## Run

Start Ollama before starting FRIDAY. Then run `python friday.py`. The terminal
prints the local URL and PIN:

```text
Open http://localhost:8000   PIN: 12345678
```

Open `http://localhost:8000` on the same computer or another device on your
local network. The app binds to `127.0.0.1` by default, so another device
cannot connect unless you set `FRIDAY_HOST`:

```powershell
$env:FRIDAY_HOST = "0.0.0.0"
$env:FRIDAY_PORT = "8000"
python friday.py
```

Only use `0.0.0.0` on a trusted local network. The PIN still protects the app.

The PIN is generated on every start unless `FRIDAY_PIN` is set. Set a fixed PIN
in PowerShell:

```powershell
$env:FRIDAY_PIN = "12345678"
python friday.py
```

You can change the default Ollama models with environment variables:

```powershell
$env:FRIDAY_MODEL = "qwen3:8b"
$env:FRIDAY_VISION = "qwen3-vl:4b"
python friday.py
```

The profile name, preferred call name, and voice can be changed from the
Settings button in the browser. Available voices are Warm female, British
female, Male, and British male.

The health endpoint is available at:

```text
http://localhost:8000/health
```

It reports Ollama connectivity, model names, Whisper/Kokoro readiness,
uptime, platform, and the local data path.

## Data and privacy

FRIDAY stores notes, memories, reminders, profile settings, conversation
history, and `.data.json` under:

```text
%USERPROFILE%\friday_files
```

The app sends chat prompts and screen images to the configured local Ollama
models. Web search queries are sent to the configured search provider. Browser
microphone audio is processed locally by `faster-whisper`.

## Notes

- The app is Windows-focused. App launching and media controls use Windows APIs.
- `open_app` only allows a predefined list of apps.
- The first run requires enough disk space for Whisper and Kokoro model files.
- The default chat model `qwen3:8b` requires a suitable Ollama installation and
  enough RAM/VRAM.
