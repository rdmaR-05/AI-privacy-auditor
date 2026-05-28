# Data Privacy Compliance Checker (RAG-based)

An AI-driven data privacy compliance checker that uses **Retrieval-Augmented Generation (RAG)** to analyze datasets against privacy regulations (GDPR, CCPA, DPDP Act) and privacy-attack knowledge. The system **does not** use hard-coded rules, regex-based PII detection, or manually defined sensitive-field lists; it relies on LLM reasoning informed by retrieved regulatory text.

## Core features

- **Knowledge base**: Ingest full-text privacy regulations and privacy-attack documents; store in a vector database with embeddings and metadata (regulation name, article/section, document type).
- **Dataset processing**: Accept CSV or Excel; extract schema (column names, data types, small sample values only). No regex or hard-coded PII detection.
- **Retrieval-augmented reasoning**: Query the vector store with schema and samples; retrieve relevant regulatory clauses and attack descriptions; provide context to an LLM.
- **LLM compliance analysis**: The LLM acts as a privacy auditor: identifies privacy-sensitive attributes, maps violations to regulation and article/section, infers possible attacks, and produces an explainable, grounded report.
- **Structured output**: Sensitive fields, violations, potential attacks, overall risk level; output as a **PDF report** with scores and tables.

## Requirements

- Python 3.10+
- **Llama 3 via Ollama** (local LLM; no API key). Install [Ollama](https://ollama.com), then run: `ollama pull llama3`

## Installation

```bash
cd "c:\Users\ASUS\Documents\2 project 2"
pip install -r requirements.txt
```

Install and run Ollama with Llama 3:

```bash
# Install Ollama from https://ollama.com, then:
ollama pull llama3
ollama run llama3   # optional: verify it runs
```

Optional: create a `.env` file in the project root (defaults use Llama 3 + Ollama):

```env
# LLM_MODEL=llama3
# OPENAI_BASE_URL=http://localhost:11434/v1
```

### Free high-quality semantic search (Pinecone + Hugging Face)

To get **high-quality semantic embeddings without local RAM** (and avoid build crashes):

1. **Pinecone** (free tier): sign up at [pinecone.io](https://www.pinecone.io/), create an API key.
2. **Hugging Face** (free): get a token at [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) with "Inference API" permission.

In `.env`:

```env
USE_PINECONE=1
PINECONE_API_KEY=your-pinecone-api-key
HUGGINGFACE_TOKEN=your-hf-token
```

Then run **Build** (option 1). The app will use Pinecone as the vector DB and Hugging Face’s Inference API for embeddings (same model as `all-MiniLM-L6-v2`). Retrieval is semantic and runs without loading sentence-transformers or TensorFlow locally. Free tier limits apply (Pinecone: ~300k vectors, 1M reads/month; HF: rate limits on inference).

## Usage

Run the app and choose **1** (Build) or **2** (Analyze) in the terminal:

```bash
python main.py
```

### 1. Build the knowledge base (option 1)

Place full-text regulations (e.g. GDPR, CCPA, DPDP Act) as `.txt` or `.md` in `data/regulations/`. Place privacy-attack descriptions in `data/attacks/`. Sample excerpts are provided.

Choose **1** when prompted. This ingests documents, chunks them, embeds them (locally with light embeddings, or with Pinecone + Hugging Face if configured), and stores them in `vector_db/` (ChromaDB) or in Pinecone.

### 2. Run compliance analysis and generate PDF report (option 2)

Choose **2** when prompted, then enter the path to your CSV or Excel file (and optionally the output PDF path). The app will:

This will:

1. Load the dataset and extract schema + limited sample values (no regex/PII lists).
2. Query the vector database with that schema/samples to retrieve relevant regulations and attack text.
3. Send schema and retrieved context to the LLM for compliance analysis.
4. Produce a structured report and write a PDF to `reports/my_report.pdf` (or the path you specify), including risk score, tables for sensitive fields, violations, and potential attacks.

- **Build**: run `python main.py`, choose **1**.
- **Analyze**: run `python main.py`, choose **2**, then enter dataset path and optional output path.

## Project structure

```
2 project 2/
├── config.py                 # Paths, model names, env vars
├── main.py                   # CLI: build, analyze
├── requirements.txt
├── README.md
├── data/
│   ├── regulations/          # GDPR, CCPA, DPDP (and other) full-text or excerpts
│   ├── attacks/              # Re-identification, linkage, attribute inference, etc.
│   └── sample_dataset.csv
├── docs/
│   └── limitations_and_ethics.md
├── reports/                  # Generated PDF reports
├── vector_db/                # ChromaDB persistence (created on build)
└── src/
    ├── knowledge_base/       # Ingest, chunk, vector store
    ├── dataset/              # Schema + sample extraction (no PII regex)
    ├── retrieval/            # Query vector DB, build LLM context
    ├── analysis/             # LLM auditor, report schema
    └── report/               # PDF generation (scores, tables)
```

## Constraints (as required)

- **No hard-coded compliance rules or sensitive-field definitions.**  
  All findings come from retrieved regulatory/attack text and LLM reasoning.
- **No regex-based PII detection.**  
  Sensitive attributes are identified only by the LLM from context.
- **Explainable and grounded.**  
  Violations are mapped to regulation name and article/section; methodology is documented.

## Limitations and ethics

See [docs/limitations_and_ethics.md](docs/limitations_and_ethics.md) for:

- Limitations (retrieval quality, LLM behavior, schema-only view, jurisdiction/version).
- Ethical considerations (use as decision support, transparency, bias, data minimization, accountability).

The tool is intended to **support** compliance and governance workflows, not to replace legal or privacy-professional review.

## License

Use and modify as needed for your context; ensure compliance with any license terms of the regulations and models you use.
