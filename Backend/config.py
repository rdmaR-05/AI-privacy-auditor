import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
REGULATIONS_DIR = DATA_DIR / "regulations"
ATTACKS_DIR = DATA_DIR / "attacks"
VECTOR_DB_PATH = PROJECT_ROOT / "vector_db"
REPORTS_DIR = PROJECT_ROOT / "reports"

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
CHROMA_COLLECTION = "privacy_knowledge"

#purana not in use
USE_LIGHT_EMBEDDINGS = os.getenv("USE_LIGHT_EMBEDDINGS", "1").lower() in ("1", "true", "yes")
EMBED_DIM = 384  # Must match for ChromaDB; light embedder produces this size


#new
USE_PINECONE = os.getenv("USE_PINECONE", "0").lower() in ("1", "true", "yes")
PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "privacy-compliance")
PINECONE_NAMESPACE = os.getenv("PINECONE_NAMESPACE", "default")
HUGGINGFACE_TOKEN = os.getenv("HUGGINGFACE_TOKEN") 

# Chunking for ingestion
CHUNK_SIZE = 800
CHUNK_OVERLAP = 150

# Retrieval
TOP_K_RETRIEVALS = 15
MIN_RELEVANCE_SCORE = 0.0  # No hard threshold; LLM reasons over all retrieved chunks


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL")
LLM_MODEL = os.getenv("LLM_MODEL")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", OLLAMA_BASE_URL)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "ollama") 


MAX_SAMPLE_ROWS = 5
MAX_SAMPLE_VALUE_LENGTH = 50

REPORT_TITLE = "Data Privacy Compliance Report"

for d in (DATA_DIR, REGULATIONS_DIR, ATTACKS_DIR, VECTOR_DB_PATH, REPORTS_DIR):
    d.mkdir(parents=True, exist_ok=True)
