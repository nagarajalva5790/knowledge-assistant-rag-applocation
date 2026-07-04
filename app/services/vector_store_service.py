from qdrant_client import QdrantClient
from qdrant_client.http import models

from app.core.logging import get_logger
from app.models.document import DocumentChunk

logger = get_logger(__name__)


class VectorStoreService:
    """Service for managing vector storage in Qdrant."""

    # Default embedding_dimension left optional so it can be inferred from first embedding
    def __init__(
        self,
        url: str,
        api_key: str = "",
        collection_name: str = "documents",
        embedding_dimension: int | None = None,
        force_recreate: bool = False,
    ) -> None:
        self._url = url
        self._api_key = api_key
        self._collection_name = collection_name
        self._embedding_dimension = embedding_dimension
        self._force_recreate = force_recreate
        self._client = self._initialize_client()

    def _initialize_client(self) -> QdrantClient:
        """Initialize Qdrant client."""
        try:
            # Some qdrant-client versions accept check_compatibility, others do not.
            # Try with the flag first, fall back to without it if the installed client
            # doesn't support the argument.
            try:
                if self._api_key:
                    return QdrantClient(url=self._url, api_key=self._api_key, check_compatibility=False)
                else:
                    return QdrantClient(url=self._url, check_compatibility=False)
            except TypeError:
                # older qdrant-client versions may not accept check_compatibility
                logger.info("QdrantClient does not support check_compatibility argument; initializing without it")
                if self._api_key:
                    return QdrantClient(url=self._url, api_key=self._api_key)
                else:
                    return QdrantClient(url=self._url)
        except Exception as e:
            logger.error(
                "Failed to initialize Qdrant client",
                extra={"error": str(e), "url": self._url},
            )
            raise

    def create_collection_if_not_exists(self, vector_size: int | None = None) -> None:
        """Create Qdrant collection if it doesn't exist.

        If vector_size is provided, use it; otherwise fall back to configured embedding_dimension.
        """
        try:
            collections = self._client.get_collections()
            collection_names = {c.name for c in collections.collections}

            if self._collection_name not in collection_names:
                size = vector_size or self._embedding_dimension
                if not size:
                    raise ValueError("Embedding dimension unknown. Provide vector_size when creating the collection.")

                logger.info(
                    "Creating Qdrant collection",
                    extra={"collection_name": self._collection_name, "vector_size": size},
                )
                self._client.create_collection(
                    collection_name=self._collection_name,
                    vectors_config=models.VectorParams(
                        size=size,
                        distance=models.Distance.COSINE,
                    ),
                )
            else:
                # If force_recreate is enabled, delete and recreate the collection with the desired size
                try:
                    info = self._client.get_collection(collection_name=self._collection_name)
                    existing_size = None
                    if hasattr(info, 'result') and info.result and hasattr(info.result, 'config'):
                        existing_size = getattr(info.result.config.params, 'vectors', None)
                    if hasattr(info, 'vectors_config') and info.vectors_config:
                        existing_size = info.vectors_config.size
                    if existing_size is None and hasattr(info, 'config') and getattr(info.config, 'params', None):
                        try:
                            existing_size = info.config.params.vectors.size
                        except Exception:
                            existing_size = None

                    if self._force_recreate:
                        size = vector_size or self._embedding_dimension
                        if not size:
                            raise ValueError("Embedding dimension unknown. Provide vector_size when recreating the collection.")
                        logger.info("force_recreate enabled: deleting existing collection", extra={"collection": self._collection_name})
                        # delete collection
                        self._client.delete_collection(collection_name=self._collection_name)
                        # create with proper size
                        self._client.create_collection(
                            collection_name=self._collection_name,
                            vectors_config=models.VectorParams(size=size, distance=models.Distance.COSINE),
                        )
                        logger.info("Recreated collection", extra={"collection": self._collection_name, "vector_size": size})
                        return

                    if existing_size is not None and vector_size and existing_size != vector_size:
                        msg = (
                            f"Existing collection '{self._collection_name}' has vector size={existing_size} "
                            f"but attempted to create/insert vectors with size={vector_size}."
                            " To fix: delete the collection and re-upload documents or recreate the collection with the correct vector size."
                        )
                        logger.error("Vector size mismatch", extra={"existing_size": existing_size, "requested_size": vector_size})
                        raise ValueError(msg)

                    logger.info(
                        "Collection already exists",
                        extra={"collection_name": self._collection_name, "existing_size": existing_size},
                    )
                except Exception as e:
                    logger.warning(
                        "Unable to validate existing collection vector size",
                        extra={"error": str(e), "collection_name": self._collection_name},
                    )
        except Exception as e:
            logger.error(
                "Failed to create collection",
                extra={"error": str(e), "collection_name": self._collection_name},
            )
            raise

    def check_document_exists(self, document_id: str) -> bool:
        """Check if a document has already been indexed."""
        try:
            response = self._client.scroll(
                collection_name=self._collection_name,
                limit=1,
                scroll_filter=models.Filter(
                    must=[
                        models.HasIdCondition(
                            has_id=[document_id],
                        ),
                    ],
                ),
            )
            return len(response[0]) > 0
        except Exception as e:
            logger.error(
                "Failed to check document existence",
                extra={"error": str(e), "document_id": document_id},
            )
            return False

    def store_vectors(
        self,
        document_id: str,
        chunks: list[DocumentChunk],
        embeddings: list[list[float]],
        filename: str,
    ) -> int:
        """Store vectors with metadata in Qdrant."""
        if len(chunks) != len(embeddings):
            raise ValueError("Number of chunks must match number of embeddings")

        try:
            # Ensure collection exists with correct vector size - infer from first embedding if needed
            first_vector_size = len(embeddings[0]) if embeddings else None
            self.create_collection_if_not_exists(vector_size=first_vector_size)

            points = []
            for chunk, embedding in zip(chunks, embeddings):
                point = models.PointStruct(
                    id=self._generate_point_id(document_id, chunk.chunk_index),
                    vector=embedding,
                    payload={
                        "document_id": document_id,
                        "filename": filename,
                        "chunk_index": chunk.chunk_index,
                        "chunk_text": chunk.content,
                    },
                )
                points.append(point)

            self._client.upsert(
                collection_name=self._collection_name,
                points=points,
            )

            logger.info(
                "Vectors stored in Qdrant",
                extra={
                    "document_id": document_id,
                    "chunk_count": len(chunks),
                    "collection_name": self._collection_name,
                },
            )
            return len(points)

        except Exception as e:
            logger.error(
                "Failed to store vectors",
                extra={"error": str(e), "document_id": document_id},
            )
            raise

    def retrieve_vectors(
        self,
        query_embedding: list[float],
        limit: int = 5,
    ) -> list[dict]:
        """Retrieve vectors similar to query embedding.

        Works across qdrant-client API variations by trying known search method names
        and call signatures.
        """
        try:
            # Try several possible client search methods/signatures
            search_methods = [
                "search",
                "search_points",
                "search_collection",
                "query",
            ]

            results = None
            last_exc: Exception | None = None
            for name in search_methods:
                fn = getattr(self._client, name, None)
                if fn is None:
                    continue
                try:
                    # try common keyword-arg signature
                    try:
                        results = fn(collection_name=self._collection_name, query_vector=query_embedding, limit=limit)
                    except TypeError:
                        # try positional args (collection_name, query_vector, limit)
                        try:
                            results = fn(self._collection_name, query_embedding, limit)
                        except TypeError:
                            # some clients expect different kw names: vector / top
                            try:
                                results = fn(collection_name=self._collection_name, vector=query_embedding, top=limit)
                            except TypeError:
                                results = None
                    if results is not None:
                        break
                except Exception as e:
                    last_exc = e
                    continue

            if results is None:
                msg = "Qdrant client does not support known search methods or call signatures"
                logger.error(msg, extra={"last_error": str(last_exc)})
                raise AttributeError(msg)

            retrieved = []
            for result in results:
                # result may be a simple dict or an object with attributes
                payload = getattr(result, "payload", None) or getattr(result, "payload", None) or (result if isinstance(result, dict) else None)
                # normalize payload to dict-like
                if payload is None:
                    # try as dict
                    try:
                        payload = dict(result)
                    except Exception:
                        payload = {}

                score = getattr(result, "score", None)
                if score is None:
                    # some responses use _score or 'distance'
                    score = getattr(result, "_score", None) or payload.get("score") or payload.get("_score")

                retrieved.append(
                    {
                        "score": score,
                        "document_id": payload.get("document_id") if isinstance(payload, dict) else None,
                        "filename": payload.get("filename") if isinstance(payload, dict) else None,
                        "chunk_index": payload.get("chunk_index") if isinstance(payload, dict) else None,
                        "chunk_text": payload.get("chunk_text") if isinstance(payload, dict) else None,
                    }
                )

            logger.info(
                "Vectors retrieved from Qdrant",
                extra={"query_results": len(retrieved), "limit": limit},
            )
            return retrieved

        except Exception as e:
            logger.error(
                "Failed to retrieve vectors",
                extra={"error": str(e), "limit": limit},
            )
            raise

    @staticmethod
    def _generate_point_id(document_id: str, chunk_index: int) -> int:
        """Generate a unique point ID from document_id and chunk_index."""
        hash_val = hash(f"{document_id}_{chunk_index}")
        return abs(hash_val) % (2**63 - 1)
