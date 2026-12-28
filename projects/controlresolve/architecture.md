# Architecture: ControlResolve

IT Control Remediation and Assurance Engine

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
  E --> J[Lifecycle event record]
  F --> J
  G --> J
  D --> K[CLI dashboard summary]
  K --> L[Dashboard trend snapshots]
```

Audit alignment: control objective, risk, solution, owner, evidence, independent retest. The remediation owner cannot certify their own remediation, and suggested owners are never IT Audit, so audit stays the independent reviewer.

Control test status and remediation status are separate. The CSV `status` is the original control test result; `lifecycle_status` is the remediation state. A finding closes only after evidence is submitted and an independent retest passes with reviewer and date recorded. A Pass or Closed control test status alone never removes a finding, a failed retest reopens it, and contradictory status, lifecycle, and outcome combinations are rejected. SLA defaults are illustrative and configurable.

History has two separate parts. Dashboard trend snapshots (`record_history`, `load_history`) store CLI dashboard counts over time. Lifecycle events (`advance_lifecycle` returns `last_event`; `record_lifecycle_event` and `load_lifecycle_events` append and validate them) store finding ID, actor, timestamp, action, previous state, new state, and outcome for each transition. Both are local JSONL files for traceability in this demonstration. Neither is immutable or tamper-proof. Duplicate finding_id values are rejected during validation.
