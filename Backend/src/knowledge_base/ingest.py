from pathlib import Path
from typing import Iterator
import hashlib
from dataclasses import dataclass

from config import REGULATIONS_DIR, ATTACKS_DIR, CHUNK_SIZE, CHUNK_OVERLAP


@dataclass
class DocumentChunk:
    text: str
    source_file: str
    document_type: str  
    regulation_name: str | None  
    article_section: str | None 
    chunk_index: int
    total_chunks: int


def _slug_from_path(path: Path) -> str:
    name = path.stem
    if "gdpr" in name.lower():
        return "GDPR"
    if "ccpa" in name.lower():
        return "CCPA"
    if "hipaa" in name.lower():
        return "HIPAA"
    if "dpdp" in name.lower() or "digital_personal" in name.lower():
        return "DPDP Act"
    if "attack" in name.lower() or path.parent.name.lower() == "attacks":
        return name.replace("_", " ").title()
    return name.replace("_", " ").title()


def _extract_article_section(line: str) -> str | None:
    line = line.strip()
    if not line or len(line) > 120:
        return None
    lower = line.lower()
    if lower.startswith("article ") or lower.startswith("art. "):
        return line.split("\n")[0].strip()[:80]
    if lower.startswith("section ") or lower.startswith("sec. "):
        return line.split("\n")[0].strip()[:80]
    if lower.startswith("§") or "article " in lower[:30]:
        return line[:80]
    return None


def _chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    if not text or not text.strip():
        return []
    
    chunks = []
    start = 0
    text = text.replace("\r\n", "\n")
    text_len = len(text)

    while start < text_len:
        end = start + chunk_size
        
        if end < text_len:
            break_at = text.rfind("\n\n", start, end + 1)
            if break_at <= start:
                break_at = text.rfind("\n", start, end + 1)
            if break_at <= start:
                break_at = text.rfind(". ", start, end + 1)
            
            if break_at > start:
                end = break_at + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
            
        new_start = end - overlap
        start = new_start if new_start > start else end
            
    return chunks


def _read_document(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") #docs ko utf8 format main read


def _iter_metadata_for_chunks(
    path: Path, document_type: str, regulation_name: str, lines: list[str]
) -> Iterator[tuple[int, str | None]]:
    current_article = None
    for i, line in enumerate(lines):
        art = _extract_article_section(line)
        if art:
            current_article = art
        yield i, current_article


def ingest_file(path: Path, document_type: str) -> Iterator[DocumentChunk]:
    text = _read_document(path)
    regulation_name = _slug_from_path(path) if document_type == "regulation" else None
    if document_type == "attack":
        regulation_name = _slug_from_path(path) 

    chunks = _chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)
    lines = text.splitlines()
    line_pos = 0
    for idx, chunk in enumerate(chunks):

        chunk_start = text.find(chunk)
        line_index = text[:chunk_start].count("\n") if chunk_start >= 0 else 0
        article_section = None
        for i in range(max(0, line_index - 2), min(len(lines), line_index + 5)):
            art = _extract_article_section(lines[i])
            if art:
                article_section = art
                break
        yield DocumentChunk(
            text=chunk,
            source_file=path.name,
            document_type=document_type,
            regulation_name=regulation_name,
            article_section=article_section,
            chunk_index=idx,
            total_chunks=len(chunks),
        )


def iter_document_paths(
    regulations_dir: Path | None = None,
    attacks_dir: Path | None = None,
) -> Iterator[tuple[Path, str]]:
    regulations_dir = regulations_dir or REGULATIONS_DIR
    attacks_dir = attacks_dir or ATTACKS_DIR
    exts = {".txt", ".md"}

    for dir_path, doc_type in [(regulations_dir, "regulation"), (attacks_dir, "attack")]:
        if not dir_path.exists():
            continue
        for path in sorted(dir_path.iterdir()):
            if path.suffix.lower() in exts and path.is_file():
                yield path, doc_type


def ingest_documents(
    regulations_dir: Path | None = None,
    attacks_dir: Path | None = None,
) -> Iterator[DocumentChunk]:
    for path, doc_type in iter_document_paths(regulations_dir, attacks_dir):
        yield from ingest_file(path, doc_type)
