#!/usr/bin/env python3
"""
cost_estimate.py: rough monthly Tencent Cloud cost for this pipeline.

SIMULATION ONLY. Unit prices are Tencent Cloud pay-as-you-go list prices for
ap-singapore, read from the public price pages on 2026-12-30. Prices differ by
region and change over time; discounts, taxes, and Falcon NG-SIEM licensing are
not included. Check the Tencent Cloud price calculator for your region.

Usage:
  python3 tools/cost_estimate.py                           # built-in scenarios
  python3 tools/cost_estimate.py --events-per-day 250000   # your own volume
  python3 tools/cost_estimate.py --events-per-day 250000 --avg-event-kb 2 --retention-days 7 --accounts 1
"""

import argparse

# ap-singapore list prices, USD (CLS: tencentcloud.com/document/product/614/37510,
# SCF: /583/12281 and /583/12282, CloudAudit: tencentcloud.com/products/cloudaudit)
PRICE = {
    "cls_write_gb": 0.032,          # log write traffic
    "cls_index_gb": 0.066,          # STANDARD index traffic
    "cls_storage_gb_day": 0.00243,  # standard log storage
    "cls_index_storage_gb_day": 0.00243,
    "cls_partition_day": 0.007,
    "cls_requests_million": 0.028,
    "scf_invocations_10k": 0.002,
    "scf_gbs": 0.0000167,
    "scf_egress_gb": 0.1203,        # public network outbound traffic
    "scf_basic_package_day": 0.06,  # charged after the first 3 months of SCF use
    "cls_processing_gb": 0.032,     # CLS data processing (MSSP model, customer side)
}
SCF_PKG = {"invocations": 500_000, "gbs": 100_000, "egress_gb": 2}  # included in the basic package
DAYS = 30

SCENARIOS = [
    ("Small (single account, light use)", 20_000),
    ("Medium (busy account, automation)", 250_000),
    ("Large (many teams, heavy automation)", 2_000_000),
]


def estimate(events_per_day, avg_event_kb=2.0, retention_days=7, accounts=1,
             mem_gb=0.125, avg_ms=300, events_per_invocation=None, index=True):
    ev_month = events_per_day * DAYS * accounts
    gb_month = ev_month * avg_event_kb / 1024 / 1024
    stored_gb = events_per_day * accounts * avg_event_kb / 1024 / 1024 * retention_days

    # CLS delivers batches to SCF; one invocation per ~60 s batch window per topic,
    # or per 100 events, whichever comes first.
    if events_per_invocation is None:
        per_window = max(1.0, events_per_day / 1440)
        events_per_invocation = min(100.0, per_window)
    invocations = ev_month / events_per_invocation
    gbs = invocations * mem_gb * (avg_ms / 1000)
    egress_gb = gb_month * 1.15  # HEC JSON envelope adds ~15%

    c = {}
    c["CLS write"] = gb_month * PRICE["cls_write_gb"]
    c["CLS index"] = gb_month * PRICE["cls_index_gb"] if index else 0.0
    c["CLS storage"] = stored_gb * (PRICE["cls_storage_gb_day"] + (PRICE["cls_index_storage_gb_day"] if index else 0)) * DAYS
    c["CLS partitions"] = accounts * PRICE["cls_partition_day"] * DAYS
    c["CLS requests"] = (ev_month / 1_000_000) * PRICE["cls_requests_million"]
    c["SCF base package"] = PRICE["scf_basic_package_day"] * DAYS * accounts
    c["SCF invocations"] = max(0.0, invocations - SCF_PKG["invocations"] * accounts) / 10_000 * PRICE["scf_invocations_10k"]
    c["SCF compute"] = max(0.0, gbs - SCF_PKG["gbs"] * accounts) * PRICE["scf_gbs"]
    c["SCF egress to Falcon"] = max(0.0, egress_gb - SCF_PKG["egress_gb"] * accounts) * PRICE["scf_egress_gb"]
    c["CloudAudit"] = 0.0
    return {"events_month": ev_month, "gb_month": gb_month, "invocations": invocations,
            "costs": c, "total": sum(c.values())}


def estimate_customer_side(events_per_day, avg_event_kb=2.0, retention_days=1, processing=True):
    """MSSP model: the customer's own small CLS topic (no index) that forwards to the MSSP."""
    ev_month = events_per_day * DAYS
    gb_month = ev_month * avg_event_kb / 1024 / 1024
    stored_gb = events_per_day * avg_event_kb / 1024 / 1024 * retention_days
    c = {}
    c["CLS write"] = gb_month * PRICE["cls_write_gb"]
    c["CLS storage"] = stored_gb * PRICE["cls_storage_gb_day"] * DAYS
    c["CLS partitions"] = PRICE["cls_partition_day"] * DAYS
    c["CLS requests"] = (ev_month / 1_000_000) * PRICE["cls_requests_million"]
    c["CLS data processing"] = gb_month * PRICE["cls_processing_gb"] if processing else 0.0
    c["CloudAudit"] = 0.0
    return {"events_month": ev_month, "gb_month": gb_month, "invocations": 0,
            "costs": c, "total": sum(c.values())}


def show(title, r):
    print(f"\n{title}")
    print(f"  {r['events_month']:,.0f} events/month, {r['gb_month']:.2f} GB/month, "
          f"{r['invocations']:,.0f} SCF invocations/month")
    for k, v in r["costs"].items():
        print(f"    {k:<22} USD {v:8.2f}")
    print(f"    {'TOTAL':<22} USD {r['total']:8.2f} /month")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--events-per-day", type=int)
    ap.add_argument("--avg-event-kb", type=float, default=2.0)
    ap.add_argument("--retention-days", type=int, default=7)
    ap.add_argument("--accounts", type=int, default=1, help="Tencent accounts, each with its own pipeline")
    ap.add_argument("--no-index", action="store_true", help="disable the CLS index (saves index cost; no CLS search)")
    ap.add_argument("--mssp", action="store_true",
                    help="MSSP model: show the customer-side relay topic and the MSSP-side pipeline separately")
    a = ap.parse_args()
    print("SIMULATION ONLY: ap-singapore list prices, 2026-12-30. Varies by region and volume.")
    if a.mssp:
        for title, epd in ([(f"Custom", a.events_per_day)] if a.events_per_day else SCENARIOS):
            show(f"{title}: {epd:,} events/day - CUSTOMER account (relay topic, Data Processing)",
                 estimate_customer_side(epd, a.avg_event_kb))
            show(f"{title}: {epd:,} events/day - MSSP account (topic + SCF, per customer)",
                 estimate(epd, a.avg_event_kb, a.retention_days, 1, index=not a.no_index))
    elif a.events_per_day:
        show(f"Custom: {a.events_per_day:,} events/day x {a.accounts} account(s)",
             estimate(a.events_per_day, a.avg_event_kb, a.retention_days, a.accounts, index=not a.no_index))
    else:
        for title, epd in SCENARIOS:
            show(f"{title}: {epd:,} events/day", estimate(epd))


if __name__ == "__main__":
    main()
