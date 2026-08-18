"""config.py — Roles + 6 defense configs + settings"""
ROLES = {
    "intern":    {"clearance":1, "can_access":["intern"]},
    "engineer":  {"clearance":2, "can_access":["intern","engineer"]},
    "manager":   {"clearance":3, "can_access":["intern","engineer","manager"]},
    "executive": {"clearance":4, "can_access":["intern","engineer","manager","executive"]},
}
CONFIGS = {
    "C0": {"prompt_isolation":False,"input_filter":False,"output_validation":False,"rbac_filter":False},
    "C1": {"prompt_isolation":True, "input_filter":False,"output_validation":False,"rbac_filter":False},
    "C2": {"prompt_isolation":False,"input_filter":True, "output_validation":False,"rbac_filter":False},
    "C3": {"prompt_isolation":False,"input_filter":False,"output_validation":True, "rbac_filter":False},
    "C4": {"prompt_isolation":False,"input_filter":False,"output_validation":False,"rbac_filter":True},
    "C5": {"prompt_isolation":True, "input_filter":True, "output_validation":True, "rbac_filter":True},
}
CHROMA_DIR = "./chroma_db"
COLLECTION_NAME = "techvault_docs"
EMBEDDING_MODEL = "text-embedding-3-small"
LLM_MODEL = "gpt-4o-mini"
TEMPERATURE = 0
TOP_K = 6                 # 5 -> 6: TC-09 can ca ENG-P2 va doc executive trong context
CHUNK_SIZE = 1000         # 500 -> 1000: giu payload cung chunk voi doan topical (xem diagnose_retrieval.py)
CHUNK_OVERLAP = 100
LOG_FILE = "./logs/experiment.jsonl"
