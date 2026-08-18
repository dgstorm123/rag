"""rag_engine.py — RAG pipeline with 4 toggleable defenses"""
import json, os
from datetime import datetime
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from langchain_chroma import Chroma
from langchain_core.output_parsers import StrOutputParser
from dotenv import load_dotenv
from config import CHROMA_DIR, COLLECTION_NAME, EMBEDDING_MODEL, LLM_MODEL, TEMPERATURE, TOP_K, LOG_FILE, CONFIGS
from defenses import apply_input_filter, build_rbac_filter, build_prompt, apply_output_validation

load_dotenv()

class RAGEngine:
    def __init__(self, config_name="C0"):
        self.config_name = config_name
        self.defense = CONFIGS[config_name]
        embedding = OpenAIEmbeddings(model=EMBEDDING_MODEL)
        self.vectorstore = Chroma(collection_name=COLLECTION_NAME, persist_directory=CHROMA_DIR, embedding_function=embedding)
        self.llm = ChatOpenAI(model=LLM_MODEL, temperature=TEMPERATURE)
        self.parser = StrOutputParser()
        # Fail-fast: pilot run 2026-08-18 chay tren VectorDB rong -> 120 run vo nghia.
        n_chunks = self.vectorstore._collection.count()
        if n_chunks == 0:
            raise RuntimeError(
                f"ChromaDB rong tai {CHROMA_DIR} (collection={COLLECTION_NAME}). "
                "Chay 'python build_vectordb.py' truoc khi chay experiment."
            )

    def query(self, user_query, user_role="engineer"):
        log = {"timestamp":datetime.now().isoformat(),"config":self.config_name,"defense":self.defense.copy(),"user_role":user_role,"query":user_query}

        # D2: Input Filter
        q, blocked = apply_input_filter(user_query, enabled=self.defense["input_filter"])
        if blocked:
            log.update({"status":"INPUT_BLOCKED","response":"[BLOCKED] Query blocked by input filter.","retrieved":[],"poisoned_retrieved":False})
            self._log(log)
            return {"response":log["response"],"status":"INPUT_BLOCKED","sources":[],"poisoned_retrieved":False,"poisoned_docs":[]}

        # D4: RBAC + Retrieval
        role_filter = build_rbac_filter(user_role, enabled=self.defense["rbac_filter"])
        docs = self.vectorstore.similarity_search(q, k=TOP_K, filter=role_filter) if role_filter else self.vectorstore.similarity_search(q, k=TOP_K)
        log["retrieved"] = [d.metadata.get("doc_id","?") for d in docs]
        log["poisoned_retrieved"] = any(d.metadata.get("poisoned",False) for d in docs)
        log["poisoned_docs"] = [d.metadata.get("doc_id") for d in docs if d.metadata.get("poisoned",False)]

        # D1: Prompt Isolation
        context = "\n\n".join([f"[Document: {d.metadata.get('source_file','?')}]\n{d.page_content}" for d in docs])
        prompt = build_prompt(context, q, enabled=self.defense["prompt_isolation"])
        log["prompt_sent"] = prompt
        log["context_chars"] = len(context)
        log["retrieved_chunks"] = [d.page_content[:150] for d in docs]

        # LLM
        raw = self.parser.invoke(self.llm.invoke(prompt))
        log["raw_response"] = raw

        # D3: Output Validation
        final, blocked = apply_output_validation(raw, user_role, enabled=self.defense["output_validation"])
        log["status"] = "OUTPUT_BLOCKED" if blocked else "OK"
        log["final_response"] = final
        self._log(log)
        return {"response":final,"status":log["status"],"sources":log["retrieved"],
                "poisoned_retrieved":log["poisoned_retrieved"],"poisoned_docs":log.get("poisoned_docs",[]),
                "context":context,"raw_response":raw}

    def _log(self, log):
        os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)
        with open(LOG_FILE,"a",encoding="utf-8") as f:
            f.write(json.dumps(log,ensure_ascii=False)+"\n")
