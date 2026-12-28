#!/usr/bin/env python3
"""Liest das Log des Endpoint Pickers und zeigt je Patient: Noten, Auswahl, Ziel."""
import json, subprocess, sys

sekunden = sys.argv[1] if len(sys.argv) > 1 else "10"
log = subprocess.check_output(["kubectl", "-n", "klinik", "logs", "deployment/r-epp", "-c", "epp", f"--since={sekunden}s"], text=True)

def kurz(name):
    teile = name.split("/")[-1].removesuffix("-rank-0").split("-")
    return "-".join(teile[-2:]) if teile[-2] in ("prefill", "decode") else teile[-1]

patienten = {}
for zeile in log.splitlines():
    try:
        z = json.loads(zeile)
    except ValueError:
        continue
    p = patienten.setdefault(z.get("x-request-id"), {"noten": {}, "uebrig": None, "ziel": None, "zeit": z.get("timestamp", "")[11:19]})
    text = z.get("body", "")
    if text == "Calculated score":
        regel = z["plugin"].split("/")[0]
        p["noten"].setdefault(regel, {})[kurz(z["endpoint"]["name"])] = z["score"]
    elif text == "Completed running filter plugins":
        p["uebrig"] = z["remainingEndpoints"]
    elif text == "Request handled":
        p["ziel"] = z["endpoint"]

for kennung, p in patienten.items():
    if not kennung or not p["ziel"]:
        continue
    print(f"{p['zeit']}  Patient {kennung[:8]}  Kandidaten: {p['uebrig']}  Ziel: {p['ziel']}")
    for regel, noten in p["noten"].items():
        print(f"  {regel:28}" + "  ".join(f"{n} {w:.2f}" for n, w in sorted(noten.items())))
