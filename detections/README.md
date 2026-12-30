# Detections

Seven starter NG-SIEM searches for Tencent Cloud CloudAudit, written against the normalized fields of
[`parser/tencent-cloud-cloudaudit.yaml`](../parser/tencent-cloud-cloudaudit.yaml). Each file holds the query,
MITRE ATT&CK mapping, suggested window and schedule, and known false positives.

| ID | Rule | Severity | ATT&CK |
|---|---|---|---|
| 001 | Root account console login | high | T1078.004 |
| 002 | CAM access key created | medium | T1098.001 |
| 003 | Administrator policy attached | high | T1098.003 |
| 004 | CloudAudit track stopped or deleted | high | T1562.008 |
| 005 | Security group opened to the internet | medium | T1562.007 |
| 006 | Burst of denied API calls | low | T1580 |
| 007 | Root console login without MFA | high | T1078.004 |

Status:
- `test`: 001 and 007 were checked against real, sanitized CloudAudit `ConsoleLogin` events
  (`userIdentity.type="Root"`, `sessionContext.MFAUsed`). 006 relies on `errorCode` `11008`, also seen in real events.
- `experimental`: 002–005 use Tencent Cloud API action names (CAM, VPC, CloudAudit write calls) that have not
  yet been seen in a real event. Confirm each one fires in your account before making it a correlation rule
  (Next-Gen SIEM → Rules → Create rule → paste the query).
