---
name: drawio-to-png-export
description: Exports every tab of each .drawio file in Output/<run_id>/Assets/ to a high-DPI PNG image using the open-source draw.io Desktop CLI after HITL #2 manual review approval.
---

# Draw.io-to-PNG Export Skill

## Governance
- MUST ONLY invoke the baselined tool `Tools/export_drawio_to_png.py` registered in `Tools/tools-manifest.json`.
- MUST ONLY execute after the user approves **HITL Gate #2** (confirming any manual `.drawio` adjustments are complete).
- MUST read actual `<diagram>` tabs from the `.drawio` XML so user edits/renames are preserved.

## Workflow Steps
1. Confirm HITL Gate #2 approval from the Orchestrator.
2. Run `python Tools/export_drawio_to_png.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Confirm every tab exported a non-empty PNG into `Output/<RUN_ID>/Assets/` and `diagrams-manifest.json` is updated with `hitl_2_status: APPROVED`.
