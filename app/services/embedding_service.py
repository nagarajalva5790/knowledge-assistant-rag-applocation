from abc import ABC, abstractmethod

from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingService(ABC):
    """Abstract base class for embedding services."""

    @abstractmethod
    def embed_text(self, text: str) -> list[float]:
        """Generate embedding for a single text."""
        pass

    @abstractmethod
    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for multiple texts."""
        pass


class HuggingFaceEmbeddingService(EmbeddingService):
    """HuggingFace embedding service using LangChain + sentence-transformers."""

    def __init__(self, model: str = "BAAI/bge-small-en-v1.5") -> None:
        self._model = model
        self._embedder = self._initialize_embedder()

    def _initialize_embedder(self):
        try:
            # preferred package
            from langchain_huggingface import HuggingFaceEmbeddings
        except Exception:
            try:
                # fallback to core langchain embeddings
                from langchain.embeddings import HuggingFaceEmbeddings
            except Exception as e:
                logger.error(
                    "Failed to import HuggingFaceEmbeddings",
                    extra={"error": str(e)},
                )
                raise

        try:
            # Initialize with model name; sentence-transformers models work here
            return HuggingFaceEmbeddings(model_name=self._model)
        except Exception as e:
            logger.error("Failed to initialize HuggingFaceEmbeddings", extra={"error": str(e)})
            raise

    def embed_text(self, text: str) -> list[float]:
        try:
            embeddings = self._embedder.embed_documents([text])
            return embeddings[0]
        except Exception as e:
            logger.error(
                "Failed to embed text",
                extra={"error": str(e), "text_length": len(text)},
            )
            raise

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        try:
            return self._embedder.embed_documents(texts)
        except Exception as e:
            logger.error(
                "Failed to embed batch",
                extra={"error": str(e), "batch_size": len(texts)},
            )
            raise
