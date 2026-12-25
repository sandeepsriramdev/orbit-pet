# Orbit AI Desktop Pet — local-first Ubuntu companion (v1.0.0)

An independently developed, MIT-licensed animated robot companion for Ubuntu, with local Ollama chat and live workstation telemetry. Designed to be lightweight and useful alongside local AI workloads. Orbit is not affiliated with Ollama, Qt, NVIDIA, or any other project with a similar name.

<p align="center">
  <img src="assets/pet-preview.png" alt="Orbit robot on transparent desktop overlay" height="200">
  <img src="assets/chat-preview.png" alt="Orbit chat with illustrative RTX 5060 Ti telemetry" height="420">
</p>

The screenshots are actual Qt-rendered previews. The GPU readings and conversation in the chat screenshot are illustrative, not measurements of your machine.

## Quick start (Ubuntu 22.04+)

You need an active graphical desktop session, Python 3.10+, and a local Ollama installation. An NVIDIA GPU is optional; NVIDIA telemetry needs a working driver and `nvidia-smi`. Orbit doesn't install or change GPU drivers, Ollama, CUDA or system services.

1. Clone the repository or download and extract its source archive.
2. Open a terminal **in your Ubuntu desktop session**, enter the extracted repository directory, and install the runtime libraries if you do not already have them:

   ```bash
   sudo apt update
   sudo apt install -y python3 python3-venv libgl1 libegl1 libxkbcommon0 libdbus-1-3 libxcb-cursor0
   ```

3. Confirm your existing Ollama installation:

   ```bash
   ollama list
   curl http://127.0.0.1:11434/api/tags
   ```

   If you have Ollama installed as a system service but it isn't running, use `sudo systemctl start ollama`. For a manual installation, use `ollama serve` in a separate terminal. If you do not have a downloaded model yet, run `ollama pull llama3.1:8b` (requires internet and disk space). See [Ollama](https://ollama.com/download/linux) for installation if necessary.

4. Install and launch (run as your regular user, not root):

   ```bash
   bash scripts/install.sh --autostart
   ~/.local/bin/orbit-pet --chat
   ```

   Omit `--autostart` if you don't want Orbit to launch at login. Installation uses a dedicated virtual environment under your home directory; it does not modify your base Python, Conda environments, ComfyUI or Ollama setup. Internet access is needed during first dependency installation. It also creates an **Orbit AI Pet** application-menu entry.

5. In Orbit's Settings, use **Find installed models**, choose a downloaded model, then Save.

### Conda installation (recommended for existing Conda users)

From the root of the cloned or extracted repository, install the Ubuntu runtime libraries in step 2, then create an isolated environment using the community channel:

```bash
conda create -n orbit-pet --override-channels -c conda-forge python=3.12 pip -y
conda activate orbit-pet
bash scripts/install-conda.sh --autostart
python -m orbit_pet --chat
```

If the environment already exists, activate it instead of recreating it. Use `--voice` to install the optional transcription dependencies, or omit `--autostart` for manual launch. The `scripts/install.sh` route above is an alternative that uses venv; do not combine both installation routes. The Conda installer uses the active environment, installs the package from the clone and creates an application-menu entry. It does not change global Conda settings or install CUDA.

On a Wayland desktop where the pet goes behind other windows, install the XCB dependencies and try XWayland:

```bash
sudo apt install -y libxcb-cursor0 libxcb-xinerama0 libxkbcommon-x11-0 \
  libxcb-icccm4 libxcb-keysyms1 libxcb-render-util0 libxcb-image0
QT_QPA_PLATFORM=xcb python -m orbit_pet
```

Quit an existing Orbit instance first. With GNOME, click the robot and use **Alt + Space → Always on Top** if necessary. The window manager may require this manual step after each launch.

For your XWayland setup, an optional window-manager fallback is available:

```bash
sudo apt install -y wmctrl
conda activate orbit-pet
bash scripts/install-conda.sh --autostart --xcb
```

This installs Orbit and creates the XWayland login entry. The pet uses Qt's topmost hint and, when `wmctrl` is available under X11/XWayland, requests above-window status once after showing. The compositor still has final control. If needed, click the pet and use **Alt + Space → Always on Top**. The chat window has its own separate always-on-top setting.

The installer replaces Orbit's previously created `~/.config/autostart/orbit-pet.desktop` only when it identifies it as an Orbit entry. Disable automatic startup with `rm ~/.config/autostart/orbit-pet.desktop`. If you previously enabled the venv installer's autostart entry, disable that first to avoid duplicate launches. Existing local memory and preferences are preserved.

### Recommended models for a 16 GB RTX 5060 Ti

| Model | Intended use |
| --- | --- |
| `llama3.1:8b` (default) | Fast everyday chat with modest VRAM use |
| `qwen2.5:14b` | More involved technical discussion |
| `gpt-oss:20b` | Reasoning-oriented chat, when memory permits |

