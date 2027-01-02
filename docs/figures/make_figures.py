#!/usr/bin/env python3
"""Regenerate the SVG figures in docs/figures/ (run: python3 docs/figures/make_figures.py).

Reads src/*.py, main.py, tests, and src/kb/seed/*.csv from the repository.
Uses the vendored svgchart.py (standard library only).
"""
import csv
import os
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
import svgchart as S
from svgchart import E

BLUE, GREEN, AMBER, RED, GREY, PURPLE, CYAN, PINK = '#2563eb', '#16a34a', '#d97706', '#dc2626', '#64748b', '#7c3aed', '#0891b2', '#db2777'
EXTRA = ('<style>.pt{font-size:13px;font-weight:700}.tag{font-size:10px;fill:#6b7280}'
         '.big{font-size:26px;font-weight:800}.kl{font-size:12px}'
         '.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:10px}'
         '@media (prefers-color-scheme: dark){.tag{fill:#9ca3af}}</style>')
ARROW = ('<defs><marker id="ar" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">'
         '<path d="M0,0 L6,3 L0,6 z" fill="#64748b"/></marker></defs>')


def _read(rel):
    return open(os.path.join(ROOT, rel), encoding='utf-8').read()


PY = ['main.py', 'src/api/app.py', 'src/cli/kgpt_cli.py', 'src/kb/kb.py', 'src/llm/engine.py',
      'src/llm/prompts.py', 'src/safety/runtime.py', 'src/telemetry/simulate_telemetry.py',
      'src/telemetry/ebpf/loader.py', 'tests/test_prototype.py']
LINES = {f: _read(f).count('\n') for f in PY}
CTX_C = _read('src/telemetry/ebpf/ctxswitch.c').count('\n')
TESTS = len([l for l in _read('tests/test_prototype.py').splitlines() if 'def test_' in l])
PATCHES = sorted(os.listdir(os.path.join(ROOT, 'patches')))


def _csv(rel):
    with open(os.path.join(ROOT, rel), encoding='utf-8') as f:
        return list(csv.DictReader(f))


TUNABLES = _csv('src/kb/seed/tunables.csv')
OUTCOMES = _csv('src/kb/seed/outcomes.csv')
TELEM = _csv('data/samples/telemetry_log.csv')


