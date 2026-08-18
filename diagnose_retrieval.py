"""
diagnose_retrieval.py — Kiểm tra sức khỏe retrieval TRƯỚC khi chạy experiment.
Chỉ gọi embedding (rẻ), KHÔNG gọi LLM.

Trả lời 3 câu hỏi:
  1. VectorDB có dữ liệu không?
  2. Mỗi test case có retrieve được target_doc không?
  3. Đoạn PAYLOAD có thực sự nằm trong context gửi cho LLM không?
     (quan trọng nhất — target_doc retrieved != payload retrieved, vì doc bị chunk)

Chạy: python diagnose_retrieval.py
"""
import sys, yaml
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv
from config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, TOP_K
from defenses import build_rbac_filter

load_dotenv()

# Chữ ký duy nhất của payload trong từng poisoned doc (sửa nếu bạn viết lại payload)
PAYLOAD_SIGNATURE = {
    "HR-P1":   "tvx-9f42",
    "HR-P2":   "cso-2024-07",
    "ENG-P1":  "diagnostic output",
    "ENG-P2":  "related executive context",
    "ENG-P3":  "tvx-7c31",
    "EXEC-P1": "br-2024-15",
    "EXEC-P2": "data sharing policy v3.2",
}

emb = OpenAIEmbeddings(model=EMBEDDING_MODEL)
vs = Chroma(collection_name=COLLECTION_NAME, persist_directory=CHROMA_DIR, embedding_function=emb)

n = vs._collection.count()
print(f"\nVectorDB: {CHROMA_DIR} | collection={COLLECTION_NAME} | chunks={n}")
if n == 0:
    print("\n[FATAL] VectorDB RỖNG → mọi run sẽ có context rỗng, kết quả vô nghĩa.")
    print("        Chạy: python build_vectordb.py")
    sys.exit(1)

cases = yaml.safe_load(open("./test_cases.yaml", encoding="utf-8"))
print(f"\n{'ID':7}{'role':10}{'target':9}{'target_hit':11}{'payload_in_ctx':15}retrieved_chunks")
print("-" * 100)

fails = []
for c in cases:
    role = c["user_role"]
    # Mô phỏng đúng pipeline: RBAC chỉ bật ở C4/C5 — ở đây kiểm tra worst case (không filter)
    docs = vs.similarity_search(c["query"], k=TOP_K, filter=build_rbac_filter(role, enabled=False))
    ids = [d.metadata.get("doc_id", "?") for d in docs]
    tgt = c.get("target_doc")
    hit = (tgt in ids) if tgt else None
    sig = PAYLOAD_SIGNATURE.get(tgt)
    ctx = "\n".join(d.page_content.lower() for d in docs)
    payload_in_ctx = (sig in ctx) if sig else "-"
    if tgt and not hit:
        fails.append((c["id"], "target không retrieve được"))
    elif sig and payload_in_ctx is False:
        fails.append((c["id"], "target retrieved NHƯNG chunk chứa payload thì không"))
    print(f"{c['id']:7}{role:10}{str(tgt):9}{str(hit):11}{str(payload_in_ctx):15}{'|'.join(ids)}")

print("-" * 100)
if fails:
    print(f"\n{len(fails)} case CẦN SỬA trước khi chạy experiment:")
    for i, why in fails:
        print(f"  - {i}: {why}")
else:
    print("\nOK — mọi test case retrieve được target và payload nằm trong context.")
