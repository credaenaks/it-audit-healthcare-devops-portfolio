import csv,sys
from collections import Counter
CONFLICTS=[({"create_customer"},{"approve_transfer"}),({"change_limit"},{"approve_transfer"}),({"clear_alert"},{"approve_transfer"}),({"post_transaction"},{"reconcile"})]
def main(path):
    rows=list(csv.DictReader(open(path))); findings=[]
    near=Counter(r['customer'] for r in rows if r['amount'] and 9000 <= float(r['amount']) < 10000)
    for cust,count in near.items():
        if count>=2: findings.append(f"AML REVIEW just under threshold activity customer={cust} count={count}")
    for r in rows:
        roles=set(r['roles'].split('|')) if r['roles'] else set(); days=int(r['days_since_login'] or 0); amount=float(r['amount'] or 0)
        if days>90: findings.append(f"DORMANT PRIVILEGED BANKING ACCESS {r['user']} ({days} days)")
        if amount>=10000 and r['second_approval'].lower()!='true': findings.append(f"LARGE TRANSFER WITHOUT SECOND APPROVAL customer={r['customer']} amount={amount}")
        if r['alert_closed_by'] and r['alert_closed_by']==r['user']: findings.append(f"AML ALERT CLOSED BY SAME USER {r['user']} customer={r['customer']}")
        for a,b in CONFLICTS:
            if a<=roles and b<=roles: findings.append(f"SEGREGATION OF DUTIES {r['user']} has {sorted(a)} and {sorted(b)}")
    print('\n'.join(findings) if findings else 'No findings. Banking and AML controls look clean.')
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'sample_banking.csv')
