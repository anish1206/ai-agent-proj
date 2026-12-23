import json
import math
import os
import logging

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
logger = logging.getLogger(__name__)

client = OpenAI(
    base_url=os.getenv("BASE_URL"),
    api_key=os.getenv("API_KEY")
)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL")
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_FOLDER = os.path.abspath(
    os.path.join(PROJECT_ROOT, os.getenv("KB_FOLDER", "knowledge_base"))
)
VECTOR_STORE_FILE = os.path.join(KB_FOLDER, "vector_store.json")


def get_embedding(text: str) -> list[float]:
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=text,
    )
    return response.data[0].embedding


def cosine_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    dot_product = sum(a * b for a, b in zip(vec_a, vec_b))
    norm_a = math.sqrt(sum(a * a for a in vec_a))
    norm_b = math.sqrt(sum(b * b for b in vec_b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot_product / (norm_a * norm_b)


def load_documents(folder_path: str) -> list[dict]:
    documents = []
    for filename in sorted(os.listdir(folder_path)):
        if filename.endswith(".txt"):
            filepath = os.path.join(folder_path, filename)
            with open(filepath, "r", encoding="utf-8") as f:
                documents.append({"source": filename, "text": f.read()})
    return documents


def chunk_document(document: dict) -> list[dict]:
    chunks = []
    chunk_id = 0
    for part in document["text"].split("\n\n"):
        cleaned = part.strip()
        if cleaned:
            chunks.append(
                {
                    "source": document["source"],
                    "chunk_id": chunk_id,
                    "text": cleaned,
                }
            )
            chunk_id += 1
    return chunks


def create_chunks(documents: list[dict]) -> list[dict]:
    chunks = []
    for doc in documents:
        chunks.extend(chunk_document(doc))
    return chunks


def add_embeddings(chunks: list[dict]) -> list[dict]:
    for chunk in chunks:
        chunk["vector"] = get_embedding(chunk["text"])
    return chunks


def save_vector_store(chunks: list[dict], filepath: str = VECTOR_STORE_FILE) -> None:
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(chunks, f, indent=4)


def load_vector_store(filepath: str = VECTOR_STORE_FILE) -> list[dict]:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def get_or_build_vector_store() -> list[dict]:
    if os.path.exists(VECTOR_STORE_FILE):
        chunks = load_vector_store(VECTOR_STORE_FILE)
        logger.info(f"Loaded {len(chunks)} chunks from the vector store file {VECTOR_STORE_FILE}")
        return chunks

    documents = load_documents(KB_FOLDER)
    chunks = create_chunks(documents)
    chunks = add_embeddings(chunks)
    save_vector_store(chunks, VECTOR_STORE_FILE)
    logger.info(f"Created and embedded {len(chunks)} chunks and saved to {VECTOR_STORE_FILE}")
    return chunks


# Loaded lazily on first search, so importing this module has no side effects
# (no file reads or embedding API calls at import time).
_chunks: list[dict] | None = None


def get_chunks() -> list[dict]:
    global _chunks
    if _chunks is None:
        _chunks = get_or_build_vector_store()
    return _chunks


def search(query: str, top_k: int = 3) -> list[dict]:
    query_vector = get_embedding(query)
    scored_chunks = []
    for chunk in get_chunks():
        score = cosine_similarity(query_vector, chunk["vector"])
        scored_chunks.append(
            {
                "score": score,
                "source": chunk["source"],
                "chunk_id": chunk["chunk_id"],
                "text": chunk["text"],
            }
        )
    scored_chunks.sort(key=lambda item: item["score"], reverse=True)
    return scored_chunks[:top_k]