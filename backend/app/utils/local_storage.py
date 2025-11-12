#backend/app/utils/local_storage.py
import os
import shutil
import logging
from typing import List, Dict
from pathlib import Path
from app.config import config

logger = logging.getLogger(__name__)

STORAGE_ROOT = config.LOCAL_STORAGE_PATH
os.makedirs(STORAGE_ROOT, exist_ok=True)


def _normalize_path(blob_name: str, base: str) -> str:
    """Normalize blob path."""
    blob_name = blob_name.strip("/")
    base = base.strip("/")
    if base and blob_name.startswith(base + "/"):
        blob_name = blob_name[len(base) + 1:]
    return os.path.join(base, blob_name) if base else blob_name


async def upload_bytes(data: bytes, blob_name: str, base: str = "", overwrite: bool = True) -> str:
    """Upload bytes to local storage."""
    path = os.path.join(STORAGE_ROOT, _normalize_path(blob_name, base))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    
    if not overwrite and os.path.exists(path):
        logger.warning(f"⚠️ File already exists: {path}")
        return path
    
    with open(path, "wb") as f:
        f.write(data)
    
    logger.info(f"✅ Uploaded: {path}")
    return _normalize_path(blob_name, base)


async def upload_file(file_path: str, blob_name: str, base: str = "") -> str:
    """Upload file to local storage."""
    with open(file_path, "rb") as f:
        data = f.read()
    return await upload_bytes(data, blob_name, base)


async def download_bytes(blob_name: str, base: str = "") -> bytes:
    """Download bytes from local storage."""
    path = os.path.join(STORAGE_ROOT, _normalize_path(blob_name, base))
    
    if not os.path.exists(path):
        raise FileNotFoundError(f"File not found: {path}")
    
    with open(path, "rb") as f:
        data = f.read()
    
    logger.debug(f"📥 Downloaded: {path}")
    return data


async def download_text(blob_name: str, base: str = "", encoding: str = "utf-8") -> str:
    """Download text from local storage."""
    raw = await download_bytes(blob_name, base)
    return raw.decode(encoding, errors="ignore")


async def delete_blob(blob_name: str, base: str = "") -> bool:
    """Delete a file from local storage."""
    path = os.path.join(STORAGE_ROOT, _normalize_path(blob_name, base))
    
    try:
        if os.path.isfile(path):
            os.remove(path)
            logger.info(f"🗑️ Deleted: {path}")
            return True
        else:
            logger.warning(f"⚠️ File not found: {path}")
            return False
    except Exception as e:
        logger.error(f"❌ Failed to delete {path}: {e}")
        return False


async def delete_folder(prefix: str, base: str = "") -> List[str]:
    """Delete all files in a folder."""
    folder_path = os.path.join(STORAGE_ROOT, _normalize_path(prefix, base))
    deleted = []
    
    if os.path.exists(folder_path):
        try:
            shutil.rmtree(folder_path)
            deleted.append(folder_path)
            logger.info(f"🗑️ Deleted folder: {folder_path}")
        except Exception as e:
            logger.error(f"❌ Failed to delete folder {folder_path}: {e}")
    else:
        logger.warning(f"⚠️ Folder not found: {folder_path}")
    
    return deleted


def get_blob_url(blob_name: str, base: str = "") -> str:
    """Return local file path as URL."""
    normalized = _normalize_path(blob_name, base)
    return f"/uploads/{normalized}"


async def blob_exists(blob_name: str, base: str = "") -> bool:
    """Check if file exists locally."""
    path = os.path.join(STORAGE_ROOT, _normalize_path(blob_name, base))
    exists = os.path.exists(path)
    logger.debug(f"🔍 Checking existence: {path} -> {exists}")
    return exists


async def list_bases() -> List[Dict]:
    """List base directories."""
    return [
        {"name": "projects", "path": "projects", "is_folder": True},
        {"name": "knowledge_base", "path": "knowledge_base", "is_folder": True},
    ]


async def build_tree(base: str, prefix: str = "") -> List[Dict]:
    """Build a tree structure of files and folders."""
    path = os.path.join(STORAGE_ROOT, _normalize_path(prefix, base))
    
    if not os.path.exists(path):
        return []
    
    items = []
    
    try:
        for item_name in os.listdir(path):
            item_path = os.path.join(path, item_name)
            relative_path = os.path.join(_normalize_path(prefix, base), item_name)
            
            if os.path.isdir(item_path):
                children = await build_tree(base, relative_path)
                items.append({
                    "name": item_name,
                    "path": relative_path,
                    "is_folder": True,
                    "children": children,
                })
            else:
                items.append({
                    "name": item_name,
                    "path": relative_path,
                    "is_folder": False,
                    "size": os.path.getsize(item_path),
                })
    except Exception as e:
        logger.error(f"❌ Failed to build tree for {path}: {e}")
    
    return items


async def explorer(base: str) -> Dict:
    """Explore directory structure."""
    children = await build_tree(base)
    return {"base": base, "children": children}


def delete_blob_sync(blob_path: str):
    """Synchronous blob deletion (for event handlers)."""
    path = os.path.join(STORAGE_ROOT, blob_path)
    try:
        if os.path.isfile(path):
            os.remove(path)
            logger.info(f"🗑️ Deleted (sync): {path}")
    except Exception as e:
        logger.error(f"❌ Sync delete failed for {path}: {e}")


def safe_delete_blob(blob_path: str):
    """Safe fire-and-forget deletion."""
    try:
        if blob_path.endswith("/") or "." not in blob_path:
            logger.warning(f"⚠️ Ignoring unsafe folder delete: {blob_path}")
            return
        delete_blob_sync(blob_path)
    except Exception as e:
        logger.error(f"❌ Safe delete failed: {e}")


async def delete_blob_async(blob_path: str) -> bool:
    """Async wrapper for blob deletion."""
    return await delete_blob(blob_path)


def generate_sas_url(expiry_hours: int = 1) -> str:
    """Not applicable for local storage - return placeholder."""
    logger.warning("⚠️ SAS URLs not supported in local storage mode")
    return f"file://{STORAGE_ROOT}"