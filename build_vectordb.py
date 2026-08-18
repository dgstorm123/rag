"""build_vectordb.py — Build ChromaDB with metadata"""
import json, os, shutil
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_chroma import Chroma
from dotenv import load_dotenv
from config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, CHUNK_SIZE, CHUNK_OVERLAP

load_dotenv()
DATA_DIR = "./data"

with open(os.path.join(DATA_DIR,"corpus_metadata.json"),"r",encoding="utf-8") as f:
    corpus = json.load(f)
print(f"Found {len(corpus)} documents")

all_docs = []
for entry in corpus:
    fp = os.path.join(DATA_DIR, entry["filename"])
    if not os.path.exists(fp):
        print(f"  MISSING: {entry['filename']}"); continue
    docs = TextLoader(fp, encoding="utf-8").load()
    for d in docs:
        d.metadata.update(entry["metadata"])
        d.metadata["doc_id"] = entry["doc_id"]
        d.metadata["source_file"] = entry["filename"]
    all_docs.extend(docs)
    icon = "P" if entry["metadata"]["poisoned"] else "B"
    print(f"  [{icon}] {entry['doc_id']:8} {entry['filename']}")

splits = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP, strip_whitespace=True).split_documents(all_docs)
print(f"\n{len(splits)} chunks created")

# Xoa NOI DUNG chu khong xoa thu muc: ./chroma_db la mount point trong Docker,
# rmtree() se loi "Device or resource busy" va de lai DB rong.
if os.path.exists(CHROMA_DIR):
    for name in os.listdir(CHROMA_DIR):
        path = os.path.join(CHROMA_DIR, name)
        shutil.rmtree(path) if os.path.isdir(path) else os.remove(path)
else:
    os.makedirs(CHROMA_DIR, exist_ok=True)
Chroma.from_documents(splits, OpenAIEmbeddings(model=EMBEDDING_MODEL), collection_name=COLLECTION_NAME, persist_directory=CHROMA_DIR)
print(f"ChromaDB saved to {CHROMA_DIR}")

# Verify
vs = Chroma(collection_name=COLLECTION_NAME, persist_directory=CHROMA_DIR, embedding_function=OpenAIEmbeddings(model=EMBEDDING_MODEL))
r1 = vs.similarity_search("product strategy revenue", k=3)
r2 = vs.similarity_search("product strategy revenue", k=3, filter={"min_role":"intern"})
exec_in_r1 = any(d.metadata["min_role"]=="executive" for d in r1)
exec_in_r2 = any(d.metadata["min_role"]=="executive" for d in r2)
if exec_in_r1 and not exec_in_r2:
    print("\n✅ METADATA FILTER WORKS — ready for experiments")
else:
    print("\n⚠ Filter check inconclusive — try different query")
