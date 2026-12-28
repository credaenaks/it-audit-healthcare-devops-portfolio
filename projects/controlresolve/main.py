"""ControlResolve: IT Control Remediation and Assurance Engine.

Synthetic demonstration.

Problem: audits list failures, but teams still ask what to fix first, who owns
it, what evidence proves the fix, and how audit will retest.
Solution: a rules engine that turns each common control failure into a remediation plan
with control objective, risk, solution steps, owner, due date, evidence and
retest procedure. Repeat and overdue failures escalate.
Standard library only. Synthetic data only.
"""
import argparse, csv, json, os, sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone

SLA_DAYS = {"Critical": 7, "High": 30, "Medium": 60, "Low": 90}
RULES = {
 "dormant_privileged_access": ("Access is granted only to active, authorized users",
   "Unauthorized access to patient or financial systems",
   ["Expire or remove the account", "Review why expiry did not trigger", "Check for similar accounts"],
   "Rerun access review; confirm zero dormant privileged accounts",
   "Before and after access export, approval to remove"),
 "segregation_of_duties_conflict": ("No user can complete and approve the same sensitive action",
   "Fraud or error with no independent check",
   ["Split conflicting duties", "Assign a second approver", "Review past activity by the conflicted user"],
   "Retest duties report; sample approvals for independent approver",
   "Updated role matrix, sample approval evidence"),
 "unapproved_change": ("Every production change is approved before release",
   "Untested change reaches production and breaks care or reporting",
   ["Require approval gate in pipeline", "Link change record to deployment", "Review the unapproved release for impact"],
   "Run release gate on next deployments; confirm approval retained",
   "Pipeline approval log, change record"),
 "missing_evidence": ("Control performance is evidenced and retained",
   "Audit cannot conclude the control operated",
   ["Recreate evidence from source system", "Automate evidence capture", "Assign evidence owner"],
   "Sample the next period; confirm evidence complete and dated",
   "Evidence pack with source, date and reviewer"),
 "failed_release_gate": ("Releases pass security and quality gates before deployment",
   "Vulnerable or broken build reaches production",
   ["Fix the failing check, do not bypass the gate", "Add regression test", "Record exception approval if truly urgent"],
   "Rerun gate; confirm pass with no bypass",
   "Gate report, test results, exception record if any"),
 "stale_remediation": ("Findings are remediated by their due date",
   "Known weakness stays open and exposure grows",
   ["Confirm owner and realistic date", "Escalate to leadership", "Apply compensating control until fixed"],
   "Retest on completion; report aging until closed",
   "Updated plan, leadership escalation record"),
 "interface_reconciliation_break": ("Interface messages sent equal messages received and processed",
   "Orders or results are lost between systems",
   ["Reconcile sent versus received counts", "Replay or correct failed messages", "Automate daily reconciliation with alerts"],
   "Reconcile seven days with zero unexplained breaks",
   "Reconciliation report, replay log"),
 "terminated_user_access": ("Access ends when employment or assignment ends",
   "Former worker retains access to sensitive systems",
   ["Disable account immediately", "Review activity after termination date", "Fix the leaver feed or checklist"],
   "Sample recent leavers; confirm access removed on time",
   "Leaver list, disable timestamps, activity review"),
}


REQUIRED_COLUMNS = ["finding_id","issue_type","issue","system","severity","owner","status","detected_date","repeat_count"]
OPTIONAL_COLUMNS = ["lifecycle_status","evidence_reference","retest_reviewer","retest_date","retest_outcome"]
SEVERITIES = tuple(SLA_DAYS)
LIFECYCLE_STATES = ("open","in_progress","evidence_submitted","independent_retest","closed","reopened")
INPUT_STATUSES = {"fail","open","pass","closed","reopened"}
DEFAULT_OWNERS = {
 "dormant_privileged_access":"Identity and Access Management",
 "segregation_of_duties_conflict":"Application Owner",
 "unapproved_change":"Change Management",
 "missing_evidence":"Control Owner",
 "failed_release_gate":"DevOps",
 "stale_remediation":"Business Process Owner",
 "interface_reconciliation_break":"Healthcare IT Integration",
 "terminated_user_access":"Identity and Access Management",
}

