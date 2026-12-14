from app.ingest import _collection, _model

def search_chunks(question: str, user_id: int, k: int = 4):
    q_emb = _model.encode([question]).tolist()
    result = _collection.query(
        query_embeddings=q_emb,
        n_results=k,
        where={"user_id": user_id},   # per-user isolation
    )
    chunks = []
    docs = result["documents"][0]
    metas = result["metadatas"][0]
    for text, meta in zip(docs, metas):
        chunks.append({"text": text, "filename": meta["filename"], "page": meta["page"]})
    return chunks