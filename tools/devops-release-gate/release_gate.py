import json,sys
def check(r):
    issues=[]
    if not r.get('build_passed'): issues.append('BUILD FAILED')
    if r.get('critical_vulnerabilities',0)>0: issues.append('CRITICAL VULNERABILITIES BLOCK RELEASE')
    if r.get('merged_by')==r.get('approved_by'): issues.append('SEGREGATION OF DUTIES: merger cannot approve production')
    if not r.get('terraform_plan_reviewed'): issues.append('TERRAFORM PLAN NOT REVIEWED')
    if not r.get('health_check_passed'): issues.append('HEALTH CHECK FAILED')
    if not r.get('rollback_ready'): issues.append('ROLLBACK NOT READY')
    if not r.get('audit_evidence_saved'): issues.append('AUDIT EVIDENCE MISSING')
    return issues
if __name__=='__main__':
    data=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'sample_release.json'))
    issues=check(data)
    print('\n'.join(issues) if issues else 'RELEASE GATE PASSED. Fast, secure, and audit ready.')
