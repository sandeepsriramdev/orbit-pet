# Third-party software and model notices

Orbit's original application source and artwork are distributed under the [MIT license](LICENSE). The source repository and GitHub source archives do not include third-party binaries, Conda environments, AI model weights, voice models, proprietary GPU drivers, or personal data.

The following components are obtained separately by users from their respective upstream projects or package repositories. The listed licenses describe the principal upstream project licenses; specific versions, modules, dependencies and model files may carry additional terms.

| Component | Purpose | Upstream license / information |
| --- | --- | --- |
| PySide6 Essentials and Shiboken6 (Qt for Python) | Graphical interface | [Qt for Python — LGPLv3/GPLv3 or commercial](https://doc.qt.io/qtforpython-6/); [Qt open-source obligations](https://www.qt.io/development/open-source-lgpl-obligations); [source](https://code.qt.io/cgit/pyside/pyside-setup.git/) |
| psutil | CPU and RAM telemetry | [BSD-3-Clause](https://github.com/giampaolo/psutil/blob/master/LICENSE) |
| Python | Runtime | [Python Software Foundation license and notices](https://docs.python.org/3/license.html) |
| Ollama | Separate local inference service | [MIT](https://github.com/ollama/ollama/blob/main/LICENSE) |
| faster-whisper (optional) | Local speech transcription | [MIT](https://github.com/SYSTRAN/faster-whisper/blob/master/LICENSE) |
| Piper (optional external process) | Local speech synthesis | [Engine GPL-3.0-or-later](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md); voice licenses vary |
| eSpeak NG (optional external process) | Basic local speech synthesis | [GPL-3.0 and component-specific notices](https://github.com/espeak-ng/espeak-ng) |
| wmctrl (optional external process) | X11/XWayland above-window request | [GPL-2.0-or-later](https://github.com/Conservatory/wmctrl) |
| ALSA utilities (optional external processes) | Audio capture and playback | [Upstream licenses and notices](https://github.com/alsa-project/alsa-utils) |
| NVIDIA driver / nvidia-smi (optional external process) | NVIDIA GPU telemetry | [NVIDIA software license information](https://www.nvidia.com/en-us/drivers/nvidia-license/) |

## Distribution

Orbit's Python installer declares runtime dependencies; it does not vendor or redistribute those packages. Qt is used through the installed Python bindings, and optional external programs are invoked through their command-line interfaces. Keep upstream copyright notices and license terms intact. If distributing an application image, installer, executable, container or other artifact that includes third-party software, review the exact licenses, applicable source-code availability, notice and relinking requirements before redistribution. The MIT license on Orbit does not supersede any third-party license.

## Models

The user selects a separately downloaded local Ollama model; optional speech models are separately obtained as well. Each model and voice may have its own license, attribution requirements, use restrictions and redistribution terms. Consult the corresponding model card before downloading, using or redistributing it. Orbit does not grant rights to those models.

Names and trademarks are used only to identify compatible technologies. Orbit is an independent project and is not affiliated with the upstream vendors.
