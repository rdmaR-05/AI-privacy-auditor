from pathlib import Path
from typing import Any

from config import PINECONE_INDEX, PINECONE_NAMESPACE
from .ingest import DocumentChunk, ingest_file, iter_document_paths
from .embedders import HuggingFaceEmbedder, light_embed


class PineconeVectorStore:
    def __init__(
        self,
        api_key: str | None = None,
        index_name: str | None = None,
        namespace: str | None = None,
        use_hf_embeddings: bool = True,
        embed_dim: int = 384,
    ):
        import os
        self.api_key = api_key or os.getenv("PINECONE_API_KEY")
        self.index_name = index_name or PINECONE_INDEX
        self.namespace = namespace or PINECONE_NAMESPACE
        self.embed_dim = embed_dim
        self._index = None
        self._pc = None
        if use_hf_embeddings and os.getenv("HUGGINGFACE_TOKEN"):
            self._embedder = HuggingFaceEmbedder()
            self._embed_dim = self._embedder.dimension
        else:
            self._embedder = None
            self._embed_dim = embed_dim

    def _embed(self, texts: list[str]) -> list[list[float]]:
        if self._embedder is not None:
            return self._embedder.embed(texts)
        return light_embed(texts, self._embed_dim)

    def _get_index(self):
        if self._index is None:
            if not self.api_key:
                raise RuntimeError(
                    "PINECONE_API_KEY is not set. Get a free key at https://www.pinecone.io/ and set it in .env."
                )
            from pinecone import Pinecone
            self._pc = Pinecone(api_key=self.api_key)
            self._index = self._pc.Index(self.index_name) # create index in pinecone, dimension=384 kyunki hum wo 384 waala model use kar rahe hai, metric =cosine
        return self._index

    def _ensure_index_exists(self):
        from pinecone import Pinecone
        if self._pc is None:
            self._pc = Pinecone(api_key=self.api_key)
        try:
            existing = [idx.name for idx in self._pc.list_indexes()]
        except Exception:
            existing = []
        if self.index_name not in existing:
            try:
                from pinecone import ServerlessSpec
                self._pc.create_index(
                    name=self.index_name,
                    dimension=self._embed_dim,
                    metric="cosine",
                    spec=ServerlessSpec(cloud="aws", region="us-east-1"),
                )
            except Exception as e:
                raise RuntimeError(
                    f"Could not create Pinecone index '{self.index_name}'. "
                    f"Create it in Pinecone console: dimension={self._embed_dim}, metric=cosine. Error: {e}"
                ) from e
        self._index = self._pc.Index(self.index_name)

    def add_chunks(self, chunks: list[DocumentChunk]) -> None:
        if not chunks:
            return
        texts = [c.text for c in chunks]
        embeddings = self._embed(texts)
        vectors = []
        for c, emb in zip(chunks, embeddings):
            meta = {
                "source_file": c.source_file,
                "document_type": c.document_type,
                "regulation_name": (c.regulation_name or "")[:1000],
                "article_section": (c.article_section or "")[:500],
                "text": c.text[:30000],  # Pinecone metadata limit 40KB
            }
            vectors.append({
                "id": f"{c.source_file}_{c.chunk_index}",
                "values": emb,
                "metadata": meta,
            })
        index = self._get_index()
        # Upsert in batches of 100
        for i in range(0, len(vectors), 100):
            batch = vectors[i : i + 100]
            index.upsert(vectors=batch, namespace=self.namespace)

    def build_from_documents(
        self,
        regulations_dir: Path | None = None,
        attacks_dir: Path | None = None,
        clear_existing: bool = True,
    ) -> None:
        from config import REGULATIONS_DIR, ATTACKS_DIR
        regulations_dir = regulations_dir or REGULATIONS_DIR
        attacks_dir = attacks_dir or ATTACKS_DIR
        self._ensure_index_exists()
        if clear_existing:
            try:
                index = self._get_index()
                index.delete(delete_all=True, namespace=self.namespace)
            except Exception:
                pass
        for path, doc_type in iter_document_paths(regulations_dir, attacks_dir):
            chunks = list(ingest_file(path, doc_type))
            if chunks:
                self.add_chunks(chunks)

    def query(
        self,
        query_text: str,
        top_k: int = 15,
        document_types: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        index = self._get_index()
        q_emb = self._embed([query_text])[0]
        filter_dict = None
        if document_types:
            filter_dict = {"document_type": {"$in": document_types}}
        response = index.query(
            vector=q_emb,
            top_k=top_k,
            namespace=self.namespace,
            include_metadata=True,
            filter=filter_dict,
        )
        out = []
        for m in (response.get("matches") or []):
            meta = m.get("metadata") or {}
            score = m.get("score") or 0.0
            out.append({
                "text": meta.get("text", ""),
                "document_type": meta.get("document_type", ""),
                "regulation_name": meta.get("regulation_name", ""),
                "article_section": meta.get("article_section", ""),
                "source_file": meta.get("source_file", ""),
                "distance": 1.0 - score if score <= 1 else 0,
                "relevance_score": score,
            })
        return out
