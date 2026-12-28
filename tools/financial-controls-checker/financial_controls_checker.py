import csv,sys
from collections import Counter
CONFLICTS=[({"create_vendor"},{"pay_vendor"}),({"issue_refund"},{"approve_refund"}),({"post_transaction"},{"reconcile"}),({"change_bank_details"},{"pay_vendor"})]
def main(path):
    rows=list(csv.DictReader(open(path)))
    findings=[]
    payments=Counter((r['vendor'],r['amount'],r['invoice']) for r in rows if r['vendor'])
    for key,count in payments.items():
        if count>1: findings.append(f"DUPLICATE PAYMENT RISK vendor={key[0]} amount={key[1]} invoice={key[2]} count={count}")
    for r in rows:
        roles=set(r['roles'].split('|')) if r['roles'] else set(); days=int(r['days_since_login'] or 0)
        if days>90: findings.append(f"DORMANT FINANCE ACCESS {r['user']} ({days} days)")
        for a,b in CONFLICTS:
            if a<=roles and b<=roles: findings.append(f"SEGREGATION OF DUTIES {r['user']} has {sorted(a)} and {sorted(b)}")
    print('\n'.join(findings) if findings else 'No findings. Financial controls look clean.')
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'sample_finance.csv')
