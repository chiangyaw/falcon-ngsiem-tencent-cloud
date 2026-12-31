# falcon-ngsiem-tencent-cloud

Send **Tencent Cloud CloudAudit** events to **CrowdStrike Falcon Next-Gen SIEM**, parse them into CPS/ECS fields,
and run starter detections on them.

> **v0.3.1.** The ingestion path is tested end to end. The parser is built from real (sanitized) CloudAudit events.
> Delivery of CloudAudit events through a tracking set into CLS is not yet tested live. Test in a non-production account first.

```
CloudAudit track ──> CLS topic ──> SCF function ──HEC (Bearer)──> Falcon NG-SIEM
                                   (CLS Function Processing)        parser + detections
```

| Folder | What |
|---|---|
| [`ingestion/terraform`](ingestion/terraform) | CLS logset/topic/index, CloudAudit track, SCF forwarder |
| [`parser`](parser) | `tencent-cloud-cloudaudit` NG-SIEM parser with test cases and samples |
| [`detections`](detections) | Seven starter rules with MITRE ATT&CK mapping |
| [`tools`](tools) | `scf_invoke.py` (egress test), `cost_estimate.py` (cost simulation), `validate_content.py` (CI checks) |
| [`docs`](docs) | [Deploy](docs/deploy.md), [cost estimate](docs/cost.md), [troubleshooting](docs/troubleshooting.md) |
| [`mssp`](mssp) | Partner / MSSP-owned ingestion: cross-account design and Tencent cost (documented, not yet tested) |

## Status

| Part | State |
|---|---|
| Ingestion (CLS → SCF → HEC) | Tested end to end on ap-singapore, 2026-12 |
| CloudAudit → CLS track | Terraform written; not yet tested live (the tracking set needs a verified account) |
| Parser | 0.2.0: built from real CloudAudit event detail (`eventVersion` 2), test cases from sanitized real events |
| Detections | 3 checked against real event shapes (`test`), 4 `experimental` |

Contributions with more real (sanitized) CloudAudit samples, especially CAM and VPC write calls, are the most useful thing you can add.

## Quick start

See [docs/deploy.md](docs/deploy.md). Short version: create the HEC connection with this parser, `terraform apply`,
enable CLS Function Processing in the console, run the egress test.

## CloudAudit event format

What the parser expects (from real events):

- camelCase fields: `eventName`, `eventSource`, `eventRegion`, `resourceType`, `actionType` (`Read`/`Write`),
  `eventType` (`ApiCall`/`ConsoleCall`), `sourceIPAddress`, `userAgent`.
- `eventTime` is epoch seconds.
- `errorCode` is a string: `"0"` on success, e.g. `"11008"` when the caller is not authorized.
- `userIdentity.type` is `Root` or `CAMUser`.
- `userIdentity.sessionContext`, `requestParameters`, `responseElements` and `resources` are JSON **strings**,
  sometimes encoded twice. The parser unpacks `sessionContext` (e.g. `MFAUsed` on `ConsoleLogin`) and `requestParameters`.

## Notes

- The HEC key is stored in the function's environment variables. Use Tencent Secrets Manager for production.
- CloudAudit's default retention and track limits apply; one track per account is enough for this design.

## License

Apache 2.0. Community project, not an official CrowdStrike or Tencent Cloud product. See [NOTICE](NOTICE).
