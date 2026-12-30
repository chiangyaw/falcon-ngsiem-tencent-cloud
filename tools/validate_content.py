#!/usr/bin/env python3
"""Offline checks for parser/ and detections/. Requires PyYAML."""
import json
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
errors = []

for p in sorted((ROOT / "parser").glob("*.yaml")):
    doc = yaml.safe_load(p.read_text())
    for key in ("name", "script", "testCases", "$schema"):
        if key not in doc:
            errors.append(f"{p.name}: missing {key}")
    for i, tc in enumerate(doc.get("testCases", []), 1):
        try:
            json.loads(tc["event"]["rawString"])
        except (KeyError, ValueError) as e:
            errors.append(f"{p.name}: test case {i} rawString is not JSON ({e})")

for p in sorted((ROOT / "parser" / "samples").glob("*.ndjson")):
    for n, line in enumerate(p.read_text().splitlines(), 1):
        if line.strip():
            try:
                json.loads(line)
            except ValueError as e:
                errors.append(f"{p.name}:{n} not JSON ({e})")

ids = set()
for p in sorted((ROOT / "detections").glob("*.yaml")):
    doc = yaml.safe_load(p.read_text())
    for key in ("name", "id", "severity", "description", "mitre_attack", "query"):
        if key not in doc:
            errors.append(f"{p.name}: missing {key}")
    if doc.get("id") in ids:
        errors.append(f"{p.name}: duplicate id {doc.get('id')}")
    ids.add(doc.get("id"))
    if doc.get("severity") not in ("informational", "low", "medium", "high", "critical"):
        errors.append(f"{p.name}: bad severity {doc.get('severity')}")
    if not re.search(r'#Vendor="tencent"', doc.get("query", "")):
        errors.append(f"{p.name}: query must filter #Vendor=\"tencent\"")

print("\n".join(errors) or f"ok: {len(ids)} detections")
sys.exit(1 if errors else 0)
