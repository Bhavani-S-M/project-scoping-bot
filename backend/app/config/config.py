#backend/app/config/config.py
import os
from dotenv import load_dotenv

load_dotenv()

# Project root (1 level above /app)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Database (async PostgreSQL)
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://scopebot:password@localhost:5432/scopebot_db")

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")

# Auth / JWT
SECRET_KEY = os.getenv("SECRET_KEY", "super-secret-key-change-this")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

# Gemini AI (replaces Azure OpenAI)
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Jina Embeddings (replaces Azure OpenAI Embeddings)
JINA_API_KEY = os.getenv("JINA_API_KEY")
JINA_MODEL = os.getenv("JINA_MODEL", "jina-embeddings-v2-base-en")

# Local File Storage (replaces Azure Blob)
LOCAL_STORAGE_PATH = os.getenv("LOCAL_STORAGE_PATH", "./local_storage")

# Knowledge Base Path
KNOWLEDGE_BASE_PATH = os.getenv("KNOWLEDGE_BASE_PATH", "./knowledgebase_base/docs")

# ChromaDB Settings
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_db")

# Email (SMTP)
SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASS = os.getenv("SMTP_PASS")

# PostgreSQL settings (for reference)
POSTGRES_DB = os.getenv("POSTGRES_DB", "scopebot_db")
POSTGRES_USER = os.getenv("POSTGRES_USER", "scopebot")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "password")