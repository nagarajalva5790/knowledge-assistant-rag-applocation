from datetime import datetime, timezone
from pathlib import Path

from fastapi import UploadFile

from app.core.config import Settings
from app.core.exceptions import DuplicateDocumentError, UnsupportedDocumentTypeError
from app.core.logging import get_logger
from app.models.document import DocumentMetadata
from app.repositories.document_repository import DocumentRepository
from app.services.document_chunking_service import DocumentChunkingService
from app.services.document_text_extractor import SUPPORTED_DOCUMENT_EXTENSIONS
from app.services.document_text_extractor import DocumentTextExtractor
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.utils.file_storage import save_upload_file, write_document_chunks
from app.utils.file_storage import write_extracted_text

logger = get_logger(__name__)


class DocumentService:
    def __init__(
        self,
        settings: Settings,
        repository: DocumentRepository,
        text_extractor: DocumentTextExtractor,
        chunking_service: DocumentChunkingService,
        embedding_service: EmbeddingService,
        vector_store: VectorStoreService,
    ) -> None:
        self._settings = settings
        self._repository = repository
        self._text_extractor = text_extractor
        self._chunking_service = chunking_service
        self._embedding_service = embedding_service
        self._vector_store = vector_store

    async def upload_document(self, upload_file: UploadFile) -> DocumentMetadata:
        filename = upload_file.filename or ""
        extension = Path(filename).suffix.lower()
        if extension not in SUPPORTED_DOCUMENT_EXTENSIONS:
            raise UnsupportedDocumentTypeError(
                f"Unsupported document type: {extension or 'unknown'}"
            )

        document_id, stored_path = await save_upload_file(
            upload_file,
            self._settings.upload_dir,
        )

        # Check if document already exists in vector store
        if self._vector_store.check_document_exists(document_id):
            raise DuplicateDocumentError(
                f"Document {document_id} has already been indexed"
            )

        extracted_text = self._text_extractor.extract(stored_path)
        chunks = self._chunking_service.split_text(document_id, extracted_text)
        extracted_text_path = write_extracted_text(
            extracted_text,
            document_id,
            self._settings.extracted_text_dir,
        )
        chunks_path = write_document_chunks(
            chunks,
            document_id,
            self._settings.chunk_dir,
        )

        # Generate embeddings for all chunks
        logger.info(
            "Generating embeddings",
            extra={"document_id": document_id, "chunk_count": len(chunks)},
        )
        chunk_texts = [chunk.content for chunk in chunks]
        embeddings = self._embedding_service.embed_batch(chunk_texts)

        # Store vectors in Qdrant
        logger.info(
            "Storing vectors in Qdrant",
            extra={"document_id": document_id, "embedding_count": len(embeddings)},
        )
        # DO NOT create collection here without knowing embedding dimension —
        # store_vectors will create the collection using the inferred vector size.
        stored_count = self._vector_store.store_vectors(
            document_id,
            chunks,
            embeddings,
            Path(filename).name,
        )

        metadata = DocumentMetadata(
            id=document_id,
            filename=Path(filename).name,
            content_type=upload_file.content_type or "application/octet-stream",
            stored_path=stored_path,
            extracted_text_path=extracted_text_path,
            chunks_path=chunks_path,
            chunk_count=len(chunks),
            uploaded_at=datetime.now(timezone.utc),
        )
        self._repository.save(metadata)

        logger.info(
            "Document uploaded successfully",
            extra={
                "document_id": document_id,
                "chunk_count": len(chunks),
                "vectors_stored": stored_count,
            },
        )

        return metadata

    def list_documents(self) -> list[DocumentMetadata]:
        return self._repository.list_documents()
