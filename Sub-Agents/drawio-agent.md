# Sub-Agent: Mermaid-to-Draw.io Diagram Agent (`drawio_agent`)

- **Phase:** Phase 1 (Triggered immediately after HITL #1 Format Selection)
- **Skill:** `Skills/mermaid-to-drawio/SKILL.md`
- **Baselined Tools Allowed (`Tools/tools-manifest.json`):**
  - `Tools/generate_drawio_from_md.py`
- **Config Source:** `Config/converter-config.json` (`paths.*`, `diagrams.*`)
- **Inputs:** `Input/*.md`
- **Outputs (`Output/<RUN_ID>/Assets/`):**
  - One `<stem>.drawio` file per `.md` file that contains Mermaid diagrams (each Mermaid diagram in a given `.md` file is placed on its own named tab inside that `.drawio` file)
  - `Output/<RUN_ID>/Assets/diagrams-manifest.json` (with `hitl_2_status: PENDING_MANUAL_REVIEW` or `SKIPPED_NO_DIAGRAMS` and start/end timestamps)

## Workflow
1. Read `Config/converter-config.json` to resolve `paths.input_dir`, `paths.output_dir`, and `paths.assets_subdir`.
2. Execute `python Tools/generate_drawio_from_md.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Verify that `Output/<RUN_ID>/Assets/diagrams-manifest.json` and one `.drawio` file per Mermaid-containing `.md` file exist and are non-empty.
4. Return the list of generated `.drawio` files, tab counts, and manifest path to the Orchestrator so it can pause at **HITL Gate #2** for manual user review/adjustments before PNG export.
5. Do **NOT** export PNG images in this sub-agent; PNG export happens only after HITL Gate #2 via `png_export_agent`.