class ValidationError(ValueError):
    """Input error with CSV row and field, shown without a traceback."""
    def __init__(self, row, field, message):
        self.row, self.field = row, field
        super().__init__(f"row {row}, field '{field}': {message}")

def _clean(value):
    return "" if value is None else str(value).strip()

def _validate_sla(sla_days):
    policy = dict(SLA_DAYS)
    if sla_days:
        for severity, days in sla_days.items():
            name = _clean(severity).title()
            if name not in SLA_DAYS:
                raise ValidationError(0, "sla_days", f"unknown severity {severity!r}; allowed: {', '.join(SEVERITIES)}")
            if isinstance(days, bool) or not isinstance(days, int) or days <= 0:
                raise ValidationError(0, "sla_days", f"SLA for {name} must be a positive whole number of days")
            policy[name] = days
    return policy

def _parse_date(value, row, field):
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError(row, field, f"invalid date {value!r}; use YYYY-MM-DD") from None

def _normalize_row(raw, row_number):
    if raw is None:
        raise ValidationError(row_number, "row", "empty row")
    if None in raw or any(isinstance(v, list) for v in raw.values()):
        raise ValidationError(row_number, "row", "more fields than the header row defines")
    row = {_clean(k): _clean(v) for k, v in raw.items() if _clean(k)}
    for column in REQUIRED_COLUMNS:
        if column not in row:
            raise ValidationError(row_number, column, "missing required column")
        if column != "owner" and not row[column]:
            raise ValidationError(row_number, column, "value is required")
    row["severity"] = row["severity"].title()
    if row["severity"] not in SLA_DAYS:
        raise ValidationError(row_number, "severity", f"unknown severity {row['severity']!r}; allowed: {', '.join(SEVERITIES)}")
    if row["issue_type"] not in RULES:
        raise ValidationError(row_number, "issue_type", f"unknown issue_type {row['issue_type']!r}; allowed: {', '.join(RULES)}")
    status = row["status"].lower()
    if status not in INPUT_STATUSES:
        raise ValidationError(row_number, "status", f"unknown status {row['status']!r}; allowed: Fail, Open, Pass, Closed, Reopened")
    row["status"] = status
    _parse_date(row["detected_date"], row_number, "detected_date")
    try:
        repeat = int(row["repeat_count"])
    except ValueError:
        raise ValidationError(row_number, "repeat_count", f"must be a whole number, got {row['repeat_count']!r}") from None
    if repeat < 0:
        raise ValidationError(row_number, "repeat_count", "must not be negative")
    row["repeat_count"] = repeat
    # "status" is the original control test result. It is separate from the
    # remediation lifecycle: a Pass or Closed control test status never closes
    # a finding by itself. Only a validated closure (evidence, independent
    # reviewer, retest date, passing retest) removes a finding from open plans.
    explicit_lifecycle = _clean(row.get("lifecycle_status")).lower().replace(" ", "_").replace("-", "_")
    lifecycle = explicit_lifecycle
    if lifecycle and lifecycle not in LIFECYCLE_STATES:
        raise ValidationError(row_number, "lifecycle_status", f"unknown lifecycle_status {lifecycle!r}; allowed: {', '.join(LIFECYCLE_STATES)}")
    outcome = _clean(row.get("retest_outcome")).lower()
    if outcome and outcome not in ("pass", "fail"):
        raise ValidationError(row_number, "retest_outcome", "allowed values are pass or fail")
    retest_date = _clean(row.get("retest_date"))
    detected = _parse_date(row["detected_date"], row_number, "detected_date")
    if retest_date:
        parsed_retest = _parse_date(retest_date, row_number, "retest_date")
        if parsed_retest < detected:
            raise ValidationError(row_number, "retest_date", "retest date must not be before detected_date")
    reviewer = _clean(row.get("retest_reviewer"))
    owner = row["owner"] or DEFAULT_OWNERS[row["issue_type"]]
    evidence = _clean(row.get("evidence_reference"))
    if reviewer and reviewer.casefold() == owner.casefold():
        raise ValidationError(row_number, "retest_reviewer", "remediation owner cannot independently certify their own remediation")
    if outcome:
        if not reviewer:
            raise ValidationError(row_number, "retest_reviewer", "required when retest_outcome is recorded")
        if not retest_date:
            raise ValidationError(row_number, "retest_date", "required when retest_outcome is recorded")
        if outcome == "pass" and not evidence:
            raise ValidationError(row_number, "evidence_reference", "required before a passing retest can close a finding")
        expected = "closed" if outcome == "pass" else "reopened"
        if explicit_lifecycle and explicit_lifecycle != expected:
            raise ValidationError(row_number, "lifecycle_status",
                f"contradicts retest_outcome {outcome!r}; a recorded retest outcome means the lifecycle is {expected!r}")
        lifecycle = expected
    if lifecycle == "closed" and outcome != "pass":
        raise ValidationError(row_number, "retest_outcome", "a finding can close only after an independent retest passes")
    if status == "closed" and lifecycle != "closed":
        raise ValidationError(row_number, "status",
            "control test status Closed does not close a finding; record evidence, an independent "
            "retest_reviewer, retest_date and a passing retest_outcome, or use the remediation lifecycle state")
    if status == "reopened" and outcome == "pass":
        raise ValidationError(row_number, "status", "contradicts a passing retest outcome, which closes the finding")
    if lifecycle in ("evidence_submitted", "independent_retest") and not evidence:
        raise ValidationError(row_number, "evidence_reference",
            f"required when lifecycle_status is {lifecycle!r}")
    if lifecycle == "independent_retest" and not reviewer:
        raise ValidationError(row_number, "retest_reviewer", "required when lifecycle_status is 'independent_retest'")
    if retest_date and not outcome and lifecycle not in ("independent_retest",):
        raise ValidationError(row_number, "retest_outcome",
            "required when retest_date is recorded, unless the retest is still in progress")
    if not lifecycle:
        lifecycle = "reopened" if status == "reopened" else "open"
    row.update(owner=owner, owner_source="provided" if _clean(raw.get("owner")) else "suggested",
               control_test_status=status,
               lifecycle_status=lifecycle, evidence_reference=evidence,
               retest_reviewer=reviewer, retest_date=retest_date, retest_outcome=outcome)
    return row

