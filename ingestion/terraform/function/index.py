"""
index.py: SCF handler. CLS Function Processing -> Falcon NG-SIEM HEC.

CLS event:   {"clslogs": {"data": "<base64(gzip(json))>"}}
  decoded:   {"topic_id", "topic_name", "records": [{"timestamp": <us>, "content": "<log line>"}]}
Egress test: {"egress_test": true}  -> POSTs one marker event and returns the HEC status.
Invoke it once after deploy to prove the function can reach Falcon before relying on the trigger.

Env: FALCON_HEC_URL (full ingest URL, .../services/collector), FALCON_HEC_API_KEY.
Never logs the API key or event payloads; logs HTTP status and counts only.
"""

import base64
import gzip
import json
import os
import time
import urllib.error
import urllib.request

HEC_URL = os.environ.get("FALCON_HEC_URL", "")
HEC_KEY = os.environ.get("FALCON_HEC_API_KEY", "")
USER_AGENT = "falcon-ngsiem-tencent-cloud/1.0"
SOURCE = "tencent-cloudaudit"
MAX_BATCH_BYTES = 8 * 1024 * 1024
RETRY_STATUS = {429, 500, 502, 503, 504}


def _post(lines):
    body = "\n".join(lines).encode("utf-8")
    last = None
    for attempt in range(3):
        req = urllib.request.Request(
            HEC_URL, data=body, method="POST",
            headers={"Authorization": f"Bearer {HEC_KEY}", "Content-Type": "application/json",
                     "User-Agent": USER_AGENT},
        )
        try:
            with urllib.request.urlopen(req, timeout=35) as r:
                return r.status, r.read(300).decode(errors="replace")
        except urllib.error.HTTPError as e:
            last = (e.code, e.read(300).decode(errors="replace"))
            if e.code not in RETRY_STATUS:
                return last
        except Exception as e:  # network errors: DNS, TLS, reset
            last = (0, f"{type(e).__name__}: {e}")
        time.sleep(2 ** attempt)
    return last


def _send(events):
    sent, batch, size = 0, [], 0

    def flush():
        status, text = _post(batch)
        print(f"HEC HTTP {status} batch={len(batch)} resp={text[:200]}")
        if status != 200:
            raise RuntimeError(f"HEC HTTP {status}")
        return len(batch)

    for ev in events:
        line = json.dumps(ev, separators=(",", ":"))
        if batch and size + len(line) > MAX_BATCH_BYTES:
            sent += flush()
            batch, size = [], 0
        batch.append(line)
        size += len(line) + 1
    if batch:
        sent += flush()
    return sent


def _egress_test():
    ev = {"time": time.time(), "event": {"message": "falcon-ngsiem-tencent-egress-test"},
          "fields": {"#source": "tencent-scf-egress-test"}}
    status, text = _post([json.dumps(ev)])
    print(f"egress test HEC HTTP {status} resp={text[:200]}")
    return {"egress_test_status": status, "response": text[:200]}


def _to_hec(rec, topic_id, topic_name):
    ts = rec.get("timestamp", time.time() * 1_000_000) / 1_000_000
    content = rec.get("content", "")
    try:
        ev = json.loads(content)
    except (TypeError, ValueError):
        ev = {"message": content}
    return {"time": ts, "event": ev,
            "fields": {"#source": SOURCE, "cls_topic_id": topic_id, "cls_topic_name": topic_name}}


def main_handler(event, context):
    if not HEC_URL or not HEC_KEY:
        raise RuntimeError("FALCON_HEC_URL / FALCON_HEC_API_KEY not set")
    if isinstance(event, dict) and event.get("egress_test"):
        return _egress_test()

    data = (event or {}).get("clslogs", {}).get("data", "")
    if not data:
        print("no clslogs.data, nothing to forward")
        return {"forwarded": 0}

    payload = json.loads(gzip.decompress(base64.b64decode(data)).decode("utf-8"))
    topic_id, topic_name = payload.get("topic_id", ""), payload.get("topic_name", "")
    events = [_to_hec(r, topic_id, topic_name) for r in payload.get("records", [])]
    sent = _send(events) if events else 0
    print(f"topic={topic_id} records={len(events)} forwarded={sent}")
    return {"forwarded": sent}
