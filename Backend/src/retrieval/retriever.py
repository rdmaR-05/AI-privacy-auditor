import requests
from config import (
    PINECONE_API_KEY, 
    PINECONE_INDEX, 
    PINECONE_NAMESPACE, 
    HUGGINGFACE_TOKEN, 
    EMBEDDING_MODEL,
    TOP_K_RETRIEVALS
)
from pinecone import Pinecone

class Retriever:
    def __init__(self):
        self.pc = Pinecone(api_key=PINECONE_API_KEY)
        self.index = self.pc.Index(PINECONE_INDEX)
        self.hf_api_url = f"https://router.huggingface.co/hf-inference/models/{EMBEDDING_MODEL}"
        self.headers = {"Authorization": f"Bearer {HUGGINGFACE_TOKEN}"}

    def _get_embedding(self, text):
        response = requests.post(self.hf_api_url, headers=self.headers, json={"inputs": [text]}, timeout=10)
        if response.status_code != 200:
             return [0.0] * 384 
        result = response.json()
        return result[0] if isinstance(result, list) and isinstance(result[0], list) else result

    def build_context_for_llm(self, schema):
        query_text = (
            f"Regulatory compliance violations for GDPR, CCPA, and DPDP Act. "
            f"Specific legal articles and privacy risks for columns: {', '.join(schema.columns)}"
        )
        query_vector = self._get_embedding(query_text)
        
        results = self.index.query(
            vector=query_vector,
            top_k=TOP_K_RETRIEVALS,
            include_metadata=True,
            namespace=PINECONE_NAMESPACE
        )

        context_str = "RELEVANT REGULATIONS AND ATTACK DESCRIPTIONS:\n\n"
        for match in results['matches']:
            meta = match['metadata']
            
            source = meta.get('regulation_name') or meta.get('source_file') or "General Privacy Principle"
            doc_type = meta.get('document_type', 'General')
            clause = f" (Ref: {meta.get('article_section')})" if meta.get('article_section') else ""
            
            text = meta.get('text', '')
            context_str += f"### SOURCE: {source}{clause} [{doc_type}] ###\n{text}\n\n"
            
        return context_str