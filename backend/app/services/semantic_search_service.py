"""
Semantic Search Service
------------------------
Chunks document text, embeds it, and stores vectors in ChromaDB so users can
ask natural language questions like "show payment terms" and get relevant
excerpts back.

chromadb is imported lazily so the rest of the app (upload, AI analysis,
risk detection, reports, dashboard, admin) keeps working even if chromadb
isn't installed yet (e.g. missing C++ Build Tools on Windows).
"""
from typing import List, Optional
from app.config import settings

_client = None
_collection = None
_import_error = None


def _get_collection():
    """Lazily initializes the ChromaDB client/collection on first real use."""
    global _client, _collection, _import_error
    if _collection is not None:
        return _collection
    if _import_error is not None:
        raise _import_error

    try:
        import chromadb
        from chromadb.utils import embedding_functions

        _client = chromadb.PersistentClient(path=str(settings.VECTOR_DB_DIR))
        embedding_fn = embedding_functions.DefaultEmbeddingFunction()
        _collection = _client.get_or_create_collection(
            name="contract_chunks",
            embedding_function=embedding_fn,
        )
        return _collection
    except Exception as e:
        _import_error = RuntimeError(
            "Semantic search is unavailable: chromadb is not installed or failed "
            f"to load ({e}). Install it with 'pip install chromadb' (Windows may "
            "need Microsoft C++ Build Tools) to enable this feature."
        )
        raise _import_error


def _chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> List[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - overlap
    return [c for c in chunks if c.strip()]


def index_document(document_id: int, filename: str, text: str) -> None:
    """Chunks and stores a document's text in the vector store, replacing any
    previous chunks for the same document (e.g. on re-analysis).
    Silently no-ops if chromadb isn't available, so AI analysis still succeeds."""
    try:
        collection = _get_collection()
    except RuntimeError:
        return

    delete_document_index(document_id)

    chunks = _chunk_text(text)
    if not chunks:
        return

    ids = [f"doc{document_id}_chunk{i}" for i in range(len(chunks))]
    metadatas = [{"document_id": document_id, "filename": filename, "chunk_index": i}
                 for i in range(len(chunks))]

    collection.add(documents=chunks, ids=ids, metadatas=metadatas)


def delete_document_index(document_id: int) -> None:
    try:
        collection = _get_collection()
    except RuntimeError:
        return

    existing = collection.get(where={"document_id": document_id})
    if existing and existing.get("ids"):
        collection.delete(ids=existing["ids"])


def search(query: str, document_id: Optional[int] = None, top_k: int = 5) -> List[dict]:
    """Raises RuntimeError with a clear message if chromadb isn't available -
    the search router turns this into a friendly HTTP 503."""
    collection = _get_collection()  # raises RuntimeError if unavailable

    where_filter = {"document_id": document_id} if document_id is not None else None

    results = collection.query(
        query_texts=[query],
        n_results=top_k,
        where=where_filter,
    )

    output = []
    docs = results.get("documents", [[]])[0]
    metas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for doc_text, meta, distance in zip(docs, metas, distances):
        relevance_score = max(0.0, 1 - distance)
        output.append({
            "document_id": meta["document_id"],
            "filename": meta["filename"],
            "snippet": doc_text.strip(),
            "relevance_score": round(relevance_score, 3),
        })
    return output