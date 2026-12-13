# PIKACHU AI — Security Architecture

- **Localhost Only**: FastAPI binds strictly to `127.0.0.1:8765`.
- **Electron Isolation**: `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true`, strict CSP, restricted preload IPC.
- **Credential Protection**: OAuth tokens are encrypted using Windows DPAPI (`CryptProtectData`) bound to your Windows user account—never stored in plaintext in MySQL.
- **Untrusted Input**: Incoming Instagram comments and AI-generated story JSON are validated with Pydantic and never executed as shell commands.
- **Publishing Guard**: Approval records bind to the video's SHA-256 hash and metadata version; any post-approval edit invalidates approval.
