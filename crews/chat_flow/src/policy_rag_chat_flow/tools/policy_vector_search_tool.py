from crewai_tools import MongoDBVectorSearchConfig, MongoDBVectorSearchTool

from policy_rag_chat_flow.config import resolve_vector_store_config

_VECTOR_INDEX_NAME = "vector_index"
_EMBEDDING_MODEL = "text-embedding-3-large"
_EMBEDDING_DIMENSIONS = 3072
_RESULTS_LIMIT = 10


class PolicyVectorSearchTool(MongoDBVectorSearchTool):
    """Vector search over the policy embeddings store."""

    def __init__(self) -> None:
        config = resolve_vector_store_config()
        super().__init__(
            connection_string=config.connection_string,
            database_name=config.database_name,
            collection_name=config.collection_name,
            vector_index_name=_VECTOR_INDEX_NAME,
            embedding_model=_EMBEDDING_MODEL,
            dimensions=_EMBEDDING_DIMENSIONS,
            query_config=MongoDBVectorSearchConfig(limit=_RESULTS_LIMIT),
        )
