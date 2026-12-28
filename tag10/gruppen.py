#!/usr/bin/env python3
"""Mehrere Patientengruppen zugleich. Jede Gruppe nennt Dringlichkeit und Team in zwei Kopfzeilen."""
import argparse, http.client, json, random, threading, time, urllib.request

p = argparse.ArgumentParser()
p.add_argument("--ziel", required=True, help="Adresse des Routers")
p.add_argument("--gruppe", action="append", required=True, metavar="OBJEKT:TEAM:ANZAHL",
               help="InferenceObjective, Team, gleichzeitige Patienten")
p.add_argument("--laenge", type=int, default=100, help="Woerter je Akte")
p.add_argument("--tokens", type=int, default=30, help="Laenge der Antwort")
p.add_argument("--sekunden", type=int, default=20, help="Dauer")
p.add_argument("--seed", type=int, default=1, help="gleicher Wert = gleiche Patienten")
a = p.parse_args()

zeiten, fehler, gruende, schloss = {}, {}, {}, threading.Lock()
ende = time.time() + a.sekunden

def arbeiter(gruppe, nr):
    objekt, team, _ = gruppe.split(":")
    kopf = {"Content-Type": "application/json",
            "x-llm-d-inference-objective": objekt, "x-llm-d-inference-fairness-id": team}
    zufall = random.Random(f"{a.seed}-{gruppe}-{nr}")
    while time.time() < ende:
        text = " ".join(f"w{zufall.randrange(10**6)}" for _ in range(a.laenge))
        koerper = json.dumps({"model": "Qwen/Qwen3-0.6B", "messages": [{"role": "user", "content": text}],
                              "max_tokens": a.tokens, "ignore_eos": True, "stream": True}).encode()
        start = time.time()
        try:
            anfrage = urllib.request.Request(a.ziel + "/v1/chat/completions", koerper, kopf)
            with urllib.request.urlopen(anfrage, timeout=60) as antwort:
                antwort.readline()
                dauer = time.time() - start
                antwort.read()
            with schloss:
                zeiten[gruppe].append(dauer)
        except (OSError, http.client.HTTPException) as f:
            grund = (getattr(f, "headers", None) or {}).get("x-llm-d-request-dropped-reason", "")
            with schloss:
                name = f"{getattr(f, 'code', type(f).__name__)} {grund}".strip()
                fehler[gruppe][name] = fehler[gruppe].get(name, 0) + 1
            time.sleep(0.5)

for g in a.gruppe:
    zeiten[g], fehler[g] = [], {}
faeden = [threading.Thread(target=arbeiter, args=(g, n)) for g in a.gruppe for n in range(int(g.split(":")[2]))]
for f in faeden: f.start()
for f in faeden: f.join()
print(f"{'GRUPPE':22}{'FERTIG':>8}{'MEDIAN':>10}{'95 %':>10}   FEHLER")
for g in a.gruppe:
    w = sorted(zeiten[g])
    m = f"{w[len(w) // 2]:>8.3f} s{w[int(len(w) * .95)]:>8.3f} s" if w else f"{'-':>10}{'-':>10}"
    print(f"{g:22}{len(w):>8}{m}   {fehler[g] or 'keine'}")
