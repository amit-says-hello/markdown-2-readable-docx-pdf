# Trigger Prompts — Markdown-to-DOCX/PDF/HTM Agentic Converter

> **First-Time Setup:** Before running this prompt for the first time on a machine, run **[PreReq-Installations-Prompt.md](PreReq-Installations-Prompt.md)** separately to install `draw.io` Desktop CLI, `python-docx`, `openpyxl`, and optional verification packages.

Use the prompt below in your AI agent session (Antigravity / Claude Code) to launch a full governed conversion run for all `.md` files placed in `Input/`.

---

## Prompt 1: Full End-to-End Markdown Conversion Orchestrator (with HITL #1, HITL #2 & Agent Evals)

```text
Act as the Master Agent Orchestrator defined in:
c:\Users\amits\Workspace\BeautifyMarkdownFile\markdown-2-readable-docx-pdf\Agent.md

1. Read Config/converter-config.json and Tools/tools-manifest.json under:
   c:\Users\amits\Workspace\BeautifyMarkdownFile\markdown-2-readable-docx-pdf\
2. Strictly enforce the rule that ONLY baselined tools listed in Tools/tools-manifest.json may be executed, and never modify files in Input/.
3. PRE-APPROVED TOOL EXECUTION (NO EXTRA CONFIRMATIONS):
   - Every baselined script under Tools/ that is whitelisted in Tools/tools-manifest.json with `"pre_approved": true` and `"requires_user_confirmation": false` is ALREADY authorized for execution.
   - Do NOT pause or prompt me for acceptance/confirmation before running any whitelisted tool in Tools/.
   - The ONLY two pauses allowed in this entire workflow are HITL Gate #1 (Format Selection) and HITL Gate #2 (Manual Draw.io Review).
4. Resolve run_id (auto -> run-YYYYMMDD-HHMMSS) and list all .md files found in Input/.
5. PAUSE at HITL Gate #1 (Format Selection) and ask me to choose which target format(s) to generate:
   - .docx
   - .pdf
   - self-contained .htm
   - or ALL formats (default: docx, pdf, htm).
6. Once I confirm the target format(s), immediately trigger Phase 1 by invoking drawio_agent (Sub-Agents/drawio-agent.md, skill Skills/mermaid-to-drawio/SKILL.md) to run Tools/generate_drawio_from_md.py and extract all Mermaid diagrams from each Input/*.md file into one multi-tab .drawio file per .md file under Output/<run_id>/Assets/.
7. PAUSE at HITL Gate #2 (Manual Draw.io Review) and ask me to open the generated .drawio file(s) in Output/<run_id>/Assets/ to make any manual corrections or adjustments before PNG export.
8. Once I confirm I am ready to proceed, execute Phases 2, 3, and 4 straight through without additional confirmation prompts:
   - Phase 2: Invoke png_export_agent (Sub-Agents/png-export-agent.md, skill Skills/drawio-to-png-export/SKILL.md) to run Tools/export_drawio_to_png.py and export all tabs of each .drawio file into PNG images under Output/<run_id>/Assets/.
   - Phase 3: Launch the selected format converter sub-agents IN PARALLEL for the same <run_id>:
     - docx_converter_agent (Sub-Agents/docx-converter-agent.md -> Tools/convert_to_docx.py) -> Output/<run_id>/<stem>.docx
     - pdf_converter_agent (Sub-Agents/pdf-converter-agent.md -> Tools/convert_to_pdf.py) -> Output/<run_id>/<stem>.pdf
     - htm_converter_agent (Sub-Agents/htm-converter-agent.md -> Tools/convert_to_htm.py) -> Output/<run_id>/<stem>.htm (100% self-contained)
     ensuring all Mermaid diagrams are replaced with their exported PNG images from Output/<run_id>/Assets/.
   - Phase 4: Invoke consistency_verifier_agent (Sub-Agents/consistency-verifier-agent.md, skill Skills/output-consistency-eval/SKILL.md) to run Tools/verify_consistency.py and Tools/generate_eval_report.py:
     - Verify content, structural, and diagram consistency of Output/<run_id>/ artifacts against Input/*.md,
     - Validate agent evaluation metrics against Schema/converter-agent-evals-metrics.schema.json,
     - Generate the multi-sheet Excel evaluation report at Reports/<run_id>/MD_Converter_Agent_Evals_Report.xlsx.
9. Present clickable links to all generated Output/<run_id>/ files, Output/<run_id>/Assets/ diagrams, consistency-verification.md, and Reports/<run_id>/MD_Converter_Agent_Evals_Report.xlsx.
```
