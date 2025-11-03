import os
import shutil
import subprocess


def _resolve_piper_bin() -> str:
    # On Windows, piper.exe is common
    return os.environ.get("PIPER_BIN", "piper")


def synthesize_with_piper(
    text: str,
    model_path: str,
    output_wav: str,
    length_scale: float = 1.0,
    noise_scale: float = 0.667,
    noise_w: float = 0.8,
    config_path: str | None = None,
) -> None:
    if not model_path:
        raise ValueError("Piper model path not provided. Use --piper-model or set PIPER_MODEL env var.")

    piper = _resolve_piper_bin()
    if not shutil.which(piper):
        raise FileNotFoundError(
            f"Piper binary '{piper}' not found in PATH. Set PIPER_BIN to full path or install Piper."
        )

    # Ensure model config exists (Piper requires <model>.onnx.json)
    derived_config = model_path + ".json"
    cfg = config_path or (derived_config if os.path.exists(derived_config) else None)
    if cfg is None:
        raise FileNotFoundError(
            f"Missing Piper config JSON next to model: '{derived_config}'. "
            "Download the matching voice package that includes both .onnx and .onnx.json."
        )

    cmd = [
        piper,
        "--model", model_path,
        "--config", cfg,
        "--output_file", output_wav,
        "--length_scale", str(length_scale),
        "--noise_scale", str(noise_scale),
        "--noise_w", str(noise_w),
    ]

    # Piper reads text from stdin
    subprocess.run(cmd, input=text.encode("utf-8"), check=True)


