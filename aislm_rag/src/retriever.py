from src.chroma_manager import ChromaManager
from src.llm import embed_text


def retrieve_documents(
    query: str,
    chroma_manager: ChromaManager,
    n_results: int = 3,
) -> list[dict]:
    collection = chroma_manager.get_collection()
    if collection.count() == 0:
        return []

    query_embedding = embed_text(query)
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(n_results, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    documents: list[dict] = []
    ids = results.get("ids", [[]])[0]
    docs = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    for doc_id, text, metadata, distance in zip(ids, docs, metadatas, distances):
        documents.append(
            {
                "id": doc_id,
                "text": text,
                "metadata": metadata or {},
                "distance": distance,
            }
        )

    return documents


def format_retrieved_context(documents: list[dict]) -> str:
    if not documents:
        return "No relevant documents found."

    sections: list[str] = []
    for index, doc in enumerate(documents, start=1):
        error_code = doc.get("metadata", {}).get("error_code", doc.get("id", "Unknown"))
        sections.append(f"Document {index} ({error_code}):\n{doc['text']}")
    return "\n\n".join(sections)


def find_document_by_error_code(
    error_code: str,
    chroma_manager: ChromaManager,
) -> dict | None:
    collection = chroma_manager.get_collection()
    if collection.count() == 0:
        return None

    results = collection.get(ids=[error_code], include=["documents", "metadatas"])
    ids = results.get("ids", [])
    if not ids:
        return None

    return {
        "id": ids[0],
        "text": results["documents"][0],
        "metadata": results["metadatas"][0] if results.get("metadatas") else {},
    }
