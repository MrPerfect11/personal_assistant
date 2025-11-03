@echo off
setlocal ENABLEDELAYEDEXPANSION

REM Defaults (edit as needed)
set OLLAMA_MODEL=llama3.1
set MODEL_PATH=%~dp0..\voice model\en_US-john-medium.onnx
set CONFIG_PATH=%~dp0..\voice model\en_US-john-medium.onnx.json
set LOG_FILE=%~dp0..\logs\session.jsonl
set LENGTH_SCALE=0.9
set NOISE_SCALE=0.667
set NOISE_W=0.8

REM Prefer venv python
set PYTHON_EXE=%~dp0..\.venv\Scripts\python.exe
if not exist "%PYTHON_EXE%" set PYTHON_EXE=python

REM Piper binary optional override
if not defined PIPER_BIN (
  REM Note: This path to piper.exe is hardcoded and may need manual adjustment if not found.
  set CANDIDATE=C:\Users\%USERNAME%\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\Scripts\piper.exe
  if exist "%CANDIDATE%" set PIPER_BIN=%CANDIDATE%
)

if not exist "%MODEL_PATH%" (
  echo Piper model not found: %MODEL_PATH%
  exit /b 1
)
if not exist "%CONFIG_PATH%" (
  echo Piper config not found: %CONFIG_PATH%
  exit /b 1
)

"%PYTHON_EXE%" "%~dp0..\ai_copilot\main.py" --mode voice --ollama-model %OLLAMA_MODEL% --piper-model "%MODEL_PATH%" --piper-config "%CONFIG_PATH%" --log-file "%LOG_FILE%" --tts-length-scale %LENGTH_SCALE% --tts-noise-scale %NOISE_SCALE% --tts-noise-w %NOISE_W% %*

endlocal