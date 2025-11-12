#backend/scripts/ingest_kb.py
#!/usr/bin/env python3
"""
Knowledge Base Ingestion Script for ChromaDB
Loads documents from knowledgebase_base/docs into ChromaDB with Jina embeddings
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.chroma_client import add_documents, clear_collection
from app.config import config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

KB_PATH = config.KNOWLEDGE_BASE_PATH


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping chunks."""
    words = text.split()
    chunks = []
    
    for i in range(0, len(words), chunk_size - overlap):
        chunk = " ".join(words[i:i + chunk_size])
        if chunk.strip():
            chunks.append(chunk)
    
    return chunks


def extract_text_from_file(file_path: Path) -> str:
    """Extract text from various file types."""
    suffix = file_path.suffix.lower()
    
    try:
        if suffix in [".txt", ".md"]:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                return f.read()
        
        elif suffix == ".pdf":
            from pdfminer.high_level import extract_text
            return extract_text(str(file_path))
        
        elif suffix == ".docx":
            from docx import Document
            doc = Document(file_path)
            return "\n".join([para.text for para in doc.paragraphs])
        
        else:
            logger.warning(f"⚠️ Unsupported file type: {suffix}")
            return ""
            
    except Exception as e:
        logger.error(f"❌ Failed to extract text from {file_path}: {e}")
        return ""


def ingest_documents():
    """Load all docs from KB path into ChromaDB."""
    
    if not os.path.exists(KB_PATH):
        logger.error(f"❌ Knowledge base path not found: {KB_PATH}")
        return
    
    logger.info(f"🔄 Starting ingestion from: {KB_PATH}")
    
    # Optional: Clear existing collection
    # clear_collection()
    
    documents = []
    supported_extensions = [".txt", ".md", ".pdf", ".docx"]
    
    for file_path in Path(KB_PATH).rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in supported_extensions:
            logger.info(f"📄 Processing: {file_path.name}")
            
            text = extract_text_from_file(file_path)
            
            if not text.strip():
                logger.warning(f"⚠️ No text extracted from: {file_path.name}")
                continue
            
            # Split into chunks
            chunks = chunk_text(text, chunk_size=500, overlap=50)
            
            parent_id = file_path.stem
            
            for i, chunk in enumerate(chunks):
                documents.append({
                    "id": f"{parent_id}_chunk_{i}",
                    "text": chunk,
                    "title": file_path.name,
                    "source": str(file_path),
                    "parent_id": parent_id
                })
    
    if not documents:
        logger.warning("⚠️ No documents found to ingest")
        return
    
    logger.info(f"🔄 Ingesting {len(documents)} document chunks...")
    
    # Batch ingestion (100 at a time)
    batch_size = 100
    for i in range(0, len(documents), batch_size):
        batch = documents[i:i + batch_size]
        logger.info(f"📦 Processing batch {i // batch_size + 1}/{(len(documents) + batch_size - 1) // batch_size}")
        add_documents(batch)
    
    logger.info(f"✅ Successfully ingested {len(documents)} document chunks into ChromaDB")


if __name__ == "__main__":
    ingest_documents()