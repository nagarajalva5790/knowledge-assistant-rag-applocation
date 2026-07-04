from fastapi import status


class AppException(Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = "Internal server error"

    def __init__(self, detail: str | None = None) -> None:
        self.detail = detail or self.detail
        super().__init__(self.detail)


class UnsupportedDocumentTypeError(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Unsupported document type"


class EmptyDocumentError(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Document contains no extractable text"


class EmptyChunksError(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Document produced no chunks"


class DocumentStorageError(AppException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = "Unable to store document"


class EmbeddingError(AppException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = "Failed to generate embeddings"


class VectorStoreError(AppException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = "Failed to store vectors in vector database"


class LLMError(AppException):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    detail = "LLM provider error"


class DuplicateDocumentError(AppException):
    status_code = status.HTTP_400_BAD_REQUEST
    detail = "Document has already been indexed"
