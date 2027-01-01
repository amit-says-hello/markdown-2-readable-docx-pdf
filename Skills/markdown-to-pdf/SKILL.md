---
name: markdown-to-pdf
description: Converts Input/*.md files into print-ready PDF (.pdf) documents under Output/<run_id>/, embedding exported PNG diagrams from Output/<run_id>/Assets/ in place of Mermaid code blocks.
---

# Markdown-to-PDF Conversion Skill

## Governance
- MUST ONLY invoke the baselined tool `Tools/convert_to_pdf.py` registered in `Tools/tools-manifest.json`.
- MUST ONLY run when `pdf` was selected in HITL #1 and after `png_export_agent` completes.
- MUST replace all Mermaid code blocks with their exported PNG images from `Output/<RUN_ID>/Assets/`.

## Workflow Steps
1. Run `python Tools/convert_to_pdf.py --config Config/converter-config.json --run-id <RUN_ID>`.
2. Verify `Output/<RUN_ID>/<stem>.pdf` and `Output/<RUN_ID>/conversion-pdf.json` exist and are non-empty.
