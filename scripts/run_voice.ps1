param(
  [string]$OllamaModel = "llama3.1",
  [string]$ModelPath = $null, # Set to null to use dynamic path
  [string]$ConfigPath = $null, # Set to null to use dynamic path
  [string]$LogFile = $null, # Set to null to use dynamic path
  [Nullable[int]]$InputDevice = $null,
  [Nullable[double]]$AutostartSeconds = $null,
  [double]$LengthScale = 0.9,
  [double]$NoiseScale = 0.667,
  [double]$NoiseW = 0.8
)

$ErrorActionPreference = "Stop"

# Resolve project root (script is in scripts/ -> go up one level)
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

# --- Resolve Paths Relative to Project Root ---
# Set default values if not provided via parameter
if (-not $ModelPath) {
  $ModelPath = Join-Path $ProjectRoot "voice model\en_US-john-medium.onnx"
}
if (-not $ConfigPath) {
  $ConfigPath = Join-Path $ProjectRoot "voice model\en_US-john-medium.onnx.json"
}
if (-not $LogFile) {
  $LogFile = Join-Path $ProjectRoot "logs\session.jsonl"
}

# Prefer venv Python; fallback to system
$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
if (Test-Path $VenvPython) {
  $PythonExe = $VenvPython
} else {
  $PythonExe = "python"
}

# Piper binary (override here if needed)
if (-not $env:PIPER_BIN -or -not (Test-Path $env:PIPER_BIN)) {
  # Note: This path to piper.exe is hardcoded and may need manual adjustment if not found.
  $Candidate = "C:\Users\$env:USERNAME\AppData\Local\Packages\PythonSoftwareFoundation.Python.3.13_qbz5n2kfra8p0\LocalCache\local-packages\Python313\Scripts\piper.exe"
  if (Test-Path $Candidate) { $env:PIPER_BIN = $Candidate }
}

if (-not (Test-Path $ModelPath)) {
  Write-Error "Piper model not found: $ModelPath"
  exit 1
}
if (-not (Test-Path $ConfigPath)) {
  Write-Error "Piper config not found: $ConfigPath"
  exit 1
}

$ArgsList = @(
  (Join-Path $ProjectRoot "ai_copilot\main.py"),
  "--mode", "voice",
  "--ollama-model", $OllamaModel,
  "--piper-model", $ModelPath,
  "--piper-config", $ConfigPath,
  "--log-file", $LogFile,
  "--tts-length-scale", $LengthScale,
  "--tts-noise-scale", $NoiseScale,
  "--tts-noise-w", $NoiseW
)

if ($InputDevice -ne $null) {
  $ArgsList += @("--input-device", $InputDevice)
}
if ($AutostartSeconds -ne $null) {
  $ArgsList += @("--autostart-seconds", $AutostartSeconds)
}

& $PythonExe @ArgsList