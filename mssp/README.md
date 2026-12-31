# Partner / MSSP-owned ingestion

The main guide ([`docs/deploy.md`](../docs/deploy.md)) assumes the **customer** runs the whole pipeline in their
own Tencent Cloud account. This folder covers the case where a **partner or MSSP already manages the
customer's Falcon console** and also **owns the Tencent Cloud ingestion infrastructure**: the CLS topics that
receive the logs, the SCF forwarders, the Falcon HEC keys, and most of the Tencent bill.

| File | What |
|---|---|
| [architecture.md](architecture.md) | How it works, cross-account authorization, onboarding and off-boarding, responsibilities, security |
| [cost.md](cost.md) | Tencent Cloud cost, split between the customer and the MSSP |

![Partner / MSSP-owned ingestion: customer accounts forward logs cross-account to per-customer CLS topics and SCF functions in the MSSP account, then to each customer's Falcon Next-Gen SIEM](../docs/images/mssp-architecture.png)

The customer keeps a small footprint: one CloudAudit track, one short-retention CLS topic, and a
cross-account forwarding task. No functions and no Falcon keys.

> **Status: based on Tencent Cloud documentation, not tested end to end across two accounts.**
> Every step links to the Tencent Cloud page it relies on (read 2026-12-30). The pipeline from the MSSP's
> CLS topic to Falcon is the same one proven in [`docs/deploy.md`](../docs/deploy.md). The cross-account hop
> is not. Please open an issue with your results if you run it.
>
> Community guidance, not an official CrowdStrike or Tencent Cloud offering.
