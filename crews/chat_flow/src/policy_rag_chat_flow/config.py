import os
from dataclasses import dataclass


@dataclass(frozen=True)
class VectorStoreConfig:
    connection_string: str
    database_name: str
    collection_name: str


def _required_env(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} env var required")
    return value


def resolve_vector_store_config() -> VectorStoreConfig:
    return VectorStoreConfig(
        connection_string=_required_env("MONGODB_CONNECTION_STRING"),
        database_name=_required_env("RAG_DB_NAME"),
        collection_name=_required_env("RAG_COLLECTION_NAME"),
    )
