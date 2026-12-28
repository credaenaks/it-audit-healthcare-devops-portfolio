import contextlib, io, json, sys, tempfile, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from main import RULES, SLA_DAYS, ValidationError, advance_lifecycle, build_plans, load_rows, main, render
SAMPLE = Path(__file__).resolve().parents[1] / "sample_data.csv"
AS_OF = date(2026, 12, 28)

def row(**over):
    base = dict(finding_id="T-1", issue_type="missing_evidence", issue="Evidence missing",
                system="Epic", severity="High", owner="Control Owner", status="Fail",
                detected_date="2026-12-01", repeat_count="0")
    base.update(over); return base

class TestControlResolve(unittest.TestCase):
    def setUp(self): self.plans = build_plans(load_rows(SAMPLE), AS_OF)
    def test_pass_rows_excluded(self):
        self.assertEqual(len(self.plans), 6)
        self.assertNotIn("C-007", [p["finding_id"] for p in self.plans])
    def test_every_plan_has_solution_evidence_retest(self):
        for p in self.plans:
            self.assertTrue(p["solution_steps"] and p["evidence_required"] and p["retest"])
    def test_repeat_and_overdue_escalate(self):
        by_id = {p["finding_id"]: p for p in self.plans}
        self.assertEqual(by_id["C-003"]["escalation"], "leadership")
        self.assertTrue(by_id["C-001"]["overdue"])
    def test_critical_sorted_first(self):
        self.assertEqual(self.plans[0]["severity"], "Critical")
    def test_all_eight_rules(self):
        rows = [row(finding_id=f"T-{i}", issue_type=t) for i, t in enumerate(RULES)]
        plans = build_plans(rows, AS_OF)
        self.assertEqual(len(plans), 8)
        self.assertTrue(all(p["control_objective"] and p["risk"] for p in plans))
    def test_each_severity_sla(self):
        for severity, days in SLA_DAYS.items():
            plan = build_plans([row(severity=severity)], date(2026,12,1))[0]
            self.assertEqual(plan["sla_days"], days)
    def test_exact_due_date_not_overdue(self):
        plan = build_plans([row(severity="Critical", detected_date="2026-12-21")], AS_OF)[0]
        self.assertEqual((plan["due_date"], plan["overdue"], plan["due_today"], plan["days_remaining"]),
                         ("2026-12-28", False, True, 0))
    def test_configurable_sla_and_suggested_owner(self):
        plan = build_plans([row(owner="  ")], AS_OF, sla_days={"High": 5})[0]
        self.assertEqual((plan["sla_days"], plan["owner_source"]), (5, "suggested"))
        self.assertTrue(plan["owner"])
    def test_whitespace_and_case_trimmed(self):
        plan = build_plans([row(issue_type=" missing_evidence ", severity=" high ", status=" fail ")], AS_OF)[0]
        self.assertEqual(plan["severity"], "High")
    def test_validation_errors_name_row_and_field(self):
        cases = [
            (row(issue_type="nope"), "issue_type"), (row(severity="Severe"), "severity"),
            (row(detected_date="28-12-2026"), "detected_date"), (row(repeat_count="-1"), "repeat_count"),
            (row(repeat_count="many"), "repeat_count"), (row(issue=""), "issue"),
            (row(status="Unknown"), "status"), (row(lifecycle_status="done"), "lifecycle_status"),
        ]
        for bad, field in cases:
            with self.subTest(field=field), self.assertRaises(ValidationError) as ctx:
                build_plans([bad], AS_OF)
            self.assertEqual((ctx.exception.row, ctx.exception.field), (2, field))
    def test_missing_column_and_empty_csv(self):
        with tempfile.TemporaryDirectory() as d:
            missing = Path(d) / "missing.csv"; missing.write_text("finding_id,issue\nT-1,X\n")
            with self.assertRaises(ValidationError) as ctx: load_rows(missing)
            self.assertEqual(ctx.exception.field, "issue_type")
            empty = Path(d) / "empty.csv"; empty.write_text("")
            with self.assertRaises(ValidationError): load_rows(empty)
            header_only = Path(d) / "header.csv"
            header_only.write_text(",".join(row()) + "\n")
            self.assertEqual(build_plans(load_rows(header_only), AS_OF), [])
    def test_critical_escalates_without_overdue_or_repeat(self):
        plan = build_plans([row(severity="Critical", detected_date="2026-12-27")], AS_OF)[0]
        self.assertEqual(plan["escalation"], "leadership")
    def test_json_and_text_consistency(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([str(SAMPLE), "--as-of", "2026-12-28", "--json"]), 0)
        plans = json.loads(out.getvalue())
        text = render(plans)
        self.assertEqual([p["finding_id"] for p in plans], [p["finding_id"] for p in self.plans])
        for p in plans: self.assertIn(p["finding_id"], text)
    def test_cli_error_has_no_traceback(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.csv"
            bad.write_text(",".join(row()) + "\n" + ",".join(row(severity="Severe").values()) + "\n")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(main([str(bad)]), 2)
            self.assertIn("row 2, field 'severity'", err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())
    def test_lifecycle_pass_closes_and_fail_reopens(self):
        plan = build_plans([row()], AS_OF)[0]
        plan = advance_lifecycle(plan, "start_remediation", "Control Owner")
        plan = advance_lifecycle(plan, "submit_evidence", "Control Owner", evidence_reference="pack-1")
        plan = advance_lifecycle(plan, "begin_retest", "Independent Reviewer")
        closed = advance_lifecycle(plan, "complete_retest", "Independent Reviewer",
                                   retest_outcome="pass", retest_date="2026-12-28")
        self.assertEqual(closed["lifecycle_status"], "closed")
        reopened = advance_lifecycle(plan, "complete_retest", "Independent Reviewer",
                                     retest_outcome="fail", retest_date="2026-12-28")
        self.assertEqual(reopened["lifecycle_status"], "reopened")
    def test_owner_cannot_certify_own_remediation(self):
        plan = build_plans([row(lifecycle_status="evidence_submitted", evidence_reference="pack-1")], AS_OF)[0]
        with self.assertRaises(ValidationError):
            advance_lifecycle(plan, "begin_retest", "control owner")
        with self.assertRaises(ValidationError):
            build_plans([row(retest_outcome="pass", retest_reviewer="Control Owner",
                             retest_date="2026-12-28", evidence_reference="pack-1")], AS_OF)
    def test_close_requires_passing_retest_and_evidence(self):
        with self.assertRaises(ValidationError):
            build_plans([row(lifecycle_status="closed")], AS_OF)
        with self.assertRaises(ValidationError):
            build_plans([row(retest_outcome="pass", retest_reviewer="Reviewer",
                             retest_date="2026-12-28")], AS_OF)

if __name__ == "__main__": unittest.main()

from main import aging_bucket, dashboard_summary, load_history, record_history, render_dashboard

class TestReviewGaps(unittest.TestCase):
    def test_duplicate_finding_id_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            build_plans([row(), row()], AS_OF)
        self.assertEqual((ctx.exception.row, ctx.exception.field), (3, "finding_id"))
        self.assertIn("first seen on row 2", str(ctx.exception))
    def test_duplicate_id_case_and_whitespace(self):
        with self.assertRaises(ValidationError):
            build_plans([row(finding_id="T-1"), row(finding_id=" t-1 ")], AS_OF)
    def test_duplicate_id_rejected_even_if_pass(self):
        with self.assertRaises(ValidationError):
            build_plans([row(status="Pass"), row()], AS_OF)
    def test_aging_buckets(self):
        self.assertEqual([aging_bucket(d) for d in (0,7,8,30,31,60,61,90,91)],
            ["0-7 days","0-7 days","8-30 days","8-30 days","31-60 days","31-60 days","61-90 days","61-90 days","over 90 days"])
    def test_plan_age_and_evidence_status(self):
        plan = build_plans([row(detected_date="2026-11-28")], AS_OF)[0]
        self.assertEqual((plan["age_days"], plan["evidence_status"]), (30, "missing"))
        plan = build_plans([row(evidence_reference="pack-1")], AS_OF)[0]
        self.assertEqual(plan["evidence_status"], "submitted")
    def test_dashboard_summary_counts(self):
        plans = build_plans(load_rows(SAMPLE), AS_OF)
        d = dashboard_summary(plans, AS_OF)
        self.assertEqual(d["open_findings"], 6)
        self.assertEqual(d["overdue"], sum(1 for p in plans if p["overdue"]))
        self.assertEqual(d["evidence_submitted"] + d["evidence_missing"], 6)
        self.assertEqual(sum(d["by_aging_bucket"].values()), 6)
        self.assertEqual(sum(d["by_severity"].values()), 6)
    def test_dashboard_empty(self):
        d = dashboard_summary([], AS_OF)
        self.assertEqual((d["open_findings"], d["oldest_open"], d["max_age_days"]), (0, None, 0))
    def test_history_record_and_load_roundtrip(self):
        plans = build_plans(load_rows(SAMPLE), AS_OF)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "history.jsonl"
            record_history(path, plans, AS_OF)
            record_history(path, plans[:2], AS_OF)
            history = load_history(path)
            self.assertEqual([h["open_findings"] for h in history], [6, 2])
            self.assertIn("trend: [6, 2]", render_dashboard(plans[:2], AS_OF, history))
    def test_history_missing_file_and_bad_json(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(load_history(Path(td) / "none.jsonl"), [])
            bad = Path(td) / "bad.jsonl"; bad.write_text("not json\n")
            with self.assertRaises(ValidationError):
                load_history(bad)
    def test_cli_dashboard_and_history(self):
        with tempfile.TemporaryDirectory() as td:
            hist = str(Path(td) / "h.jsonl")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(SAMPLE), "--dashboard", "--record-history", hist]), 0)
            self.assertIn("Remediation CLI dashboard", out.getvalue())
            self.assertIn("Dashboard trend snapshots recorded: 1", out.getvalue())
            self.assertEqual(len(load_history(hist)), 1)
    def test_cli_dashboard_json_payload(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([str(SAMPLE), "--dashboard", "--json"]), 0)
        payload = json.loads(out.getvalue())
        self.assertEqual(payload["dashboard"]["open_findings"], len(payload["plans"]))

