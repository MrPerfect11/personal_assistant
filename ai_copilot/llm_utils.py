import os
from typing import Optional

import requests


def generate_with_ollama(
    model: str,
    prompt: str,
    system: Optional[str] = None,
    temperature: float = 0.6,
    host: str = None,
) -> str:
    """Generate a response using Ollama's /api/generate endpoint.

    Requires Ollama running locally. Set OLLAMA_HOST to override host.
    """
    base = host or os.environ.get("OLLAMA_HOST", "http://localhost:11434")
    url = f"{base.rstrip('/')}/api/generate"

    payload = {
        "model": model,
        "prompt": prompt,
        "options": {"temperature": temperature},
        "stream": False,
    }
    if system:
        payload["system"] = system

    resp = requests.post(url, json=payload, timeout=600)
    resp.raise_for_status()
    data = resp.json()
    return data.get("response", "").strip()