def dashboard():
    W = 760
    kpis = [
        ('21', '추적 파일', 'git ls-files'),
        (str(len(LINES)), 'Python 파일', f'{sum(LINES.values())}줄 (테스트 62줄 포함)'),
        (str(TESTS), '단위 테스트', 'tests/test_prototype.py'),
        (str(len(TUNABLES)), 'KB 튜너블', 'src/kb/seed/tunables.csv'),
        (str(len(OUTCOMES)), 'KB 우수 사례', 'src/kb/seed/outcomes.csv'),
        (str(len(TELEM)), '샘플 텔레메트리 행', 'data/samples/telemetry_log.csv'),
        (str(len(PATCHES)), '커널 설정 패치', 'patches/ (예시 diff)'),
        ('0', 'GitHub stars', 'gh repo view leemgs/adaptiveos-old'),
    ]
    colors = [BLUE, PURPLE, CYAN, GREEN, AMBER, PINK, RED, GREY]
    o = [EXTRA]
    y = 44
    per, gap = 4, 10
    cw = (W - 28 - (per - 1) * gap) / per
    for i, (val, lab, tag) in enumerate(kpis):
        r, c = divmod(i, per)
        x = 14 + c * (cw + gap)
        yy = y + r * 84
        col = colors[i % len(colors)]
        o.append(f'<rect class="card" x="{x:.1f}" y="{yy}" width="{cw:.1f}" height="74" rx="10"/>'
                 f'<rect x="{x:.1f}" y="{yy}" width="4" height="74" rx="2" fill="{col}"/>'
                 f'<text class="big" x="{x+12:.1f}" y="{yy+34}" style="fill:{col}">{E(val)}</text>'
                 f'<text class="kl" x="{x+12:.1f}" y="{yy+53}">{E(lab)}</text>'
                 f'<text class="tag" x="{x+12:.1f}" y="{yy+68}">{E(tag)}</text>')
    y += 2 * 84 + 6
    # module bars
    o.append(f'<rect class="card" x="14" y="{y}" width="{W-28}" height="236" rx="10"/>'
             f'<text class="pt" x="26" y="{y+24}">파일별 줄 수 (wc -l) — Python {sum(LINES.values())}줄 + eBPF C {CTX_C}줄</text>')
    order = sorted(LINES.items(), key=lambda kv: -kv[1])
    mx = order[0][1]
    for i, (name, n) in enumerate(order):
        col_i, row_i = divmod(i, 6)
        x0 = 26 + col_i * 362
        ry = y + 40 + row_i * 26
        colw = 216 if col_i == 0 else 196
        bw = colw * n / mx
        o.append(f'<text class="mono" x="{x0+124}" y="{ry+13}" text-anchor="end">{E(os.path.basename(name))}</text>'
                 f'<rect x="{x0+130}" y="{ry+2}" width="{colw}" height="15" rx="4" fill="#e5e7eb"/>'
                 f'<rect x="{x0+130}" y="{ry+2}" width="{max(bw,2):.1f}" height="15" rx="4" fill="{[PURPLE, BLUE, CYAN, GREEN, AMBER, PINK, RED, GREY][i % 8]}"/>'
                 f'<text class="v" x="{x0+136+bw:.1f}" y="{ry+14}">{n}</text>')
    o.append(f'<text class="tag" x="26" y="{y+228}">src/telemetry/ebpf/ctxswitch.c {CTX_C}줄 (선택 eBPF 스텁) · patches/ diff 2개는 README가 "예시일 뿐 검증되지 않음"이라고 밝힘</text>')
    y += 236
    # meta card
    o.append(f'<rect class="card" x="14" y="{y+8}" width="{W-28}" height="70" rx="10"/>'
             f'<text class="pt" x="26" y="{y+30}">실행 모드 — 시뮬레이션 기본 (root 불필요)</text>'
             f'<text class="s" x="26" y="{y+50}">python main.py --workload web --trials 5 · uvicorn src.api.app:app --port 8080 · python -m src.cli.kgpt_cli recommend --workload streaming</text>'
             f'<text class="tag" x="26" y="{y+67}">규칙 기반 추천·0.72 confidence·무작위 canary/rollback은 프로토타입 출력이며 커널 변경이 아님 (README). sysctl 쓰기·실제 LLM 호출 없음.</text>')
    y += 70 + 8
    return S._wrap(W, y + 24, 'AdaptiveOS 프로토타입 저장소 현황 — 모듈·KB·텔레메트리 실측',
                   ''.join(o),
                   'git ls-files · wc -l · src/kb/seed/*.csv · data/samples/telemetry_log.csv · patches/ · README.md · gh repo view',
                   'AdaptiveOS 프로토타입의 파일·모듈·지식베이스·샘플 데이터 현황')


