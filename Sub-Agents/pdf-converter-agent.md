# Sub-Agent: Markdown-to-PDF Converter Agent (`pdf_converter_agent`)

- **Phase:** Phase 3 (Runs in parallel with `docx_converter_agent` and `htm_converter_agent` when `pdf` is selected in HITL #1)
- **Skill:** `Skills/markdown-to-pdf/SKILL.md`
- **Baselined Tools Allowed (`Tools/tools-manifest.json`):**
  - `Tools/convert_to_pdf.py`
- **Config Source:** `Config/converter-config.json` (`conversion.pdf.*`)
- **Inputs:**
  - `Input/*.md`
  - `Output/<RUN_ID>/Assets/*.png` & `Output/<RUN_ID>/Assets/diagrams-manifest.json`
- **Outputs (`Output/<RUN_ID>/`):**
  - `Output/<RUN_ID>/<stem>.pdf` for each input `.md` file
  - `Output/<RUN_ID>/conversion-pdf.json` (conversion manifest & timestamps)

## Workflow
1. Verify `pdf` was selected in HITL #1 and `enabled_sub_agents.pdf_converter_agent` is `true`.
2. Execute `python Tools/convert_to_pdf.py --config Config/converter-config.json --run-id <RUN_ID>`.
3. Verify every input `.md` file produced a readable, print-ready `.pdf` file with exported PNG images embedded in place of Mermaid code blocks.
4. Return output `.pdf` paths and timing metrics to the Orchestrator.
