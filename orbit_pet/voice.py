"""Optional offline speech; microphone records only after a click."""
from __future__ import annotations
import shutil
import subprocess
import tempfile
from pathlib import Path
import threading


def speak(text: str, piper_model: str = "") -> None:
    if piper_model:
        if not shutil.which("piper") or not shutil.which("aplay"):
            raise RuntimeError("Piper and aplay must be installed for Piper speech.")
        with tempfile.TemporaryDirectory(prefix="orbit-voice-") as tmp:
            wav = str(Path(tmp) / "speech.wav")
            subprocess.run(["piper", "--model", piper_model, "--output_file", wav],
                           input=text[:1500], text=True, check=True, timeout=40,
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
            subprocess.run(["aplay", wav], check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    elif shutil.which("espeak-ng"):
        subprocess.run(["espeak-ng", "-s", "165", "--stdin"], input=text[:1500],
                       text=True, check=True, timeout=90, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    else:
        raise RuntimeError("Install espeak-ng or configure a local Piper voice.")


def transcribe(model: str = "base.en", duration: int = 6, stop: threading.Event | None = None) -> str:
    if not shutil.which("arecord"):
        raise RuntimeError("Install alsa-utils for microphone input.")
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("Run scripts/install.sh --voice to enable transcription.") from exc
    with tempfile.TemporaryDirectory(prefix="orbit-mic-") as tmp:
        wav = str(Path(tmp) / "recording.wav")
        duration = max(1, min(15, duration))
        subprocess.run(["arecord", "-q", "-D", "default", "-f", "S16_LE", "-r", "16000",
                        "-c", "1", "-d", str(duration), wav], check=True, timeout=duration+5,
                       stderr=subprocess.PIPE)
        if stop is not None and stop.is_set():
            return ""
        # No automatic model download. User must opt in and prepare the local model.
        recognizer = WhisperModel(model, device="cpu", compute_type="int8", local_files_only=True)
        segments, _ = recognizer.transcribe(wav, beam_size=3)
        return " ".join(s.text.strip() for s in segments).strip()