Model quantization, context length, other GPU programs and Ollama allocation affect performance. These recommendations are not benchmark results. Orbit does not download models automatically. Requests are capped at 384 generated tokens and Ollama is asked to unload the model after two idle minutes, so it is less likely to compete with ComfyUI or other AI work.

## Built-in features

- **Desktop pet:** original animated robot, breathing/hover motion, blinking, happy, thinking, talking, resting and listening expressions. Click to pet it, double-click to chat, drag on supported desktop environments. Right-click for the context menu.
- **Local chat:** model selection, background Ollama requests, bounded recent context, helpful error messages and no cloud API keys.
- **Memory:** SQLite chat history across launches and user-curated notes. Use Memory to save a preference or remove all local history and notes. Orbit does not automatically infer permanent memories.
- **System monitoring:** CPU, RAM, NVIDIA utilization, temperature and reported VRAM. A five-second background refresh avoids blocking the UI.
- **GPU activity notification:** two high-utilization samples (at least 65%) followed by three low-utilization samples (at most 15%) trigger a notification. This is a heuristic: it does not know whether a particular model, ComfyUI workflow or training job has completed. The notification says GPU activity has settled.
- **Remember desktop position:** Orbit remembers its last X11/XWayland position, resets to a visible location if the monitor changes, and offers Reset pet position in the context menu. Native Wayland placement remains compositor-dependent.
- **Optional wandering:** available on X11-compatible desktop sessions, off by default. Enable it in Settings if you want Orbit to move around the bottom of the screen.
- **Optional offline voice:** read outputs aloud, or record a six-second push-to-talk clip and review the transcript before sending.
- **Application launcher, tray controls and optional login startup:** no root-level daemon or dedicated background service.

## Voice (optional)

### Speak replies

For a basic offline voice:

```bash
sudo apt install -y espeak-ng
```

Turn on **Read replies aloud (offline)** in Settings.

