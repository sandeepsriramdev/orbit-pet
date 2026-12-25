# Verification — 0.1.0

Tested with Python 3.12, PySide6 Essentials 6.12.1 and psutil 7.2.2 in a Linux execution environment.

- 13 automated tests passed: configuration, local-only endpoint and proxy/redirect rejection, mocked HTTP chat/model listing, memory persistence and clearing, telemetry parsing/collection and GPU activity detection, and headless Qt UI/chat/error handling.
- Actual Qt pet and chat previews generated and visually inspected.
- Shell script syntax checks passed.
- App installed from the repository into a fresh temporary home; launcher help, app-menu entry, and optional autostart entry confirmed; uninstall removed application files while preserving a dummy memory database.
- Not tested on an actual Ubuntu X11/Wayland compositor, live NVIDIA GPU, real Ollama inference, a physical microphone or audio playback.
- No actual model weights, chat histories, credentials, system logs or virtual environments included.

Re-run tests: `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v`
