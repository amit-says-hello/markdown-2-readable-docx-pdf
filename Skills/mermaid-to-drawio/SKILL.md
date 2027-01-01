---
name: mermaid-to-drawio
description: Extracts all Mermaid diagrams from Input/*.md files and creates one multi-tab .drawio file per .md file under Output/<run_id>/Assets/, placing each Mermaid diagram on its own named tab before HITL #2 manual review.
---

# Mermaid-to-Draw.io Generation Skill

## Governance
- MUST ONLY invoke the baselined tool `Tools/generate_drawio_from_md.py` registered in `Tools/tools-manifest.json`.
- MUST NEVER modify files inside `Input/`.
- MUST write all `.drawio` files and `diagrams-manifest.json` under `Output/<RUN_ID>/Assets/`.
- MUST NOT export PNGs before HITL Gate #2 is approved by the user.

## Workflow Steps
1. Read `Config/converter-config.json`.
2. Run `python Tools/generate_drawio_from_md.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Confirm each `.md` file with Mermaid diagrams produced one `<stem>.drawio` file with one tab per diagram.
4. Hand off to the Orchestrator to pause at **HITL Gate #2** so the user can inspect and manually adjust the `.drawio` file(s).
