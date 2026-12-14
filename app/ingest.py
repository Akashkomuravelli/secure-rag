import io
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer

_client = chromadb.PersistentClient(path="chroma_data")
_collection = _client.get_or_create_collection("documents")
_model = SentenceTransformer("all-MiniLM-L6-v2")

def chunk_text(text: str, size: int = 800, overlap: int = 150):
    chunks, start = [], 0
    while start < len(text):
        chunks.append(text[start:start + size])
        start += size - overlap
    return chunks

def ingest_pdf(data: bytes, user_id: int, doc_id: int, filename: str) -> int:
    reader = PdfReader(io.BytesIO(data))
    ids, texts, metas = [], [], []

    for page_num, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        for i, chunk in enumerate(chunk_text(text)):
            ids.append(f"{doc_id}-{page_num}-{i}")
            texts.append(chunk)
            metas.append({
                "user_id": user_id,
                "doc_id": doc_id,
                "filename": filename,
                "page": page_num,
            })

    if not texts:
        return 0

    embeddings = _model.encode(texts).tolist()
    _collection.add(ids=ids, documents=texts, embeddings=embeddings, metadatas=metas)
    return len(texts)