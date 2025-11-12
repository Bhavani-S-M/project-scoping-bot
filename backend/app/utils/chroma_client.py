#backend/app/utils/chroma_client.py
import os
import chromadb
from chromadb.config import Settings
import logging
import requests
from typing import List, Dict
from app.config import config

logger = logging.getLogger(__name__)

# Initialize ChromaDB client (persistent storage)
CHROMA_PATH = config.CHROMA_PERSIST_DIR
chroma_client = chromadb.PersistentClient(
    path=CHROMA_PATH,
    settings=Settings(anonymized_telemetry=False)
)

COLLECTION_NAME = "knowledge_base"
JINA_API_KEY = config.JINA_API_KEY
JINA_MODEL = config.JINA_MODEL or "jina-embeddings-v2-base-en"
JINA_API_URL = "https://api.jina.ai/v1/embeddings"


def get_or_create_collection():
    """Get or create the ChromaDB collection for knowledge base."""
    try:
        collection = chroma_client.get_collection(COLLECTION_NAME)
        logger.info(f"✅ Loaded existing collection: {COLLECTION_NAME}")
    except Exception:
        collection = chroma_client.create_collection(
            name=COLLECTION_NAME,
            metadata={"description": "Local knowledge base for RAG"}
        )
        logger.info(f"✅ Created new collection: {COLLECTION_NAME}")
    return collection


def generate_embedding(text: str) -> List[float]:
    """Generate embeddings using Jina AI API (with safety truncation)."""
    if not JINA_API_KEY:
        logger.warning("⚠️ No Jina API key found. Skipping embedding.")
        return []

    # --- ✅ FIX: Truncate text to avoid Jina 8192-token overflow ---
    if len(text) > 30000:  # 30k chars ≈ 8k tokens
        logger.warning(f"⚠️ Truncating long text from {len(text)} to 30000 chars for Jina embedding safety")
        text = text[:30000]

    headers = {
        "Authorization": f"Bearer {JINA_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": JINA_MODEL,
        "input": text,
    }

    try:
        response = requests.post(JINA_API_URL, headers=headers, json=payload)
        response.raise_for_status()
        result = response.json()
        embedding = result["data"][0]["embedding"]
        logger.debug(f"✅ Generated embedding (len={len(embedding)}) for text of size {len(text)}")
        return embedding
    except requests.exceptions.HTTPError as http_err:
        logger.error(f"❌ Jina HTTP error: {http_err.response.text}")
    except Exception as e:
        logger.error(f"❌ Jina embedding failed: {e}")

    # Fallback — return zero vector to keep pipeline alive
    return [0.0] * 768


def add_documents(documents: List[Dict[str, str]]):
    """Add documents to ChromaDB with Jina embeddings."""
    collection = get_or_create_collection()

    ids = [doc["id"] for doc in documents]
    texts = [doc["text"] for doc in documents]
    metadatas = [
        {
            "title": doc.get("title", ""),
            "source": doc.get("source", ""),
            "parent_id": doc.get("parent_id", doc["id"]),
        }
        for doc in documents
    ]

    logger.info(f"🔄 Generating embeddings for {len(texts)} documents...")
    embeddings = []

    for i, text in enumerate(texts):
        if i % 10 == 0:
            logger.info(f"Processing embedding {i + 1}/{len(texts)}")
        emb = generate_embedding(text)
        embeddings.append(emb if emb else [0.0] * 768)

    collection.add(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas,
    )
    logger.info(f"✅ Added {len(documents)} documents to ChromaDB")


def search_similar(query: str, k: int = 5) -> List[Dict]:
    """Search for similar documents using Jina embeddings."""
    collection = get_or_create_collection()
    query_embedding = generate_embedding(query)

    if not query_embedding:
        logger.warning("⚠️ Failed to generate query embedding — returning empty result.")
        return []

    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
            include=["documents", "metadatas", "distances"],
        )

        hits = []
        for i in range(len(results["ids"][0])):
            hits.append(
                {
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "title": results["metadatas"][0][i].get("title", ""),
                    "parent_id": results["metadatas"][0][i].get("parent_id", ""),
                    "distance": results["distances"][0][i],
                }
            )

        logger.info(f"✅ Found {len(hits)} similar documents for query")
        return hits
    except Exception as e:
        logger.error(f"❌ ChromaDB search failed: {e}")
        return []


def clear_collection():
    """Clear all documents from the collection."""
    try:
        chroma_client.delete_collection(COLLECTION_NAME)
        logger.info(f"🗑️ Cleared collection: {COLLECTION_NAME}")
        get_or_create_collection()
    except Exception as e:
        logger.error(f"❌ Failed to clear collection: {e}")
