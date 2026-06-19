import re
from pathlib import Path

from src.chroma_manager import ChromaManager
from src.llm import embed_texts

DEFAULT_KB_DIR = Path(__file__).resolve().parent.parent / "knowledge_base"
ERROR_CODE_PATTERN = re.compile(r"E\d{3,5}")


def error_code_from_filename(filename: str) -> str | None:
    match = ERROR_CODE_PATTERN.search(filename)
    return match.group(0) if match else None


def load_knowledge_base(kb_dir: Path = DEFAULT_KB_DIR) -> list[dict]:
    by_code: dict[str, dict] = {}

    for txt_file in sorted(kb_dir.glob("*.txt")):
        content = txt_file.read_text(encoding="utf-8").strip()
        if not content:
            continue

        error_code = error_code_from_filename(txt_file.stem) or error_code_from_filename(content)
        if not error_code:
            continue

        candidate = {
            "id": error_code,
            "text": content,
            "metadata": {"error_code": error_code, "source": txt_file.name},
        }

        existing = by_code.get(error_code)
        if existing is None:
            by_code[error_code] = candidate
            continue

        existing_is_error_file = existing["metadata"]["source"].startswith("Error_")
        candidate_is_error_file = txt_file.name.startswith("Error_")
        if candidate_is_error_file and not existing_is_error_file:
            by_code[error_code] = candidate
        elif candidate_is_error_file == existing_is_error_file and len(content) > len(existing["text"]):
            by_code[error_code] = candidate

    return list(by_code.values())


def ingest_knowledge_base(
    kb_dir: Path = DEFAULT_KB_DIR,
    chroma_manager: ChromaManager | None = None,
) -> int:
    manager = chroma_manager or ChromaManager()
    documents = load_knowledge_base(kb_dir)
    collection = manager.get_or_create_collection()

    if not documents:
        return collection.count()

    ids = [doc["id"] for doc in documents]
    texts = [doc["text"] for doc in documents]
    metadatas = [doc["metadata"] for doc in documents]
    embeddings = embed_texts(texts)

    collection.upsert(
        ids=ids,
        documents=texts,
        metadatas=metadatas,
        embeddings=embeddings,
    )

    stale_ids = [
        doc_id
        for doc_id in collection.get(include=[]).get("ids", [])
        if doc_id not in ids
    ]
    if stale_ids:
        collection.delete(ids=stale_ids)

    return collection.count()


def ensure_collection_populated(
    kb_dir: Path = DEFAULT_KB_DIR,
    chroma_manager: ChromaManager | None = None,
    force_reingest: bool = False,
) -> tuple[ChromaManager, int]:
    manager = chroma_manager or ChromaManager()
    if force_reingest or manager.document_count() == 0:
        count = ingest_knowledge_base(kb_dir, manager)
    else:
        count = manager.document_count()
    return manager, count