For a more natural voice, install a compatible Piper CLI and obtain a local ONNX voice model and its corresponding JSON config. See [Piper](https://github.com/OHF-Voice/piper1-gpl). Install ALSA playback utilities (`sudo apt install -y alsa-utils`), enter the local ONNX model path in Settings, and enable speech. Orbit invokes the Piper executable and plays the generated local WAV with `aplay`. No voice model is bundled.

### Microphone input

```bash
sudo apt install -y alsa-utils
conda activate orbit-pet
bash scripts/install-conda.sh --voice
```

If you used the venv installer instead, run `bash scripts/install.sh --voice`.

Explicitly download the Whisper model once (this step requires internet; it downloads the model, not your recording):

```bash
python -c 'from faster_whisper.utils import download_model; print(download_model("base.en"))'
```

Run this in the active Orbit Conda environment, or replace `python` with the venv installer's interpreter at `${XDG_DATA_HOME:-$HOME/.local/share}/orbit-pet/app/venv/bin/python`.

Use **Mic · 6 sec** in chat to record and transcribe a short clip with CPU-based faster-whisper. The app does not listen outside this click-triggered recording. You must review the transcript and press Send. Temporary WAV files are normally deleted after processing. The speech recognizer uses cached model files only; if no local model is found, the application shows an error instead of downloading it. You may specify a local model directory in Settings. Recording requires a functioning local microphone/ALSA default input; an RDP session may not expose one.

Voice output and transcription are optional integrations, not verified on your physical audio devices.

## Privacy and permissions

- The client only accepts HTTP loopback URLs and disables proxies and redirects. Conventional cloud model names are rejected. **A local endpoint alone does not guarantee local inference:** use downloaded models and, if desired, enable Ollama's own local-only mode per the [official Ollama FAQ](https://docs.ollama.com/faq) by setting `disable_ollama_cloud` in its server configuration or `OLLAMA_NO_CLOUD=1` in its service environment, then restarting Ollama. Orbit does not change that system-wide setting automatically.
- System telemetry and saved notes are provided to the selected model as prompt context. No screen capture, camera capture, remote API calls, background microphone recording, or analytics are implemented in Orbit.
- SQLite memory is stored unencrypted on your device; the application sets restrictive file permissions. Do not store credentials or sensitive corporate/borrower data. The source repository contains no personal chat history.
- There is no LLM tool-calling or arbitrary shell execution. Monitoring and optional audio use fixed subprocess arguments (no shell). The model can suggest commands, but can't run them. Future command execution should be added only with an explicit approval and allowlist design.
- Locally saved preferences: `${XDG_CONFIG_HOME:-~/.config}/orbit-pet/settings.json`.
- Locally saved chat and notes: `${XDG_DATA_HOME:-~/.local/share}/orbit-pet/memory.sqlite3`.
- Deleting memory removes the app's stored records; it is not a forensic secure erase or a deletion of external backups/Ollama logs.

## Desktop compatibility

- X11 / Xorg (including many xrdp sessions): intended to support free dragging, positioning, always-on-top and optional wandering.
- Wayland: compositor policies can restrict free positioning, above-window behavior and tray icons. Orbit disables automatic wandering on Wayland and tries compositor-managed dragging. Use right-click or the chat launcher if double-click is unreliable. GNOME may require an AppIndicator extension for a tray icon.
- Launch from a terminal within the actual desktop session, not a headless SSH console. If connecting to Ubuntu remotely with Windows Remote Desktop, launch Orbit inside that graphical session. A single-instance file lock prevents duplicate pets for the same Linux user across sessions. Quit the existing instance before moving to another session.
- Clicking the pet never executes model-generated commands.

## Troubleshooting

| Symptom | What to try |
| --- | --- |
| Ollama connection error | Run `curl http://127.0.0.1:11434/api/tags` and verify the service is running. |
| Model not found | Open Settings → Find installed models; select a model from `ollama list`. |
| Qt xcb plugin fails | Install the Ubuntu runtime libraries in step 2. On Ubuntu, also try `sudo apt install libxcb-xinerama0 libxkbcommon-x11-0` if the error persists. |
| Pet position fixed or top behavior differs | Check `echo "$XDG_SESSION_TYPE"`. Wayland constrains placement. |
| No GPU stats | Run `nvidia-smi` in the same user session. CPU and RAM remain available if GPU telemetry fails. |
| Mic has no audio | Run `arecord -l` or check audio forwarding in your remote desktop. Install optional dependencies and the Whisper model first. |
| Slow responses or OOM | Select the 8B model, close competing GPU programs, and check `nvidia-smi`. |
| Forgot where pet is | Use Reset pet position in the context menu or tray menu; native Wayland positioning may be compositor-controlled. |

## Repository layout

```text
orbit-pet/
├── orbit_pet/
│   ├── app.py          # Qt UI, menus, worker coordination
│   ├── art.py          # Original vector-style procedural artwork
│   ├── core.py         # Config, SQLite memory, local Ollama API
│   ├── monitor.py      # Read-only CPU/RAM/GPU telemetry
│   └── voice.py        # Optional speech and microphone
├── assets/             # App icon and actual rendered previews
├── scripts/            # Install, uninstall, developer run, preview generator
├── tests/              # Core, monitor, and headless Qt integration tests
├── .github/workflows/  # Automated GitHub Actions checks
├── pyproject.toml
└── README.md
```

## Development

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m orbit_pet --chat
```

Run the tests without needing an active Ollama service or NVIDIA GPU:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
for script in scripts/*.sh; do bash -n "$script"; done
```

The HTTP unit tests run a loopback mock server. The offscreen UI integration test exercises actual Qt painting, chat, saved replies and error handling. The test suite does not send prompts to Ollama or download voice models.

Generate previews:

```bash
PYTHONPATH=. QT_QPA_PLATFORM=offscreen python scripts/generate-previews.py
```

## Uninstall

For the Conda installation, quit Orbit, activate its environment and run:

```bash
python -m pip uninstall orbit-desktop-pet
rm -f ~/.config/autostart/orbit-pet.desktop
rm -f ~/.local/share/applications/org.orbitpet.Orbit-conda.desktop
```

If you use custom XDG paths, remove the equivalent entries there. This preserves the Conda environment, saved memory and settings.

For the venv installation, quit Orbit first, then:

```bash
bash scripts/uninstall.sh
```

This removes the app virtual environment, launcher, app-menu entry and autostart entry, preserving local settings and chat history. To remove your personal data, use Memory → Delete all notes and chat history before uninstalling, or manually delete the orbit-pet configuration and data folders after reviewing their contents.

## Source repository and license

The project uses the [MIT license](LICENSE); third-party dependencies retain their own licenses. See [third-party notices](THIRD_PARTY_NOTICES.md) for component licenses and redistribution considerations. The repository is the canonical source. The published release source archive contains the code, installation scripts, artwork and tests, not model weights or personal data.

Contributions are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). For security reporting and privacy boundaries, see [SECURITY.md](SECURITY.md).

## Release notes — 1.0.0

The finished desktop-pet release: local Ollama conversations, persistent memory, animated pet, five-second system telemetry, heuristic GPU-idle notifications, optional offline audio, Conda installation, login autostart, independently pinnable chat, X11/XWayland position restoration, and a best-effort optional X11 topmost fallback. Source and tests are maintained in GitHub. The scope is intentionally complete as a local desktop companion rather than an autonomous agent platform. Exact workload-completion detection, screen awareness, arbitrary command execution and third-party integrations are outside this release.

Headless Qt and mocked Ollama tests cover the app. The original pet and GNOME manual pinning were confirmed on a user workstation; the new release's automatic X11 pinning still needs a live compositor check. See TESTING.md for precise verification scope.
