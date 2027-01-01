# Prerequisites Installation Prompt — Markdown-to-DOCX/PDF/HTM Framework

Run this prompt **once manually (separately)** before your first execution of `Trigger-Prompt.md`. It verifies and installs all required Python packages and external binaries, and syncs the installed binary paths into `Config/converter-config.json`.

---

## Prompt: Install & Verify All Framework Prerequisites

```text
Act as the Environment Setup Assistant for the framework located at:
c:\Users\amits\Workspace\BeautifyMarkdownFile\markdown-2-readable-docx-pdf\

Perform a complete one-time prerequisite check and installation before the main conversion framework is triggered:

1. Verify Python 3.9+ is installed (`python --version`).
2. Install required Python packages:
   - `python -m pip install python-docx openpyxl`
3. Install optional recommended Python packages (for deeper PDF text-stream parity and full JSON Schema Draft 2020-12 validation):
   - `python -m pip install pypdf jsonschema`
4. Check whether open-source draw.io Desktop CLI (`draw.io.exe` on Windows, `draw.io` on macOS/Linux) is installed:
   - On Windows: check `C:\Program Files\draw.io\draw.io.exe` or `%LOCALAPPDATA%\Programs\draw.io\draw.io.exe` (or PATH). If missing, install machine-wide (preferred) or per-user via:
     `winget install --id JGraph.Draw --silent --accept-package-agreements --accept-source-agreements`
     - **Important (Windows Per-User Install):** If installed under `%LOCALAPPDATA%\Programs\draw.io`, ensure `ALL APPLICATION PACKAGES` has read+execute permission so Electron CLI can run inside the agent sandbox without elevated prompts:
       `icacls "%LOCALAPPDATA%\Programs\draw.io" /grant "*S-1-15-2-1:(OI)(CI)(RX)"`
   - On macOS: check `/Applications/draw.io.app/Contents/MacOS/draw.io`. If missing, install via:
     `brew install --cask drawio`
   - On Linux: report the official GitHub Releases installer link (`https://github.com/jgraph/drawio-desktop/releases`) if `drawio` is not on PATH.
5. Verify a headless PDF rendering engine is available:
   - Check Google Chrome (`chrome.exe`) or Microsoft Edge (`msedge.exe`) for headless `--print-to-pdf` support.
   - If neither Chrome nor Edge is found, install `weasyprint` (`python -m pip install weasyprint`) or inform me to install Chrome/Edge.
6. Update `Config/converter-config.json`:
   - Set `diagrams.drawio_cli_path` to the verified draw.io executable path.
   - Set `framework.base_dir` to the current workspace root path if needed.
7. Run a final verification check printing installed versions/paths for:
   - Python, `python-docx`, `openpyxl`, `pypdf`, `jsonschema`
   - `draw.io` Desktop CLI path
   - Headless Chrome / Edge path
8. Report a concise readiness summary confirming the environment is ready for `Trigger-Prompt.md`. Do NOT run the conversion workflow yet.
```
