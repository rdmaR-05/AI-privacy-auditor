# System Flow, Inputs/Outputs, and Architecture

This document describes the end-to-end flow of the Data Privacy Compliance Checker, with **inputs and outputs at each step**, for use in system architecture and flow diagrams.

---

## 1. High-Level Flow (Two Phases)

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE A: KNOWLEDGE BASE CONSTRUCTION (run once or when regulations change)       │
│  Command: python main.py build                                                    │
└─────────────────────────────────────────────────────────────────────────────────┘
    INPUTS                    PROCESS                           OUTPUT
    ──────                    ───────                           ──────
    Regulations (txt/md)  →   Ingest → Chunk → Embed → Store  →  Vector DB
    Attack docs (txt/md)

┌─────────────────────────────────────────────────────────────────────────────────┐
│  PHASE B: COMPLIANCE ANALYSIS (run per dataset)                                  │
│  Command: python main.py analyze <dataset.csv> -o report.pdf                     │
└─────────────────────────────────────────────────────────────────────────────────┘
    INPUTS                    PROCESS                                    OUTPUT
    ──────                    ───────                                    ──────
    CSV/Excel dataset    →    Schema → Retrieve → LLM → PDF Report  →   PDF report
    Vector DB (from A)
```

---

## 2. Phase A: Knowledge Base Construction — Step-by-Step

### Step A1: Document Ingestion

| Item | Description |
|------|-------------|
| **Input** | • **Regulations directory** (`data/regulations/`): Unstructured text files (`.txt`, `.md`) — e.g. GDPR, CCPA, DPDP Act full-text or excerpts.<br>• **Attacks directory** (`data/attacks/`): Unstructured text files describing privacy attacks (e.g. re-identification, linkage, attribute inference). |
| **Process** | • Scan directories for `.txt` and `.md`.<br>• Read each file as UTF-8 text.<br>• Derive metadata from path/filename: regulation name (e.g. GDPR, CCPA), document type (`regulation` or `attack`). |
| **Output** | Raw document text + metadata (source file, document type, regulation/attack name). |

---

### Step A2: Chunking

| Item | Description |
|------|-------------|
| **Input** | Full document text from A1; config: `CHUNK_SIZE` (e.g. 800 chars), `CHUNK_OVERLAP` (e.g. 150). |
| **Process** | • Split text into overlapping chunks (by character count, breaking at paragraph/sentence where possible).<br>• For each chunk, optionally extract article/section labels from nearby lines (e.g. "Article 4(1)", "Section 1798.100") for metadata only — not used as compliance rules. |
| **Output** | List of **DocumentChunk**: `text`, `source_file`, `document_type`, `regulation_name`, `article_section`, `chunk_index`, `total_chunks`. |

---

### Step A3: Embedding and Vector Storage

| Item | Description |
|------|-------------|
| **Input** | List of DocumentChunks from A2; embedding model (e.g. `all-MiniLM-L6-v2`); ChromaDB persist path. |
| **Process** | • Generate embeddings for each chunk text (sentence-transformers).<br>• Store in ChromaDB with metadata: `source_file`, `document_type`, `regulation_name`, `article_section`, `chunk_index`, `total_chunks`. |
| **Output** | **Vector database** (ChromaDB) on disk: collection of chunk embeddings + metadata. Path: `vector_db/`. |

---

## 3. Phase B: Compliance Analysis — Step-by-Step

### Step B1: Dataset Loading and Schema Extraction

| Item | Description |
|------|-------------|
| **Input** | • **Dataset file**: CSV or Excel (path provided to `analyze` command). |
| **Process** | • Load dataset (pandas).<br>• Extract **schema**: column names, inferred data types (integer, float, string, boolean, datetime).<br>• For each column: take a **small sample** of values (limited rows, truncated length) — no regex, no hard-coded PII detection. |
| **Output** | **SchemaSummary**: `file_path`, `num_rows`, `num_columns`, `columns[]` where each column has `name`, `dtype`, `sample_values[]`. |

**Explicit outputs (data structures):**
- `SchemaSummary.file_path` (string)
- `SchemaSummary.num_rows`, `num_columns` (integers)
- `SchemaSummary.columns[i].name`, `dtype`, `sample_values` (list of strings, truncated)

---

### Step B2: Retrieval (RAG Query)

| Item | Description |
|------|-------------|
| **Input** | • **SchemaSummary** from B1 (serialized to text via `to_text_for_retrieval()`).<br>• **Vector database** from Phase A.<br>• Config: `TOP_K_RETRIEVALS` (e.g. 15). |
| **Process** | • Build a single query string from schema + column names + data types + sample values.<br>• Embed the query (same embedding model as A3).<br>• Query vector DB for top-K most similar chunks (by embedding similarity).<br>• No filtering by hard-coded rules — purely semantic similarity. |
| **Output** | List of **retrieved chunks**: each with `text`, `document_type`, `regulation_name`, `article_section`, `source_file`, `relevance_score`. Formatted as a single **context string** for the LLM (regulatory clauses section + attack descriptions section). |

**Explicit outputs:**
- **Retrieved context string**: concatenation of "[Regulation name, Article/Section]\nchunk text\n" for regulations and "[Attack name]\nchunk text\n" for attacks.

---

### Step B3: LLM Compliance Analysis

| Item | Description |
|------|-------------|
| **Input** | • **Schema text**: SchemaSummary serialized for LLM (same as retrieval query text).<br>• **Retrieved context**: Regulatory and attack text from B2.<br>• **System prompt**: Instructions to act as a data privacy compliance auditor; base conclusions only on retrieved text; no regex or fixed PII lists.<br>• **User prompt**: Dataset schema + retrieved context + request for structured JSON.<br>• **LLM**: Llama 3 via Ollama (OpenAI-compatible API). |
| **Process** | • Send system + user message to LLM.<br>• LLM reasons over schema and retrieved context only.<br>• Parse model response as JSON; extract and validate against **ComplianceReport** schema. |
| **Output** | **ComplianceReport** (structured): |
| | • `sensitive_fields[]`: `field_name`, `reason`, `regulation_reference` |
| | • `violations[]`: `regulation_name`, `clause_or_article`, `explanation`, `affected_fields[]` |
| | • `potential_attacks[]`: `attack_type`, `description`, `related_fields[]`, `mitigation_suggestion` |
| | • `overall_risk_level`: low | medium | high | critical |
| | • `summary`, `methodology_note` |

---

### Step B4: PDF Report Generation

| Item | Description |
|------|-------------|
| **Input** | • **ComplianceReport** from B3.<br>• **Dataset name** (e.g. filename).<br>• **Output path** (optional; default: `reports/compliance_report_<dataset_stem>.pdf`). |
| **Process** | • Map `overall_risk_level` to numeric **risk score** (e.g. low=25, medium=50, high=75, critical=100).<br>• Build PDF with ReportLab: title, date, risk score table, summary, tables for sensitive fields, violations, potential attacks, methodology note. |
| **Output** | **PDF file**: Compliance report with scores, tables (sensitive fields, violations, potential attacks), and methodology. |

---

## 4. End-to-End Data Flow Summary Table

| Step | Component | Input(s) | Output(s) |
|------|-----------|----------|-----------|
| A1 | Ingest | Regulations dir, Attacks dir (txt/md files) | Raw document text + metadata |
| A2 | Chunk | Document text, CHUNK_SIZE, CHUNK_OVERLAP | List of DocumentChunk |
| A3 | Vector store | DocumentChunks, embedding model | Vector DB (ChromaDB on disk) |
| B1 | Dataset processor | CSV/Excel file | SchemaSummary |
| B2 | Retriever | SchemaSummary, Vector DB | Retrieved context string |
| B3 | LLM Auditor | Schema text, Retrieved context, prompts | ComplianceReport (JSON-like structure) |
| B4 | PDF generator | ComplianceReport, dataset name, output path | PDF report file |

---

## 5. Component / Module View (for Architecture Diagram)

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                           CLI (main.py)                                       │
│  Commands: build | analyze <dataset> [-o report.pdf]                          │
└──────────────────────────────────────────────────────────────────────────────┘
        │                                    │
        ▼                                    ▼
┌───────────────────────┐          ┌───────────────────────────────────────────┐
│  Knowledge Base        │          │  Compliance Analysis Pipeline              │
│  (Phase A)             │          │  (Phase B)                                 │
├───────────────────────┤          ├───────────────────────────────────────────┤
│ • Ingest (ingest.py)   │          │ • Dataset processor (processor.py)         │
│ • Vector store         │          │ • Retriever (retriever.py)  ◄─── Vector DB │
│   (vector_store.py)    │──────────│ • LLM Auditor (llm_auditor.py)              │
│ • Embedding model      │          │ • PDF generator (pdf_generator.py)         │
│   (sentence-transformers)         │ • Report schema (report_schema.py)         │
└───────────────────────┘          └───────────────────────────────────────────┘
        │                                    │
        ▼                                    ▼
   vector_db/                          reports/*.pdf
   (ChromaDB)                          (PDF report)
```

