# Verification — 1.0.0

Tested with Python 3.12, PySide6 Essentials 6.12.1 and psutil 7.2.2 in a Linux execution environment.

- 14 automated tests passed: configuration, loopback-only endpoint and proxy/redirect rejection, mocked HTTP chat/model listing, memory persistence and clearing, telemetry parsing/collection and GPU activity detection, headless Qt UI/chat/error handling, restored position (including disconnected-monitor fallback), and independent chat pin setting.
- Actual Qt pet and chat previews were generated and visually inspected for the original release; artwork and chat presentation remain unchanged.
- All shell scripts passed syntax checks.
- The original venv installer and uninstall script were tested in a disposable home, confirming app-menu and autostart entries and preserved memory.
- The 1.0.0 Conda installer built and installed the wheel into an isolated Python environment exposing the active Conda prefix variables, created the XWayland launcher and replaced a prior Orbit login startup entry. The installed CLI reported Orbit 1.0.0. An actual Conda installation was not available in the test runner.
- The user confirmed the original pet ran on their Ubuntu workstation and that GNOME's manual Always on Top command worked. The new release's optional wmctrl fallback, live compositor behavior, live NVIDIA GPU/Ollama inference and physical microphone/audio playback were not tested by this runner.
- No model weights, chat histories, secrets or virtual environments are included.

Re-run: `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`
