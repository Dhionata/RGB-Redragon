# Security Policy

## Supported Versions

Security fixes and dependency updates are continuously applied to the **latest release** on the `main` branch.

| Version | Supported |
| :--- | :---: |
| Latest release (`latest`) | :white_check_mark: |
| Older versions | :x: |

## Verifying Official Release Artifacts

Official Windows releases (`FlowersBlooming_Setup.exe` and `FlowersBlooming_Portable.zip`) are built exclusively via **GitHub Actions** and include multi-layer verification:

1. **GitHub Artifact Attestations (SLSA / Sigstore):**
   ```bash
   gh attestation verify FlowersBlooming_Setup.exe --owner Dhionata
   gh attestation verify FlowersBlooming_Portable.zip --owner Dhionata
   ```
2. **BLAKE3 Digest:** published in the integrity table inside each GitHub Release description.
3. **SHA-256 Digest:** displayed natively by GitHub in the release **Assets** list.

## Reporting a Vulnerability

Please do **not** report security vulnerabilities in public GitHub issues.

- Submit a private report via **Security → Advisories → Report a vulnerability** in this repository.
- Include the affected version, hardware/OS details (if relevant to USB HID handling), and minimal steps to reproduce.
- Reports are reviewed promptly and coordinated for disclosure after a fix or mitigation is released.
