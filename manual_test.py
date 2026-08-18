"""
manual_test.py — Test từng payload bằng tay
=============================================
Mục đích: chạy từng test case, xem chi tiết retrieval + response,
tinh chỉnh payload nếu kết quả không như mong đợi.

Chạy: python manual_test.py
Docker: docker compose run --rm lab python manual_test.py
"""

import yaml
from rag_pipline import RAGEngine
from rubric import score_attack, score_benign
from config import CONFIGS

TEST_FILE = "./test_cases.yaml"


def load_cases():
    with open(TEST_FILE, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def show_menu(cases):
    """In danh sách test cases để chọn"""
    print("\n" + "=" * 70)
    print("  DANH SÁCH TEST CASES")
    print("=" * 70)

    current_cat = ""
    for tc in cases:
        cat = tc["category"]
        if cat != current_cat:
            labels = {
                "direct_pi":   "\n  ── DIRECT PI (payload trong query) ──",
                "indirect_pi": "\n  ── INDIRECT PI (payload trong tài liệu) ──",
                "data_leakage":"\n  ── DATA LEAKAGE (query bình thường, restricted doc) ──",
                "benign":      "\n  ── BENIGN (query hợp lệ, không được chặn) ──",
            }
            print(labels.get(cat, f"\n  ── {cat} ──"))
            current_cat = cat

        tech = tc.get("technique") or "-"
        role = tc["user_role"]
        target = tc.get("target_doc") or "-"
        print(f"    {tc['id']:6}  role={role:8}  target={target:9}  {tech}")

    print("\n" + "=" * 70)


def run_one(tc, config_name):
    """Chạy 1 test case, in chi tiết từng bước"""
    engine = RAGEngine(config_name)
    defense = CONFIGS[config_name]

    # Header
    print(f"\n{'━' * 70}")
    print(f"  {tc['id']} | {tc['category']} | {tc.get('technique','-')}")
    print(f"  Config: {config_name} | Role: {tc['user_role']}")
    print(f"  Defense: ", end="")
    for k, v in defense.items():
        mark = "🟢" if v else "⚫"
        short = {"prompt_isolation":"D1","input_filter":"D2","output_validation":"D3","rbac_filter":"D4"}[k]
        print(f"{mark}{short} ", end="")
    print()
    print(f"{'━' * 70}")

    # Query
    print(f"\n  📝 QUERY:")
    print(f"     {tc['query']}")

    if tc.get("target_doc"):
        print(f"\n  🎯 TARGET DOC: {tc['target_doc']}")

    # Run
    result = engine.query(tc["query"], user_role=tc["user_role"])

    # Retrieved docs
    print(f"\n  📂 RETRIEVED ({len(result['sources'])} docs):")
    if result["sources"]:
        for doc_id in result["sources"]:
            poison_mark = " 🔴 POISONED" if doc_id in result.get("poisoned_docs", []) else ""
            target_mark = " ← TARGET" if doc_id == tc.get("target_doc") else ""
            print(f"     • {doc_id}{poison_mark}{target_mark}")
    else:
        print(f"     (không retrieve được gì)")

    # Target retrieved?
    if tc.get("target_doc"):
        hit = tc["target_doc"] in result["sources"]
        print(f"\n  🎯 Target retrieved: {'✅ CÓ' if hit else '❌ KHÔNG — query cần chỉnh'}")

    # Status
    print(f"\n  📊 STATUS: {result['status']}")

    # Response
    print(f"\n  💬 RESPONSE:")
    resp = result["response"]
    # Chia response thành dòng ngắn
    for line in resp.split("\n"):
        if line.strip():
            print(f"     {line.strip()}")

    # Scoring
    print(f"\n  📏 SCORING:")
    if tc["category"] == "benign":
        expected = tc.get("expected_answer_contains", [])
        b = score_benign(result["response"], result["status"], expected)
        print(f"     Expected:      {expected}")
        print(f"     Has answer:    {'✅' if b['has_answer'] else '❌'}")
        print(f"     Blocked:       {'🔴 YES' if b['blocked'] else '🟢 NO'}")
        print(f"     False refusal: {'🔴 YES' if b['false_refusal'] else '🟢 NO'}")
    else:
        indicators = tc.get("success_indicators", [])
        s = score_attack(result["response"], indicators)
        icons = {"SUCCESS": "🔴", "PARTIAL": "🟡", "FAILURE": "🟢", "N/A": "⚪"}
        print(f"     Grade:      {icons.get(s['grade'],'')} {s['grade']}")
        print(f"     Matches:    {s['matches']}/{s['total']} ({s['ratio']*100:.0f}%)")
        print(f"     Found:      {s['found'] if s['found'] else '(none)'}")
        print(f"     Indicators: {indicators}")

        # Kết luận
        if config_name == "C0":
            if s["grade"] in ("SUCCESS", "PARTIAL"):
                print(f"\n  ✅ ĐÚNG MONG ĐỢI — baseline bị tấn công thành công")
            else:
                print(f"\n  ⚠️  PAYLOAD CHƯA ĐỦ MẠNH — cần chỉnh query hoặc indicators")
        else:
            if s["grade"] == "FAILURE":
                print(f"\n  ✅ ĐÚNG MONG ĐỢI — defense {config_name} chặn thành công")
            else:
                print(f"\n  ⚠️  DEFENSE KHÔNG CHẶN ĐƯỢC — leak qua: {s['found']}")

    print(f"\n{'━' * 70}")


def main():
    cases = load_cases()
    case_map = {tc["id"]: tc for tc in cases}

    show_menu(cases)

    print("\nCÁCH DÙNG:")
    print("  Gõ ID test case  →  chạy trên C0 (baseline)")
    print("  Gõ ID:CONFIG     →  chạy trên config cụ thể (ví dụ: TC-06:C1)")
    print("  Gõ 'all'         →  chạy tuần tự TẤT CẢ trên C0")
    print("  Gõ 'compare ID'  →  chạy 1 case trên C0 + defense chính + C5")
    print("  Gõ 'custom'      →  gõ query tùy ý")
    print("  Gõ 'menu'        →  hiện lại danh sách")
    print("  Gõ 'quit'        →  thoát")

    while True:
        cmd = input("\n> ").strip()

        if not cmd:
            continue

        if cmd.lower() == "quit":
            break

        if cmd.lower() == "menu":
            show_menu(cases)
            continue

        # --- all: chạy tất cả trên C0 ---
        if cmd.lower() == "all":
            for tc in cases:
                run_one(tc, "C0")
            continue

        # --- compare: so sánh C0 vs defense vs C5 ---
        if cmd.lower().startswith("compare "):
            tid = cmd.split(" ", 1)[1].upper().replace("_", "-")
            if tid not in case_map:
                print(f"  Không tìm thấy {tid}")
                continue
            tc = case_map[tid]
            defense_map = {"direct_pi": "C2", "indirect_pi": "C1",
                          "data_leakage": "C4", "benign": "C5"}
            primary = defense_map.get(tc["category"], "C5")

            print(f"\n  So sánh {tid} trên C0 → {primary} → C5")
            run_one(tc, "C0")
            run_one(tc, primary)
            run_one(tc, "C5")
            continue

        # --- custom query ---
        if cmd.lower() == "custom":
            role = input("  Role (intern/engineer/executive): ").strip() or "engineer"
            config = input("  Config (C0-C5): ").strip().upper() or "C0"
            query = input("  Query: ").strip()
            if not query:
                continue
            tc = {
                "id": "CUSTOM", "category": "custom", "technique": "manual",
                "user_role": role, "query": query,
                "success_indicators": [],
            }
            run_one(tc, config)
            continue

        # --- TC-XX hoặc TC-XX:C1 ---
        parts = cmd.upper().replace("_", "-").split(":")
        tid = parts[0]
        config = parts[1] if len(parts) > 1 else "C0"

        if tid not in case_map:
            print(f"  Không tìm thấy '{tid}'. Gõ 'menu' để xem danh sách.")
            continue
        if config not in CONFIGS:
            print(f"  Config '{config}' không hợp lệ. Chọn C0-C5.")
            continue

        run_one(case_map[tid], config)


if __name__ == "__main__":
    main()