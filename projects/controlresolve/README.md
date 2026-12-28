# ControlResolve

IT Control Remediation and Assurance Engine

Independent IT control remediation demonstration based on common control failure scenarios. Built with synthetic data. Part of Keep It Alive, Keep It Secure.

A Python rules engine that turns eight common control failures into structured remediation plans with control objective, risk, solution steps, owner, due date, escalation, evidence required, and an independent retest lifecycle.

## Problem and solution
Audit reports name failures. Teams still need the fix, owner, due date, evidence and retest. This project moves a finding from open, to remediation in progress, evidence submitted, independent retest, then closed on a pass or reopened on a fail. The remediation owner cannot certify their own remediation.

## Control test status is not remediation status
The CSV `status` column is the original control test result. It is separate from the remediation lifecycle (`lifecycle_status`, also reported as `remediation_status`). A control test status of Pass or Closed never closes or hides a finding by itself. A finding leaves the open plans only after a validated closure: evidence submitted, an independent reviewer who is not the remediation owner, a retest date, and a passing retest outcome. A failed retest reopens the finding even if the control test status says Pass. Contradictory combinations, such as Closed status without a passing retest or a lifecycle state that disagrees with a recorded retest outcome, are rejected with a row and field error.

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
The test suite currently contains 42 unit tests, verified by execution.

## CSV schema
Required columns: `finding_id`, `issue_type`, `issue`, `system`, `severity`, `owner`, `status`, `detected_date`, `repeat_count`.
Optional columns: `lifecycle_status`, `evidence_reference`, `retest_reviewer`, `retest_date`, `retest_outcome`.
Dates use YYYY-MM-DD. Whitespace is trimmed. Duplicate `finding_id` values are rejected.
A blank owner receives a suggested owner by issue type, marked `owner_source: suggested`. Suggested owners are control, application, business process, or operations owners, never IT Audit: the audit function independently reviews remediation rather than owning it. A suggestion is not an approved assignment; assignment acceptance is a future enhancement.
Allowed severity values: Critical, High, Medium, Low.
Allowed status values (original control test result): Fail, Open, Pass, Closed, Reopened.
Allowed lifecycle values (remediation status): open, in_progress, evidence_submitted, independent_retest, closed, reopened.
Allowed issue_type values: dormant_privileged_access, segregation_of_duties_conflict, unapproved_change, missing_evidence, failed_release_gate, stale_remediation, interface_reconciliation_break, terminated_user_access.
Allowed retest_outcome values: pass, fail.
`evidence_submitted` and `independent_retest` require an `evidence_reference`. `independent_retest` also requires a `retest_reviewer`. A recorded retest outcome requires reviewer, retest date, and, for a pass, evidence. Retest dates must fall between the detected date and the review date.

## SLA policy
Default calendar day targets are illustrative demonstration defaults, not universal audit requirements: Critical 7, High 30, Medium 60, Low 90. Override them with repeatable `--sla SEVERITY=DAYS` flags or the `sla_days` argument to `build_plans`. A finding due on the review date is due today, not overdue.

## CLI dashboard, trend snapshots, and lifecycle events
```bash
python3 main.py sample_data.csv --as-of 2026-12-28 --dashboard
python3 main.py sample_data.csv --record-history history.jsonl
python3 main.py sample_data.csv --dashboard --event-history events.jsonl
```
The dashboard is a command-line summary, not a graphical dashboard. It shows open findings, overdue, due today, leadership escalation, severity, lifecycle, aging buckets, evidence submitted or missing, and retest state.
`--record-history` appends one dashboard trend snapshot per run to a JSON Lines file and prints the open and overdue trend. Snapshots are counts over time, not a record of who changed what.
Lifecycle events are separate. Each `advance_lifecycle` transition returns a `last_event` record with finding ID, actor, timestamp, action, previous state, new state, and outcome. Append events with `record_lifecycle_event`, read and validate them with `load_lifecycle_events`, or pass `--event-history` to validate and count an event file alongside the CLI dashboard.
Both JSONL files are local traceability aids. Neither is immutable or tamper-proof.

## Error handling
Invalid input reports the CSV row and field and exits with code 2, with no Python traceback. Example:
```text
Error: row 2, field 'severity': unknown severity 'Severe'; allowed: Critical, High, Medium, Low
```

## Sample output and architecture
See `sample_output.txt`, `architecture.md`, and `REVIEW_AND_CORRECTIONS.md`.

## Limitations and security
Independent demonstration only, not a production audit or GRC platform and not deployed in an employer environment. It does not persist findings in a database or manage real evidence files. Reviewer independence is a name comparison, a demonstration safeguard; production use requires authenticated identities and role-based authorization. Rules, owners, SLAs and escalation must be tailored to organization policy before real use. Remediation recommendations require human review. No patient, client, credential or employer data. Synthetic data only.

ControlResolve is the portfolio project name for this demonstration. Trademark, domain, and commercial name availability have not been verified, and no commercial product or vendor approval is claimed.

Keep It Alive, Keep It Secure. Development builds it. Operations keeps it alive and secure. Audit proves it.
