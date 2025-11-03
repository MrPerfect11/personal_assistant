import os
from functools import lru_cache
from typing import Optional, Tuple


def _faster_whisper_available() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:
        return False


@lru_cache(maxsize=1)
def _load_model():
    if _faster_whisper_available():
        from faster_whisper import WhisperModel  # imported lazily
        model_name = os.environ.get("WHISPER_MODEL", "base")
        compute_type = os.environ.get("WHISPER_COMPUTE", "auto")
        # Default to CPU unless user explicitly requests CUDA
        requested_device = (os.environ.get("WHISPER_DEVICE", "cpu").lower())
        device = "cuda" if requested_device == "cuda" else "cpu"
        if device == "cpu" and compute_type == "auto":
            compute_type = "int8"
        try:
            return ("faster", WhisperModel(model_name, device=device, compute_type=compute_type))
        except Exception:
            # Automatic CPU fallback for missing/cuDNN issues
            return ("faster", WhisperModel(model_name, device="cpu", compute_type="int8"))
    else:
        import torch  # imported lazily
        import whisper  # imported lazily
        model_name = os.environ.get("WHISPER_MODEL", "base")
        device = "cuda" if torch.cuda.is_available() else "cpu"
        return ("openai", whisper.load_model(model_name, device=device))


def transcribe(audio_path: str, language: Optional[str] = None) -> str:
    kind, model = _load_model()
    if kind == "faster":
        try:
            segments, _info = model.transcribe(audio_path, language=language)
        except Exception:
            # Retry once with CPU re-init if a GPU/cuDNN error surfaces at runtime
            from faster_whisper import WhisperModel
            model = WhisperModel(os.environ.get("WHISPER_MODEL", "base"), device="cpu", compute_type="int8")
            # refresh cache with CPU model
            _load_model.cache_clear()
            @lru_cache(maxsize=1)
            def _reload():
                return ("faster", model)
            globals()["_load_model"] = _reload  # replace for subsequent calls
            segments, _info = model.transcribe(audio_path, language=language)
        text_parts = [seg.text for seg in segments]
        return (" ".join(text_parts)).strip()
    else:
        result = model.transcribe(audio_path, language=language)
        return result.get("text", "").strip()


