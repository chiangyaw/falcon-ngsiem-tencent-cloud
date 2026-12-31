# Falcon Next-Gen SIEM: Tencent Cloud Integration

Send **Tencent Cloud** logs to **CrowdStrike Falcon Next-Gen SIEM** through Cloud Log Service (CLS): audit, network,
security, host, container and application logs. Ready-made content (parser and starter detections) is included for
**CloudAudit**, the Tencent Cloud audit log.

> [!NOTE]
> **v0.3.1.** The ingestion path (CLS → SCF → HEC) is tested end to end. The parser is built from real (sanitized)
> CloudAudit events. Delivery of CloudAudit events through a tracking set into CLS is not yet tested live.
> Test in a non-production account first.

## How it works

![Tencent Cloud logs (audit, network, security, host, container, application) → Cloud Log Service → SCF function → Falcon Next-Gen SIEM HEC](docs/images/architecture.png)

1. Tencent Cloud services send their logs to **Cloud Log Service (CLS)**, much as AWS services send logs to CloudWatch Logs.
2. **CLS Function Processing** passes each batch of new logs to an **SCF function**, which posts them to a Falcon
   **HEC data connector** over HTTPS.
3. A **parser** maps the events to CPS/ECS fields, and **Next-Gen SIEM** searches and detections run on them.

This repo ships everything for **CloudAudit** (the audit log): Terraform, a parser, and starter detections. The
forwarder passes on any CLS record unchanged, so other logs in CLS can use the same path. Each log format usually needs
its own HEC connector with a parser for that format, and its own copy of the forwarder pointed at that connector.

| Log type | Examples shipped to CLS |
|---|---|
| Audit | CloudAudit operation logs |
| Network | Flow Logs (ENI, NAT Gateway, CCN), CLB access logs, API Gateway, CDN |
| Security | WAF access and attack logs, Cloud Firewall, Cloud Workload Protection, TCSS (container security) |
| Host and container | CVM file logs and syslog via LogListener, TKE cluster and audit logs |
| Application | CLS SDK / API, Kafka protocol, OpenTelemetry, SCF function logs |

Source: Tencent Cloud CLS docs, [Tencent Cloud Service Log Access](https://www.tencentcloud.com/document/product/614/38200)
and [Collection Overview](https://www.tencentcloud.com/document/product/614/31652). Only CloudAudit is tested with this repo.

## What you get

| Folder | Contents |
|---|---|
| [`ingestion/terraform`](ingestion/terraform) | CLS logset, topic and index; CloudAudit track; SCF forwarder |
| [`parser`](parser) | `tencent-cloud-cloudaudit` NG-SIEM parser, with test cases and sample events |
| [`detections`](detections) | Seven starter rules with MITRE ATT&CK mapping ([list below](#detections)) |
| [`tools`](tools) | `scf_invoke.py` (egress test), `cost_estimate.py` (cost simulation), `validate_content.py` (CI checks) |
| [`docs`](docs) | [Deploy guide](docs/deploy.md), [cost estimate](docs/cost.md), [troubleshooting](docs/troubleshooting.md) |
| [`mssp`](mssp) | Partner / MSSP-owned ingestion: cross-account design and Tencent cost (documented, not yet tested) |

## Status

| Part | State |
|---|---|
| Ingestion (CLS → SCF → HEC) | Tested end to end on ap-singapore, 2026-12 |
| CloudAudit → CLS track | Terraform written; not yet tested live (the tracking set needs a verified account) |
| Parser | 0.2.0: built from real CloudAudit event detail (`eventVersion` 2), test cases from sanitized real events |
| Detections | 3 checked against real event shapes (`test`), 4 `experimental` |

## Quick start

**You need:** a Falcon Next-Gen SIEM tenant with permission to add parsers and data connections; a verified
Tencent Cloud account with CLS, SCF and CloudAudit activated; Terraform; Python 3 for the test tool.

1. **Falcon:** import [`parser/tencent-cloud-cloudaudit.yaml`](parser/tencent-cloud-cloudaudit.yaml), create an HEC
   connection that uses it, and generate an API key.
2. **Tencent Cloud:** create a CAM user with programmatic access only, then run `terraform apply` in
   [`ingestion/terraform`](ingestion/terraform).
3. **Console:** enable **CLS Function Processing** from the topic to the function. Terraform can't create this link.
4. **Verify:** run the egress test (`tools/scf_invoke.py --egress-test`), then search NG-SIEM for
   `#Vendor="tencent" #event.module="cloudaudit"`.

Full steps, policies and teardown: [docs/deploy.md](docs/deploy.md). Something not arriving:
[docs/troubleshooting.md](docs/troubleshooting.md).

## Detections

| Rule | Severity | Status | MITRE ATT&CK |
|---|---|---|---|
| [Root account console login](detections/root-console-login.yaml) | high | test | T1078.004 |
| [Root console login without MFA](detections/root-console-login-no-mfa.yaml) | high | test | T1078.004 |
| [Burst of denied API calls](detections/api-access-denied-burst.yaml) | low | test | T1580 |
| [Administrator policy attached](detections/admin-policy-attached.yaml) | high | experimental | T1098.003 |
| [CloudAudit track stopped or deleted](detections/audit-tampering.yaml) | high | experimental | T1562.008 |
| [CAM access key created](detections/access-key-created.yaml) | medium | experimental | T1098.001 |
| [Security group opened to the internet](detections/security-group-open-to-internet.yaml) | medium | experimental | T1562.007 |

Each rule file holds the query, suggested window and schedule, and known false positives.
See [detections/README.md](detections/README.md) for what `test` and `experimental` mean for each rule.

## CloudAudit event format

What the parser expects (from real events):

- camelCase fields: `eventName`, `eventSource`, `eventRegion`, `resourceType`, `actionType` (`Read`/`Write`),
  `eventType` (`ApiCall`/`ConsoleCall`), `sourceIPAddress`, `userAgent`.
- `eventTime` is epoch seconds.
- `errorCode` is a string: `"0"` on success, e.g. `"11008"` when the caller is not authorized.
- `userIdentity.type` is `Root` or `CAMUser`.
- `userIdentity.sessionContext`, `requestParameters`, `responseElements` and `resources` are JSON **strings**,
  sometimes encoded twice. The parser unpacks `sessionContext` (e.g. `MFAUsed` on `ConsoleLogin`) and `requestParameters`.

## Security notes

- The HEC key is stored in the function's environment variables, visible to anyone who can read the function's
  configuration. Use Tencent Secrets Manager for production.
- CloudAudit's default retention and track limits apply; one track per account is enough for this design.

## Contributing

More real (sanitized) CloudAudit samples, especially CAM and VPC write calls, are the most useful thing you can add.
Run `python3 tools/validate_content.py` before opening a pull request.

The diagram's source is [`docs/images/architecture.html`](docs/images/architecture.html). Edit it and re-render the
`#diagram` element to PNG at 2x; don't edit the PNG directly.

## License

Apache 2.0. Community project, not an official CrowdStrike or Tencent Cloud product. See [NOTICE](NOTICE).
