#!/usr/bin/env python3
"""Liest die Logs der Sidecars: Wer hat welche Akte gelesen, wer hat gesprochen, wie lange?"""
import json, subprocess, sys

sekunden = sys.argv[1] if len(sys.argv) > 1 else "10"

def kubectl(*args):
    return subprocess.check_output(["kubectl", "-n", "klinik", *args], text=True)

namen = {}
for pod in json.loads(kubectl("get", "pods", "-l", "pool=klinik", "-o", "json"))["items"]:
    namen[pod["status"].get("podIP")] = "-".join(pod["metadata"]["name"].split("-")[-2:])

zeilen = []
for name in namen.values():
    if not name.startswith("decode"):
        continue
    voll = next(p for p in kubectl("get", "pods", "-l", "llm-d.ai/role=decode", "-o", "name").split() if p.endswith(name))
    for zeile in kubectl("logs", voll, "-c", "sidecar", f"--since={sekunden}s").splitlines():
        try:
            z = json.loads(zeile)
        except ValueError:
            continue
        if z.get("body") != "request finished":
            continue
        leser = namen.get(z.get("prefiller", "").split(":")[0], "-")
        zeilen.append(f"{z['timestamp'][11:19]}  Weg {z.get('path', '?'):15} lesen: {leser:9} {z.get('prefillDuration', 0):.3f} s   "
                      f"sprechen: {name:8} {z.get('decodeDuration', 0):.3f} s   Status {z.get('status')}")
print("\n".join(sorted(zeilen)))
