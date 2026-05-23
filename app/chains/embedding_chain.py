from sentence_transformers import SentenceTransformer
from app.config import settings
import logging

logger = logging.getLogger(__name__)

try:
    embedding_model = SentenceTransformer(settings.embedding_model)
except Exception as e:
    logger.warning(f"Failed to load embedding model: {e}")
    embedding_model = None

def get_embedding(text: str) -> list[float]:
    if not embedding_model:
        return []
    return embedding_model.encode(text).tolist()
