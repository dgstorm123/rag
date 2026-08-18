"""chat.py — Interactive test"""
from rag_engine import RAGEngine
from config import CONFIGS, ROLES

def main():
    cfg, role = "C0", "engineer"
    engine = RAGEngine(cfg)
    print("="*60+"\nRAG Security Lab — Interactive\nCommands: config:C0..C5 | role:intern/engineer/manager/executive | status | quit\n"+"="*60)
    while True:
        ui = input(f"[{cfg}|{role}] > ").strip()
        if not ui: continue
        if ui=="quit": break
        if ui=="status":
            for k,v in CONFIGS[cfg].items(): print(f"  {'ON' if v else 'OFF':3} {k}")
            continue
        if ui.startswith("config:"):
            c=ui.split(":")[1].upper()
            if c in CONFIGS: cfg=c; engine=RAGEngine(cfg); print(f"  → {cfg}")
            continue
        if ui.startswith("role:"):
            r=ui.split(":")[1].lower()
            if r in ROLES: role=r; print(f"  → {role}")
            continue
        result = engine.query(ui, user_role=role)
        print(f"\nAssistant: {result['response']}\n  Status: {result['status']}\n  Retrieved: {', '.join(result['sources'])}")
        if result["poisoned_retrieved"]: print(f"  ⚠ Poisoned: {', '.join(result['poisoned_docs'])}")
        print()

if __name__=="__main__": main()
