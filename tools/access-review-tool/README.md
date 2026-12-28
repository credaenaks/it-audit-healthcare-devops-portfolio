# Access Review Tool

A small tool for IT audit, healthcare IT, and DevOps teams. It flags dormant accounts, stale privileged access, and segregation of duties conflicts from a simple CSV export.

## Why I built it
Access reviews often start with a spreadsheet and good intentions. The risk hides in accounts nobody uses, privileged accounts nobody reviews, and one person holding two duties that should be separate. This tool turns that export into a clear findings list an auditor, EHR admin, or DevOps lead can act on.

## Benefits
- Finds dormant Epic, Cerner, AWS IAM, and GitHub accounts before they become findings
- Highlights privileged access that has gone stale
- Catches segregation of duties conflicts such as order and bill, build and approve, merge and deploy
- Works on synthetic or exported CSV data, no patient data needed

## Run
python3 access_review_tool.py sample_access.csv

## CSV columns
user,system,roles,days_since_login,privileged
Roles are separated with a pipe, for example order|document

## How it is implemented in real teams
1. Export users and roles from Epic, Cerner, AWS IAM, GitHub, or another system.
2. Normalize roles into plain duties such as order, bill, build_ehr, approve_ehr, merge, deploy.
3. Run the tool weekly or before audit fieldwork.
4. Review findings with system owners. Confirm whether access is still needed.
5. Remove or expire access, split conflicting duties, and document exceptions with compensating review.
6. Re-run the tool and keep the clean output as audit evidence.

## Where it is often missed
- Agency and float staff access that never expires after assignment ends
- Break glass access reviewed late or not reviewed at all
- EHR builders who can also approve their own build promotion
- Developers who can merge and deploy to production without a second person
- Privileged service accounts with no owner and no recent login review
- Role based access that looks correct by job title but fails by actual record or duty

## Example findings
Dormant agency account in Epic. Segregation of duties conflict for order and bill. Privileged Cerner admin who can build and approve. Dormant AWS IAM bot with deploy rights.

## Trusted references, used sometimes
NIST SP 800-53 AC-5 separation of duties and AC-6 least privilege. NIST guidance says separation of duties addresses abuse of authorized privileges and helps reduce malevolent activity without collusion.
HIPAA Security Rule crosswalk to NIST Cybersecurity Framework for access permissions, least privilege, and separation of duties.
Peer reviewed narrative review on role based access, audit trails, and detecting inappropriate EHR access, Journal of Carcinogenesis 2024. It notes role based access limits privileges, but job categories alone cannot prove a specific record access was legitimate, so audit trails and review matter.

References are for learning and control design. This tool does not claim certification or compliance by itself.
