#!/usr/bin/env python3
"""Zaehlt, wie viele Patienten Haupthaus und Neubau in den naechsten Sekunden fertig behandeln."""
import json, re, subprocess, sys, time, urllib.request

sekunden = int(sys.argv[1]) if len(sys.argv) > 1 else 10
HAEUSER = {"klinik": "haupthaus", "neubau": "neubau"}
text = subprocess.check_output(["kubectl", "-n", "klinik", "get", "pods", "-l", "pool in (klinik,neubau)", "-o", "json"])
pods = [(HAEUSER[p["metadata"]["labels"]["pool"]], p["status"].get("podIP")) for p in json.loads(text)["items"]]

def stand():
    summe = dict.fromkeys(HAEUSER.values(), 0)
    for haus, ip in pods:
        if ip:
            seite = urllib.request.urlopen(f"http://{ip}:8000/metrics", timeout=5).read().decode()
            summe[haus] += sum(float(w) for w in re.findall(r"^vllm:request_success_total{.*} (\S+)$", seite, re.M))
    return summe

vorher = stand()
time.sleep(sekunden)
nachher = stand()
neu = {h: nachher[h] - vorher[h] for h in vorher}
gesamt = sum(neu.values()) or 1
for haus, zahl in neu.items():
    print(f"{haus:12}{zahl:>6.0f} Patienten {100 * zahl / gesamt:>6.1f} %")
