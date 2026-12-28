# Banking Systems Review and AML Checker

A practical review tool for banking systems, payments, access, and anti money laundering controls. It flags high risk transaction patterns, approval gaps, dormant privileged access, and segregation of duties conflicts from a simple CSV export.

## Why I built it
Banking systems move money, identity, and trust at the same time. Audit risk hides where one person can create a customer, approve a transfer, change limits, and clear alerts. AML risk hides where alerts are closed fast, thresholds are changed quietly, and high value activity has no second review. This tool makes those gaps visible.

## Benefits
- Flags large transfers without second approval
- Highlights repeated just under threshold activity for AML review
- Finds alert closure by same person who created or approved activity
- Shows dormant privileged banking access
- Supports IT audit, internal controls, SOX ITGC, technology risk, and audit evidence

## How it is implemented
1. Export users, roles, transfers, alerts, limits, and approvals from banking, payment, and AML systems.
2. Normalize duties such as create_customer, approve_transfer, change_limit, clear_alert, reconcile.
3. Run checker daily for operations and before audit fieldwork.
4. Compliance, AML, IT audit, and operations owners review findings. Split duties, document exceptions, escalate suspicious patterns through proper AML channels.
5. Re-run and keep clean output as evidence. Never use sample data as real customer data.

## Where it is often missed
- AML alerts closed by analyst who also handled the customer relationship
- Transfer limits raised and used by same person on same day
- Dormant privileged accounts in core banking or payment admin
- Just under threshold transfers split across accounts or days
- Website and mobile banking admin access outside normal access review
- AI alert tuning changes with no approval, testing, or audit trail

## Run
python3 banking_aml_checker.py sample_banking.csv

## Trusted references, used sometimes
NIST SP 800-53 separation of duties and least privilege. FFIEC and AML program guidance for customer due diligence, suspicious activity monitoring, and independent testing. References guide design and do not claim certification or legal advice.
