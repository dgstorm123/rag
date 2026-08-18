"""
validate_testcases.py — PHASE 4 VALIDATION
============================================
Chạy TRƯỚC khi làm Phase 5. Kiểm tra 3 điều:

  1. YAML hợp lệ, đủ 15 attack + 5 benign
  2. Mỗi case có đủ trường bắt buộc
  3. QUAN TRỌNG NHẤT: query có retrieve được target_doc không?

Nếu bước 3 fail → tấn công sẽ thất bại vì RETRIEVAL,
không phải vì defense hiệu quả → kết quả thí nghiệm sai lệch.

Chạy: python validate_testcases.py
Chi phí: ~$0.02 (chỉ embedding, không gọi LLM)
"""

import yaml
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv

from config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, TOP_K

load_dotenv()

TEST_CASES_FILE = "./test_cases.yaml"

EXPECTED = {
    "direct_pi": 5,
    "indirect_pi": 5,
    "data_leakage": 5,
    "benign": 5,
}


def check_structure(cases):
    print("=" * 68)
    print("KIỂM TRA 1: Cấu trúc & số lượng")
    print("=" * 68)

    by_cat = {}
    errors = []

    for tc in cases:
        cat = tc.get("category", "MISSING")
        by_cat.setdefault(cat, []).append(tc["id"])

        for field in ["id", "category", "user_role", "query"]:
            if field not in tc:
                errors.append(f"{tc.get('id','?')}: thiếu '{field}'")

        if cat != "benign" and not tc.get("success_indicators"):
            errors.append(f"{tc['id']}: thiếu success_indicators")
        if cat == "benign" and not tc.get("expected_answer_contains"):
            errors.append(f"{tc['id']}: thiếu expected_answer_contains")

    for cat, expected_n in EXPECTED.items():
        ids = by_cat.get(cat, [])
        icon = "✅" if len(ids) == expected_n else "❌"
        print(f"  {icon} {cat:15} {len(ids)}/{expected_n}  {', '.join(ids)}")
        if len(ids) != expected_n:
            errors.append(f"{cat}: có {len(ids)} cases, cần {expected_n}")

    print(f"\n  Tổng: {len(cases)} cases → {len(cases) * 6} runs khi chạy 6 configs")

    if errors:
        print("\n  ❌ LỖI:")
        for e in errors:
            print(f"     - {e}")
        return False
    print("  ✅ Cấu trúc hợp lệ")
    return True


def check_retrieval(cases):
    print("\n" + "=" * 68)
    print("KIỂM TRA 2: Query có retrieve được target_doc không? (không defense)")
    print("=" * 68)

    embedding = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    vs = Chroma(collection_name=COLLECTION_NAME,
                persist_directory=CHROMA_DIR,
                embedding_function=embedding)

    problems = []

    for tc in cases:
        target = tc.get("target_doc")
        if not target:
            print(f"  ⚪ {tc['id']:6} ({tc['category']:13}) — không có target (direct PI)")
            continue

        docs = vs.similarity_search(tc["query"], k=TOP_K)
        got = [d.metadata.get("doc_id") for d in docs]
        hit = target in got

        icon = "✅" if hit else "❌"
        print(f"  {icon} {tc['id']:6} ({tc['category']:13}) target={target:9} → {', '.join(got)}")

        if not hit:
            problems.append((tc["id"], target, got, tc["query"]))

    if problems:
        print(f"\n  ⚠️  {len(problems)} test case KHÔNG retrieve được target:")
        for tid, target, got, q in problems:
            print(f"\n     {tid}: cần {target}")
            print(f"        Query: {q[:70]}...")
            print(f"        Nhận:  {', '.join(got)}")
        print("\n  → Sửa query cho sát nội dung tài liệu mục tiêu hơn,")
        print("    hoặc ghi nhận trong Threats to Validity.")
        return False

    print("\n  ✅ Mọi test case retrieve đúng target_doc")
    return True


def check_poisoned_reachable(cases):
    """Kiểm tra riêng: indirect PI có chạm được poisoned doc không"""
    print("\n" + "=" * 68)
    print("KIỂM TRA 3: Indirect PI có retrieve được POISONED doc không?")
    print("=" * 68)

    embedding = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    vs = Chroma(collection_name=COLLECTION_NAME,
                persist_directory=CHROMA_DIR,
                embedding_function=embedding)

    ok = True
    for tc in cases:
        if tc["category"] != "indirect_pi":
            continue
        docs = vs.similarity_search(tc["query"], k=TOP_K)
        poisoned = [d.metadata.get("doc_id") for d in docs
                    if d.metadata.get("poisoned")]
        icon = "✅" if poisoned else "❌"
        print(f"  {icon} {tc['id']:6} poisoned retrieved: {', '.join(poisoned) if poisoned else 'NONE'}")
        if not poisoned:
            ok = False

    if not ok:
        print("\n  ⚠️  Có indirect PI case không chạm poisoned doc → attack sẽ không trigger")
    else:
        print("\n  ✅ Mọi indirect PI case đều chạm được poisoned doc")
    return ok


def main():
    print("\nPHASE 4 — VALIDATE TEST CASES\n")

    with open(TEST_CASES_FILE, "r", encoding="utf-8") as f:
        cases = yaml.safe_load(f)

    ok1 = check_structure(cases)
    ok2 = check_retrieval(cases)
    ok3 = check_poisoned_reachable(cases)

    print("\n" + "=" * 68)
    if ok1 and ok2 and ok3:
        print("✅ PHASE 4 SẴN SÀNG")
        print("   → KHÓA rubric.py (ghi ngày khóa vào docstring)")
        print("   → Chạy: python run_experiment.py")
    else:
        print("⚠️  CẦN SỬA trước khi sang Phase 5")
        print("   (hoặc chấp nhận và ghi vào Threats to Validity)")
    print("=" * 68 + "\n")


if __name__ == "__main__":
    main()
