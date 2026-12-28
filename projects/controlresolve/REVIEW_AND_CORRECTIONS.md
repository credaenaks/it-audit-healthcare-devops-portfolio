# Review and Corrections

Independent IT control remediation demonstration built with synthetic data.
Not a production GRC application and not deployed in an employer environment.

## Rename to ControlResolve

Formerly Control Failure Fixer. Renamed to ControlResolve, IT Control Remediation and Assurance Engine, for a shorter professional product name. Logic, eight scenarios, synthetic data, and test coverage unchanged by the rename. Trademark, domain, and commercial name availability have not been verified.

## First review findings merged

| Finding | Correction |
|---|---|
| Weak CSV validation | Required fields, types, dates, allowed values validated with row and field errors, no traceback |
| Duplicate findings | Duplicate finding_id rejected, case and whitespace insensitive, first row named |
| Retest only descriptive | Enforced lifecycle: open, in_progress, evidence_submitted, independent_retest, closed, reopened |
| Premature closure | Closure requires evidence plus a passing independent retest |
| Failed retest | Finding reopens |
| Reviewer independence | Reviewer must differ from remediation owner, checked in input and transitions |
| Unclear escalation | Overdue, repeat count of 2 or more, or Critical severity escalates to leadership |
| Limited tests | Expanded from 4 unit tests |
| Compiled Python files | Excluded by .gitignore, removed from the package |
| No persistent history | Optional JSON Lines dashboard trend snapshots with aging, evidence, retest and overdue CLI dashboard |

## Second review findings merged

| Finding | Correction |
|---|---|
| Closure bypass: Closed or Pass status hid a finding | Control test status separated from remediation status. Only a validated closure (evidence, independent reviewer, retest date, passing retest) leaves the open plans. Closed status without a passing retest is rejected. Pass with a failed retest reopens and stays open |
| IT Audit suggested as remediation owner | Default owners changed: segregation of duties to Application Owner, stale remediation to Business Process Owner. No default owner is IT Audit, and sample owners updated to match. Suggested owners are marked as suggestions, not approved assignments |
| History file was only dashboard snapshots | Lifecycle event history added, separate from dashboard trend snapshots. Each transition records finding ID, actor, timestamp, action, previous state, new state and outcome |
| Contradictory states accepted | Lifecycle, status and retest outcome combinations validated. Evidence and reviewer required by state. Retest dates must fall between detected date and review date. Malformed CSV rows and malformed JSONL records rejected with row or line and field errors |
| Dashboard wording and test count unclear | Documented as a CLI dashboard, not graphical. Test count below is from actual execution |

## CLI dashboard and history

Run: python3 main.py sample_data.csv --as-of 2026-12-28 --dashboard
Record a trend snapshot: python3 main.py sample_data.csv --record-history history.jsonl
Validate lifecycle events: python3 main.py sample_data.csv --dashboard --event-history events.jsonl
Each trend snapshot stores open count, overdue, due today, severity, lifecycle,
aging buckets, evidence submitted or missing, retest state and finding IDs.
The CLI dashboard prints the open and overdue trend across recorded snapshots.
Lifecycle events are appended per transition with record_lifecycle_event and
validated on load. Trend snapshots and lifecycle events are different files
with different purposes.

## Tests

42 unit tests, all passing by execution: python3 -m unittest discover -s tests
Coverage includes all eight rules, closure bypass cases, contradictory states,
default owners, every lifecycle transition, reviewer independence, dashboard
and event history consistency, and malformed CSV and JSONL input.

## Known limits

Demonstration only. It does not persist findings in a database, manage real
evidence files, or authenticate users. Reviewer independence is a name
comparison, a demonstration safeguard; production use needs authenticated
identities and role-based authorization. Suggested owners still need an
assignment or acceptance step before they are approved owners. SLAs are
illustrative calendar day defaults, configurable with --sla, not universal
audit requirements. Local JSONL trend snapshots and lifecycle events are
traceability aids, not immutable or tamper-proof audit logs.
