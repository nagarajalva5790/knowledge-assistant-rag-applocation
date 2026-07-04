from functools import lru_cache

from fastapi import Depends

from app.core.config import Settings, get_settings
from app.core.exceptions import EmbeddingError, VectorStoreError, LLMError
from app.repositories.document_repository import DocumentRepository
from app.services.document_chunking_service import DocumentChunkingService
from app.services.document_service import DocumentService
from app.services.document_text_extractor import DocumentTextExtractor
from app.services.embedding_service import EmbeddingService, HuggingFaceEmbeddingService
from app.services.llm_service import LLMService, GroqLLMService
from app.services.qa_service import QAService
from app.services.vector_store_service import VectorStoreService


@lru_cache
def get_document_text_extractor() -> DocumentTextExtractor:
    return DocumentTextExtractor()


def get_document_chunking_service(
    settings: Settings = Depends(get_settings),
) -> DocumentChunkingService:
    return DocumentChunkingService(settings.chunk_size, settings.chunk_overlap)


def get_document_repository(
    settings: Settings = Depends(get_settings),
) -> DocumentRepository:
    return DocumentRepository(settings.metadata_path)


def get_embedding_service(
    settings: Settings = Depends(get_settings),
) -> EmbeddingService:
    # Currently only huggingface provider supported for embeddings
    if settings.embedding_provider.lower() != "huggingface":
        raise EmbeddingError(
            f"Unsupported embedding provider: {settings.embedding_provider}"
        )
    try:
        return HuggingFaceEmbeddingService(model=settings.embedding_model)
    except Exception as e:
        raise EmbeddingError(f"Failed to initialize embedding service: {str(e)}")


def get_vector_store(
    settings: Settings = Depends(get_settings),
) -> VectorStoreService:
    try:
        return VectorStoreService(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key,
            collection_name=settings.collection_name,
            embedding_dimension=None,
            force_recreate=settings.force_recreate_collection,
        )
    except Exception as e:
        raise VectorStoreError(f"Failed to initialize vector store: {str(e)}")


def get_llm_service(
    settings: Settings = Depends(get_settings),
) -> LLMService:
    provider = settings.llm_provider.lower()
    if provider == "groq":
        if not settings.groq_api_key:
            raise LLMError("Groq API key is required for Groq provider (set GROQ_API_KEY)")
        # Pre-check langchain and groq integration availability
        try:
            import importlib.util

            missing = []
            for mod in ("langchain_groq", "langchain_core"):
                if importlib.util.find_spec(mod) is None:
                    missing.append(mod)
            if missing:
                raise LLMError(
                    "Missing packages required by Groq LLM: " + ", ".join(missing) + ". Please install them (e.g., pip install langchain-groq langchain-core)"
                )
        except LLMError:
            raise
        except Exception as e:
            raise LLMError(f"Failed to verify Groq/LangChain packages: {e}")

        try:
            return GroqLLMService(api_key=settings.groq_api_key, model=settings.llm_model)
        except Exception as e:
            raise LLMError(f"Failed to initialize Groq LLM service: {str(e)}")
    else:
        raise LLMError(f"Unsupported LLM provider: {settings.llm_provider}")


def get_qa_service(
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStoreService = Depends(get_vector_store),
    llm_service: LLMService = Depends(get_llm_service),
) -> QAService:
    return QAService(embedding_service, vector_store, llm_service)


def get_document_service(
    settings: Settings = Depends(get_settings),
    repository: DocumentRepository = Depends(get_document_repository),
    text_extractor: DocumentTextExtractor = Depends(get_document_text_extractor),
    chunking_service: DocumentChunkingService = Depends(get_document_chunking_service),
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store: VectorStoreService = Depends(get_vector_store),
) -> DocumentService:
    return DocumentService(
        settings,
        repository,
        text_extractor,
        chunking_service,
        embedding_service,
        vector_store,
    )
