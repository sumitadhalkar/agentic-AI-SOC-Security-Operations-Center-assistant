"""
File: app/rag/ingest_knowledge.py
Purpose: One-shot (idempotent) ingestion of the local knowledge base -
MITRE ATT&CK technique summaries and internal threat intel notes - into the
vector store. Runs automatically on API startup (see app/main.py) and can
also be run standalone: `python -m app.rag.ingest_knowledge`.
"""
import json
from pathlib import Path

from app.core.logging_config import get_logger
from app.rag.vectorstore import get_vectorstore

logger = get_logger(__name__)

_DATA_DIR = Path(__file__).parent / "knowledge_data"


def _load_mitre_chunks() -> tuple[list[str], list[str], list[dict]]:
    techniques = json.loads((_DATA_DIR / "mitre_attack.json").read_text(encoding="utf-8"))
    ids, texts, metadatas = [], [], []
    for technique in techniques:
        ids.append(f"mitre-{technique['id']}")
        texts.append(
            f"MITRE ATT&CK {technique['id']} - {technique['name']} "
            f"(Tactic: {technique['tactic']}). {technique['description']}"
        )
        metadatas.append({"source": "mitre_attack", "technique_id": technique["id"], "name": technique["name"]})
    return ids, texts, metadatas


def _load_threat_intel_chunks() -> tuple[list[str], list[str], list[dict]]:
    raw_markdown = (_DATA_DIR / "threat_intel_notes.md").read_text(encoding="utf-8")
    sections = [section.strip() for section in raw_markdown.split("## ") if section.strip()]

    ids, texts, metadatas = [], [], []
    for index, section in enumerate(sections):
        lines = section.splitlines()
        heading = lines[0].strip() if lines else f"section-{index}"
        body = "\n".join(lines[1:]).strip()
        ids.append(f"ti-note-{index}")
        texts.append(f"{heading}: {body}")
        metadatas.append({"source": "internal_threat_intel", "heading": heading})
    return ids, texts, metadatas


def ingest_all() -> int:
    """Loads and upserts the full local knowledge base. Returns document count."""
    store = get_vectorstore()

    mitre_ids, mitre_texts, mitre_meta = _load_mitre_chunks()
    ti_ids, ti_texts, ti_meta = _load_threat_intel_chunks()

    store.upsert_documents(mitre_ids + ti_ids, mitre_texts + ti_texts, mitre_meta + ti_meta)
    total = store.count()
    logger.info("Knowledge base ingestion complete. Vector store now holds %d documents.", total)
    return total


if __name__ == "__main__":
    ingest_all()
