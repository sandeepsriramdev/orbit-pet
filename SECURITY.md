# Security policy

## Supported version

The latest stable 1.x release is the intended supported version. Orbit is a community project provided as-is, without a guaranteed support or response-time commitment.

## Reporting a vulnerability

Do not post exploitable details, tokens, private conversations, personal data or credentials in public issues. Use GitHub's private vulnerability reporting feature if available on the repository's Security page. Otherwise, contact the maintainer privately through the repository owner profile and ask for a private reporting channel before sending technical details. Provide a sanitized reproduction, affected version, potential impact and suggested mitigation if known.

## Security and privacy boundaries

- Orbit only contacts the configured local Ollama loopback endpoint. The Ollama service can itself use external services if configured to do so; use downloaded models and Ollama's local-only mode where appropriate.
- Chat history and saved notes are stored locally in an unencrypted SQLite database with restricted file permissions. Avoid storing credentials, regulated data or confidential workplace information.
- Audio recording is user initiated; voice features are optional. Do not commit or share recordings or transcripts inadvertently.
- Model responses are display text, not executable shell commands.
- The app assumes a trusted local operating-system user, local Ollama service and installed command-line tools. It is not a network-facing multi-user service or a sandbox for untrusted software.
