<p align="center">
  <img src="assets/repo-logo.svg" alt="adaptiveos-old logo" width="100%">
</p>

# AdaptiveOS — Prototype

> 📊 **Docs & visual dashboard:** [docs/README.md](docs/README.md) — 5-stage architecture, semantic KB and repository dashboard charts generated from this repository's own files.
This repository provides a runnable prototype of **AdaptiveOS**, mapping to the paper’s architecture: Telemetry → Semantic KB → LLM Reasoning → Safety Runtime → Interfaces (CLI/REST).  
It defaults to **simulation mode** (no root) and includes **optional eBPF stubs** for ctx-switch sampling (root + bcc). The rule-based recommendations, confidence value, and random canary/rollback decisions are prototype outputs, not validated kernel changes. No sysctl writes or real LLM calls are made.

## Install
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Simulated end‑to‑end
```bash
python main.py --workload web --trials 5
```

Use a positive trial count. Supported workloads: `web`, `oltp`, `streaming`, and `sensor`. Run the examples from the repository root. The knowledge base is loaded relative to the module location.

## REST API
```bash
uvicorn src.api.app:app --reload --port 8080
curl -X POST localhost:8080/recommend -H "Content-Type: application/json" -d '{"workload":"oltp"}'
```

The API rejects null or negative telemetry fields, invalid workloads, and NUMA imbalance outside 0–1 with HTTP 422. Integer telemetry fields must be JSON integers (not booleans, strings, or floating-point values). Fields omitted from the request use the defaults in `src/api/app.py`.

## CLI
```bash
python -m src.cli.kgpt_cli recommend --workload streaming
```

## Verification

```bash
python -m unittest discover -s tests -v
python -m compileall -q main.py src tests
```

Tests cover CLI invocation, positive trial counts, telemetry validation, and knowledge-base lookup from another working directory. The optional eBPF path and illustrative kernel patches require separate kernel-specific validation.

## Tree
```
AdaptiveOS/
├── LICENSE.md                # Apache-2.0
├── README.md                 # 실행/구성/주의사항
├── requirements.txt          # Python dependencies (installation requires packages)
├── main.py                   # 시뮬레이션 E2E 오케스트레이터
├── data/samples/telemetry_log.csv
├── patches/
│   ├── merge_writeback.patch             # vm.dirty_* → vm.dirty_budget_ratio 통합
│   └── sched_child_runs_first.patch      # CFS 레거시 knob 중립화
└── src/
    ├── api/app.py            # FastAPI 엔드포인트(/recommend)
    ├── cli/kgpt_cli.py       # 개발자 CLI
    ├── kb/kb.py              # 시맨틱 KB + 간단 검색
    │   └── seed/{tunables.csv,outcomes.csv}
    ├── llm/{engine.py,prompts.py}  # 규칙기반 LLM 대체 + 플러그인 훅
    ├── safety/runtime.py     # 카나리/롤백/SLO 가드레일
    └── telemetry/
        ├── simulate_telemetry.py         # 루트 불필요 시뮬레이션
        └── ebpf/{ctxswitch.c,loader.py}  # 선택: bcc 필요(루트)

```

### Notes
- Patches correspond to the **configuration simplification** case studies in the paper (merge `dirty_*` knobs; neutralize `sched_child_runs_first`).  
- The LLM engine defaults to a **rule‑based fallback**; plug in your provider by setting env `KGPT_USE_OPENAI=1` and implementing the call in `src/llm/engine.py`.

