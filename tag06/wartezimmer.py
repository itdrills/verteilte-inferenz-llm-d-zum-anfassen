#!/usr/bin/env python3
"""Zeigt jede Sekunde, wie viele Patienten je Praxis behandelt werden und warten."""
import json, re, subprocess, sys, time, urllib.request

sekunden = int(sys.argv[1]) if len(sys.argv) > 1 else 10
text = subprocess.check_output(["kubectl", "-n", "klinik", "get", "pods", "-l", "pool=klinik", "-o", "json"])
praxen = sorted((p["metadata"]["name"], p["status"]["podIP"]) for p in json.loads(text)["items"])

print("behandelt+wartet   " + " ".join(f"{name[-5:]:>7}" for name, _ in praxen))
for _ in range(sekunden):
    zeile = []
    for _, ip in praxen:
        seite = urllib.request.urlopen(f"http://{ip}:8000/metrics", timeout=5).read().decode()
        laufend, wartend = (int(float(re.search(rf"^vllm:num_requests_{art}{{.*}} (\S+)$", seite, re.M)[1]))
                            for art in ("running", "waiting"))
        zeile.append(f"{laufend}+{wartend}")
    print(time.strftime("%H:%M:%S           ") + " ".join(f"{z:>7}" for z in zeile), flush=True)
    time.sleep(1)
