# EHR Interface Controls — HL7/FHIR transitions of care

Every interface is an access path and a patient-safety path.

## Reconciliation controls
- Orders sent vs received (ORM), results returned (ORU), registration/ADT, scheduling (SIU)
- Daily counts + exception queue review; silent failure alerts within 1 hour
- Break-glass access: auto-expire, next-day review, trend to care leadership

## Change control for EHR builds
- Builder != approver for Epic/Cerner build promotion (segregation of duties)
- Interface changes tested with clinical workflow scripts before go-live
- Downtime paper records reconciled for completeness before billing closure

## Access at go-live and after
- Role access by clinical assignment; agency/float access ends with assignment
- 30/60/90-day post-go-live access clean-up; dormant account removal
- Privileged EHR admin sessions reviewed with cloud admin sessions in one risk view
