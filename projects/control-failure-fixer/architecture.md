# Architecture: Control Failure Fixer

```mermaid
flowchart LR
  A[Finding CSV] --> B[Validation: row and field errors]
  B --> C[Rules engine by issue type]
  C --> D[Fix plan: solution owner due date]
  D --> E[Remediation in progress]
  E --> F[Evidence submitted]
  F --> G[Independent retest]
  G -->|pass| H[Close finding]
  G -->|fail| I[Reopen and escalate]
```

Audit alignment: control objective, risk, solution, owner, evidence, independent retest. The remediation owner cannot certify their own remediation. A finding closes only after evidence is submitted and an independent retest passes. SLA defaults are illustrative and configurable.

Dashboard and history: dashboard_summary aggregates aging, evidence, retest and overdue counts; record_history appends JSON Lines snapshots; load_history validates them. Duplicate finding_id values are rejected during validation.
