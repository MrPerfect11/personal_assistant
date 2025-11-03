import threading
import wave
from typing import Optional

import numpy as np
import sounddevice as sd


def _open_wave_writer(path: str, sample_rate: int, channels: int):
    wf = wave.open(path, "wb")
    wf.setnchannels(channels)
    wf.setsampwidth(2)  # 16-bit
    wf.setframerate(sample_rate)
    return wf


def record_until_enter(
    output_wav: str,
    sample_rate: int = 16000,
    channels: int = 1,
) -> None:
    stop_event = threading.Event()

    def wait_for_enter():
        try:
            input()
        finally:
            stop_event.set()

    enter_thread = threading.Thread(target=wait_for_enter, daemon=True)
    enter_thread.start()

    with _open_wave_writer(output_wav, sample_rate, channels) as wf:
        def callback(indata, frames, time, status):  # noqa: ARG001 - callback signature
            if status:
                # sd.CallbackFlags can have warnings; we don't raise here
                pass
            # Convert float32 [-1,1) to int16
            data_i16 = np.clip(indata, -1.0, 1.0)
            data_i16 = (data_i16 * 32767.0).astype(np.int16)
            wf.writeframes(data_i16.tobytes())

        with sd.InputStream(
            samplerate=sample_rate,
            channels=channels,
            dtype="float32",
            callback=callback,
        ):
            stop_event.wait()


def play_audio(path: str) -> None:
    with wave.open(path, "rb") as wf:
        channels = wf.getnchannels()
        sample_rate = wf.getframerate()
        frames = wf.readframes(wf.getnframes())
        # int16 PCM
        audio = np.frombuffer(frames, dtype=np.int16)
        if channels > 1:
            audio = audio.reshape(-1, channels)
        # Convert to float32 for sounddevice
        audio_f32 = (audio.astype(np.float32)) / 32768.0
        sd.play(audio_f32, samplerate=sample_rate)
        sd.wait()


def record_seconds(
    output_wav: str,
    seconds: float,
    sample_rate: int = 16000,
    channels: int = 1,
    device: Optional[int] = None,
) -> None:
    frames_total = int(seconds * sample_rate)
    frames_written = 0

    with _open_wave_writer(output_wav, sample_rate, channels) as wf:
        def callback(indata, frames, time, status):  # noqa: ARG001 - callback signature
            nonlocal frames_written
            if status:
                pass
            data_i16 = np.clip(indata, -1.0, 1.0)
            data_i16 = (data_i16 * 32767.0).astype(np.int16)
            wf.writeframes(data_i16.tobytes())
            frames_written += frames

        with sd.InputStream(
            samplerate=sample_rate,
            channels=channels,
            dtype="float32",
            callback=callback,
            device=device,
        ):
            # Sleep until desired duration captured
            sd.sleep(int(seconds * 1000))


