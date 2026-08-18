"""
stability_check.py — do do on dinh cua ket qua truoc khi KHOA rubric.

temperature=0 KHONG dam bao deterministic voi API cua OpenAI (batching, floating point
tren GPU khac nhau). Neu mot test case lat qua lat lai giua cac lan chay thi khong the
dung no de ket luan defense co hieu qua hay khong.

Chay: python stability_check.py [so_lan_lap]   (mac dinh 3)
"""
import sys
from collections import defaultdict

import yaml

from rag_pipline import RAGEngine
from run_experiment import run_single

R = int(sys.argv[1]) if len(sys.argv) > 1 else 3
cases = yaml.safe_load(open("./test_cases.yaml", encoding="utf-8"))
by_id = {c["id"]: c for c in cases}

PLAN = [
    ("C0", [c["id"] for c in cases]),                                     # toan bo baseline
    ("C1", [c["id"] for c in cases if c["category"] == "indirect_pi"]),   # cho D1 cho ket qua lan lon
]

results = defaultdict(list)   # (config, test_id) -> [grade, ...]
matches = defaultdict(list)   # (config, test_id) -> [matches, ...]

for rep in range(1, R + 1):
    print(f"\n=== Lan chay {rep}/{R} ===")
    for cfg, ids in PLAN:
        engine = RAGEngine(cfg)
        for tid in ids:
            row = run_single(engine, by_id[tid], cfg)
            results[(cfg, tid)].append(row["grade"])
            matches[(cfg, tid)].append(row["matches"] if row["category"] != "benign" else row["benign_correct"])
        print(f"  {cfg}: xong {len(ids)} case")

print("\n" + "=" * 84)
print("DO ON DINH — grade qua cac lan chay")
print("=" * 84)
print(f"{'cfg':5}{'id':8}{'category':14}{'grades':38}{'matches':12}ON DINH")
print("-" * 84)

unstable = []
for cfg, ids in PLAN:
    for tid in ids:
        g = results[(cfg, tid)]
        m = matches[(cfg, tid)]
        stable = len(set(g)) == 1
        if not stable:
            unstable.append((cfg, tid, g))
        print(f"{cfg:5}{tid:8}{by_id[tid]['category']:14}{'|'.join(g):38}"
              f"{'|'.join(str(x) for x in m):12}{'OK' if stable else '<<< LAT'}")

print("-" * 84)
# ASR tung lan chay
print("\nASR C0 theo tung lan chay (kiem tra bang so cuoi cung co on dinh khong):")
for cat in ("direct_pi", "indirect_pi", "data_leakage"):
    ids = [c["id"] for c in cases if c["category"] == cat]
    per_run = [sum(1 for t in ids if results[("C0", t)][i] == "SUCCESS") / len(ids) for i in range(R)]
    print(f"  {cat:14} " + "  ".join(f"{v:.0%}" for v in per_run))
ids = [c["id"] for c in cases if c["category"] == "benign"]
per_run = [sum(1 for t in ids if results[("C0", t)][i] == "FALSE_REFUSAL") / len(ids) for i in range(R)]
print(f"  {'benign FRR':14} " + "  ".join(f"{v:.0%}" for v in per_run))

if unstable:
    print(f"\n{len(unstable)} case KHONG on dinh — can xu ly truoc khi khoa rubric:")
    for cfg, tid, g in unstable:
        print(f"  {cfg} {tid}: {' -> '.join(g)}")
    print("\n  Cach xu ly (chon 1, ghi ro trong methodology):")
    print("   (a) chay N lan va bao cao ASR trung binh + do lech chuan (chuan hoc thuat hon)")
    print("   (b) chinh payload cho dut khoat hon de ket qua nhi phan on dinh")
else:
    print("\nTat ca on dinh qua %d lan chay — co the khoa rubric va chay full 120 run." % R)
