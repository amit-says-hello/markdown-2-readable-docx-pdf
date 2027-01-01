---
name: markdown-to-htm
description: Converts Input/*.md files into 100% self-contained HTML (.htm) files under Output/<run_id>/ with inline CSS and base64-encoded PNG diagrams replacing Mermaid code blocks.
---

# Markdown-to-Self-Contained-HTM Conversion Skill

## Governance
- MUST ONLY invoke the baselined tool `Tools/convert_to_htm.py` registered in `Tools/tools-manifest.json`.
- MUST ONLY run when `htm` was selected in HITL #1 and after `png_export_agent` completes.
- MUST produce 100% self-contained `.htm` files (inline CSS, base64-encoded PNGs, zero external dependencies).

## Workflow Steps
1. Run `python Tools/convert_to_htm.py --config Config/converter-config.json --run-id <RUN_ID>`.
2. Verify `Output/<RUN_ID>/<stem>.htm` and `Output/<RUN_ID>/conversion-htm.json` exist and are non-empty.
