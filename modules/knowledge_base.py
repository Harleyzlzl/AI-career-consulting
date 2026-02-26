"""
知识库构建与检索模块
- 使用 sentence-transformers (BGE-M3) 计算嵌入向量
- 使用 numpy 实现高效向量相似度检索
- 数据以 pickle 持久化存储，避免 ChromaDB 在 Windows 上的兼容性问题
"""

import os
import pickle
import numpy as np
import pandas as pd
from sentence_transformers import SentenceTransformer
from tqdm import tqdm
import config

_model = None
_store_cache = None
_store_cache_mtime = None

STORE_FILE = os.path.join(config.VECTOR_DB_PATH, "career_kb.pkl")


def _detect_device():
    try:
        import torch
        if torch.cuda.is_available():
            return "cuda"
    except ImportError:
        pass
    return "cpu"


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        device = _detect_device()
        print(f"加载嵌入模型 (设备: {device})...")
        _model = SentenceTransformer(config.EMBEDDING_MODEL_PATH, device=device)
    return _model


def _load_store() -> dict:
    if os.path.exists(STORE_FILE):
        with open(STORE_FILE, "rb") as f:
            return pickle.load(f)
    return {"documents": [], "metadatas": [], "ids": [], "embeddings": None}


def _load_store_cached(force_reload: bool = False) -> dict:
    global _store_cache, _store_cache_mtime
    if not os.path.exists(STORE_FILE):
        _store_cache = {"documents": [], "metadatas": [], "ids": [], "embeddings": None}
        _store_cache_mtime = None
        return _store_cache

    current_mtime = os.path.getmtime(STORE_FILE)
    if (
        force_reload
        or _store_cache is None
        or _store_cache_mtime is None
        or current_mtime != _store_cache_mtime
    ):
        _store_cache = _load_store()
        _store_cache_mtime = current_mtime
    return _store_cache


def _save_store(store: dict):
    global _store_cache, _store_cache_mtime
    os.makedirs(os.path.dirname(STORE_FILE), exist_ok=True)
    with open(STORE_FILE, "wb") as f:
        pickle.dump(store, f)
    _store_cache = store
    _store_cache_mtime = os.path.getmtime(STORE_FILE)


def encode_texts(texts: list[str], batch_size: int = 64) -> np.ndarray:
    model = get_model()
    return model.encode(texts, batch_size=batch_size, show_progress_bar=True, normalize_embeddings=True)


# ===================== 数据构建 =====================

def build_esco_occupation_docs():
    occ_path = os.path.join(config.ESCO_DIR, "occupations.csv")
    rel_path = os.path.join(config.ESCO_DIR, "occupation_skill_relations.csv")
    skills_path = os.path.join(config.ESCO_DIR, "skills.csv")

    if not all(os.path.exists(p) for p in [occ_path, rel_path, skills_path]):
        print("ESCO 数据文件缺失，跳过")
        return [], [], []

    print("加载 ESCO 数据...")
    df_occ = pd.read_csv(occ_path)
    df_rel = pd.read_csv(rel_path)
    df_skills = pd.read_csv(skills_path)

    skill_name_map = dict(zip(df_skills["ID"], df_skills["PREFERREDLABEL"]))
    essential_rels = df_rel[df_rel["RELATIONTYPE"] == "essential"]
    occ_skills = essential_rels.groupby("OCCUPATIONID")["SKILLID"].apply(list).to_dict()

    documents, metadatas, ids = [], [], []

    for _, row in tqdm(df_occ.iterrows(), total=len(df_occ), desc="构建ESCO文档"):
        occ_id = row["ID"]
        title = row["PREFERREDLABEL"]
        desc = str(row.get("DESCRIPTION", ""))[:1500]
        alt_labels = str(row.get("ALTLABELS", "")).replace("\n", ", ")

        skill_ids = occ_skills.get(occ_id, [])
        skill_names = [skill_name_map[sid] for sid in skill_ids if sid in skill_name_map]

        doc_text = f"Occupation: {title}\n"
        if alt_labels and alt_labels != "nan":
            doc_text += f"Also known as: {alt_labels}\n"
        if desc and desc != "nan":
            doc_text += f"Description: {desc}\n"
        if skill_names:
            doc_text += f"Required skills: {', '.join(skill_names[:20])}\n"
        doc_text += "Source: ESCO taxonomy"

        documents.append(doc_text)
        metadatas.append({"source": "esco", "title": title, "occupation_id": str(occ_id)})
        ids.append(f"esco_{occ_id}")

    return documents, metadatas, ids


