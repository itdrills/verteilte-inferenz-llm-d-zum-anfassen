#!/usr/bin/env python3
"""Zwei Gruppen zugleich: kurze Fragen und lange Akten. Zeigt die Wartezeiten getrennt."""
import argparse, http.client, json, random, threading, time, urllib.request

p = argparse.ArgumentParser()
p.add_argument("--ziel", required=True, help="Adresse des Routers")
p.add_argument("--kurz", type=int, default=4, help="gleichzeitige Patienten mit kurzer Frage")
p.add_argument("--lang", type=int, default=20, help="gleichzeitige Patienten mit langer Akte")
p.add_argument("--laenge", type=int, default=900, help="Woerter je langer Akte")
p.add_argument("--sekunden", type=int, default=15, help="Dauer")
p.add_argument("--seed", type=int, default=1, help="gleicher Wert = gleiche Patienten")
a = p.parse_args()

zeiten, fehler, schloss = {"kurz": [], "lang": []}, {}, threading.Lock()
ende = time.time() + a.sekunden

def arbeiter(gruppe, nr):
    zufall = random.Random(f"{a.seed}-{gruppe}-{nr}")
    while time.time() < ende:
        woerter = a.laenge if gruppe == "lang" else 10
        text = " ".join(f"w{zufall.randrange(10**6)}" for _ in range(woerter))
        koerper = json.dumps({"model": "Qwen/Qwen3-0.6B", "messages": [{"role": "user", "content": text}],
                              "max_tokens": 20, "ignore_eos": True, "stream": True}).encode()
        start = time.time()
        try:
            anfrage = urllib.request.Request(a.ziel + "/v1/chat/completions", koerper, {"Content-Type": "application/json"})
            with urllib.request.urlopen(anfrage, timeout=60) as antwort:
                antwort.readline()
                dauer = time.time() - start
                antwort.read()
            with schloss:
                zeiten[gruppe].append(dauer)
        except (OSError, http.client.HTTPException) as f:
            with schloss:
                name = str(getattr(f, "code", type(f).__name__))
                fehler[name] = fehler.get(name, 0) + 1

faeden = [threading.Thread(target=arbeiter, args=(g, n)) for g in ("kurz", "lang") for n in range(getattr(a, g))]
for f in faeden: f.start()
for f in faeden: f.join()
print(f"{'GRUPPE':8}{'FERTIG':>8}{'MEDIAN':>10}{'95 %':>10}   Zeit bis zum ersten Token")
for gruppe, werte in zeiten.items():
    werte.sort()
    if werte:
        print(f"{gruppe:8}{len(werte):>8}{werte[len(werte) // 2]:>8.3f} s{werte[int(len(werte) * .95)]:>8.3f} s")
print(f"Fehler {fehler or 'keine'}")
