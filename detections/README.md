# Detections

Starter NG-SIEM searches for Tencent Cloud CloudAudit, written against the normalized fields of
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

All rules are `experimental`. Event names were taken from Tencent Cloud API action names. Confirm each one
fires on a real event in your account before turning it into a correlation rule
(Next-Gen SIEM → Rules → Create rule → paste the query).
