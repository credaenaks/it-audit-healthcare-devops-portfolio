# Review and Corrections

Independent IT control remediation demonstration built with synthetic data.
Not a production GRC application and not deployed in an employer environment.

## Review findings merged

| Finding | Correction |
|---|---|
| Weak CSV validation | Required fields, types, dates, allowed values validated with row and field errors, no traceback |
| Duplicate findings | Duplicate finding_id rejected, case and whitespace insensitive, first row named |
| Retest only descriptive | Enforced lifecycle: open, in_progress, evidence_submitted, independent_retest, closed, reopened |
| Premature closure | Closure requires evidence plus a passing independent retest |
| Failed retest | Finding reopens |
| Reviewer independence | Reviewer must differ from remediation owner, checked in input and transitions |
| Unclear escalation | Overdue, repeat count of 2 or more, or Critical severity escalates to leadership |
| Limited tests | Expanded from 4 to 28 unit tests |
| Compiled Python files | Excluded by .gitignore, removed from the package |
| No persistent history | Optional JSON Lines history snapshots with aging, evidence, retest and overdue dashboard |

## Dashboard and history

Run: python3 main.py sample_data.csv --as-of 2026-12-28 --dashboard
Record a snapshot: python3 main.py sample_data.csv --record-history history.jsonl
Each snapshot stores open count, overdue, due today, severity, lifecycle,
aging buckets, evidence submitted or missing, retest state and finding IDs.
The dashboard prints the open and overdue trend across recorded snapshots.

## Known limits

Demonstration only. It does not persist findings in a database, manage real
evidence files, or authenticate users. Reviewer independence is a name
comparison; production use needs authenticated identities and authorization.
SLAs are illustrative calendar day defaults, configurable with --sla, not
universal audit requirements. History is a local append only file, not a
tamper proof audit log.
