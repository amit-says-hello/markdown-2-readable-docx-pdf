# Markdown-to-Readable DOCX / PDF / Self-Contained HTM Agentic Framework

A governed, multi-agent document conversion and evaluation framework that transforms Markdown (`.md`) files in `Input/` into publication-ready **`.docx`**, **`.pdf`**, and **100% self-contained `.htm`** artifacts under `Output/<run_id>/`, converting embedded Mermaid diagrams into editable multi-tab `.drawio` files and high-DPI `.png` images along the way, and generating a schema-validated **`.xlsx` Agent Evaluation Report** under `Reports/<run_id>/`.

---

## Key Capabilities
- **100% Config-Driven:** All paths, default formats, rendering options, verification thresholds, and eval report settings live in `Config/converter-config.json`.
- **HITL Gate #1 (Format Selection):** Prompts the user to pick `.docx`, `.pdf`, self-contained `.htm`, or **all** (default: all three formats).
- **Mermaid-to-Draw.io Multi-Tab Extraction (`drawio_agent`):** Reads every Mermaid diagram in each `Input/*.md` file and creates **one `.drawio` file per `.md` file** in `Output/<run_id>/Assets/`, placing each Mermaid diagram on its own named tab.
- **HITL Gate #2 (Manual Draw.io Review):** Pauses before PNG export so you can open the `.drawio` file(s), make manual layout or label adjustments, and confirm when ready to proceed.
- **Per-Tab PNG Export (`png_export_agent`):** Uses open-source `draw.io` Desktop CLI to export every tab of each `.drawio` file into PNG images in `Output/<run_id>/Assets/`.
- **Parallel Format Converters (`docx_converter_agent`, `pdf_converter_agent`, `htm_converter_agent`):** Runs only the HITL #1 selected converters in parallel, replacing Mermaid blocks with the exported PNG images. Self-contained `.htm` embeds all CSS and base64 PNGs inline.
- **Output Consistency Verification (`consistency_verifier_agent`):** Audits every generated artifact in `Output/<run_id>/` against `Input/*.md` for heading match, text overlap, table parity, embedded diagram counts, and zero raw Mermaid leaks.
- **Per-Run `.xlsx` Agent Evaluation Report:** Validates execution telemetry against `Schema/converter-agent-evals-metrics.schema.json` and writes a 5-sheet workbook to `Reports/<run_id>/MD_Converter_Agent_Evals_Report.xlsx`.
- **Strict Baselined Tooling:** Sub-agents may *only* execute tools registered in `Tools/tools-manifest.json`.

---

## Architecture Overview

The framework follows a **layered, config-driven multi-agent architecture** that cleanly separates human governance, agent reasoning, deterministic document processing, and quantitative evaluation:

1. **Master Agent Orchestrator (`Agent.md`):** Reads `Config/converter-config.json` and `Tools/tools-manifest.json`, assigns a unique `<run_id>`, enforces read-only protection on `Input/`, and coordinates all sub-agents across four structured phases.
2. **Two Mandatory Human-in-the-Loop (HITL) Gates:**
   - **HITL Gate #1 (Format Selection):** Pauses at initialization so the user can choose `.docx`, `.pdf`, self-contained `.htm`, or **ALL** formats (default).
   - **HITL Gate #2 (Manual Draw.io Review):** Pauses after `drawio_agent` extracts Mermaid blocks into multi-tab `.drawio` files, allowing the user to inspect and fine-tune diagram layouts or labels before PNG export.