def build_onet_enriched_docs():
    occ_path = os.path.join(config.ONET_DIR, "Occupation Data.xlsx")
    skills_path = os.path.join(config.ONET_DIR, "Skills.xlsx")
    knowledge_path = os.path.join(config.ONET_DIR, "Knowledge.xlsx")
    content_path = os.path.join(config.ONET_DIR, "Content Model Reference.xlsx")
    interests_path = os.path.join(config.ONET_DIR, "Interests.xlsx")

    if not os.path.exists(occ_path):
        print("O*NET 数据文件缺失，跳过")
        return [], [], []

    print("加载 O*NET 数据...")
    df_occ = pd.read_excel(occ_path)
    df_content = pd.read_excel(content_path)
    element_map = dict(zip(df_content["Element ID"], df_content["Element Name"]))

    def load_scored_elements(path, threshold=3.0):
        if not os.path.exists(path):
            return {}
        df = pd.read_excel(path)
        df = df[df["Scale ID"] == "IM"]
        df = df[df["Data Value"] > threshold]
        grouped = {}
        for _, r in df.iterrows():
            code = r["O*NET-SOC Code"]
            name = element_map.get(r["Element ID"], r["Element ID"])
            grouped.setdefault(code, []).append(name)
        return grouped

    skills_map = load_scored_elements(skills_path)
    knowledge_map = load_scored_elements(knowledge_path, threshold=2.5)

    interest_map = {}
    if os.path.exists(interests_path):
        df_int = pd.read_excel(interests_path)
        df_int = df_int[df_int["Scale ID"] == "OI"]
        df_int = df_int[df_int["Data Value"] > 4.0]
        for _, r in df_int.iterrows():
            code = r["O*NET-SOC Code"]
            name = element_map.get(r["Element ID"], r["Element ID"])
            interest_map.setdefault(code, []).append(name)

    documents, metadatas, ids = [], [], []

    for _, row in tqdm(df_occ.iterrows(), total=len(df_occ), desc="构建O*NET文档"):
        code = row["O*NET-SOC Code"]
        title = row["Title"]
        desc = row["Description"]

        skills = list(dict.fromkeys(skills_map.get(code, [])))[:15]
        knowledge = list(dict.fromkeys(knowledge_map.get(code, [])))[:10]
        interests = list(dict.fromkeys(interest_map.get(code, [])))[:5]

        doc_text = f"Job Title: {title}\nDescription: {desc}\n"
        if skills:
            doc_text += f"Core Skills: {', '.join(skills)}\n"
        if knowledge:
            doc_text += f"Knowledge Required: {', '.join(knowledge)}\n"
        if interests:
            doc_text += f"Interest Types: {', '.join(interests)}\n"
        doc_text += "Source: O*NET Database"

        documents.append(doc_text)
        metadatas.append({"source": "onet", "code": code, "title": title})
        ids.append(f"onet_{code}")

    return documents, metadatas, ids


# ===================== 检索 =====================

def search_occupations(query: str, n_results: int = 10, source_filter: str = None) -> dict:
    """基于余弦相似度的向量检索"""
    empty = {"documents": [[]], "metadatas": [[]], "ids": [[]], "distances": [[]]}

    store = _load_store_cached()
    if not store["documents"] or store["embeddings"] is None:
        print("知识库为空，请先运行 python build_knowledge_base.py")
        return empty

    query_vec = encode_texts([query])[0]
    all_embeddings = store["embeddings"]

    similarities = all_embeddings @ query_vec

    if source_filter:
        mask = np.array([m.get("source") == source_filter for m in store["metadatas"]])
        similarities = np.where(mask, similarities, -1.0)

    top_k = min(n_results, len(store["documents"]))
    top_indices = np.argsort(similarities)[-top_k:][::-1]

    return {
        "documents": [[store["documents"][i] for i in top_indices]],
        "metadatas": [[store["metadatas"][i] for i in top_indices]],
        "ids": [[store["ids"][i] for i in top_indices]],
        "distances": [[float(1 - similarities[i]) for i in top_indices]],
    }


# ===================== 构建入口 =====================

def build_full_knowledge_base():
    all_docs, all_metas, all_ids = [], [], []

    print("=" * 50)
    print("第 1 步：构建 O*NET 增强文档")
    docs, metas, ids = build_onet_enriched_docs()
    all_docs.extend(docs)
    all_metas.extend(metas)
    all_ids.extend(ids)
    print(f"O*NET: {len(docs)} 条")

    print("=" * 50)
    print("第 2 步：构建 ESCO 职业文档")
    docs, metas, ids = build_esco_occupation_docs()
    all_docs.extend(docs)
    all_metas.extend(metas)
    all_ids.extend(ids)
    print(f"ESCO: {len(docs)} 条")

    print("=" * 50)
    print(f"合计 {len(all_docs)} 条文档")
    print("第 3 步：计算嵌入向量...")
    embeddings = encode_texts(all_docs, batch_size=64)

    store = {
        "documents": all_docs,
        "metadatas": all_metas,
        "ids": all_ids,
        "embeddings": embeddings,
    }

    print("第 4 步：保存知识库...")
    _save_store(store)
    size_mb = os.path.getsize(STORE_FILE) / (1024 * 1024)
    print(f"知识库已保存到: {STORE_FILE} ({size_mb:.1f} MB)")
    print(f"共 {len(all_docs)} 条职业数据，向量维度: {embeddings.shape[1]}")
    print("知识库构建完成！")


def upsert_documents(documents: list[str], metadatas: list[dict], ids: list[str]):
    """Upsert documents into the local pickle vector store."""
    if not documents:
        return
    if not (len(documents) == len(metadatas) == len(ids)):
        raise ValueError("documents/metadatas/ids length mismatch")

    store = _load_store_cached()
    existing_ids = {doc_id: idx for idx, doc_id in enumerate(store["ids"])}
    pending_docs = []
    pending_metas = []
    pending_ids = []

    for doc, meta, doc_id in zip(documents, metadatas, ids):
        if doc_id in existing_ids:
            idx = existing_ids[doc_id]
            store["documents"][idx] = doc
            store["metadatas"][idx] = meta
        else:
            pending_docs.append(doc)
            pending_metas.append(meta)
            pending_ids.append(doc_id)

    if pending_docs:
        new_embeddings = encode_texts(pending_docs, batch_size=64)
        if store["embeddings"] is None:
            store["embeddings"] = new_embeddings
        else:
            store["embeddings"] = np.vstack([store["embeddings"], new_embeddings])
        store["documents"].extend(pending_docs)
        store["metadatas"].extend(pending_metas)
        store["ids"].extend(pending_ids)

    _save_store(store)


if __name__ == "__main__":
    build_full_knowledge_base()
