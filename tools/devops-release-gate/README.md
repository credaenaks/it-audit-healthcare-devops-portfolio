# DevOps Release Gate

A practical CI/CD release gate for regulated teams. It checks build, scan, approval, deployment health, and audit evidence before a release is called done.

## Why I built it
Speed is easy to celebrate. Proof is harder. In healthcare and audit environments, a fast release that cannot show who approved it, what was scanned, and whether rollback was ready creates risk. This tool makes the gate visible.

## Benefits
- Faster releases with change control built in, not bolted on
- Clear segregation of duties between merge, approve, and deploy
- Kubernetes and AWS deployment checks before users feel failure
- Audit evidence captured on every release

## How it is implemented
1. Developer opens pull request. CI builds Docker image and runs tests.
2. Vulnerability scan blocks critical findings.
3. Terraform plan is reviewed as change evidence.
4. A second person approves production. Builder is not approver.
5. Deploy to Amazon EKS with health checks and rollback ready.
6. Release log stores commit, scan result, approver, deploy result, and rollback status.

## Where it is often missed
- Emergency hotfix bypasses approval and never gets documented
- Pipeline service account can deploy anything with no owner review
- Terraform drift changes production outside the pipeline
- Scan runs but critical findings do not block release
- Rollback exists on paper but was never tested
- Secrets live in pipeline variables with broad access

## Run the checker
python3 release_gate.py sample_release.json

## Trusted references, used sometimes
NIST SP 800-53 change control and least privilege principles. AWS and Kubernetes official documentation for deployment health and rollback practices. References support design, they do not claim certification.
