import os
from collections.abc import Mapping
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dotenv is provided by crewai's env today.
    load_dotenv = None


DATA_DIR = "data"

_ENV_TO_INPUT = {
    "EMBEDDER_DB_NAME": "db_name",
    "EMBEDDER_COLLECTION_NAME": "collection_name",
}


def load_environment() -> None:
    """Load credentials/config from the root or embedder .env files."""
    if load_dotenv is None:
        return

    embedder_root = Path(__file__).resolve().parents[2]
    repo_root = embedder_root.parent
    load_dotenv(repo_root / ".env")
    load_dotenv(embedder_root / ".env")


def resolve_kickoff_inputs(
    inputs: Mapping[str, str] | None = None,
    env: Mapping[str, str] | None = None,
) -> dict[str, str]:
    """Resolve Flow inputs for crewai run, env overrides, or direct kickoff.

    PDFs are always read from the ``data`` folder inside this project. The
    MongoDB target must be supplied via ``EMBEDDER_DB_NAME`` /
    ``EMBEDDER_COLLECTION_NAME`` or by passing ``inputs`` directly.
    """
    values = env if env is not None else os.environ

    resolved = {
        "data_dir": DATA_DIR,
    }
    for env_name, input_name in _ENV_TO_INPUT.items():
        value = values.get(env_name)
        if value:
            resolved[input_name] = value

    if inputs:
        resolved.update({key: value for key, value in inputs.items() if value})

    for key, env_name in (("db_name", "EMBEDDER_DB_NAME"), ("collection_name", "EMBEDDER_COLLECTION_NAME")):
        if not resolved.get(key):
            raise ValueError(f"{env_name} env var required")

    return resolved