from main import (DEFAULT_OWNERS, lifecycle_event, load_lifecycle_events,
                  record_lifecycle_event)

class TestSecondReview(unittest.TestCase):
    def test_closed_status_without_passing_retest_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            build_plans([row(status="Closed")], AS_OF)
        self.assertEqual(ctx.exception.field, "status")
        with self.assertRaises(ValidationError):
            build_plans([row(status="Closed", lifecycle_status="closed",
                             evidence_reference="pack-1")], AS_OF)
    def test_pass_status_alone_does_not_exclude_finding(self):
        plans = build_plans([row(status="Pass")], AS_OF)
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0]["control_test_status"], "pass")
        self.assertEqual(plans[0]["remediation_status"], "open")
    def test_pass_with_failed_retest_reopens_and_stays_open(self):
        plans = build_plans([row(status="Pass", evidence_reference="pack-1",
                                 retest_reviewer="Independent Reviewer",
                                 retest_date="2026-12-20", retest_outcome="fail")], AS_OF)
        self.assertEqual(len(plans), 1)
        self.assertEqual(plans[0]["lifecycle_status"], "reopened")
        self.assertEqual(plans[0]["control_test_status"], "pass")
    def test_validated_closure_is_only_exclusion(self):
        closed = row(status="Closed", lifecycle_status="closed", evidence_reference="pack-1",
                     retest_reviewer="Independent Reviewer", retest_date="2026-12-20",
                     retest_outcome="pass")
        self.assertEqual(build_plans([closed], AS_OF), [])
        for missing in ("evidence_reference", "retest_reviewer", "retest_date"):
            bad = dict(closed); bad[missing] = ""
            with self.subTest(missing=missing), self.assertRaises(ValidationError):
                build_plans([bad], AS_OF)
    def test_contradictory_lifecycle_and_outcome_rejected(self):
        base = dict(evidence_reference="pack-1", retest_reviewer="Independent Reviewer",
                    retest_date="2026-12-20")
        for lifecycle, outcome in (("open", "pass"), ("in_progress", "fail"),
                                   ("independent_retest", "pass"), ("reopened", "pass")):
            with self.subTest(lifecycle=lifecycle, outcome=outcome), \
                    self.assertRaises(ValidationError):
                build_plans([row(lifecycle_status=lifecycle, retest_outcome=outcome, **base)], AS_OF)
        with self.assertRaises(ValidationError):
            build_plans([row(status="Reopened", retest_outcome="pass", **base)], AS_OF)
    def test_evidence_and_reviewer_required_by_state(self):
        with self.assertRaises(ValidationError) as ctx:
            build_plans([row(lifecycle_status="evidence_submitted")], AS_OF)
        self.assertEqual(ctx.exception.field, "evidence_reference")
        with self.assertRaises(ValidationError) as ctx:
            build_plans([row(lifecycle_status="independent_retest",
                             evidence_reference="pack-1")], AS_OF)
        self.assertEqual(ctx.exception.field, "retest_reviewer")
        with self.assertRaises(ValidationError):
            build_plans([row(retest_reviewer="Control Owner")], AS_OF)
    def test_retest_date_validation(self):
        base = dict(evidence_reference="pack-1", retest_reviewer="Independent Reviewer",
                    retest_outcome="fail")
        with self.assertRaises(ValidationError) as ctx:
            build_plans([row(retest_date="2026-11-01", **base)], AS_OF)
        self.assertEqual(ctx.exception.field, "retest_date")
        with self.assertRaises(ValidationError):
            build_plans([row(retest_date="2027-01-05", **base)], AS_OF)
        with self.assertRaises(ValidationError):
            build_plans([row(detected_date="2027-01-05")], AS_OF)
        with self.assertRaises(ValidationError):
            build_plans([row(retest_date="2026-12-20")], AS_OF)
    def test_default_owners_never_it_audit(self):
        self.assertNotIn("IT Audit", DEFAULT_OWNERS.values())
        self.assertEqual(DEFAULT_OWNERS["segregation_of_duties_conflict"], "Application Owner")
        self.assertEqual(DEFAULT_OWNERS["stale_remediation"], "Business Process Owner")
        for issue_type, owner in DEFAULT_OWNERS.items():
            plan = build_plans([row(issue_type=issue_type, owner="")], AS_OF)[0]
            self.assertEqual((plan["owner"], plan["owner_source"]), (owner, "suggested"))
    def test_all_lifecycle_transitions_and_invalid_ones(self):
        plan = build_plans([row()], AS_OF)[0]
        with self.assertRaises(ValidationError):
            advance_lifecycle(plan, "submit_evidence", "Control Owner", evidence_reference="p")
        with self.assertRaises(ValidationError):
            advance_lifecycle(plan, "complete_retest", "Reviewer",
                              retest_outcome="pass", retest_date="2026-12-28")
        plan = advance_lifecycle(plan, "start_remediation", "Control Owner",
                                 timestamp="2026-12-28T10:00:00Z")
        self.assertEqual(plan["last_event"]["previous_state"], "open")
        self.assertEqual(plan["last_event"]["new_state"], "in_progress")
        with self.assertRaises(ValidationError):
            advance_lifecycle(plan, "submit_evidence", "Control Owner")
        plan = advance_lifecycle(plan, "submit_evidence", "Control Owner",
                                 evidence_reference="pack-1")
        with self.assertRaises(ValidationError):
            advance_lifecycle(plan, "begin_retest", "Control Owner")
        plan = advance_lifecycle(plan, "begin_retest", "Independent Reviewer")
        with self.assertRaises(ValidationError):
            advance_lifecycle(plan, "complete_retest", "Other Reviewer",
                              retest_outcome="pass", retest_date="2026-12-28")
        closed = advance_lifecycle(plan, "complete_retest", "Independent Reviewer",
                                   retest_outcome="pass", retest_date="2026-12-28",
                                   timestamp="2026-12-28T11:00:00Z")
        self.assertEqual(closed["last_event"]["outcome"], "pass")
        with self.assertRaises(ValidationError):
            advance_lifecycle(closed, "start_remediation", "Control Owner")
    def test_lifecycle_event_history_roundtrip_and_validation(self):
        event = lifecycle_event("T-1", "Independent Reviewer", "complete_retest",
                                "independent_retest", "reopened", outcome="fail",
                                timestamp="2026-12-28T11:00:00Z")
        self.assertEqual(event["timestamp"], "2026-12-28T11:00:00+00:00")
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "events.jsonl"
            record_lifecycle_event(path, event)
            loaded = load_lifecycle_events(path)
            self.assertEqual(loaded, [event])
            for bad in ('not json\n', '{"finding_id": "T-1"}\n',
                        json.dumps({**event, "new_state": "done"}) + "\n",
                        json.dumps({**event, "outcome": "maybe"}) + "\n",
                        json.dumps({**event, "timestamp": "yesterday"}) + "\n"):
                path.write_text(bad)
                with self.subTest(bad=bad[:30]), self.assertRaises(ValidationError):
                    load_lifecycle_events(path)
    def test_dashboard_and_event_history_consistency_via_cli(self):
        plan = build_plans([row()], AS_OF)[0]
        plan = advance_lifecycle(plan, "start_remediation", "Control Owner",
                                 timestamp="2026-12-28T10:00:00Z")
        with tempfile.TemporaryDirectory() as td:
            events_path = Path(td) / "events.jsonl"
            record_lifecycle_event(events_path, plan["last_event"])
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(SAMPLE), "--dashboard",
                                       "--event-history", str(events_path), "--json"]), 0)
            payload = json.loads(out.getvalue())
            self.assertEqual(payload["dashboard"]["open_findings"], len(payload["plans"]))
            self.assertEqual(len(payload["lifecycle_events"]), 1)
            self.assertEqual(payload["lifecycle_events"][0]["finding_id"], "T-1")
    def test_malformed_csv_extra_fields_and_duplicate_header(self):
        with tempfile.TemporaryDirectory() as td:
            extra = Path(td) / "extra.csv"
            extra.write_text(",".join(row()) + "\n" + ",".join(row().values()) + ",surprise\n")
            with self.assertRaises(ValidationError):
                build_plans(load_rows(extra), AS_OF)
            dup = Path(td) / "dup.csv"
            dup.write_text(",".join(row()) + ",status\n")
            with self.assertRaises(ValidationError):
                load_rows(dup)
    def test_malformed_dashboard_history_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "h.jsonl"
            for bad in ('[1, 2]\n', '{"open_findings": "six", "overdue": 1}\n',
                        '{"open_findings": -1, "overdue": 0}\n'):
                path.write_text(bad)
                with self.subTest(bad=bad.strip()), self.assertRaises(ValidationError):
                    load_history(path)
    def test_sample_owners_are_not_it_audit(self):
        for plan in build_plans(load_rows(SAMPLE), AS_OF):
            self.assertNotEqual(plan["owner"], "IT Audit")
