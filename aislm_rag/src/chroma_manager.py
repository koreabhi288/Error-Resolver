from pathlib import Path

import chromadb
from chromadb.api.models.Collection import Collection

COLLECTION_NAME = "aislm_errors"
DEFAULT_PERSIST_DIR = Path(__file__).resolve().parent.parent / "chroma_db"


class ChromaManager:
    def __init__(self, persist_dir: Path = DEFAULT_PERSIST_DIR):
        self.persist_dir = persist_dir
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.persist_dir))

    def collection_exists(self) -> bool:
        existing = {c.name for c in self.client.list_collections()}
        return COLLECTION_NAME in existing

    def get_collection(self) -> Collection:
        return self.client.get_or_create_collection(name=COLLECTION_NAME)

    def get_or_create_collection(self) -> Collection:
        return self.get_collection()

    def document_count(self) -> int:
        if not self.collection_exists():
            return 0
        return self.get_collection().count()
