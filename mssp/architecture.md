# How MSSP-owned ingestion works

```
Customer A Tencent account        MSSP Tencent account                                Customer A Falcon console
┌────────────────────┐    ┌──────────────────────────────────────────────┐      (managed by the MSSP)
│ CloudAudit track   ├───>│ CLS topic cust-a ─> SCF cust-a ── HEC key A ─┼────> NG-SIEM: parser + detections
└────────────────────┘    │                                              │
Customer B Tencent account│                                              │      Customer B Falcon console
┌────────────────────┐    │                                              │
│ CloudAudit track   ├───>│ CLS topic cust-b ─> SCF cust-b ── HEC key B ─┼────> NG-SIEM: parser + detections
└────────────────────┘    └──────────────────────────────────────────────┘
```

- **One pipeline per customer** in the MSSP's Tencent account: a CLS logset and topic, and an SCF function,
  all named and tagged for that customer.
- The customer's **CloudAudit track** delivers to that customer's topic in the MSSP account. A track can name a
  destination account (`storage_account_id`, `storage_app_id` on `tencentcloud_audit_track`).
- Each customer's function forwards to **that customer's own HEC connection**, created in the Falcon console
  the MSSP already manages. One key per customer, so one customer's key or fault never affects another.
- Keep each customer's pipeline in the **same region** as the customer's Tencent account.

## Onboarding a customer

1. **MSSP, Falcon console:** create the customer's HEC connection with the
   [`tencent-cloud-cloudaudit`](../parser/tencent-cloud-cloudaudit.yaml) parser, and import the
   [detections](../detections). Note the HEC URL and key.
2. **MSSP, Tencent account:** deploy [`ingestion/terraform`](../ingestion/terraform) once for the customer:
   ```hcl
   name_prefix        = "cust-a"
   create_audit_track = false          # the customer creates the track
   falcon_hec_url     = "https://<customer-a-connection>.ingest.<cloud>.crowdstrike.com/services/collector"
   tags               = { tenant = "cust-a" }
   ```
   Use a separate Terraform state (or workspace) per customer. Enable CLS Function Processing on the new topic
   ([deploy step 4](../docs/deploy.md#4-enable-cls-function-processing-console)). Send the customer the topic ID,
   region, and the MSSP's account ID and AppId.
3. **Customer, Tencent account:** create a CloudAudit track with storage type CLS, pointing at the MSSP's
   account and topic.
4. **MSSP:** run the [egress test](../docs/deploy.md#5-verify), then confirm the customer's events arrive:
   `#Vendor="tencent" #event.module="cloudaudit" | groupBy(cloud.account.id)`.

## Off-boarding

1. Customer deletes the CloudAudit track.
2. MSSP disables Function Processing on the topic, runs `terraform destroy` for that customer, and deletes the
   customer's HEC connection.

## Responsibilities

| Task | Customer | MSSP |
|---|---|---|
| Verify Tencent account identity, enable CloudAudit | **Owns** | Advises |
| Create the CloudAudit track to the MSSP topic | **Owns** | Provides topic ID, region, account |
| CLS topic and SCF function: deploy, patch, monitor | — | **Owns** |
| HEC connection, parser, detections in the Falcon console | — | **Owns** |
| Rotate the HEC key | — | **Owns** |
| Tencent bill for the pipeline | Per contract | **Pays** (recharge to customer) |
| Off-boarding | Deletes the track | Deletes everything else |

## Security

- **One HEC key per customer**, never shared between customers.
- Store HEC keys in **Tencent Secrets Manager (SSM)** instead of function environment variables, and limit who
  can read function configuration in the MSSP account.
- Run Terraform with a **CAM sub-account** limited to CLS, SCF and Tag, with no console access.
- **Tag every resource** with `tenant` and use tag-based CAM policies so operators only reach the customers
  they serve. Tags also split the Tencent bill per customer.
- The customer's audit logs pass through the MSSP's Tencent account. Record this, and the region, in the
  customer contract.
- **Monitor** SCF errors per function, and alert on a customer whose events stop arriving in Falcon.
