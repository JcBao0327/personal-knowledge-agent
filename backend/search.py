import json
import numpy as np

from database import SessionLocal, DocumentChunk
from embeddings import get_embedding
from vector_store import search_vector_store


def search_relevant_chunks_chroma(query: str, top_k: int = 3):
    query_embedding = get_embedding(query)

    results = search_vector_store(
        query_embedding=query_embedding,
        top_k=top_k
    )

    return results


def cosine_similarity(a, b):
    a = np.array(a)
    b = np.array(b)

    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))


def search_relevant_chunks(query: str, top_k: int = 3):
    query_vector = get_embedding(query)

    db = SessionLocal()
    chunks = db.query(DocumentChunk).all()

    results = []

    for chunk in chunks:
        if not chunk.embedding:
            continue

        chunk_vector = json.loads(chunk.embedding)

        score = cosine_similarity(query_vector, chunk_vector)

        results.append({
            "chunk_id": chunk.id,
            "document_id": chunk.document_id,
            "filename": chunk.filename,
            "chunk_index": chunk.chunk_index,
            "content": chunk.content,
            "score": float(score)
        })

    db.close()

    results.sort(key=lambda x: x["score"], reverse=True)

    return results[:top_k]