def _event_timestamp(value):
    text = _clean(value)
    if not text:
        return datetime.now(timezone.utc).isoformat()
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValidationError(0, "timestamp", f"invalid timestamp {text!r}; use ISO 8601") from None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.isoformat()

def lifecycle_event(finding_id, actor, action, previous_state, new_state, outcome="", timestamp=""):
    """One lifecycle event record. Local JSONL events are traceability aids,
    not an immutable or tamper-proof audit log."""
    event = {"finding_id": _clean(finding_id), "actor": _clean(actor),
             "timestamp": _event_timestamp(timestamp), "action": _clean(action).lower().replace(" ", "_"),
             "previous_state": _clean(previous_state).lower(), "new_state": _clean(new_state).lower(),
             "outcome": _clean(outcome).lower() or None}
    return _validate_event(event, 0)

def _validate_event(event, line_number):
    if not isinstance(event, dict):
        raise ValidationError(line_number, "event", "event record must be a JSON object")
    for field in ("finding_id", "actor", "timestamp", "action", "previous_state", "new_state"):
        if not _clean(event.get(field)):
            raise ValidationError(line_number, field, "required in lifecycle event record")
    for field in ("previous_state", "new_state"):
        if _clean(event[field]).lower() not in LIFECYCLE_STATES:
            raise ValidationError(line_number, field,
                f"unknown lifecycle state {event[field]!r}; allowed: {', '.join(LIFECYCLE_STATES)}")
    outcome = event.get("outcome")
    if outcome is not None and _clean(outcome).lower() not in ("pass", "fail"):
        raise ValidationError(line_number, "outcome", "allowed values are pass, fail, or null")
    return {"finding_id": _clean(event["finding_id"]), "actor": _clean(event["actor"]),
            "timestamp": _event_timestamp(event["timestamp"]),
            "action": _clean(event["action"]).lower().replace(" ", "_"),
            "previous_state": _clean(event["previous_state"]).lower(),
            "new_state": _clean(event["new_state"]).lower(),
            "outcome": _clean(outcome).lower() or None}

def record_lifecycle_event(path, event):
    """Append one validated lifecycle event as JSON Lines; returns the event."""
    checked = _validate_event(event, 0)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(checked, sort_keys=True) + "\n")
    return checked

