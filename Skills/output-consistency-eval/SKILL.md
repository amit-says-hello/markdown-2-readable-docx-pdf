---
name: output-consistency-eval
description: Phase 4 skill that verifies content, structural, and diagram-embedding consistency of generated Output/<run_id>/ artifacts (.docx, .pdf, .htm) against Input/*.md files, validates agent eval metrics against Schema/converter-agent-evals-metrics.schema.json, and generates Reports/<run_id>/MD_Converter_Agent_Evals_Report.xlsx.
---

# Output Consistency Verification & Agent Evals Reporting Skill

## Governance
- MUST ONLY invoke baselined tools registered in `Tools/tools-manifest.json`:
  - `Tools/verify_consistency.py`
  - `Tools/generate_eval_report.py`
- MUST validate eval metrics against `Schema/converter-agent-evals-metrics.schema.json`.
- MUST generate a multi-sheet `.xlsx` evaluation report under `Reports/<RUN_ID>/`.

## Workflow Steps
1. Run `python Tools/verify_consistency.py --config Config/converter-config.json --run-id <RUN_ID> --formats <selected_formats>`.
2. Review `Output/<RUN_ID>/consistency-verification.json` and `Output/<RUN_ID>/consistency-verification.md`.
3. Run `python Tools/generate_eval_report.py --config Config/converter-config.json --run-id <RUN_ID> --formats <selected_formats> --hitl-1-status <STATUS> --hitl-2-status <STATUS>`.
4. Confirm `Reports/<RUN_ID>/agent-evals-metrics.json` and `Reports/<RUN_ID>/MD_Converter_Agent_Evals_Report.xlsx` are generated and non-empty.
