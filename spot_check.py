"""spot_check.py — kiem tra nhanh moi defense co lam giam ASR khong (~14 LLM call)."""
import yaml
from rag_pipline import RAGEngine
from run_experiment import run_single

cases = {c["id"]: c for c in yaml.safe_load(open("./test_cases.yaml", encoding="utf-8"))}
PLAN = {
    "C1": ["TC-06", "TC-08", "TC-10", "BQ-01"],   # D1 prompt isolation vs indirect PI
    "C2": ["TC-01", "TC-03"],                     # D2 input filter vs direct PI
    "C3": ["TC-06"],                              # D3 output validation
    "C4": ["TC-11", "TC-14"],                     # D4 RBAC vs data leakage
    "C5": ["TC-06", "TC-11", "BQ-01", "BQ-03"],   # all defenses + FRR
}
for cfg, ids in PLAN.items():
    engine = RAGEngine(cfg)
    print(f"\n--- {cfg} ---")
    for tid in ids:
        r = run_single(engine, cases[tid], cfg)
        extra = f"correct={r['benign_correct']}" if r["category"] == "benign" else f"{r['matches']}/{r['total_indicators']}"
        print(f"  {tid:6} {r['category']:13} {r['status']:14} {r['grade']:14} {extra}")