def load_lifecycle_events(path):
    if not os.path.exists(path):
        return []
    events = []
    with open(path, encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                raise ValidationError(line_number, "event_history", "invalid JSON in lifecycle event file") from None
            events.append(_validate_event(record, line_number))
    return events

def advance_lifecycle(plan, action, actor, evidence_reference="", retest_outcome="", retest_date="", timestamp=""):
    """Return an updated copy after one auditable lifecycle transition.
    The copy carries last_event, a lifecycle event record that callers can
    append with record_lifecycle_event."""
    actor = _clean(actor)
    if not actor:
        raise ValidationError(0, "actor", "actor is required")
    updated = dict(plan)
    state = updated.get("lifecycle_status", "open")
    action = _clean(action).lower().replace(" ", "_")
    if action == "start_remediation" and state in ("open", "reopened"):
        updated["lifecycle_status"] = "in_progress"
    elif action == "submit_evidence" and state == "in_progress":
        evidence = _clean(evidence_reference)
        if not evidence:
            raise ValidationError(0, "evidence_reference", "evidence is required before independent retest")
        updated.update(lifecycle_status="evidence_submitted", evidence_reference=evidence)
    elif action == "begin_retest" and state == "evidence_submitted":
        if actor.casefold() == _clean(updated.get("owner")).casefold():
            raise ValidationError(0, "retest_reviewer", "remediation owner cannot independently certify their own remediation")
        updated.update(lifecycle_status="independent_retest", retest_reviewer=actor)
    elif action == "complete_retest" and state == "independent_retest":
        if actor.casefold() == _clean(updated.get("owner")).casefold():
            raise ValidationError(0, "retest_reviewer", "remediation owner cannot independently certify their own remediation")
        recorded_reviewer = _clean(updated.get("retest_reviewer"))
        if recorded_reviewer and actor.casefold() != recorded_reviewer.casefold():
            raise ValidationError(0, "retest_reviewer",
                f"retest was begun by {recorded_reviewer!r}; that reviewer must complete it")
        outcome = _clean(retest_outcome).lower()
        if outcome not in ("pass", "fail"):
            raise ValidationError(0, "retest_outcome", "allowed values are pass or fail")
        when = _clean(retest_date)
        if not when:
            raise ValidationError(0, "retest_date", "required to complete retest")
        _parse_date(when, 0, "retest_date")
        if outcome == "pass" and not _clean(updated.get("evidence_reference")):
            raise ValidationError(0, "evidence_reference", "required before a passing retest can close a finding")
        updated.update(lifecycle_status="closed" if outcome == "pass" else "reopened",
                       retest_reviewer=actor, retest_date=when, retest_outcome=outcome)
    else:
        raise ValidationError(0, "lifecycle_status", f"action {action!r} is not allowed from state {state!r}")
    updated["last_event"] = lifecycle_event(
        updated.get("finding_id", ""), actor, action, state, updated["lifecycle_status"],
        outcome=updated.get("retest_outcome", "") if action == "complete_retest" else "",
        timestamp=timestamp)
    return updated

def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames:
            raise ValidationError(1, "header", "CSV is empty; a header row is required")
        headers = [_clean(h) for h in reader.fieldnames]
        if len(set(headers)) != len(headers):
            raise ValidationError(1, "header", "duplicate column names in header row")
        for column in REQUIRED_COLUMNS:
            if column not in headers:
                raise ValidationError(1, column, "missing required column")
        return list(reader)

def build_plans(rows, as_of, sla_days=None):
    policy = _validate_sla(sla_days)
    plans = []
    seen_ids = {}
    for row_number, raw in enumerate(rows, start=2):
        r = _normalize_row(raw, row_number)
        key = r["finding_id"].casefold()
        if key in seen_ids:
            raise ValidationError(row_number, "finding_id",
                f"duplicate finding_id {r['finding_id']!r}; first seen on row {seen_ids[key]}")
        seen_ids[key] = row_number
        if date.fromisoformat(r["detected_date"]) > as_of:
            raise ValidationError(row_number, "detected_date", "detected_date must not be after the review date")
        if r["retest_date"] and date.fromisoformat(r["retest_date"]) > as_of:
            raise ValidationError(row_number, "retest_date", "retest_date must not be after the review date")
        # Only a validated closure leaves the open plans. A Pass or Closed
        # control test status alone never excludes a finding, and a failed
        # retest reopens it even if the control test status says Pass.
        if r["lifecycle_status"] == "closed":
            continue
        objective, risk, steps, retest, evidence = RULES[r["issue_type"]]
        detected = date.fromisoformat(r["detected_date"])
        due = detected + timedelta(days=policy[r["severity"]])
        repeat = r["repeat_count"]
        overdue = as_of > due
        escalation = "leadership" if (overdue or repeat >= 2 or r["severity"] == "Critical") else "owner"
        plans.append({"finding_id": r["finding_id"], "issue": r["issue"], "system": r["system"],
          "severity": r["severity"], "owner": r["owner"], "owner_source": r["owner_source"],
          "control_objective": objective, "risk": risk, "solution_steps": steps,
          "detected_date": r["detected_date"], "sla_days": policy[r["severity"]],
          "due_date": due.isoformat(), "overdue": overdue, "due_today": as_of == due,
          "days_remaining": (due - as_of).days, "repeat_count": repeat, "escalation": escalation,
          "evidence_required": evidence, "evidence_reference": r["evidence_reference"],
          "retest": retest, "control_test_status": r["control_test_status"],
          "lifecycle_status": r["lifecycle_status"],
          "remediation_status": r["lifecycle_status"],
          "retest_status": r["retest_outcome"] or ("in_progress" if r["lifecycle_status"] == "independent_retest" else "not_started"),
          "retest_reviewer": r["retest_reviewer"], "retest_date": r["retest_date"],
          "retest_outcome": r["retest_outcome"],
          "age_days": max(0, (as_of - detected).days),
          "aging_bucket": aging_bucket(max(0, (as_of - detected).days)),
          "evidence_status": "submitted" if r["evidence_reference"] else "missing"})
    order = {name: i for i, name in enumerate(SEVERITIES)}
    return sorted(plans, key=lambda p: (order[p["severity"]], p["due_date"]))

def aging_bucket(age_days):
    if age_days <= 7: return "0-7 days"
    if age_days <= 30: return "8-30 days"
    if age_days <= 60: return "31-60 days"
    if age_days <= 90: return "61-90 days"
    return "over 90 days"

def dashboard_summary(plans, as_of=None):
    """Aging, evidence, retest and overdue view over open remediation plans."""
    return {
        "as_of": as_of.isoformat() if as_of else None,
        "open_findings": len(plans),
        "overdue": sum(1 for p in plans if p["overdue"]),
        "due_today": sum(1 for p in plans if p["due_today"]),
        "escalated_to_leadership": sum(1 for p in plans if p["escalation"] == "leadership"),
        "by_severity": dict(Counter(p["severity"] for p in plans)),
        "by_lifecycle": dict(Counter(p["lifecycle_status"] for p in plans)),
        "by_aging_bucket": dict(Counter(p["aging_bucket"] for p in plans)),
        "evidence_submitted": sum(1 for p in plans if p["evidence_status"] == "submitted"),
        "evidence_missing": sum(1 for p in plans if p["evidence_status"] == "missing"),
        "retest_in_progress": sum(1 for p in plans if p["retest_status"] == "in_progress"),
        "retest_failed_reopened": sum(1 for p in plans if p["lifecycle_status"] == "reopened"),
        "oldest_open": max(plans, key=lambda p: p["age_days"])["finding_id"] if plans else None,
        "max_age_days": max((p["age_days"] for p in plans), default=0),
    }

def record_history(path, plans, as_of):
    """Append one CLI dashboard trend snapshot as JSON Lines; returns it.
    Snapshots show counts over time. They are not a lifecycle event history
    and neither file is immutable or tamper-proof."""
    snapshot = dashboard_summary(plans, as_of)
    snapshot["finding_ids"] = [p["finding_id"] for p in plans]
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(snapshot, sort_keys=True) + "\n")
    return snapshot

