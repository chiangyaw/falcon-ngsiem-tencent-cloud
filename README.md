# falcon-ngsiem-tencent-cloud

Send **Tencent Cloud CloudAudit** events to **CrowdStrike Falcon Next-Gen SIEM**, parse them into CPS/ECS fields,
and run starter detections on them.

> **Early release.** The ingestion path is tested. The parser and detections are drafts that have not yet been
> validated against real CloudAudit events. Test in a non-production account first.

```
CloudAudit track ──> CLS topic ──> SCF function ──HEC (Bearer)──> Falcon NG-SIEM
                                   (CLS Function Processing)        parser + detections
```

| Folder | What |
|---|---|
| [`ingestion/terraform`](ingestion/terraform) | CLS logset/topic/index, CloudAudit track, SCF forwarder |
| [`parser`](parser) | `tencent-cloud-cloudaudit` NG-SIEM parser with test cases and samples |
| [`detections`](detections) | Six starter rules with MITRE ATT&CK mapping |
| [`tools`](tools) | `scf_invoke.py` (egress test), `validate_content.py` (CI checks) |
| [`docs`](docs) | [Deploy](docs/deploy.md), [troubleshooting](docs/troubleshooting.md) |

## Status

| Part | State |
|---|---|
| Ingestion (CLS → SCF → HEC) | Tested end to end on ap-singapore, 2026-12 |
| CloudAudit → CLS track | Terraform written, not yet tested |
| Parser | Draft 0.1.0: field names from the CloudAudit API model; to be validated on real CLS-delivered events |
| Detections | Experimental, not yet fired on real events |

Contributions with real (sanitized) CloudAudit samples are the most useful thing you can add.

## Quick start

See [docs/deploy.md](docs/deploy.md). Short version: create the HEC connection with this parser, `terraform apply`,
enable CLS Function Processing in the console, run the egress test.

## Notes

- The HEC key is stored in the function's environment variables. Use Tencent Secrets Manager for production.
- CloudAudit's default retention and track limits apply; one track per account is enough for this design.

## License

Apache 2.0. Community project, not an official CrowdStrike or Tencent Cloud product. See [NOTICE](NOTICE).