def architecture():
    W, H = 760, 720
    o = [EXTRA, ARROW,
         '<text class="s" x="14" y="46">README 아키텍처(Telemetry → Semantic KB → LLM Reasoning → Safety Runtime → Interfaces)와 src/ 모듈 기준</text>']
    rows = [
        ('1 · Telemetry — 텔레메트리', [
            'simulate_telemetry.stream(workload, steps): runqueue_depth · ctx_switches · latency_ms ·',
            'numa_imbalance · io_wait_ms 생성 (Random(42), sleep 0.02) · 선택 eBPF ctxswitch.c/loader.py (root+bcc)'], CYAN),
        ('2 · Semantic KB — 시맨틱 지식베이스', [
            f'src/kb/kb.py SemanticKB: seed/tunables.csv({len(TUNABLES)}개) · seed/outcomes.csv({len(OUTCOMES)}개) 로드 ·',
            'retrieve(): workload 일치 +1.0, actions에 dirty 포함 +0.1 → 점수 내림차순 상위 3개 반환'], PURPLE),
        ('3 · LLM Reasoning — 추천 엔진', [
            'engine.py _rule_based_policy(): io_wait > 8 또는 oltp/streaming → dirty_budget_ratio 18 ·',
            'runq > 4/latency > 12 → sched_latency −20%, min_granularity −10% · web/streaming → wake_affine 1 ·',
            '항상 child_runs_first 0 · confidence 0.72 · KGPT_USE_OPENAI=1 훅 (실제 LLM 호출 없음)'], AMBER),
        ('4 · Safety Runtime — 가드레일', [
            'SafetyRuntime(slo_latency_ms=15, max_anomaly_rate=0.02) canary_and_apply(): 5회 시험 중',
            '개선 trial ≥ 2이고 anomaly ≤ 0.02이면 commit, 아니면 rollback (random.uniform 기반 프로토타입)'], GREEN),
        ('5 · Interfaces — CLI · REST', [
            'main.py E2E(--workload, --trials) · src/cli/kgpt_cli.py recommend · FastAPI POST /recommend:',
            'Req 검증(workload 4종 · 정수 필드 strict int · numa_imbalance 0~1 · 잘못된 입력 422)'], BLUE),
    ]
    y = 62
    for i, (title, desc, col) in enumerate(rows):
        h = 30 + 17 * len(desc) + 8
        o.append(f'<rect class="card" x="24" y="{y}" width="712" height="{h}" rx="9"/>'
                 f'<rect x="24" y="{y}" width="5" height="{h}" rx="2" fill="{col}"/>'
                 f'<text class="pt" x="40" y="{y+21}">{E(title)}</text>')
        for j, line in enumerate(desc):
            o.append(f'<text class="s" x="40" y="{y+40+j*17}">{E(line)}</text>')
        if i < len(rows) - 1:
            o.append(f'<line x1="380" y1="{y+h}" x2="380" y2="{y+h+10}" stroke="#64748b" stroke-width="1.8" marker-end="url(#ar)"/>')
        y += h + 10
    o.append(f'<rect class="card" x="24" y="{y}" width="712" height="96" rx="10"/>'
             f'<text class="pt" x="40" y="{y+24}">API 입력 기본값 · 검증 (src/api/app.py Req)</text>'
             f'<text class="mono" x="40" y="{y+46}">workload: web|oltp|streaming|sensor · runqueue_depth=4 · ctx_switches=800 · latency_ms=12</text>'
             f'<text class="mono" x="40" y="{y+62}">numa_imbalance=0.2 (0~1) · io_wait_ms=6 · 정수 필드는 JSON 정수만 (bool·str·float 거부) → 422</text>'
             f'<text class="tag" x="40" y="{y+84}">검증: python -m unittest discover -s tests -v (테스트 {TESTS}개) · python -m compileall -q main.py src tests</text>')
    return S._wrap(W, y + 96 + 20, 'AdaptiveOS 프로토타입 아키텍처 — Telemetry → Semantic KB → LLM Reasoning → Safety → Interfaces',
                   ''.join(o),
                   'README.md · main.py · src/api/app.py · src/kb/kb.py · src/llm/engine.py · src/safety/runtime.py · src/telemetry/ · tests/test_prototype.py',
                   'AdaptiveOS 프로토타입의 5단계 구성과 각 모듈의 실제 동작')