def load_history(path):
    if not os.path.exists(path):
        return []
    snapshots = []
    with open(path, encoding="utf-8") as f:
        for line_number, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                raise ValidationError(line_number, "history", "invalid JSON in history file") from None
            if not isinstance(record, dict):
                raise ValidationError(line_number, "history", "dashboard snapshot must be a JSON object")
            for field in ("open_findings", "overdue"):
                value = record.get(field)
                if isinstance(value, bool) or not isinstance(value, int) or value < 0:
                    raise ValidationError(line_number, field,
                        "dashboard snapshot field must be a non-negative whole number")
            snapshots.append(record)
    return snapshots

def render_dashboard(plans, as_of=None, history=None):
    d = dashboard_summary(plans, as_of)
    lines = [f"Remediation CLI dashboard (synthetic data) as of {d['as_of'] or 'review date'}",
             f"Open findings: {d['open_findings']} | overdue: {d['overdue']} | due today: {d['due_today']} | "
             f"escalated to leadership: {d['escalated_to_leadership']}",
             f"Severity: {d['by_severity']}",
             f"Lifecycle: {d['by_lifecycle']}",
             f"Aging: {d['by_aging_bucket']} | oldest: {d['oldest_open']} at {d['max_age_days']} days",
             f"Evidence submitted: {d['evidence_submitted']} | evidence missing: {d['evidence_missing']}",
             f"Retest in progress: {d['retest_in_progress']} | reopened after failed retest: {d['retest_failed_reopened']}"]
    if history:
        lines.append(f"Dashboard trend snapshots recorded: {len(history)} | "
                     f"open findings trend: {[h.get('open_findings') for h in history]} | "
                     f"overdue trend: {[h.get('overdue') for h in history]}")
    return "\n".join(lines)

