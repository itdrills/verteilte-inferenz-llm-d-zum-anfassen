#!/usr/bin/env python3
"""Schickt Patienten in die Klinik und zeigt, welche Praxis wie viele bekam."""
import argparse, http.client, json, random, re, subprocess, threading, time, urllib.request

p = argparse.ArgumentParser()
p.add_argument("--ziel", required=True, help="Adresse, z. B. http://10.43.0.1:8000")
p.add_argument("--anzahl", type=int, default=120, help="Patienten insgesamt")
p.add_argument("--gleichzeitig", type=int, default=12, help="so viele auf einmal")
p.add_argument("--akten", type=int, default=0, help="verschiedene lange Akten, 0 = keine")
p.add_argument("--laenge", type=int, default=500, help="Woerter je Akte")
p.add_argument("--antwort", type=int, default=20, help="Token je Antwort")
p.add_argument("--gemischt", action="store_true", help="jede sechste Antwort zehnmal so lang")
p.add_argument("--stempel", action="store_true", help="laufende Nummer VOR jede Akte setzen")
p.add_argument("--seed", type=int, default=1, help="gleicher Wert = gleiche Patienten")
a = p.parse_args()

def praxen():
    text = subprocess.check_output(["kubectl", "-n", "klinik", "get", "pods", "-l", "pool=klinik", "-o", "json"])
    return {x["metadata"]["name"]: x["status"]["podIP"] for x in json.loads(text)["items"] if x["status"].get("podIP")}

def zaehler(ip):
    text = urllib.request.urlopen(f"http://{ip}:8000/metrics", timeout=5).read().decode()
    def summe(name):
        return sum(float(w) for w in re.findall(rf"^vllm:{name}{{.*}} (\S+)$", text, re.M))
    return [summe("request_success_total"), summe("prompt_tokens_total"), summe("prefix_cache_hits_total")]

zufall = random.Random(a.seed)
akten = [" ".join(f"w{zufall.randrange(10**6)}" for _ in range(a.laenge)) for _ in range(a.akten)]
liste = []
for nr in range(a.anzahl):
    nachrichten = [{"role": "user", "content": f"Frage {nr} von Lauf {a.seed}"}]
    if akten:
        kopf = f"Vorgang {a.seed}-{nr}. " if a.stempel else ""
        nachrichten.insert(0, {"role": "system", "content": kopf + zufall.choice(akten)})
    token = a.antwort * 10 if a.gemischt and nr % 6 == 0 else a.antwort
    liste.append({"model": "Qwen/Qwen3-0.6B", "messages": nachrichten, "max_tokens": token,
                  "ignore_eos": True, "stream": True})

erste, status, schloss = [], {}, threading.Lock()

def arbeiter():
    while True:
        with schloss:
            if not liste:
                return
            koerper = json.dumps(liste.pop(0)).encode()
        start = time.time()
        try:
            anfrage = urllib.request.Request(a.ziel + "/v1/chat/completions", koerper, {"Content-Type": "application/json"})
            with urllib.request.urlopen(anfrage, timeout=120) as antwort:
                antwort.readline()
                dauer, code = time.time() - start, antwort.status
                antwort.read()
        except urllib.error.HTTPError as fehler:
            dauer, code = None, fehler.code
        except (OSError, http.client.HTTPException) as fehler:
            dauer, code = None, type(fehler).__name__
        with schloss:
            status[code] = status.get(code, 0) + 1
            if dauer is not None:
                erste.append(dauer)

vorher = {name: zaehler(ip) for name, ip in praxen().items()}
start = time.time()
faeden = [threading.Thread(target=arbeiter) for _ in range(a.gleichzeitig)]
for f in faeden: f.start()
for f in faeden: f.join()
ende = time.time() - start

print(f"{'PRAXIS':28}{'PATIENTEN':>10}{'TOKEN':>10}{'AUS CACHE':>11}")
summe = [0, 0, 0]
for name, ip in sorted(praxen().items()):
    neu = [n - v for n, v in zip(zaehler(ip), vorher.get(name, [0, 0, 0]))]
    summe = [s + n for s, n in zip(summe, neu)]
    print(f"{name:28}{neu[0]:>10.0f}{neu[1]:>10.0f}{neu[2]:>11.0f}")
erste.sort()
print(f"Status {status} in {ende:.1f} s")
if summe[1]:
    print(f"Trefferquote {100 * summe[2] / summe[1]:.1f} %")
if erste:
    print(f"erstes Token: Median {erste[len(erste) // 2]:.3f} s, 95 % unter {erste[int(len(erste) * .95)]:.3f} s, laengste {erste[-1]:.3f} s")
