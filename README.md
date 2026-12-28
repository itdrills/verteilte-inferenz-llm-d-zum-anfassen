# Distributed Inference with llm-d – companion repository

Files for the course **Distributed Inference with llm-d** (German: *Verteilte LLM-Inferenz mit llm-d*) by ITDrills.
Every file has been tested in the course lab.
It will be free to read on itdrills.com (English) and itdrills.de (German).

You run several model servers behind the llm-d router: routing by load and prefix cache, separate prefill and decode,
priorities and fairness, autoscaling with KEDA, failures and a move without downtime. No GPU, no cloud account.

## What is real and what is simulated

| Real | Simulated |
|---|---|
| llm-d router (Endpoint Picker), Kubernetes, KEDA, Prometheus, Gateway API | model servers (`llm-d-inference-sim`), GPUs (GPU Lab Simulator) |
| every routing decision, queue, failure and rollout | response times, the text of the answers, the KV cache transfer |

Timings from this lab say nothing about the speed of real GPUs.

## The lab

| VM | Role | Runs |
|---|---|---|
| `llmd1` (4 vCPU, 12 GB) | administration | k3s server, router, Prometheus, Grafana, KEDA, load generators |
| `gpu1` (2 vCPU, 4 GB) | treatment rooms | k3s agent, 4 simulated GPUs, model servers |
| `gpu2` (2 vCPU, 4 GB) | treatment rooms | k3s agent, 4 simulated GPUs, model servers |

## Files

| Folder | Topic | Files |
|---|---|---|
| `tag00` | Preparation | values for the GPU simulator, the first simulated model server, one chat request |
| `tag01` | One server alone | short and long prompts; `praxis-defekt.yaml` is broken on purpose |
| `tag02` | Blind distribution | six servers behind a Service, a load generator (`patienten.py`), a queue viewer (`wartezimmer.py`) |
| `tag03` | The router | Helm values for the llm-d router; `warum.py` shows why a server was chosen |
| `tag04` | Prefix cache | cache-affine routing against load-based routing |
| `tag05` | Affinity against load | values with a calibrated prefill throughput |
| `tag06` | Precise cache index | KV events, read-only access to the router metrics |
| `tag07` | Measuring | Prometheus, dashboard, alert, GuideLLM job |
| `tag08` | Prefill and decode apart | `DisaggregatedSet`, sidecar; `weg.py` follows a request through both roles |
| `tag09` | The threshold | values that separate always, sometimes or never |
| `tag10` | Triage | priorities, fairness and limits with flow control; `gruppen.py` sends several groups at once |
| `tag11` | Autoscaling | KEDA `ScaledObject`; one that asks for more GPUs than there are |
| `tag12` | Failures | a pair of routers, a liveness probe, simulated GPU faults |
| `tag13` | The move | agentgateway, `HTTPRoute` weights, a second pool; `neubau-defekt.yaml` returns errors on purpose |
| `tag14` | Competition | do not read `stoerung.yaml` and `router-stoerung.yaml` before you have found the five faults |

Files with `defekt` in their name are broken on purpose. They belong to the diagnosis tasks.
The course explains every file step by step; the files are there to compare, not as a ready-made setup. Names and comments
are in German, as in the course.

**For the lab only.** There is no TLS and no login in front of the router. Do not expose it to the internet.

## Versions (checked 2026-12-28)

Ubuntu 24.04 · k3s v1.37.4+k3s1 · Helm 4.3.3 · llm-d 1.1.0 (router chart, simulator and sidecar 1.1.0) ·
GPU Lab Simulator 0.4.0 · LeaderWorkerSet 1.1.0 · KEDA chart 2.21.2 · kube-prometheus-stack 96.11.0 ·
agentgateway 1.8.1 · GuideLLM 0.9.0

Tested on x86-64 VMs.

## License

MIT