3. **Six Specialized Sub-Agents (`Sub-Agents/` + `Skills/`):**
   - **Phase 1 — `drawio_agent`:** Parses every `Input/*.md` file and creates one multi-tab `.drawio` file per `.md` file under `Output/<run_id>/Assets/` (one tab per Mermaid diagram).
   - **Phase 2 — `png_export_agent`:** After HITL #2 approval, uses open-source `draw.io` Desktop CLI to export every tab of each `.drawio` file to high-DPI `.png` images in `Output/<run_id>/Assets/`.
   - **Phase 3 — Parallel Format Converters (`docx_converter_agent`, `pdf_converter_agent`, `htm_converter_agent`):** Fan out in parallel for the formats chosen in HITL #1, rendering styled Word, print-ready PDF, and 100% self-contained HTM (inline CSS + base64 PNGs) artifacts under `Output/<run_id>/` with exported PNGs replacing raw Mermaid blocks.
   - **Phase 4 — `consistency_verifier_agent`:** Audits every generated output artifact against its `Input/*.md` source baseline (heading match, text overlap, table parity, embedded image count, zero Mermaid leaks) and generates a schema-validated 5-sheet `.xlsx` evaluation report under `Reports/<run_id>/`.
4. **Strict Baselined Tooling & Schema Contracts:** Every Python script in `Tools/` is whitelisted and pre-approved in `Tools/tools-manifest.json` (eliminating unwanted mid-run tool confirmation prompts), while all manifests and agent evaluations adhere to JSON Schemas in `Schema/`.

![End-to-End Orchestration Workflow](Assets/01_end_to_end_orchestration_workflow.jpg)

> For the detailed sequence diagram, sub-agent-to-tool matrix, and governance contracts, see [Architecture.md](Architecture.md).

---

## Folder Structure

```text
markdown-2-readable-docx-pdf/
├── Agent.md                        # Master Agent Orchestrator workflow
├── PreReq-Installations-Prompt.md  # One-time manual prompt to install & verify all prerequisites
├── Trigger-Prompt.md               # Ready-to-use prompt to trigger the Orchestrator
├── README.md                       # This file
├── Architecture.md                 # End-to-end Mermaid workflow/sequence diagrams & mapping
├── Config/
│   └── converter-config.json       # Centralized framework, rendering & eval configuration
├── Input/                          # Place source .md file(s) here (read-only during runs)
├── Output/                         # Per-run converted outputs (Output/<run_id>/)
│   └── <run_id>/
│       ├── Assets/                 # Per-.md multi-tab .drawio files, exported .pngs & diagrams-manifest.json
│       ├── <stem>.docx             # Generated Word document (if selected)
│       ├── <stem>.pdf              # Generated PDF document (if selected)
│       ├── <stem>.htm              # Generated self-contained HTML (if selected)
│       └── consistency-verification.{json,md}
├── Reports/                        # Per-run Agent Evals (Reports/<run_id>/)
│   └── <run_id>/
│       ├── agent-evals-metrics.json
│       └── MD_Converter_Agent_Evals_Report.xlsx
├── Schema/
│   ├── converter-agent-evals-metrics.schema.json
│   ├── diagrams-manifest-schema.json
│   └── consistency-verification-schema.json
├── Tools/
│   ├── tools-manifest.json         # Authoritative allowlist of baselined tools
│   ├── common_utils.py
│   ├── generate_drawio_from_md.py
│   ├── export_drawio_to_png.py
│   ├── convert_to_docx.py
│   ├── convert_to_pdf.py
│   ├── convert_to_htm.py
│   ├── verify_consistency.py
│   └── generate_eval_report.py
├── Skills/                         # Reusable SKILL.md definitions for each sub-agent
├── Sub-Agents/                     # Specialized sub-agent workflow definitions
└── Assets/                         # Framework architecture diagrams
    ├── 01_end_to_end_orchestration_workflow.jpg
    └── 02_hitl_parallel_sequence.jpg
```

---

## Quick Start

### Option A: Agent-Orchestrated Run (Recommended)
1. **One-Time Prerequisites Setup (Run Separately First):** Copy and run the prompt from [PreReq-Installations-Prompt.md](PreReq-Installations-Prompt.md) once to install and verify `draw.io` Desktop CLI, `python-docx`, `openpyxl`, and optional verification packages.
2. Place one or more `.md` files into `Input/`.
3. Copy the prompt from [Trigger-Prompt.md](Trigger-Prompt.md) into your AI agent session (Antigravity / Claude Code). Baselined scripts whitelisted in `Tools/tools-manifest.json` execute automatically without extra confirmation prompts.
4. Respond to **HITL Gate #1** (choose `docx`, `pdf`, `htm`, or `all` [default]).
5. Inspect/adjust the generated `.drawio` file(s) in `Output/<run_id>/Assets/` at **HITL Gate #2** and confirm to proceed.
6. Collect your converted files in `Output/<run_id>/` and your `.xlsx` evaluation report in `Reports/<run_id>/`.