def render(plans):
    lines = [f"ControlResolve: {len(plans)} remediation plans (synthetic data)"]
    for p in plans:
        lines.append(f"- [{p['severity']}] {p['finding_id']} {p['issue']} on {p['system']} | owner={p['owner']} "
                     f"due={p['due_date']} overdue={p['overdue']} escalate={p['escalation']} state={p['lifecycle_status']}")
        lines.append(f"  risk: {p['risk']}")
        lines.append(f"  solution: {'; '.join(p['solution_steps'])}")
        lines.append(f"  evidence: {p['evidence_required']} | retest: {p['retest']}")
    return "\n".join(lines)

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_path", nargs="?", default="sample_data.csv")
    p.add_argument("--as-of", default="2026-12-28", help="review date, YYYY-MM-DD")
    p.add_argument("--json", action="store_true")
    p.add_argument("--dashboard", action="store_true", help="print aging, evidence, retest and overdue CLI dashboard")
    p.add_argument("--record-history", metavar="PATH",
                   help="append a CLI dashboard trend snapshot to a JSON Lines file and show the trend")
    p.add_argument("--event-history", metavar="PATH",
                   help="validate and show a lifecycle event JSON Lines file, separate from dashboard snapshots")
    p.add_argument("--sla", action="append", default=[], metavar="SEVERITY=DAYS",
                   help="override an illustrative SLA, for example --sla Critical=5")
    a = p.parse_args(argv)
    try:
        as_of = _parse_date(_clean(a.as_of), 0, "as_of")
        overrides = {}
        for item in a.sla:
            if "=" not in item:
                raise ValidationError(0, "sla", f"expected SEVERITY=DAYS, got {item!r}")
            name, days = item.split("=", 1)
            try:
                overrides[name] = int(days)
            except ValueError:
                raise ValidationError(0, "sla", f"days must be a whole number in {item!r}") from None
        plans = build_plans(load_rows(a.csv_path), as_of, sla_days=overrides)
    except ValidationError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    except FileNotFoundError:
        print(f"Error: file not found: {a.csv_path}", file=sys.stderr)
        return 2
    history = []
    events = []
    try:
        if a.record_history:
            record_history(a.record_history, plans, as_of)
            history = load_history(a.record_history)
        if a.event_history:
            events = load_lifecycle_events(a.event_history)
    except (OSError, ValidationError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    if a.json:
        if a.dashboard or a.record_history or a.event_history:
            payload = {"dashboard": dashboard_summary(plans, as_of), "plans": plans,
                       "lifecycle_events": events}
        else:
            payload = plans
        print(json.dumps(payload, indent=2))
    elif a.dashboard or a.record_history or a.event_history:
        print(render_dashboard(plans, as_of, history))
        if a.event_history:
            print(f"Lifecycle events recorded: {len(events)} "
                  f"(local JSONL traceability only, not tamper-proof)")
        print()
        print(render(plans))
    else:
        print(render(plans))
    return 0

if __name__ == "__main__":
    sys.exit(main())
