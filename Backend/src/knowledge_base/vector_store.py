import requests
import time
import os
from pathlib import Path
from pinecone import Pinecone, ServerlessSpec
from config import (
    PINECONE_API_KEY, 
    PINECONE_INDEX, 
    PINECONE_NAMESPACE, 
    HUGGINGFACE_TOKEN, 
    EMBEDDING_MODEL,
    TOP_K_RETRIEVALS,
    REGULATIONS_DIR,
    ATTACKS_DIR
)
from .ingest import ingest_file, iter_document_paths

class PrivacyVectorStore:
    def __init__(self):
        if not PINECONE_API_KEY:
            raise ValueError("PINECONE_API_KEY is missing in .env")
        
        self.pc = Pinecone(api_key=PINECONE_API_KEY)
        self._ensure_index_exists()
        self.index = self.pc.Index(PINECONE_INDEX)
        
        self.hf_api_url = f"https://router.huggingface.co/hf-inference/models/{EMBEDDING_MODEL}"
        self.headers = {"Authorization": f"Bearer {HUGGINGFACE_TOKEN}"}

    def _ensure_index_exists(self):
        existing = [idx.name for idx in self.pc.list_indexes()]
        if PINECONE_INDEX not in existing:
            self.pc.create_index(
                name=PINECONE_INDEX,
                dimension=384,
                metric="cosine",
                spec=ServerlessSpec(cloud="aws", region="us-east-1"),
            )

    def _get_embedding(self, texts: list[str]):
        payload = {"inputs": texts, "options": {"wait_for_model": True}}
        
        for attempt in range(5):
            try:
                response = requests.post(self.hf_api_url, headers=self.headers, json=payload, timeout=30)
                
                if response.status_code == 200:
                    return response.json()
                
                if response.status_code == 503:
                    wait_time = (attempt + 1) * 5
                    print(f"HF Model loading, waiting {wait_time}s")
                    time.sleep(wait_time)
                    continue
                
                if response.status_code == 429:
                    print("Rate limit hit! Sleeping 30s...")
                    time.sleep(30)
                    continue

                print(f"HF Error {response.status_code}: {response.text}")
            
            except Exception as e:
                print(f"Connection error: {e}")
            
            time.sleep(2)
            
        raise RuntimeError("Batch embedding failed after multiple retries.")
    
    
    def add_chunks(self, chunks):
        if not chunks: return
        
        texts = [c.text for c in chunks]
        embeddings = self._get_embedding(texts)
        
        vectors = []
        for i, chunk in enumerate(chunks):
            meta = {
                "source": chunk.source_file,
                "type": chunk.document_type,
                "text": chunk.text[:30000],
                "regulation": chunk.regulation_name or ""
            }
            vectors.append({
                "id": f"{chunk.source_file}_{chunk.chunk_index}", 
                "values": embeddings[i], 
                "metadata": meta
            })
            
        self.index.upsert(vectors=vectors, namespace=PINECONE_NAMESPACE)

    def build_from_documents(self, regulations_dir=None, attacks_dir=None, clear_existing=True):
        reg_dir = regulations_dir or REGULATIONS_DIR
        atk_dir = attacks_dir or ATTACKS_DIR
        
        if clear_existing:
            try: self.index.delete(delete_all=True, namespace=PINECONE_NAMESPACE)
            except: pass

        for path, doc_type in iter_document_paths(reg_dir, atk_dir):
            print(f"Ingesting: {path.name}")
            batch = []
            for chunk in ingest_file(path, doc_type):
                batch.append(chunk)

                if len(batch) >= 10:
                    self.add_chunks(batch)
                    batch = []
                    time.sleep(1) 
            
            if batch:
                self.add_chunks(batch)
                
def get_vector_store():
    return PrivacyVectorStore()