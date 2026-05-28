import inspect
import os
import sys
import warnings
from pathlib import Path
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
os.environ.setdefault("TF_ENABLE_ONEDNN_OPTS", "0")
warnings.filterwarnings("ignore", message=".*Protobuf.*")
warnings.filterwarnings("ignore", message=".*oneDNN.*")
warnings.filterwarnings("ignore", module="tensorflow")

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import (
    REGULATIONS_DIR,
    ATTACKS_DIR,
    VECTOR_DB_PATH,
    REPORTS_DIR,
    USE_LIGHT_EMBEDDINGS,
    USE_PINECONE,
)
from src.knowledge_base.vector_store import get_vector_store
from src.dataset.processor import DatasetProcessor, MongoDatasetProcessor
from src.retrieval.retriever import Retriever
from src.analysis.llm_auditor import LLMAuditor
from src.report.pdf_generator import generate_pdf_report

def run_build(regulations_dir=None, attacks_dir=None):
    reg_dir = Path(regulations_dir) if regulations_dir else REGULATIONS_DIR
    atk_dir = Path(attacks_dir) if attacks_dir else ATTACKS_DIR
    store = get_vector_store()
    print("Ingesting documents and building vector index")
    store.build_from_documents(reg_dir, atk_dir, clear_existing=True)
    if USE_PINECONE:
        print("Vector index updated in Pinecone.")
    else:
        print(f"Vector DB persisted at: {VECTOR_DB_PATH}")


def run_analyze(dataset_input: str, output_path: str | None = None):
    is_mongo = dataset_input.startswith("mongodb://") or dataset_input.startswith("mongodb+srv://")
    
    if is_mongo:
        print("Processing MongoDB database schema and samples")
        schema = MongoDatasetProcessor.process(dataset_input)
        dataset_name = "mongodb_database"
        dataset_stem = "mongodb_database"
    else:
        dataset_path = Path(dataset_input)
        if not dataset_path.exists():
            print(f"Dataset not found: {dataset_path}", file=sys.stderr)
            return

        print("Processing dataset schema and samples")
        schema = DatasetProcessor.process(dataset_path)
        dataset_name = dataset_path.name
        dataset_stem = dataset_path.stem

    print("Retrieving relevant regulatory and attack context")
    retriever = Retriever()
    context = retriever.build_context_for_llm(schema)

    print("Running LLM compliance analysis")  
    auditor = LLMAuditor()
    report = auditor.analyze(
        summary=schema,
        retrieved_context=context,
    )

    out_path = output_path
    if not out_path:
        out_path = REPORTS_DIR / f"compliance_report_{dataset_stem}.pdf"
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    generate_pdf_report(report, dataset_name=dataset_name, output_path=out_path)
    print(f"Report saved to: {out_path}")
    return report

def main():
    print("  1 = Build knowledge base   (ingest regulations + attacks into vector DB)")
    print("  2 = Analyze dataset        (run compliance check and generate PDF report)\n")

    choice = input("Enter 1 or 2: ").strip()

    if choice == "1":
        run_build()
        print("\nDone.")

    elif choice == "2":
        print("\n--- Analyze ---")
        dataset = input("Path to CSV/Excel file or MongoDB URI: ").strip()
        if not dataset:
            print("No path given. Exiting.")
            return
        out = input("Output PDF path (optional; press Enter for default in reports/): ").strip()
        try:
            run_analyze(dataset, out if out else None)
            print("\nDone.")
        except RuntimeError as e:
            print("\n" + str(e))
            sys.exit(1)

    else:
        print("Invalid choice. Please run again and enter 1 or 2.")
        sys.exit(1)


if __name__ == "__main__":
    main()