### Option B: Direct CLI Execution (Windows PowerShell)
```powershell
$RUN_ID = "run-manual-001"
$CFG = "Config/converter-config.json"

# Phase 1: Extract Mermaid diagrams to multi-tab .drawio files under Output/$RUN_ID/Assets/
python Tools/generate_drawio_from_md.py --config $CFG --run-id $RUN_ID

# [HITL Gate #2: Inspect & manually adjust Output/$RUN_ID/Assets/*.drawio]

# Phase 2: Export every .drawio tab to PNG images
python Tools/export_drawio_to_png.py --config $CFG --run-id $RUN_ID

# Phase 3: Convert to selected formats (run all three or a subset)
python Tools/convert_to_docx.py --config $CFG --run-id $RUN_ID
python Tools/convert_to_pdf.py  --config $CFG --run-id $RUN_ID
python Tools/convert_to_htm.py  --config $CFG --run-id $RUN_ID

# Phase 4: Verify consistency & generate .xlsx Agent Evaluation Report
python Tools/verify_consistency.py   --config $CFG --run-id $RUN_ID --formats docx,pdf,htm
python Tools/generate_eval_report.py --config $CFG --run-id $RUN_ID --formats docx,pdf,htm
```

---

## Prerequisites
> **Automated Setup Prompt:** You can run **[PreReq-Installations-Prompt.md](PreReq-Installations-Prompt.md)** manually once before triggering the framework to check, install, and configure all items below automatically.

- **Python 3.9+**
- **Required Python Packages:**
  ```powershell
  python -m pip install python-docx openpyxl
  ```
- **Optional Python Packages** *(for deeper PDF text-stream verification & Draft 2020-12 JSON schema validation)*:
  ```powershell
  python -m pip install pypdf jsonschema
  ```
- **Open-Source draw.io Desktop (`diagrams.net`)** *(required for `.drawio` -> per-tab `.png` export via CLI)*:
  - **Windows (`winget`):** `winget install JGraph.Draw` *(default path: `C:\Program Files\draw.io\draw.io.exe`)*
  - **macOS (Homebrew):** `brew install --cask drawio` *(default path: `/Applications/draw.io.app/Contents/MacOS/draw.io`)*
  - **Linux / Direct Download:** [drawio-desktop GitHub Releases](https://github.com/jgraph/drawio-desktop/releases)
  - Update `diagrams.drawio_cli_path` in `Config/converter-config.json` if installed in a custom location.
- **PDF Rendering Engine:** Automatically detects **Google Chrome** or **Microsoft Edge** in headless mode (no extra pip package required). Optionally supports `weasyprint` or `wkhtmltopdf` via `conversion.pdf.engine` in `Config/converter-config.json`.

---

## Setting Up in a Local Agentic IDE (Antigravity / Claude Code)

1. Open the `markdown-2-readable-docx-pdf` folder as your workspace.
2. Run **[PreReq-Installations-Prompt.md](PreReq-Installations-Prompt.md)** once to install `python-docx`, `openpyxl`, `draw.io` Desktop CLI, and sync `Config/converter-config.json`.
3. Update `framework.base_dir` (your local workspace root path) and `diagrams.drawio_cli_path` (your local `draw.io` Desktop CLI executable path) appropriately in `Config/converter-config.json`.
4. Place your `.md` file(s) inside `Input/`.
5. Paste the prompt from **[Trigger-Prompt.md](Trigger-Prompt.md)** into your chat session and follow only the two HITL prompts (Format Selection & Draw.io Review).
