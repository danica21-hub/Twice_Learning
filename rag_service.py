import hashlib
import json
import os
import re
import threading
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np

from chat import client

DATA_DIR = Path(os.getenv("RAG_DATA_DIR", str(Path(__file__).resolve().parent / "data" / "knowledge")))
INDEX_DIR = DATA_DIR / "indexes"
DOCUMENT_DIR = DATA_DIR / "documents"
_lock = threading.Lock()


def embedding_model() -> str:
    provider = os.getenv("EMBEDDING_PROVIDER", "local").strip()
    if provider not in {"local", "openai", "hash"}:
        raise ValueError("EMBEDDING_PROVIDER 必须为 local、openai 或 hash")
    default = {"local": "BAAI/bge-small-zh-v1.5", "hash": "char-bigram-v1", "openai": ""}[provider]
    model = os.getenv("EMBEDDING_MODEL", default).strip()
    if not model:
        raise ValueError("请配置 EMBEDDING_MODEL")
    return f"{provider}:{model}"


def split_text(text: str, size: int = 500, overlap: int = 80) -> list[str]:
    text = text.replace("\r\n", "\n").strip()
    chunks = []
    for start in range(0, len(text), size - overlap):
        chunk = text[start : start + size].strip()
        if chunk:
            chunks.append(chunk)
        if start + size >= len(text):
            break
    return chunks


@lru_cache(maxsize=1)
def local_embedding_model(model: str):
    from fastembed import TextEmbedding

    return TextEmbedding(model_name=model, cache_dir=str(DATA_DIR / "model_cache"))


def hash_vectors(texts: list[str]) -> np.ndarray:
    # 轻量演示用的字符特征向量，不具备训练模型的语义能力。
    vectors = np.zeros((len(texts), 4096), dtype="float32")
    for row, text in zip(vectors, texts):
        text = re.sub(r"\s+", "", text.lower())
        for token in list(text) + [text[i:i + 2] for i in range(len(text) - 1)]:
            bucket = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=4).digest(), "little") % 4096
            row[bucket] += 1
    return vectors


def embed(texts: list[str], model: str) -> np.ndarray:
    provider, model = model.split(":", 1)
    vectors = []
    if provider == "hash":
        vectors = hash_vectors(texts)
    elif provider == "local":
        vectors = list(local_embedding_model(model).embed(texts))
    else:
        for start in range(0, len(texts), 32):
            response = client.with_options(timeout=30.0, max_retries=0).embeddings.create(
                model=model, input=texts[start : start + 32]
            )
            vectors.extend(item.embedding for item in sorted(response.data, key=lambda x: x.index))
    array = np.asarray(vectors, dtype="float32")
    if array.ndim != 2 or len(array) != len(texts) or not np.isfinite(array).all():
        raise ValueError("Embedding 返回格式无效")
    faiss.normalize_L2(array)
    return array


def index_document(
    filename: str, text: str = "", *,
    pages: list[tuple[int | None, str]] | None = None,
    original: bytes | None = None,
) -> int:
    if Path(filename).name != filename or Path(filename).suffix.lower() not in {".txt", ".md", ".pdf"}:
        raise ValueError("仅支持有效文件名的 PDF、TXT 和 Markdown 文件")
    parts = [(page, chunk) for page, content in (pages if pages is not None else [(None, text)])
             for chunk in split_text(content)]
    chunks = [chunk for _, chunk in parts]
    page_numbers = [page for page, _ in parts]
    if not chunks:
        raise ValueError("资料内容不能为空")
    model = embedding_model()
    vectors = embed(chunks, model)
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    key = hashlib.sha256(filename.encode("utf-8")).hexdigest()
    with _lock:
        INDEX_DIR.mkdir(parents=True, exist_ok=True)
        DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)
        # 元数据最后写入，检索时仅加载有元数据的索引。
        faiss.write_index(index, str(INDEX_DIR / f"{key}.faiss"))
        destination = DOCUMENT_DIR / f"{key}{Path(filename).suffix.lower()}"
        if original is not None:
            destination.write_bytes(original)
        else:
            destination.write_text(text, encoding="utf-8")
        (INDEX_DIR / f"{key}.json").write_text(
            json.dumps({"file": filename, "model": model, "chunks": chunks, "pages": page_numbers}, ensure_ascii=False),
            encoding="utf-8",
        )
    return len(chunks)


def retrieve(question: str, limit: int = 4) -> list[dict]:
    model = embedding_model()
    with _lock:
        metadata = list(INDEX_DIR.glob("*.json"))
        if not metadata:
            raise FileNotFoundError("知识库为空，请先上传资料")
        query = embed([question], model)
        hits = []
        for path in metadata:
            info = json.loads(path.read_text(encoding="utf-8"))
            if info["model"] != model:
                raise ValueError("Embedding 模型已变更，请使用原模型或重新建立索引")
            index = faiss.read_index(str(path.with_suffix(".faiss")))
            if index.d != query.shape[1]:
                raise ValueError("Embedding 维度不一致，请重新建立索引")
            scores, positions = index.search(query, min(limit, index.ntotal))
            for score, position in zip(scores[0], positions[0]):
                if position >= 0:
                    pos = int(position)
                    hits.append({"file": info["file"], "chunk": info["chunks"][pos],
                                 "page": info.get("pages", [None] * len(info["chunks"]))[pos],
                                 "score": float(score)})
    return sorted(hits, key=lambda hit: hit["score"], reverse=True)[:limit]