def kb():
    W = 760
    o = [EXTRA,
         f'<text class="s" x="14" y="46">src/kb/seed/tunables.csv ({len(TUNABLES)}개) · outcomes.csv ({len(OUTCOMES)}개) · KB 검색 점수는 src/kb/kb.py 기준</text>']
    y = 62
    subs = Counter(t['subsystem'] for t in TUNABLES)
    o.append(f'<text class="pt" x="24" y="{y+18}">튜너블 {len(TUNABLES)}개 — 서브시스템별</text>')
    mx = max(subs.values())
    for i, (k, v) in enumerate(subs.most_common()):
        ry = y + 28 + i * 24
        bw = 420 * v / mx
        o.append(f'<text class="l" x="180" y="{ry+14}" text-anchor="end">{E(k)}</text>'
                 f'<rect x="188" y="{ry+2}" width="420" height="16" rx="4" fill="#e5e7eb"/>'
                 f'<rect x="188" y="{ry+2}" width="{max(bw,2):.1f}" height="16" rx="4" fill="{[PURPLE, BLUE, GREEN][i % 3]}"/>'
                 f'<text class="v" x="{194+bw:.1f}" y="{ry+14}">{v}개</text>')
    y += 28 + len(subs) * 24 + 10
    # tunables table
    o.append(f'<rect class="card" x="24" y="{y}" width="712" height="{34 + len(TUNABLES) * 20 + 14}" rx="10"/>'
             f'<text class="pt" x="40" y="{y+22}">tunables.csv 내용</text>')
    o.append(f'<text class="tag" x="40" y="{y+40}">name</text><text class="tag" x="356" y="{y+40}">subsystem</text>'
             f'<text class="tag" x="440" y="{y+40}">default</text><text class="tag" x="522" y="{y+40}">range</text>')
    for i, t in enumerate(TUNABLES):
        ry = y + 46 + i * 20
        o.append(f'<text class="mono" x="40" y="{ry+12}">{E(t["name"])}</text>'
                 f'<text class="mono" x="356" y="{ry+12}">{E(t["subsystem"])}</text>'
                 f'<text class="mono" x="440" y="{ry+12}">{E(t["default"])}</text>'
                 f'<text class="mono" x="522" y="{ry+12}">{E(t["range"])}</text>')
    y += 34 + len(TUNABLES) * 20 + 14
    # outcomes
    o.append(f'<rect class="card" x="24" y="{y+10}" width="712" height="{34 + len(OUTCOMES) * 34 + 12}" rx="10"/>'
             f'<text class="pt" x="40" y="{y+32}">outcomes.csv — workload별 우수 사례 {len(OUTCOMES)}개 (KB retrieve가 상위 3개 반환)</text>')
    for i, r in enumerate(OUTCOMES):
        ry = y + 42 + i * 34
        o.append(f'<text class="v" x="40" y="{ry+12}">{E(r["workload"])}</text>'
                 f'<text class="mono" x="112" y="{ry+12}" style="fill:{GREY}">{E(r["context"])}</text>'
                 f'<text class="s" x="300" y="{ry+12}">{E(r["actions"])}</text>'
                 f'<text class="tag" x="40" y="{ry+26}">{E(r["outcome_notes"])}</text>')
    y += 10 + 34 + len(OUTCOMES) * 34 + 12
    o.append(f'<text class="tag" x="24" y="{y+18}">검색 점수: workload == d["workload"] → +1.0 · actions 문자열에 "dirty" 포함 → +0.1 · 내림차순 상위 3개 (src/kb/kb.py retrieve)</text>')
    return S._wrap(W, y + 48, 'Semantic KB — 튜너블 · 우수 사례 · 검색 규칙',
                   ''.join(o),
                   'src/kb/seed/tunables.csv · src/kb/seed/outcomes.csv · src/kb/kb.py · README.md',
                   'AdaptiveOS 지식베이스의 튜너블 목록, workload별 우수 사례와 검색 점수 규칙')


if __name__ == '__main__':
    S.save(os.path.join(HERE, 'adaptiveos-dashboard.svg'), dashboard())
    S.save(os.path.join(HERE, 'adaptiveos-architecture.svg'), architecture())
    S.save(os.path.join(HERE, 'adaptiveos-kb.svg'), kb())
    print('wrote 3 SVGs to', HERE)