**External dependencies:**
- **Inputs from user**: Regulations dir, Attacks dir (Phase A); Dataset path (Phase B).
- **LLM**: Llama 3 via Ollama (HTTP API at `localhost:11434/v1`).
- **Embeddings**: sentence-transformers (local model, no API).

---

## 6. Mermaid Diagrams (for direct use in docs/diagrams)

### 6.1 High-level flow (Mermaid flowchart)

```mermaid
flowchart LR
    subgraph PhaseA["Phase A: Build KB"]
        A1[Regulations & Attacks .txt/.md] --> A2[Ingest & Chunk]
        A2 --> A3[Embed & Store]
        A3 --> VDB[(Vector DB)]
    end

    subgraph PhaseB["Phase B: Analyze"]
        DS[CSV/Excel] --> B1[Schema + Samples]
        B1 --> B2[Retrieve from Vector DB]
        VDB --> B2
        B2 --> B3[LLM Compliance Analysis]
        B3 --> B4[PDF Report]
        B4 --> PDF[Compliance Report PDF]
    end
```

### 6.2 Detailed flow with inputs/outputs (Mermaid)

```mermaid
flowchart TB
    subgraph Inputs
        REG[Regulations directory]
        ATK[Attacks directory]
        CSV[CSV/Excel dataset]
    end

    subgraph KB["Knowledge Base Construction"]
        A1[Document Ingestion]
        A2[Chunking]
        A3[Embedding + ChromaDB]
        REG --> A1
        ATK --> A1
        A1 --> A2
        A2 --> A3
        A3 --> VDB[(Vector DB)]
    end

    subgraph Analysis["Compliance Analysis"]
        B1[Dataset Load + Schema Summary]
        B2[Retrieval: query Vector DB]
        B3[LLM: Llama 3]
        B4[PDF Generator]
        CSV --> B1
        B1 -->|SchemaSummary| B2
        VDB --> B2
        B2 -->|Retrieved context| B3
        B1 -->|Schema text| B3
        B3 -->|ComplianceReport| B4
        B4 --> PDF[PDF Report]
    end
```

