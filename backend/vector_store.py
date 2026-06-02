import chromadb

chroma_client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = chroma_client.get_or_create_collection(
    name="knowledge_chunks"
)


def add_chunk_to_vector_store(
    chunk_id: int,
    document_id: int,
    filename: str,
    chunk_index: int,
    content: str,
    embedding: list
):
    collection.add(
        ids=[str(chunk_id)],
        embeddings=[embedding],
        documents=[content],
        metadatas=[
            {
                "chunk_id": chunk_id,
                "document_id": document_id,
                "filename": filename,
                "chunk_index": chunk_index
            }
        ]
    )


def search_vector_store(query_embedding: list, top_k: int = 3):
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    output = []

    ids = results["ids"][0]
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    for i in range(len(ids)):
        output.append({
            "chunk_id": metadatas[i]["chunk_id"],
            "document_id": metadatas[i]["document_id"],
            "filename": metadatas[i]["filename"],
            "chunk_index": metadatas[i]["chunk_index"],
            "content": documents[i],
            "distance": distances[i]
        })

    return output