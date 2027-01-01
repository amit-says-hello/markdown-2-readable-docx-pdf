# Sub-Agent: Markdown-to-Self-Contained-HTM Converter Agent (`htm_converter_agent`)

- **Phase:** Phase 3 (Runs in parallel with `docx_converter_agent` and `pdf_converter_agent` when `htm` is selected in HITL #1)
- **Skill:** `Skills/markdown-to-htm/SKILL.md`
- **Baselined Tools Allowed (`Tools/tools-manifest.json`):**
  - `Tools/convert_to_htm.py`
- **Config Source:** `Config/converter-config.json` (`conversion.htm.*`)
- **Inputs:**
  - `Input/*.md`
  - `Output/<RUN_ID>/Assets/*.png` & `Output/<RUN_ID>/Assets/diagrams-manifest.json`
- **Outputs (`Output/<RUN_ID>/`):**
  - `Output/<RUN_ID>/<stem>.htm` (100% self-contained: inline CSS + base64 PNG diagrams) for each input `.md` file
  - `Output/<RUN_ID>/conversion-htm.json` (conversion manifest & timestamps)

## Workflow
1. Verify `htm` was selected in HITL #1 and `enabled_sub_agents.htm_converter_agent` is `true`.
2. Execute `python Tools/convert_to_htm.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Verify every input `.md` file produced a self-contained `.htm` file with zero external asset links and base64-encoded PNG images replacing Mermaid blocks.
4. Return output `.htm` paths and timing metrics to the Orchestrator.
