# Framework Architecture — Markdown-to-Readable-DOCX/PDF/HTM Agentic Converter

## 1. Architectural Overview
The `markdown-2-readable-docx-pdf` framework is a **config-driven, human-governed, multi-agent document conversion and evaluation pipeline**. It separates **orchestration (`Agent.md`)**, **specialized sub-agents (`Sub-Agents/`)**, **reusable skills (`Skills/`)**, **deterministic baselined Python tools (`Tools/`)**, and **JSON data contracts (`Schema/`)** into clean, loosely coupled modules.

Every execution is isolated under a unique `<run_id>`:
- **Input (Read-Only):** `Input/*.md`
- **Converted Artifacts:** `Output/<run_id>/<stem>.{docx,pdf,htm}`
- **Diagram Assets:** `Output/<run_id>/Assets/<stem>.drawio` (one multi-tab `.drawio` per `.md` file) + per-tab exported `.png` images + `diagrams-manifest.json`
- **Consistency Audit:** `Output/<run_id>/consistency-verification.{json,md}`
- **Agent Evaluation Report:** `Reports/<run_id>/agent-evals-metrics.json` & `Reports/<run_id>/MD_Converter_Agent_Evals_Report.xlsx`

---

## 2. End-to-End Orchestration Workflow

![End-to-End Orchestration Workflow](Assets/01_end_to_end_orchestration_workflow.jpg)

---

## 3. Sequence Diagram (HITL Gates, Parallel Conversion & Agent Evals)

![Sequence Diagram — HITL Gates, Parallel Conversion & Agent Evals](Assets/02_hitl_parallel_sequence.jpg)

---

## 4. Sub-Agent to Skill & Tool Mapping

| Phase | Sub-Agent | Skill | Baselined Tool(s) | Responsibility |
|---|---|---|---|---|
| Phase 1 | `drawio_agent` | `mermaid-to-drawio` | `generate_drawio_from_md.py` | Reads all Mermaid diagrams in `Input/*.md` and creates one multi-tab `.drawio` file per `.md` file in `Output/<run_id>/Assets/`. |
| Phase 2 | `png_export_agent` | `drawio-to-png-export` | `export_drawio_to_png.py` | After HITL #2 approval, exports every tab of every `.drawio` file in `Output/<run_id>/Assets/` to high-DPI `.png` images via draw.io CLI. |
| Phase 3a | `docx_converter_agent` | `markdown-to-docx` | `convert_to_docx.py` | Converts `Input/*.md` to styled `.docx` in `Output/<run_id>/`, replacing Mermaid blocks with exported PNGs (runs in parallel if `docx` chosen). |
| Phase 3b | `pdf_converter_agent` | `markdown-to-pdf` | `convert_to_pdf.py` | Converts `Input/*.md` to print-ready `.pdf` in `Output/<run_id>/`, replacing Mermaid blocks with exported PNGs (runs in parallel if `pdf` chosen). |
| Phase 3c | `htm_converter_agent` | `markdown-to-htm` | `convert_to_htm.py` | Converts `Input/*.md` to 100% self-contained `.htm` (inline CSS + base64 PNGs) in `Output/<run_id>/` (runs in parallel if `htm` chosen). |
| Phase 4 | `consistency_verifier_agent` | `output-consistency-eval` | `verify_consistency.py`, `generate_eval_report.py` | Verifies content/heading/table/diagram parity of `Output/<run_id>/` artifacts vs `Input/*.md` and writes `Reports/<run_id>/MD_Converter_Agent_Evals_Report.xlsx`. |

---

## 5. Governance & Evaluation Guarantees
- **Tool Allowlist Enforcement:** `Tools/tools-manifest.json` explicitly binds each baselined tool to its `allowed_agents` and CLI contract.
- **Two-Stage HITL Control:** Format selection (HITL #1) and manual `.drawio` visual adjustment (HITL #2) are mandatory orchestration gates.
- **Run Isolation:** All outputs and diagram assets are partitioned under `Output/<run_id>/` and all evaluation reports under `Reports/<run_id>/`.
- **Schema-Driven Agent Evals:** Every run is evaluated against `Schema/converter-agent-evals-metrics.schema.json` and exported as a 5-sheet `.xlsx` workbook (`Run Summary`, `File Conversion Evals`, `Sub-Agent Timings`, `Consistency Audit Details`, `Guardrails & Telemetry`).
