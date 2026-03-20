"""
RAG (Retrieval-Augmented Generation) query interface.
Searches the agent's vector knowledge base and returns relevant passages.
"""

from pathlib import Path

DB_PATHS = {
    "Buffett": Path(__file__).parent / "buffett" / "vectordb",
}

_collections = {}


def _get_collection(agent_name: str):
    if agent_name in _collections:
        return _collections[agent_name]

    db_path = DB_PATHS.get(agent_name)
    if not db_path or not db_path.exists():
        return None

    try:
        import chromadb
        from chromadb.utils import embedding_functions
        client = chromadb.PersistentClient(path=str(db_path))
        ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"
        )
        collection = client.get_collection("buffett", embedding_function=ef)
        _collections[agent_name] = collection
        return collection
    except Exception as e:
        print(f"[RAG] Failed to load collection for {agent_name}: {e}", flush=True)
        return None


def query_knowledge(agent_name: str, query: str, n_results: int = 3) -> str:
    """
    Query the agent's knowledge base for relevant passages.
    Returns a formatted string ready to inject into the prompt.
    """
    collection = _get_collection(agent_name)
    if not collection:
        return ""

    try:
        results = collection.query(
            query_texts=[query],
            n_results=n_results,
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]

        if not docs:
            return ""

        lines = [f"--- Relevant passages from Buffett's letters ---"]
        for doc, meta in zip(docs, metas):
            source = meta.get("source", "unknown").replace("berkshire_letter_", "Letter ").replace(".txt", "")
            lines.append(f"[{source}]: {doc.strip()[:400]}")
        return "\n\n".join(lines)
    except Exception as e:
        print(f"[RAG] Query error: {e}", flush=True)
        return ""
