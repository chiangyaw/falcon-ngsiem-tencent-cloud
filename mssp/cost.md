# Tencent Cloud cost for MSSP-owned ingestion

> **Disclaimer: this is a simulation, not a quote.** Tencent Cloud pay-as-you-go **list prices for
> ap-singapore**, read on **2026-12-30**. Real cost varies by **region**, **data volume**, event size,
> retention, discounts and taxes. Only Tencent Cloud cost is covered. Unit prices and assumptions are in
> [`docs/cost.md`](../docs/cost.md); re-run with [`tools/cost_estimate.py`](../tools/cost_estimate.py).

## Who pays

| Item | Paid by |
|---|---|
| CloudAudit (free) | Customer's account |
| CLS write, index, storage, partitions, requests | MSSP |
| SCF basic package, invocations, compute, egress to Falcon | MSSP |

The MSSP recharges the customer in whatever way its contract says. The `tenant` tag splits the bill.

## Per customer

Each customer has its own pipeline, so cost grows linearly with the number of customers.

| Customer size | Events/day | GB/month | Tencent cost/month |
|---|---:|---:|---:|
| Small | 20,000 | ~1.1 | ~USD 2 |
| Medium | 250,000 | ~14 | ~USD 6 |
| Large | 2,000,000 | ~114 | ~USD 34 |

## Across the MSSP

| Customers | Events/day each | Tencent cost/month |
|---:|---:|---:|
| 10 | 250,000 | ~USD 58 |
| 50 | 250,000 | ~USD 292 |

```sh
python3 tools/cost_estimate.py --events-per-day 250000 --accounts 10
```

For a medium customer the monthly cost splits roughly into the SCF basic package (~USD 1.80), egress to
Falcon (~USD 1.74) and CLS (~USD 2.30). Small customers are mostly the fixed SCF package.

## A simple recharge basis

- **Fixed per customer:** about **USD 2/month**, covering the SCF basic package and the CLS partition.
- **Plus per GB:** about **USD 0.27/GB**, covering CLS write (0.032), index (0.066), 7 days of storage
  (~0.034) and egress to Falcon (~0.138). Without the CLS index, about **USD 0.19/GB**.

Use each customer's measured GB/month (CLS topic statistics after a week) for the per-GB part.

## Keeping it down

- Turn off the CLS index unless the MSSP searches in CLS; Falcon is the search tool.
- Keep CLS retention at 7 days.
- Ask customers whether a write-only track (`Write`) is enough. Read events are usually most of the volume.
