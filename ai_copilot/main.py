import argparse
import json
import os
import sys
import tempfile
from datetime import datetime

# Ensure local imports work without package installation
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.append(CURRENT_DIR)

import audio_utils
import llm_utils
import stt_utils
import tts_utils


def load_resume(resume_path: str) -> dict:
    with open(resume_path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_system_prompt(resume: dict) -> str:
    name = resume.get("name", "")
    title = resume.get("title", "")
    summary = resume.get("summary", "")
    skills = ", ".join(resume.get("skills", []))
    tools = ", ".join(resume.get("tools", []))
    style = resume.get("style", "concise, clear, helpful")

    # Optional sections
    contact = resume.get("contact", {})
    contact_parts = []
    for key in ["email", "mobile", "linkedin", "github", "address"]:
        val = contact.get(key)
        if val:
            contact_parts.append(f"{key}: {val}")
    contact_str = "; ".join(contact_parts)

    education_lines = []
    for edu in resume.get("education", []):
        school = edu.get("school", "")
        degree = edu.get("degree", "")
        dates = edu.get("dates", "")
        focus = ", ".join(edu.get("focus", []))
        education_lines.append(f"- {degree} @ {school} ({dates}). Focus: {focus}")
    education_str = "\n".join(education_lines)

    experience_lines = []
    for exp in resume.get("experience", []):
        role = exp.get("role", "")
        company = exp.get("company", "")
        dates = exp.get("dates", "")
        highlights = exp.get("highlights", [])
        experience_lines.append(f"- {role}, {company} ({dates})")
        for h in highlights:
            experience_lines.append(f"  • {h}")
    experience_str = "\n".join(experience_lines)

    project_lines = []
    for proj in resume.get("projects", []):
        name_p = proj.get("name", "")
        year = proj.get("year", "")
        stack = ", ".join(proj.get("stack", []))
        psum = proj.get("summary", "")
        project_lines.append(f"- {name_p} ({year}) [{stack}]: {psum}")
    projects_str = "\n".join(project_lines)

    languages = resume.get("languages", {})
    lang_parts = [f"{lang}: {level}" for lang, level in languages.items()]
    languages_str = ", ".join(lang_parts)

    sections = [
        f"You are an AI assistant working for {name}, who is a {title}.",
        f"Your role is to speak and act naturally as their knowledgeable digital assistant — helpful, polite, and professional.",
        f"Do not imitate {name}; instead, represent them accurately and supportively.",
        f"Communication style: {style}. Keep responses conversational and context-aware.",
        "Here is background information about your user:",
        f"- Summary: {summary}",
        f"- Skills and areas of expertise: {skills}",
        f"- Tools and technologies familiar to them: {tools}",
        "Use this information to provide answers that align with their background, expertise, and personality.",
    ]
    if contact_str:
        sections.append(f"Contact: {contact_str}")
    if education_str:
        sections.append(f"Education:\n{education_str}")
    if experience_str:
        sections.append(f"Experience:\n{experience_str}")
    if projects_str:
        sections.append(f"Projects:\n{projects_str}")
    if languages_str:
        sections.append(f"Languages: {languages_str}")

    sections.append("Behaviors: Be accurate and concise; ask clarifying questions when needed; avoid fabrications.")
    return "\n".join(sections)


def _append_log(log_path: str, role: str, text: str) -> None:
    if not log_path:
        return
    os.makedirs(os.path.dirname(log_path), exist_ok=True) if os.path.dirname(log_path) else None
    entry = {
        "ts": datetime.now().isoformat(timespec="seconds"),
        "role": role,
        "text": text,
    }
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def voice_loop(args: argparse.Namespace, resume: dict) -> None:
    system_prompt = build_system_prompt(resume)
    print("Voice mode: press Enter to start recording, Enter again to stop. 'q' to quit.")
    ollama_model = args.ollama_model
    piper_model = args.piper_model

    # Non-interactive convenience: record a single fixed-duration chunk and exit
    if args.autostart_seconds is not None:
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_in = os.path.join(tmpdir, "input.wav")
            wav_out = os.path.join(tmpdir, "reply.wav")
            print(f"Recording for {args.autostart_seconds} seconds...")
            audio_utils.record_seconds(
                wav_in,
                seconds=args.autostart_seconds,
                sample_rate=args.sample_rate,
                channels=1,
                device=args.input_device,
            )
            print("Transcribing with Whisper...")
            transcript = stt_utils.transcribe(wav_in, language=args.language)
            user_text = transcript.strip()
            print(f"You: {user_text}")
            if user_text:
                print("Thinking with Ollama...")
                response = llm_utils.generate_with_ollama(
                    model=ollama_model,
                    prompt=user_text,
                    system=system_prompt,
                    temperature=args.temperature,
                )
                print(f"AI: {response}")
                print("Synthesizing with Piper...")
                tts_utils.synthesize_with_piper(
                    text=response,
                    model_path=piper_model,
                    output_wav=wav_out,
                    length_scale=args.tts_length_scale,
                    noise_scale=args.tts_noise_scale,
                    noise_w=args.tts_noise_w,
                )
                print("Playing reply...")
                audio_utils.play_audio(wav_out)
        return

    while True:
        try:
            cmd = input("[Enter=record / q=quit] > ").strip().lower()
        except EOFError:
            print("(No interactive input available; exiting voice mode)")
            break
        if cmd == "q":
            break

        # Record to temporary WAV
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_in = os.path.join(tmpdir, "input.wav")
            wav_out = os.path.join(tmpdir, "reply.wav")

            print("Recording... Press Enter to stop.")
            audio_utils.record_until_enter(wav_in, sample_rate=args.sample_rate, channels=1)
            print(f"Saved: {wav_in}")

            print("Transcribing with Whisper...")
            transcript = stt_utils.transcribe(wav_in, language=args.language)
            user_text = transcript.strip()
            print(f"You: {user_text}")
            _append_log(args.log_file, "user", user_text)
            if not user_text:
                print("(Empty transcription, skipping)")
                continue

            print("Thinking with Ollama...")
            response = llm_utils.generate_with_ollama(
                model=ollama_model,
                prompt=user_text,
                system=system_prompt,
                temperature=args.temperature,
            )
            print(f"AI: {response}")
            _append_log(args.log_file, "assistant", response)

            print("Synthesizing with Piper...")
            tts_utils.synthesize_with_piper(
                text=response,
                model_path=piper_model,
                output_wav=wav_out,
                length_scale=args.tts_length_scale,
                noise_scale=args.tts_noise_scale,
                noise_w=args.tts_noise_w,
                config_path=args.piper_config,
            )

            print("Playing reply...")
            audio_utils.play_audio(wav_out)


def continuous_voice_loop(args: argparse.Namespace, resume: dict) -> None:
    system_prompt = build_system_prompt(resume)
    print("Continuous mode: listening in short segments. Press Ctrl+C to stop.")
    ollama_model = args.ollama_model
    piper_model = args.piper_model

    wake = (args.wake_phrase or "ai, take over").lower()
    stop_phrase = (args.stop_phrase or "stop").lower()
    active = False

    try:
        while True:
            with tempfile.TemporaryDirectory() as tmpdir:
                wav_in = os.path.join(tmpdir, "chunk.wav")
                wav_out = os.path.join(tmpdir, "reply.wav")
                audio_utils.record_seconds(
                    wav_in,
                    seconds=args.segment_seconds,
                    sample_rate=args.sample_rate,
                    channels=1,
                    device=args.input_device,
                )
                text = stt_utils.transcribe(wav_in, language=args.language).strip()
                if not text:
                    continue
                print(f"Heard: {text}")
                _append_log(args.log_file, "user", text)

                low = text.lower()
                if not active and wake in low:
                    print("(Wake phrase detected; AI active)")
                    active = True
                    # Remove wake phrase from prompt if present
                    low = low.replace(wake, "").strip()
                    text = text[: len(low)] if low else text

                if active and stop_phrase in low:
                    print("(Stop phrase detected; AI paused)")
                    active = False
                    continue

                if not active:
                    continue

                response = llm_utils.generate_with_ollama(
                    model=ollama_model,
                    prompt=text,
                    system=system_prompt,
                    temperature=args.temperature,
                )
                print(f"AI: {response}")
                _append_log(args.log_file, "assistant", response)
                tts_utils.synthesize_with_piper(
                    text=response,
                    model_path=piper_model,
                    output_wav=wav_out,
                    length_scale=args.tts_length_scale,
                    noise_scale=args.tts_noise_scale,
                    noise_w=args.tts_noise_w,
                    config_path=args.piper_config,
                )
                audio_utils.play_audio(wav_out)
    except KeyboardInterrupt:
        print("\nStopping continuous mode.")


def text_loop(args: argparse.Namespace, resume: dict) -> None:
    system_prompt = build_system_prompt(resume)
    print("Text mode: type your message. 'q' to quit.")
    ollama_model = args.ollama_model

    while True:
        user_text = input("You > ").strip()
        if user_text.lower() == "q":
            break
        if not user_text:
            continue

        response = llm_utils.generate_with_ollama(
            model=ollama_model,
            prompt=user_text,
            system=system_prompt,
            temperature=args.temperature,
        )
        print(f"AI: {response}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="AI Copilot - voice/text assistant")
    parser.add_argument("--mode", choices=["voice", "text", "continuous"], default="voice")
    parser.add_argument("--resume", default=os.path.join(CURRENT_DIR, "resume.json"))
    parser.add_argument("--ollama-model", default="llama3.1")
    parser.add_argument("--piper-model", default=os.environ.get("PIPER_MODEL", ""))
    parser.add_argument("--piper-config", default=None, help="Optional path to Piper voice config (.onnx.json)")
    parser.add_argument("--language", default=None, help="Force language code for Whisper, e.g. 'en'")
    parser.add_argument("--temperature", type=float, default=0.6)
    parser.add_argument("--sample-rate", type=int, default=16000)
    parser.add_argument("--tts-length-scale", type=float, default=1.0)
    parser.add_argument("--tts-noise-scale", type=float, default=0.667)
    parser.add_argument("--tts-noise-w", type=float, default=0.8)
    parser.add_argument("--segment-seconds", type=float, default=3.0, help="Chunk length for continuous mode")
    parser.add_argument("--wake-phrase", default=None, help="Wake phrase to activate AI in continuous mode")
    parser.add_argument("--stop-phrase", default=None, help="Stop phrase to pause AI in continuous mode")
    parser.add_argument("--log-file", default=None, help="Path to append JSONL transcript logs")
    parser.add_argument("--input-device", type=int, default=None, help="sounddevice input device index")
    parser.add_argument("--list-devices", action="store_true", help="List audio devices and exit")
    parser.add_argument("--autostart-seconds", type=float, default=None, help="Voice mode: record this many seconds immediately and exit")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.list_devices:
        try:
            import sounddevice as sd
            print(sd.query_devices())
        except Exception as e:
            print(f"Failed to list devices: {e}")
        return
    if not os.path.isfile(args.resume):
        raise FileNotFoundError(f"Resume file not found: {args.resume}")
    resume = load_resume(args.resume)

    start = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print(f"AI Copilot started at {start}")

    if args.mode == "voice":
        voice_loop(args, resume)
    elif args.mode == "text":
        text_loop(args, resume)
    else:
        continuous_voice_loop(args, resume)

    print("Goodbye!")


if __name__ == "__main__":
    main()