### 6.3 Sequence (analyze command)

```mermaid
sequenceDiagram
    participant User
    participant CLI
    participant Processor
    participant Retriever
    participant VectorDB
    participant LLM
    participant PDF

    User->>CLI: analyze dataset.csv -o report.pdf
    CLI->>Processor: process(dataset_path)
    Processor->>Processor: load CSV, extract schema + samples
    Processor-->>CLI: SchemaSummary

    CLI->>Retriever: build_context_for_llm(schema)
    Retriever->>Retriever: schema.to_text_for_retrieval()
    Retriever->>VectorDB: query(embed(query_text), top_k)
    VectorDB-->>Retriever: list of chunks + metadata
    Retriever-->>CLI: retrieved context string

    CLI->>LLM: analyze(schema_text, retrieved_context)
    LLM-->>CLI: ComplianceReport (JSON)

    CLI->>PDF: generate_pdf_report(report, dataset_name, path)
    PDF-->>CLI: output path
    CLI-->>User: Report saved to report.pdf
```

---

## 7. File/Artifact Summary for Diagrams

| Artifact | Type | Produced by | Consumed by |
|----------|------|-------------|-------------|
| Regulations/attacks (.txt, .md) | Unstructured text | User / data prep | Ingest (A1) |
| DocumentChunk | In-memory struct | Ingest + Chunk (A2) | Vector store (A3) |
| Vector DB (ChromaDB) | Persisted index | Vector store (A3) | Retriever (B2) |
| CSV/Excel | File | User | Dataset processor (B1) |
| SchemaSummary | In-memory struct | Dataset processor (B1) | Retriever (B2), LLM Auditor (B3) |
| Retrieved context | String | Retriever (B2) | LLM Auditor (B3) |
| ComplianceReport | In-memory struct | LLM Auditor (B3) | PDF generator (B4) |
| PDF report | File | PDF generator (B4) | User |

---

You can use this document to draw **system architecture diagrams**, **data flow diagrams**, **sequence diagrams**, and **component diagrams** in any tool (Draw.io, Lucidchart, PlantUML, or Mermaid in Markdown).
