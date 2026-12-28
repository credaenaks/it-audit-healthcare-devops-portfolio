# Control Failure Fixer

Independent IT control remediation demonstration based on common control failure scenarios. Built with synthetic data.

A Python rules engine that turns eight common control failures into structured fix plans with control objective, risk, solution steps, owner, due date, escalation, evidence required, and an independent retest lifecycle.

## Problem and solution
Audit reports name failures. Teams still need the fix, owner, due date, evidence and retest. This project moves a finding from open, to remediation in progress, evidence submitted, independent retest, then closed on a pass or reopened on a fail. The remediation owner cannot certify their own remediation.

## Supported scenarios
Dormant privileged access, segregation of duties conflict, unapproved change, missing evidence, failed release gate, stale remediation, interface reconciliation break, terminated user access.

## Run
Requires Python 3.10 or newer. Standard library only, so `requirements.txt` intentionally lists no packages.
```bash
python3 main.py sample_data.csv --as-of 2026-12-28
python3 main.py sample_data.csv --as-of 2026-12-28 --json
python3 main.py sample_data.csv --as-of 2026-12-28 --sla Critical=5 --sla High=14
python3 -m unittest discover -s tests -v
```

## CSV schema
Required columns: `finding_id`, `issue_type`, `issue`, `system`, `severity`, `owner`, `status`, `detected_date`, `repeat_count`.
Optional columns: `lifecycle_status`, `evidence_reference`, `retest_reviewer`, `retest_date`, `retest_outcome`.
Dates use YYYY-MM-DD. Whitespace is trimmed. A blank owner receives a suggested owner by issue type, marked `owner_source: suggested`.
Allowed severity values: Critical, High, Medium, Low.
Allowed status values: Fail, Open, Pass, Closed, Reopened.
Allowed lifecycle values: open, in_progress, evidence_submitted, independent_retest, closed, reopened.
Allowed issue_type values: dormant_privileged_access, segregation_of_duties_conflict, unapproved_change, missing_evidence, failed_release_gate, stale_remediation, interface_reconciliation_break, terminated_user_access.
Allowed retest_outcome values: pass, fail.

## SLA policy
Default calendar day targets are illustrative demonstration defaults, not universal audit requirements: Critical 7, High 30, Medium 60, Low 90. Override them with repeatable `--sla SEVERITY=DAYS` flags or the `sla_days` argument to `build_plans`. A finding due on the review date is due today, not overdue.

## Error handling
Invalid input reports the CSV row and field and exits with code 2, with no Python traceback. Example:
```text
Error: row 2, field 'severity': unknown severity 'Severe'; allowed: Critical, High, Medium, Low
```

## Sample output and architecture
See `sample_output.txt` and `architecture.md`.

## Limitations and security
Independent demonstration only, not a production audit platform and not deployed in an employer environment. Rules, owners, SLAs and escalation must be tailored to organization policy before real use. Remediation recommendations require human review. No patient, client, credential or employer data. Synthetic data only.

Keep It Alive, Keep It Secure. Development builds it. Operations keeps it alive and secure. Audit proves it.

## Dashboard and persistent history

python3 main.py sample_data.csv --as-of 2026-12-28 --dashboard

Shows open findings, overdue, due today, leadership escalation, severity,
lifecycle, aging buckets, evidence submitted or missing, and retest state.

python3 main.py sample_data.csv --record-history history.jsonl

Appends one dashboard snapshot to a JSON Lines history file and prints the
open and overdue trend. Duplicate finding_id values are rejected.
See REVIEW_AND_CORRECTIONS.md for the review findings and corrections.
