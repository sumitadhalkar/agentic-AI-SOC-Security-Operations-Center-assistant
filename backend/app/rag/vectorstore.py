"""
File: app/rag/vectorstore.py
Purpose: Thin wrapper around a persistent ChromaDB collection. Embeddings are
generated through the shared LLMClient (Gemini or the deterministic mock),
never through Chroma's built-in embedding function, so RAG behavior stays
consistent with whichever provider the rest of the platform is using.
"""
from functools import lru_cache
from typing import List

import chromadb

from app.core.config import get_settings
from app.core.logging_config import get_logger
from app.llm.factory import get_llm_client

logger = get_logger(__name__)


class VectorStore:
    def __init__(self) -> None:
        settings = get_settings()
        self._client = chromadb.PersistentClient(path=settings.chroma_persist_dir)
        self._collection = self._client.get_or_create_collection(name=settings.chroma_collection)
        self._llm = get_llm_client()

    def upsert_documents(self, ids: List[str], texts: List[str], metadatas: List[dict]) -> None:
        if not texts:
            return
        embeddings = self._llm.embed(texts)
        self._collection.upsert(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)
        logger.info("Upserted %d documents into vector store.", len(texts))

    def query(self, query_text: str, top_k: int = 5) -> List[dict]:
        if self._collection.count() == 0:
            logger.warning("Vector store is empty - run app/rag/ingest_knowledge.py first.")
            return []

        query_embedding = self._llm.embed([query_text])[0]
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count()),
        )

        chunks: List[dict] = []
        documents = results.get("documents") or [[]]
        metadatas = results.get("metadatas") or [[]]
        distances = results.get("distances") or [[]]
        for text, metadata, distance in zip(documents[0], metadatas[0], distances[0]):
            similarity_score = max(0.0, 1.0 - distance)
            chunks.append(
                {
                    "text": text,
                    "source": metadata.get("source", "unknown"),
                    "score": round(similarity_score, 4),
                    "metadata": metadata,
                }
            )
        return chunks

    def count(self) -> int:
        return self._collection.count()


@lru_cache
def get_vectorstore() -> VectorStore:
    return VectorStore()
