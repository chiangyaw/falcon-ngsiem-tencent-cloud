# Troubleshooting

Lessons from building and testing this pipeline.

| Symptom | Cause | Fix |
|---|---|---|
| Events land with `@error=true`, "The event was filtered out by the parser" | Connection uses `aws-generic` | Attach `tencent-cloud-cloudaudit` |
| HEC returns an empty reply / connection closed | Wrong auth scheme: `Authorization: Splunk <key>` | Use `Authorization: Bearer <key>` |
| CLS native "Splunk delivery" fails verification | It only sends `Splunk` auth | Use the SCF forwarder (this repo) |
| Function never runs | CLS Function Processing exists but is **disabled** | Turn the toggle on (deploy step 4) |
| `CreateDeliverCloudFunction` → `InternalError.BindTrigger` | Seen on two separate accounts | Create the delivery in the console |
| Old events never arrive after enabling the delivery | CLS forwards only new logs | Generate fresh events |
| `FailedOperation: role not exist` on audit track create | CloudAudit service role not authorized | Open the CloudAudit console and accept the service authorization |
| `UnauthorizedOperation (cloudaudit:CreateAuditTrack)` | Deployer has no CloudAudit write policy | Attach `QcloudAuditFullAccess` |
| `ResourceNotFound.Role` on SCF create | `SCF_QcsRole` missing | Open the SCF console once |
| SCF log shows `HEC HTTP 0 ... RemoteDisconnected` | Network path from SCF | Run the egress test; check the URL ends in `/services/collector` |

Falcon publishes no ingest IP ranges and the HEC endpoint has no source-IP allowlist, so no Falcon-side network change is needed.
