# Partner / MSSP-owned ingestion

The main guide ([`docs/deploy.md`](../docs/deploy.md)) assumes the **customer** runs the ingestion pipeline in
their own Tencent Cloud account. This folder covers the case where a **partner or MSSP already manages the
customer's Falcon console** and also **owns the Tencent Cloud ingestion infrastructure**: the CLS topics, the
SCF forwarders, and the Tencent bill for them.

| File | What |
|---|---|
| [architecture.md](architecture.md) | How it works, onboarding and off-boarding, responsibilities, security |
| [cost.md](cost.md) | Tencent Cloud cost per customer and for the MSSP as a whole |

The customer's only Tencent task is one CloudAudit track that sends its audit events to the MSSP.
Everything after that, through to the customer's Falcon console, is run by the MSSP.

> Community guidance, not an official CrowdStrike or Tencent Cloud offering.
