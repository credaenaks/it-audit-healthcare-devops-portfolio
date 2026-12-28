# Financial Controls Checker

A practical checker for website and finance operations. It flags segregation of duties conflicts, stale vendor access, duplicate payments, and approval gaps from a simple CSV export.

## Why I built it
Money moves fast online. Controls often move slow. A website can take payment, create vendors, approve refunds, and reconcile accounts with too few eyes on the process. This tool makes those gaps visible before audit or loss does.

## Benefits
- Finds one person who can create vendor and pay vendor
- Flags duplicate payment risk by vendor, amount, and invoice
- Highlights refunds approved by the same person who issued them
- Shows stale finance and website admin access
- Supports SOX ITGC, internal controls, and audit evidence

## How it is implemented
1. Export users, roles, vendors, payments, and refunds from website, payment, and finance systems.
2. Normalize duties such as create_vendor, approve_payment, issue_refund, approve_refund, reconcile.
3. Run checker weekly and before month end close.
4. Finance and IT owners review findings, split duties, remove stale access, document exceptions.
5. Re-run and keep clean output as evidence.

## Where it is often missed
- Website admin also controls payment settings and refunds
- Vendor bank details changed and paid by same person
- Duplicate invoices paid through different channels
- Refund fraud hidden inside normal customer service work
- Dormant finance accounts after role change or exit
- Reconciliation done by person who posted the transactions

## Run
python3 financial_controls_checker.py sample_finance.csv

## Trusted references, used sometimes
NIST SP 800-53 separation of duties and least privilege. SOX internal control principles for authorization, segregation, and evidence. References guide design and do not claim certification.
