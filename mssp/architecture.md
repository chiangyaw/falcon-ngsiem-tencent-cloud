# How MSSP-owned ingestion works

> **Not tested end to end across two accounts.** This design follows the Tencent Cloud documentation
> linked below (read 2026-12-30). Validate it in a pilot before you rely on it.

```
Customer Tencent account                       MSSP Tencent account                           Customer's Falcon console
┌───────────────────────────────────────┐      ┌──────────────────────────────────────────┐   (managed by the MSSP)
│ CloudAudit track                      │      │                                          │
│   └─> CLS topic "audit-relay"         │      │ CLS topic cust-a ─> SCF cust-a ── HEC ───┼─> NG-SIEM: parser + detections
│       (1-day retention, no index)     │      │      ▲            (Function Processing)  │
│         └─ cross-account forwarding ──┼──────┼──────┘                                   │
│            (Ship to CLS or Data       │ role │  CAM role trusted by the customer        │
│             Processing)               │ ARN +│  account, CLS as service carrier,        │
└───────────────────────────────────────┘ ext. │  cls:UploadLog on topic cust-a only      │
                                          ID   └──────────────────────────────────────────┘
```

## Why the extra hop in the customer account

A CloudAudit tracking set ships to a CLS topic. Tencent documents cross-account tracking sets only for
**Tencent Cloud Organizations**: the organization admin account collects logs from its member accounts
([cross-account log delivery for group accounts](https://www.tencentcloud.com/document/product/1021/76482)).
An MSSP and its customers are normally separate, unrelated accounts, so the customer ships to a topic in
its own account first. CLS then forwards that topic to the MSSP's account, which Tencent documents for
unrelated root accounts.

## Cross-account forwarding: two documented options

| | Ship to CLS | Data Processing |
|---|---|---|
| What it does | Delivers logs from a topic to a topic in another account or region | Processes logs and writes the output to a fixed topic, optionally in another root account |
| Cross-region | Supported | Not supported: keep both topics in the same region |
| Access | **Allowlist: request it with a Tencent Cloud ticket** | No allowlist mentioned |
| Latency | ≤ 500 ms | Not stated |
| Limits | 50 tasks per account, 50 source topics per task, no loops (A → B → A) | See the CLS limits page |
| Billing | Not stated on the page: confirm with Tencent | Processing charged to the customer account; write traffic charged to the MSSP account |
| Reference | [Ship to CLS (cross-account and cross-region)](https://www.tencentcloud.com/document/product/614/80805) | [Data Processing limits](https://www.tencentcloud.com/document/product/614/67234) ("Cross-account is supported. Cross-region is not supported yet."), [setup steps (Chinese)](https://cloud.tencent.com/document/product/614/63940) |

Both only forward logs written **after** the task is created. Delivered logs keep the source format, which is
what the [parser](../parser/tencent-cloud-cloudaudit.yaml) expects. Use Data Processing with no
transformation (pass-through) so the events reach Falcon unchanged.

Fallback if neither option is available in your region: a Kafka-protocol subscription between accounts
([Synchronizing logs across accounts via Kafka data subscription](https://www.tencentcloud.com/document/product/614/69239)).

## Cross-account authorization (both options)

Per the Tencent pages above, the account that **owns the target topic** (the MSSP) creates the role:

1. **MSSP:** in CAM, create a policy that allows `cam:GetRole`, `cam:GetPolicy` and
   `cam:ListAttachedRolePolicies`, plus `cls:UploadLog` and `cls:DescribeTopics` **on that customer's topic
   only**.
2. **MSSP:** create a role with **Tencent Cloud account** as the carrier and **Other root account** as the
   type. Enter the customer's account ID, turn on verification, and set an **external ID** (unique per
   customer).
3. **MSSP:** attach the policy, then add the **CLS service** (`cls.cloud.tencent.com`) as a second carrier of
   the role.
4. **MSSP → customer:** send the role ARN (`qcs::cam::uin/<MSSP account ID>:roleName/<role name>`), the
   external ID, the region, and the target topic.
5. **Customer:** enter the role ARN and external ID when creating the forwarding task. Extra spaces make
   verification fail.

## Onboarding a customer

1. **MSSP, Falcon console:** create the customer's HEC connection with the
   [`tencent-cloud-cloudaudit`](../parser/tencent-cloud-cloudaudit.yaml) parser, and import the
   [detections](../detections).
2. **MSSP, Tencent account:** deploy [`ingestion/terraform`](../ingestion/terraform) for the customer, in the
   customer's region:
   ```hcl
   name_prefix        = "cust-a"
   create_audit_track = false          # the track lives in the customer account
   falcon_hec_url     = "https://<customer-a-connection>.ingest.<cloud>.crowdstrike.com/services/collector"
   tags               = { tenant = "cust-a" }
   ```
   Use a separate Terraform state (or workspace) per customer. Turn on CLS Function Processing for the topic
   ([deploy step 4](../docs/deploy.md#4-enable-cls-function-processing-console)), then create the CAM role
   (see above).
3. **Customer, Tencent account:** create a CLS logset and topic (1-day retention, no index), then a CloudAudit
   tracking set that ships to it
   ([Shipping logs with a tracking set](https://www.tencentcloud.com/document/product/1021/42145)).
4. **Customer:** create the forwarding task (Ship to CLS or Data Processing) from that topic to the MSSP
   topic, using the role ARN and external ID.
5. **MSSP:** run the [egress test](../docs/deploy.md#5-verify), then check events arrive:
   `#Vendor="tencent" #event.module="cloudaudit" | groupBy(cloud.account.id)`. The first tracking-set
   shipment starts about 10 minutes after the track is created.

## Off-boarding

1. Customer deletes the forwarding task, the tracking set and the relay topic.
2. MSSP deletes the CAM role, turns off Function Processing, runs `terraform destroy` for that customer, and
   deletes the customer's HEC connection.

## Responsibilities

| Task | Customer | MSSP |
|---|---|---|
| CloudAudit tracking set and relay topic | **Owns** | Advises |
| Cross-account forwarding task (and allowlist ticket, if Ship to CLS) | **Owns** | Provides role ARN, external ID, topic |
| CAM role for cross-account writes | — | **Owns** |
| CLS topic and SCF function: deploy, patch, monitor | — | **Owns** |
| HEC connection, parser, detections in the Falcon console | — | **Owns** |
| HEC key rotation | — | **Owns** |
| Tencent bill | Relay topic and forwarding | MSSP topic and SCF (see [cost.md](cost.md)) |

## Security

- **One CAM role, one external ID and one HEC key per customer.** Never share them between customers.
- Scope each role's `cls:UploadLog` to that customer's topic, so one customer cannot write into another's.
- Store HEC keys in **Tencent Secrets Manager (SSM)** rather than function environment variables, and limit who
  can read function configuration in the MSSP account.
- **Tag every resource** with `tenant` and use tag-based CAM policies so operators only reach the customers
  they serve. Tags also split the MSSP's Tencent bill per customer.
- The customer's audit logs leave its account for the MSSP's. Record this, and the region, in the contract.
- **Monitor** SCF errors per function and alert when a customer's events stop arriving in Falcon.

## References (read 2026-12-30)

- CloudAudit: [Shipping logs with a tracking set](https://www.tencentcloud.com/document/product/1021/42145),
  [Cross-account log delivery for group accounts](https://www.tencentcloud.com/document/product/1021/76482),
  [CreateAuditTrack](https://www.tencentcloud.com/document/product/1021/45906)
- CLS: [Ship to CLS (cross-account and cross-region)](https://www.tencentcloud.com/document/product/614/80805),
  [Data Processing limits](https://www.tencentcloud.com/document/product/614/67234),
  [Data Processing cross-account output (Chinese)](https://cloud.tencent.com/document/product/614/63940),
  [Kafka data subscription across accounts](https://www.tencentcloud.com/document/product/614/69239)
