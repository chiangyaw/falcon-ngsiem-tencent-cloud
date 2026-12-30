#!/usr/bin/env python3
"""
scf_invoke.py: invoke an SCF function synchronously and print its return value
and log tail. Standard library only.

Usage:
  export TENCENTCLOUD_SECRET_ID=... TENCENTCLOUD_SECRET_KEY=...
  python3 tools/scf_invoke.py --region ap-singapore --function falcon-ngsiem-cls-to-falcon --egress-test

  --egress-test  sends {"egress_test": true}: the function POSTs one marker event to Falcon
  --event FILE   sends the JSON in FILE instead
"""

import argparse
import datetime
import hashlib
import hmac
import http.client
import json
import os
import sys
import time


def require_env(key):
    val = os.environ.get(key, "")
    if not val:
        sys.exit(f"ERROR: {key} not set")
    return val


SECRET_ID = require_env("TENCENTCLOUD_SECRET_ID")
SECRET_KEY = require_env("TENCENTCLOUD_SECRET_KEY")
REGION = os.environ.get("TENCENTCLOUD_REGION", "")
HEC_KEY = os.environ.get("FALCON_HEC_API_KEY", "")


def scf_api(action, payload):
    service, host, version = "scf", "scf.tencentcloudapi.com", "2018-04-16"
    ct = "application/json; charset=utf-8"
    ts = int(time.time())
    date = datetime.datetime.fromtimestamp(ts, datetime.timezone.utc).strftime("%Y-%m-%d")
    body = json.dumps(payload, separators=(",", ":"))
    canon = "\n".join([
        "POST", "/", "",
        f"content-type:{ct}\nhost:{host}\n",
        "content-type;host",
        hashlib.sha256(body.encode()).hexdigest(),
    ])
    scope = f"{date}/{service}/tc3_request"
    s2s = "\n".join(["TC3-HMAC-SHA256", str(ts), scope,
                     hashlib.sha256(canon.encode()).hexdigest()])

    def h(key, msg):
        return hmac.new(key, msg.encode(), hashlib.sha256).digest()

    sk = h(h(h(("TC3" + SECRET_KEY).encode(), date), service), "tc3_request")
    sig = hmac.new(sk, s2s.encode(), hashlib.sha256).hexdigest()
    headers = {
        "Host": host, "Content-Type": ct,
        "X-TC-Action": action, "X-TC-Version": version,
        "X-TC-Timestamp": str(ts), "X-TC-Region": REGION,
        "Authorization": (f"TC3-HMAC-SHA256 Credential={SECRET_ID}/{scope}, "
                          f"SignedHeaders=content-type;host, Signature={sig}"),
    }
    conn = http.client.HTTPSConnection(host, timeout=120)
    conn.request("POST", "/", body=body.encode(), headers=headers)
    raw = conn.getresponse().read().decode()
    conn.close()
    resp = json.loads(raw).get("Response", {})
    if "Error" in resp:
        e = resp["Error"]
        raise RuntimeError(f"SCF {action}: {e['Code']} - {e['Message']}")
    return resp


def scrub(text):
    return text.replace(HEC_KEY, "***") if HEC_KEY else text


def main():
    global REGION
    ap = argparse.ArgumentParser(description="Invoke an SCF function synchronously")
    ap.add_argument("--region", default=REGION, required=not REGION)
    ap.add_argument("--function", required=True)
    ap.add_argument("--namespace", default="default")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--egress-test", action="store_true")
    g.add_argument("--event")
    args = ap.parse_args()

    REGION = args.region
    if args.egress_test:
        event = {"egress_test": True}
    else:
        with open(args.event) as f:
            event = json.load(f)
    r = scf_api("Invoke", {
        "FunctionName": args.function,
        "Namespace": args.namespace,
        "InvocationType": "RequestResponse",
        "ClientContext": json.dumps(event),
        "LogType": "Tail",
    })
    res = r.get("Result", {})
    print(f"RequestId : {res.get('FunctionRequestId')}")
    print(f"InvokeResult: {res.get('InvokeResult')}  (0 = success)  Duration: {res.get('Duration')} ms")
    ret = res.get("RetMsg", "")
    try:
        print("Return    :\n" + scrub(json.dumps(json.loads(ret), indent=2)))
    except (json.JSONDecodeError, TypeError):
        print("Return    : " + scrub(str(ret)))
    if res.get("ErrMsg"):
        print("Error     : " + scrub(res["ErrMsg"]))
    if res.get("Log"):
        print("Log tail  :\n" + scrub(res["Log"]))


if __name__ == "__main__":
    main()
