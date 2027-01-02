# adaptiveos-old docs

> Entry point for the `docs/` folder. **AdaptiveOS 프로토타입**은 논문 아키텍처를 옮긴 실행 가능한 프로토타입입니다: Telemetry → Semantic KB → LLM Reasoning → Safety Runtime → Interfaces(CLI/REST). 기본은 **시뮬레이션 모드**(root 불필요)이고, 커널을 실제로 바꾸지 않습니다.

![adaptiveos-old 저장소 현황: 추적 파일 21, Python 파일 10개 275줄, 단위 테스트 6개, KB 튜너블 8개, 우수 사례 4개, 샘플 텔레메트리 60행, 커널 설정 패치 2개, GitHub stars 0](figures/adaptiveos-dashboard.svg)

<sub>📊 그림은 [`figures/make_figures.py`](figures/make_figures.py)가 저장소 파일을 읽어 생성합니다.</sub>

## 한눈에 보기

| 항목 | 값 | 근거 |
| --- | --: | --- |
| 추적 파일 | **21** | `git ls-files` |
| Python | **10개 · 275줄** (`tests/test_prototype.py` 62줄 포함) + eBPF C 15줄 | `wc -l` |
| 단위 테스트 | **6개** | `tests/test_prototype.py` |
| KB 튜너블 | **8개** (mm 3 · sched 4 · block 1) | `src/kb/seed/tunables.csv` |
| KB 우수 사례 | **4개** — web · oltp · streaming · sensor | `src/kb/seed/outcomes.csv` |
| 샘플 텔레메트리 | **60행** | `data/samples/telemetry_log.csv` |
| 커널 패치 | **2개** (`merge_writeback.patch`, `sched_child_runs_first.patch`) — 예시 diff | `patches/` |
| 라이선스 | Apache-2.0 | `LICENSE.md` |
| GitHub stars | **0** | `gh repo view leemgs/adaptiveos-old` |

## 아키텍처 (5단계)

![AdaptiveOS 아키텍처: Telemetry(simulate_telemetry / 선택 eBPF) → Semantic KB(tunables 8 · outcomes 4, retrieve 상위 3) → LLM Reasoning(규칙 기반 추천, confidence 0.72, KGPT_USE_OPENAI 훅) → Safety Runtime(5회 시험, SLO 15ms, anomaly 0.02, commit/rollback) → Interfaces(main.py, CLI, POST /recommend, 422 검증)](figures/adaptiveos-architecture.svg)

| 모듈 | 줄 | 실제 동작 |
| --- | --: | --- |
| `src/telemetry/simulate_telemetry.py` | 23 | `stream(workload, steps)`가 `Random(42)`로 5개 지표를 생성 (sleep 0.02) |
| `src/telemetry/ebpf/ctxswitch.c` · `loader.py` | 15 · 21 | 선택 eBPF 스텁 — root + bcc 필요, README는 별도 커널 검증이 필요하다고 명시 |
| `src/kb/kb.py` | 39 | `SemanticKB` — `seed/tunables.csv`·`outcomes.csv` 로드, `retrieve()` 상위 3개 |
| `src/llm/engine.py` · `prompts.py` | 29 · 10 | 규칙 기반 `_rule_based_policy()`, `confidence 0.72`, `KGPT_USE_OPENAI=1` 훅(구현은 비어 있음) |
| `src/safety/runtime.py` | 18 | `canary_and_apply()` — 5회 시험·SLO 15ms·anomaly 0.02로 commit/rollback 결정 (무작위) |
| `src/api/app.py` | 27 | FastAPI `POST /recommend`, `Req` 검증 실패 시 422 |
| `src/cli/kgpt_cli.py` | 20 | `recommend --workload <web\|oltp\|streaming\|sensor>` |
| `main.py` | 26 | E2E 오케스트레이터 `--workload --trials` |

<sub>근거: `wc -l`, `src/*.py`, README §Tree·§Notes.</sub>

## Semantic KB

![Semantic KB: 튜너블 8개(sched 4, mm 3, block 1) 목록과 outcomes.csv 4개 workload별 사례, 검색 점수 규칙(workload 일치 +1.0, actions에 dirty 포함 +0.1, 상위 3개)](figures/adaptiveos-kb.svg)

| file | 내용 |
| --- | --- |
| `src/kb/seed/tunables.csv` | `vm.dirty_background_ratio` 10 · `vm.dirty_ratio` 20 · `vm.dirty_budget_ratio` 18 · `kernel.sched_min_granularity_ns` 2250000 · `kernel.sched_latency_ns` 24000000 · `kernel.sched_child_runs_first` 1 · `kernel.sched_wake_affine` 1 · `iosched.elevator` none |
| `src/kb/seed/outcomes.csv` | web(low_runq_high_ctx) · oltp(steady_io_bursty_mem) · streaming(burst_wakeups) · sensor(bursty_irq_io) |
| 검색 점수 | `workload` 일치 → +1.0, `actions`에 `dirty` 포함 → +0.1, 내림차순 상위 3개 |

## 실행 · 검증

```bash
python -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt

python main.py --workload web --trials 5          # 시뮬레이션 E2E
python -m src.cli.kgpt_cli recommend --workload streaming
uvicorn src.api.app:app --reload --port 8080      # POST /recommend
curl -X POST localhost:8080/recommend -H "Content-Type: application/json" -d '{"workload":"oltp"}'

python -m unittest discover -s tests -v
python -m compileall -q main.py src tests
```

API 입력은 `workload`(web·oltp·streaming·sensor)와 정수 필드(`runqueue_depth` 4 · `ctx_switches` 800 · `latency_ms` 12 · `io_wait_ms` 6), `numa_imbalance` 0.2(0~1)이며, 정수 자리에 bool·문자열·실수를 넣으면 422로 거부됩니다.

## 그림 목록

| 그림 | 보여 주는 내용 | 근거 |
| --- | --- | --- |
| [저장소 현황](figures/adaptiveos-dashboard.svg) | 파일·모듈·KB·샘플 데이터 실측 | `git ls-files`; `wc -l`; `src/kb/seed/*.csv` |
| [아키텍처](figures/adaptiveos-architecture.svg) | 5단계 구성과 각 모듈 동작, API 검증 | README; `src/*.py` |
| [Semantic KB](figures/adaptiveos-kb.svg) | 튜너블 8개, 우수 사례 4개, 검색 규칙 | `src/kb/seed/*.csv`; `src/kb/kb.py` |

```bash
python3 docs/figures/make_figures.py
```

## 참고 (정확성 메모)

- README는 규칙 기반 추천·confidence 0.72·무작위 canary/rollback이 **프로토타입 출력**이며 검증된 커널 변경이 아니라고 명시합니다. sysctl 쓰기와 실제 LLM 호출은 없습니다.
- `patches/`의 두 diff는 논문의 설정 단순화 사례에 대응하는 **예시**이며, README는 "별도 커널별 검증이 필요"하다고 밝힙니다.
- `KGPT_USE_OPENAI=1`은 훅만 있고 `src/llm/engine.py`에 실제 호출 구현이 비어 있습니다.
- `data/samples/telemetry_log.csv`는 2025-09-27 타임스탬프의 샘플 60행입니다.
