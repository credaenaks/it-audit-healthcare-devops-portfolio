import csv, sys
CONFLICTS=[({"order"},{"bill"}),({"merge"},{"deploy"}),({"build_ehr"},{"approve_ehr"}),({"create_vendor"},{"pay_vendor"})]
def main(path):
    findings=[]
    with open(path,newline='') as f:
        for row in csv.DictReader(f):
            user=row['user']; system=row['system']; roles=set(row['roles'].split('|')); days=int(row['days_since_login']); priv=row['privileged'].lower()=='true'
            if days>90: findings.append(f"DORMANT {system}: {user} ({days} days)")
            if priv and days>30: findings.append(f"PRIVILEGED STALE {system}: {user} ({days} days)")
            for a,b in CONFLICTS:
                if a<=roles and b<=roles: findings.append(f"SEGREGATION OF DUTIES {system}: {user} has {sorted(a)} and {sorted(b)}")
    print("\n".join(findings) if findings else "No findings. Access looks clean.")
if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'sample_access.csv')
