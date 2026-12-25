# Contributing to Orbit

Orbit is a small local-first desktop companion. Contributions that improve reliability, accessibility, installation, portability or documentation are welcome. Please open an issue before undertaking major changes.

## Developer setup

Use a dedicated environment and a downloaded local Ollama model for manual testing.

```bash
conda create -n orbit-dev --override-channels -c conda-forge python=3.12 pip -y
conda activate orbit-dev
python -m pip install -e .
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -v
for script in scripts/*.sh; do bash -n "$script"; done
```

The tests use mocked HTTP responses and offscreen Qt rendering and do not require GPU access or model downloads. For desktop changes, test the affected X11, XWayland or native Wayland behavior in an actual graphical session when possible.

## Pull requests

- Keep changes focused; describe the issue, expected result and tests.
- Add regression tests for bug fixes where practical.
- Preserve the existing local-first design and explicit microphone recording behavior.
- Never commit model weights, credentials, database files, personal conversations, workplace data or recordings. Redact private information from logs and screenshots.
- Do not add arbitrary model-generated command execution, network exposure or new permissions without an explicit design and security review.
- Ensure new dependencies and assets have compatible, documented terms.
- By submitting a contribution you agree to license your contribution under the repository's MIT license, and confirm you have the right to contribute it.

Please be respectful and constructive. For security vulnerabilities, follow [SECURITY.md](SECURITY.md) rather than posting exploit details in a public issue.
