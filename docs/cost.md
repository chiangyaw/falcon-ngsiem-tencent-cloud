# Cost estimate

> **Disclaimer: this is a simulation, not a quote.** Figures use Tencent Cloud pay-as-you-go **list prices for
> ap-singapore**, read from Tencent's public price pages on **2026-12-30**. Your cost will differ by **region**,
> **data volume**, event size, retention, discounts, taxes, and future price changes. Falcon Next-Gen SIEM
> licensing is **not** included. Confirm with the
> [Tencent Cloud price calculator](https://buy.tencentcloud.com/price/cls/calculator) and your CrowdStrike account team.

## What you pay for

| Component | Billed by | Unit price (ap-singapore) | Notes |
|---|---|---|---|
| CloudAudit | — | free | Tencent: "CloudAudit is currently free of charge" |
| CLS log write | GB written | USD 0.032/GB | Every audit event lands here first |
| CLS index | GB indexed | USD 0.066/GB | Optional. Lets you search in CLS; not needed for Falcon. Turn off to save ~40% of the CLS cost |
| CLS storage | GB × day | USD 0.00243/GB/day (log) + same for index | 7-day retention by default |
| CLS partition | partition × day | USD 0.007/partition/day | One partition is enough for most accounts |
| CLS requests | million requests | USD 0.028/million | Small |
| SCF basic package | day | USD 0.06/day (~USD 1.80/month) | Charged after the first 3 months of SCF use. Includes 500k invocations, 100k GBs, 2 GB egress per month |
| SCF invocations | 10k calls | USD 0.002/10k | Beyond the package |
| SCF compute | GB-second | USD 0.0000167/GBs | 128 MB, ~0.3 s per batch |
| SCF egress to Falcon | GB sent | USD 0.1203/GB | Beyond the 2 GB in the package. Biggest item at volume |

The SCF free tier (months 1–3) is ignored, so the numbers reflect steady state.

## Sample scenarios (one Tencent account, 2 KB average event, 7-day CLS retention)

| Scenario | Events/day | GB/month | Tencent cost/month |
|---|---:|---:|---:|
| Small: one account, light use | 20,000 | ~1.1 | **~USD 2** |
| Medium: busy account with automation | 250,000 | ~14 | **~USD 6** |
| Large: many teams, heavy automation | 2,000,000 | ~114 | **~USD 34** |

Breakdown for the medium scenario:

| Item | USD/month |
|---|---:|
| CLS write | 0.46 |
| CLS index | 0.94 |
| CLS storage | 0.49 |
| CLS partition | 0.21 |
| CLS requests | 0.21 |
| SCF basic package | 1.80 |
| SCF invocations / compute | 0.00 (inside the package) |
| SCF egress to Falcon | 1.74 |
| **Total** | **~5.85** |

Event size varies (console events with session context are larger than plain API calls). Measure yours: in
CLS, check the topic's daily write volume after a week.

## Run your own numbers

```sh
python3 tools/cost_estimate.py --events-per-day 250000 --avg-event-kb 2 --retention-days 7
python3 tools/cost_estimate.py --events-per-day 250000 --no-index     # without the CLS index
python3 tools/cost_estimate.py --events-per-day 50000 --accounts 10   # ten accounts, one pipeline each
```

The script holds the unit prices at the top. Replace them with your region's prices for a better estimate.

## Ways to cut cost

- **Turn off the CLS index** if nobody searches in CLS. Falcon is the search tool.
- **Keep CLS retention short** (7 days is the minimum). Falcon holds the long-term copy.
- **Record write events only** (`audit_action_type = "Write"`). Reads are usually the bulk of CloudAudit volume.
  You lose read-based detections, such as the denied-API burst rule, so decide per environment.

## Falcon side

Data ingested into Next-Gen SIEM counts toward your Falcon NG-SIEM licence. A simple sizing number is the
**GB/month** column above. Ask your CrowdStrike account team how it maps to your licence.
