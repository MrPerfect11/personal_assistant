# AI Copilot (Local Voice Agent)

Offline, privacy-first AI voice agent that can listen, transcribe, think locally with Ollama, and speak back with Piper.

## Requirements
- Python 3.10+
- Windows (tested), macOS/Linux should also work
- Ollama installed and a model pulled (e.g., `llama3.1`)
- Piper installed and a voice model (e.g., `en_US-amy-low.onnx`)

## Setup
```bash
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

## Run (Text Mode)
```bash
.\.venv\Scripts\python ai_copilot\main.py --mode text --ollama-model llama3.1
```

## Run (Push-to-talk Voice)
```powershell
.\.venv\Scripts\python ai_copilot\main.py --mode voice `
  --ollama-model llama3.1 `
  --piper-model "S:\\Projects\\assistant\\voice model\\en_US-john-medium.onnx" `
  --piper-config "S:\\Projects\\assistant\\voice model\\en_US-john-medium.onnx.json" `
  --log-file S:\\Projects\\assistant\\logs\\session.jsonl
```
- PowerShell uses backtick ` for line continuation. For CMD, replace backticks with carets ^.

### Quick launch scripts
- PowerShell:
```powershell
scripts\run_voice.ps1
# options
scripts\run_voice.ps1 -AutostartSeconds 10
scripts\run_voice.ps1 -InputDevice 3
scripts\run_voice.ps1 -ModelPath "S:\\Projects\\assistant\\voice model\\en_US-john-medium.onnx" -ConfigPath "S:\\Projects\\assistant\\voice model\\en_US-john-medium.onnx.json"
# faster speech (lower length scale = faster)
scripts\run_voice.ps1 -LengthScale 0.85
```
- CMD:
```cmd
scripts\run_voice.cmd
scripts\run_voice.cmd --autostart-seconds 10
```
> The CMD launcher defaults to `--tts-length-scale 0.9`. Adjust by appending, e.g. `--tts-length-scale 0.85`.
- Press Enter to start/stop recording. The agent transcribes, generates, and speaks.
- Piper requires the matching config JSON next to the model. If omitted, pass `--piper-config` explicitly.

Non-interactive (no keyboard, records N seconds immediately):
```powershell
.\.venv\Scripts\python ai_copilot\main.py --mode voice `
  --ollama-model llama3.1 `
  --piper-model "S:\\Projects\\assistant\\voice model\\en_US-john-medium.onnx" `
  --piper-config "S:\\Projects\\assistant\\voice model\\en_US-john-medium.onnx.json" `
  --autostart-seconds 10
```

## Run (Continuous with Wake/Stop)
```bash
.\.venv\Scripts\python ai_copilot\main.py --mode continuous \
  --ollama-model llama3.1 \
  --piper-model "C:\\path\\to\\en_US-amy-low.onnx" \
  --wake-phrase "ai, take over" \
  --stop-phrase "stop" \
  --segment-seconds 3 \
  --log-file S:\\Projects\\assistant\\logs\\session.jsonl
```

## Select Audio Device (for mic/Zoom/Discord/loopback)
- List devices:
```python
import sounddevice as sd; print(sd.query_devices())
```
- Then run with:
```bash
... --input-device <index>
```

## Persona
Edit `ai_copilot/resume.json`. The controller builds a detailed system prompt from:
- name, title, style, summary, skills, tools
- contact, education, experience, projects, languages

## Whisper Engine
- Uses `faster-whisper` by default if installed. Configure with env:
  - `WHISPER_MODEL=base|small|medium|large-v3`
  - `WHISPER_DEVICE=auto|cpu|cuda`
  - `WHISPER_COMPUTE=auto|int8|int8_float16|float16|float32`
- Falls back to `openai-whisper` (if installed) with CUDA if available.

### GPU vs CPU (Windows cuDNN errors)
If you see errors like `Could not locate cudnn_ops64_9.dll` or `Invalid handle. Cannot load symbol cudnnCreateTensorDescriptor`, force CPU mode:
```powershell
$env:WHISPER_DEVICE="cpu"
$env:WHISPER_COMPUTE="int8"
```
Then run voice/text again. This avoids GPU/cuDNN requirements.

## Notes
- Ollama: `ollama serve` (in a separate terminal), `ollama pull llama3.1`
- Piper: set path to your `.onnx` model with `--piper-model` or `PIPER_MODEL`. Ensure the matching `.onnx.json` is present or pass `--piper-config`.
- Logs: pass `--log-file <path>` to write JSONL transcript entries `{ts, role, text}`

## Troubleshooting
- Paths with spaces (e.g., `S:\\Projects\\assistant\\voice model\\...`): always quote the path.
- Piper not found: set `PIPER_BIN` to full path of `piper.exe`.
- Piper missing config: download the full voice package so you have both `.onnx` and `.onnx.json`, or pass `--piper-config`.
- No audio input: use `--list-devices`, then pass `--input-device <index>`.
- Non-interactive shells: use `--autostart-seconds` in voice mode.

