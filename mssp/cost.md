# Tencent Cloud cost for MSSP-owned ingestion

> **Disclaimer: this is a simulation, not a quote.** Tencent Cloud pay-as-you-go **list prices for
> ap-singapore**, read on **2026-12-30**. Real cost varies by **region**, **data volume**, event size,
> retention, discounts and taxes. Only Tencent Cloud cost is covered. Unit prices and assumptions are in
> [`docs/cost.md`](../docs/cost.md). The design itself is
> [not yet tested end to end](architecture.md).

## Who pays

| Item | Paid by |
|---|---|
| CloudAudit (free) | Customer |
| Relay topic: CLS write, 1-day storage, partition, requests | Customer |
| Cross-account forwarding: Data Processing | Customer (about USD 0.032/GB) |
| Cross-account forwarding: Ship to CLS | **Not stated by Tencent: confirm before you quote** |
| MSSP topic: CLS write (including the cross-account write), index, storage, partition, requests | MSSP |
| SCF basic package, invocations, compute, egress to Falcon | MSSP |

## Per customer (Data Processing forwarding)

| Customer size | Events/day | GB/month | Customer account | MSSP account |
|---|---:|---:|---:|---:|
| Small | 20,000 | ~1.1 | ~USD 0.30 | ~USD 2 |
| Medium | 250,000 | ~14 | ~USD 1.40 | ~USD 6 |
| Large | 2,000,000 | ~114 | ~USD 9.50 | ~USD 34 |

```sh
python3 tools/cost_estimate.py --mssp
python3 tools/cost_estimate.py --mssp --events-per-day 250000
```

## Across the MSSP

The MSSP's side grows linearly with the number of customers, since each one has its own topic and function:

| Customers | Events/day each | MSSP account cost/month |
|---:|---:|---:|
| 10 | 250,000 | ~USD 58 |
| 50 | 250,000 | ~USD 292 |

## A simple recharge basis for the MSSP side

- **Fixed per customer:** about **USD 2/month**, covering the SCF basic package and the CLS partition.
- **Plus per GB:** about **USD 0.27/GB**, covering CLS write (0.032), index (0.066), 7 days of storage
  (~0.034) and egress to Falcon (~0.138). Without the CLS index, about **USD 0.19/GB**.

Use each customer's measured GB/month (from the MSSP topic's statistics after a week) for the per-GB part.

## Keeping it down

- Turn off the CLS index on the MSSP topic unless the MSSP searches in CLS; Falcon is the search tool.
- Keep the customer's relay topic at 1 day with no index, and the MSSP topic at 7 days.
- Ask customers whether a write-only tracking set (`Write`) is enough. Read events are usually most of the volume.
