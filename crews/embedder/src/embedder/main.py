#!/usr/bin/env python
from crewai.flow import Flow, listen, start
from pydantic import BaseModel

from embedder.config import load_environment, resolve_kickoff_inputs
from embedder.services import PdfEmbeddingService


class EmbeddingState(BaseModel):
    data_dir: str = "data"
    db_name: str = ""
    collection_name: str = ""
    files: int = 0
    embedded: int = 0
    skipped: int = 0


class PdfEmbeddingFlow(Flow[EmbeddingState]):
    @start()
    def embed_pdfs(self):
        print(
            f"Embedding PDFs from: {self.state.data_dir} → "
            f"{self.state.db_name}.{self.state.collection_name}"
        )
        result = PdfEmbeddingService(
            data_dir=self.state.data_dir,
            db_name=self.state.db_name,
            collection_name=self.state.collection_name,
        ).call()
        self.state.files = result["files"]
        self.state.embedded = result["embedded"]
        self.state.skipped = result["skipped"]

    @listen(embed_pdfs)
    def report(self):
        print(
            f"Embedding finished: {self.state.embedded} embedded/updated, "
            f"{self.state.skipped} skipped of {self.state.files} PDF(s)."
        )
        return self.state.model_dump()


def kickoff(inputs: dict[str, str] | None = None):
    load_environment()
    PdfEmbeddingFlow().kickoff(inputs=resolve_kickoff_inputs(inputs))


def plot():
    PdfEmbeddingFlow().plot()


if __name__ == "__main__":
    kickoff()
