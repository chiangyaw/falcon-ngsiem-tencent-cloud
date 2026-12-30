# Deploy

Tencent Cloud CloudAudit → CLS topic → SCF (CLS Function Processing) → Falcon NG-SIEM HEC.

## 1. Falcon: create the HEC connection

1. Next-Gen SIEM → Data onboarding → **Add connection** → HEC / HTTP Event Connector.
2. Parser: upload [`parser/tencent-cloud-cloudaudit.yaml`](../parser/tencent-cloud-cloudaudit.yaml) as a custom parser first
   (Next-Gen SIEM → Parsers → Import), then select it here. Don't use `aws-generic`: it drops these events.
3. Save, then **Generate API key**. Copy the API URL and key. The ingest URL is
   `https://<connection-id>.ingest.<cloud>.crowdstrike.com/services/collector`.

## 2. Tencent Cloud: account and deployer

1. Identity verification and a payment method on the main account. CloudAudit tracking sets require a verified account.
2. Open the CLS, SCF and CloudAudit consoles once each to activate them. Opening SCF creates `SCF_QcsRole`.
   In CloudAudit, accept the **service authorization** prompt (it creates CloudAudit's service role).
   Without it, creating the track fails with `FailedOperation: role not exist`.
3. CAM → Users → **Create User**, programmatic access only. Attach
   `QcloudCLSFullAccess`, `QcloudSCFFullAccess`, `QcloudAuditFullAccess`, `QcloudTagFullAccess`.
   Never use the main account's API key.

## 3. Terraform

```sh
export TENCENTCLOUD_SECRET_ID=...  TENCENTCLOUD_SECRET_KEY=...
export TF_VAR_falcon_hec_api_key=...
cd ingestion/terraform
cp terraform.tfvars.example terraform.tfvars   # set region and falcon_hec_url
terraform init
terraform apply
```

Creates: CLS logset and topic (with index), a CloudAudit track delivering to the topic, and the SCF function.

## 4. Enable CLS Function Processing (console)

Terraform can't create this link, and the API call (`CreateDeliverCloudFunction`) returned
`InternalError.BindTrigger` in testing. Use the console:

CLS → Log Topic → `falcon-ngsiem-cloudaudit` → **Function Processing** → Create →
namespace `default`, function `falcon-ngsiem-cls-to-falcon`, version `$LATEST` → Save.
**Check the toggle shows enabled.** A created-but-disabled delivery forwards nothing.

CLS forwards only logs written after the delivery is enabled.

## 5. Verify

1. Egress test (proves the function reaches Falcon):
   ```sh
   python3 tools/scf_invoke.py --region ap-singapore --function falcon-ngsiem-cls-to-falcon --egress-test
   ```
   Expect `egress_test_status: 200`. In NG-SIEM: `#source="tencent-scf-egress-test"`.
2. Generate an audit event, e.g. `DescribeInstances` in the CVM console, then after 2–5 minutes:
   ```
   #Vendor="tencent" #event.module="cloudaudit" | head(20)
   ```
   No events: check the delivery is enabled (step 4), then SCF → function → **Log query**.

## Teardown

Delete the Function Processing delivery in the CLS console, then `terraform destroy`. Delete the HEC connection in Falcon.
