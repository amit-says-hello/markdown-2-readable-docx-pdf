# Sub-Agent: Output Consistency Verifier & Agent Eval Reporter (`consistency_verifier_agent`)

- **Phase:** Phase 4 (Runs AFTER all selected Phase 3 format converter sub-agents complete)
- **Skill:** `Skills/output-consistency-eval/SKILL.md`
- **Baselined Tools Allowed (`Tools/tools-manifest.json`):**
  - `Tools/verify_consistency.py`
  - `Tools/generate_eval_report.py`
- **Config Source:** `Config/converter-config.json` (`verification.*`, `evaluation.*`)
- **Schemas:**
  - `Schema/consistency-verification-schema.json`
  - `Schema/converter-agent-evals-metrics.schema.json`
- **Inputs:**
  - `Input/*.md`
  - `Output/<RUN_ID>/*.(docx|pdf|htm)`
  - `Output/<RUN_ID>/Assets/diagrams-manifest.json`
  - `Output/<RUN_ID>/conversion-*.json`
- **Outputs:**
  - `Output/<RUN_ID>/consistency-verification.json`
  - `Output/<RUN_ID>/consistency-verification.md`
  - `Reports/<RUN_ID>/agent-evals-metrics.json`
  - `Reports/<RUN_ID>/MD_Converter_Agent_Evals_Report.xlsx`

## Workflow
1. Execute `python Tools/verify_consistency.py --config Config/converter-config.json --run-id <RUN_ID> --formats <selected_formats>` to compare every generated output artifact against its source `.md` file in `Input/`.
2. Execute `python Tools/generate_eval_report.py --config Config/converter-config.json --run-id <RUN_ID> --formats <selected_formats>` (passing HITL #1/#2 status and LLM metadata) to validate metrics against `Schema/converter-agent-evals-metrics.schema.json` and produce `Reports/<RUN_ID>/MD_Converter_Agent_Evals_Report.xlsx`.
3. Return overall consistency score, discrepancies (if any), and the `.xlsx` evaluation report path to the Orchestrator.
