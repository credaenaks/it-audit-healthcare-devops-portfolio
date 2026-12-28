"""Access-review analytics on synthetic data.

Flags dormant accounts, privileged access without recent review,
and segregation-of-duties conflicts (e.g. order + bill, merge + deploy).
Run: python3 access_review.py
"""
from dataclasses import dataclass

@dataclass
class Account:
    user: str
    system: str          # Epic, Cerner, AWS IAM, GitHub
    roles: set
    days_since_login: int
    privileged: bool

CONFLICTS = [({"order"}, {"bill"}), ({"merge"}, {"deploy"}), ({"build_ehr"}, {"approve_ehr"})]

def review(accounts):
    findings = []
    for a in accounts:
        if a.days_since_login > 90:
            findings.append(f"DORMANT {a.system}: {a.user} ({a.days_since_login}d)")
        if a.privileged and a.days_since_login > 30:
            findings.append(f"PRIVILEGED-STALE {a.system}: {a.user}")
        for left, right in CONFLICTS:
            if left <= a.roles and right <= a.roles:
                findings.append(f"SOD {a.system}: {a.user} has {left} + {right}")
    return findings

if __name__ == "__main__":
    demo = [
        Account("nurse.float01", "Epic", {"order", "document"}, 5, False),
        Account("agency.temp07", "Epic", {"order", "bill"}, 120, False),
        Account("ehr.admin", "Cerner", {"build_ehr", "approve_ehr"}, 45, True),
        Account("dev.kim", "GitHub", {"merge"}, 1, False),
        Account("ops.bot", "AWS IAM", {"deploy"}, 200, True),
    ]
    for f in review(demo):
        print(f)
