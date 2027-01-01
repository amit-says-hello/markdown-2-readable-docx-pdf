# Sub-Agent: Markdown-to-DOCX Converter Agent (`docx_converter_agent`)

- **Phase:** Phase 3 (Runs in parallel with `pdf_converter_agent` and `htm_converter_agent` when `docx` is selected in HITL #1)
- **Skill:** `Skills/markdown-to-docx/SKILL.md`
- **Baselined Tools Allowed (`Tools/tools-manifest.json`):**
  - `Tools/convert_to_docx.py`
- **Config Source:** `Config/converter-config.json` (`conversion.docx.*`)
- **Inputs:**
  - `Input/*.md`
  - `Output/<RUN_ID>/Assets/*.png` & `Output/<RUN_ID>/Assets/diagrams-manifest.json`
- **Outputs (`Output/<RUN_ID>/`):**
  - `Output/<RUN_ID>/<stem>.docx` for each input `.md` file
  - `Output/<RUN_ID>/conversion-docx.json` (conversion manifest & timestamps)

## Workflow
1. Verify `docx` was selected in HITL #1 and `enabled_sub_agents.docx_converter_agent` is `true`.
2. Execute `python Tools/convert_to_docx.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Verify every input `.md` file produced a styled `.docx` file with exported PNG images embedded in place of Mermaid code blocks.
4. Return output `.docx` paths and timing metrics to the Orchestrator.
