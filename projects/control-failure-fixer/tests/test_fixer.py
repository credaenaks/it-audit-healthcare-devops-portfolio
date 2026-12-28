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

class TestFixer(unittest.TestCase):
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
