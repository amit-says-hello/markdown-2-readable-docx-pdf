---
name: markdown-to-docx
description: Converts Input/*.md files into professionally styled Microsoft Word (.docx) documents under Output/<run_id>/, embedding exported PNG diagrams from Output/<run_id>/Assets/ in place of Mermaid code blocks.
---

# Markdown-to-DOCX Conversion Skill

## Governance
- MUST ONLY invoke the baselined tool `Tools/convert_to_docx.py` registered in `Tools/tools-manifest.json`.
- MUST ONLY run when `docx` was selected in HITL #1 and after `png_export_agent` completes.
- MUST replace all Mermaid code blocks with their exported PNG images from `Output/<RUN_ID>/Assets/`.

## Workflow Steps
1. Run `python Tools/convert_to_docx.py --config Config/converter-config.json --run-id <RUN_ID>`.
2. Verify `Output/<RUN_ID>/<stem>.docx` and `Output/<RUN_ID>/conversion-docx.json` exist and are non-empty.
