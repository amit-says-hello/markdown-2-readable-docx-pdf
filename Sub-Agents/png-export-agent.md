# Sub-Agent: Draw.io-to-PNG Export Agent (`png_export_agent`)

- **Phase:** Phase 2 (Triggered immediately after HITL #2 Manual Draw.io Review Approval)
- **Skill:** `Skills/drawio-to-png-export/SKILL.md`
- **Baselined Tools Allowed (`Tools/tools-manifest.json`):**
  - `Tools/export_drawio_to_png.py`
- **Config Source:** `Config/converter-config.json` (`diagrams.*`)
- **Inputs:**
  - `Output/<RUN_ID>/Assets/*.drawio` (potentially manually edited by the user during HITL #2)
  - `Output/<RUN_ID>/Assets/diagrams-manifest.json`
- **Outputs (`Output/<RUN_ID>/Assets/`):**
  - One high-DPI `.png` image file per tab of every `.drawio` file (`<stem>_<idx>_<tab_slug>.png`)
  - Updated `Output/<RUN_ID>/Assets/diagrams-manifest.json` (`hitl_2_status: APPROVED`, PNG paths, byte sizes, and export timestamps)

## Workflow
1. Confirm HITL Gate #2 has been explicitly approved by the user (or skipped when zero Mermaid diagrams exist).
2. Execute `python Tools/export_drawio_to_png.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Verify every tab of every `.drawio` file produced a non-empty `.png` file in `Output/<RUN_ID>/Assets/`.
4. Return exported PNG paths and counts to the Orchestrator to trigger the Phase 3 parallel format converter sub-agents.
