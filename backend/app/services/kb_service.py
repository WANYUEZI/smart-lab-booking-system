import hashlib
import os

from pathlib import Path

import logging

import chromadb
from chromadb.api.models.Collection import Collection

from app.services.bge_embedding import OnnxBgeEmbeddingFunction

logger = logging.getLogger(__name__)

# 资料目录：backend/data/kb（不放 app 里面）
BASE_DIR = Path(__file__).resolve().parent.parent.parent
KB_DIR = BASE_DIR / "data" / "kb"
CHROMA_DIR = BASE_DIR / "data" / "chroma"

_collection = None
_embedding_fn = None


def get_embedding_fn():
    """中文向量模型 bge-small-zh-v1.5（懒加载，第一次检索时才加载模型）"""
    global _embedding_fn
    if _embedding_fn is None:
        _embedding_fn = OnnxBgeEmbeddingFunction()
    return _embedding_fn


VERSION_FILE = CHROMA_DIR / "kb_version.txt"


def _load_docs():
    docs, ids, metas = [], [], []
    for path in sorted(KB_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        docs.append(text)
        ids.append(path.stem)
        metas.append({"source": path.name})
    return docs, ids, metas


def get_collection() -> Collection:
    """向量库的初始化；md 内容变了会自动重建，避免知识库改了不生效"""
    global _collection
    if _collection is not None:
        return _collection

    KB_DIR.mkdir(parents=True, exist_ok=True)
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    col = client.get_or_create_collection(
        name="lab_kb", embedding_function=get_embedding_fn()
    )

    docs, ids, metas = _load_docs()
    digest = hashlib.sha1("\n".join(docs).encode("utf-8")).hexdigest()
    old_digest = VERSION_FILE.read_text(encoding="utf-8").strip() if VERSION_FILE.exists() else ""
    if docs and (col.count() != len(docs) or old_digest != digest):
        logger.info("知识库内容有变化，重建向量集合")
        client.delete_collection("lab_kb")
        col = client.get_or_create_collection(
            name="lab_kb", embedding_function=get_embedding_fn()
        )
        col.add(ids=ids, documents=docs, metadatas=metas)
        VERSION_FILE.write_text(digest, encoding="utf-8")

    _collection = col
    return col


def search_with_sources(query: str, k: int = 3) -> dict:
    """返回拼接后的资料正文和来源名，前端可展示“依据”"""
    col = get_collection()
    if col.count() == 0:
        return {"content": "", "sources": []}

    res = col.query(query_texts=[query], n_results=k)
    docs = (res.get("documents") or [[]])[0]
    metas = (res.get("metadatas") or [[]])[0]
    distances = (res.get("distances") or [[]])[0]

    score_parts = []
    for doc, meta, dist in zip(docs, metas, distances):
        score = 1 / (1 + dist)
        if score < 0.5:
            continue
        name = (meta or {}).get("source") or ""
        score_parts.append({"score": score, "name": name, "content": f"[{name}]\n{doc}"})

    score_parts.sort(key=lambda x: x["score"], reverse=True)
    final = score_parts[:k]
    return {
        "content": "\n\n".join(item["content"] for item in final),
        "sources": [item["name"] for item in final],
    }


def search(query: str, k: int = 3) -> str:
    """保持旧调用方式：只返回拼接后的资料正文"""
    return search_with_sources(query, k=k)["content"]


def warmup():
    """启动时预热：把向量模型加载 + 第一次检索的开销留在启动阶段，别让它落在第一个用户请求上"""
    try:
        col = get_collection()
        if col.count() > 0:
            search("实验室开放时间", k=1)
        logger.info("知识库预热完成，共 %d 条资料", col.count())
    except Exception:
        # 预热失败不影响服务启动，第一次真检索时会再试一次
        logger.exception("知识库预热失败")
