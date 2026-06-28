from dataclasses import dataclass
from pathlib import Path


@dataclass
class GenericPdfMeta:
    title: str      # filename stem, e.g. "reclamo_001"
    category: str   # parent directory name, e.g. "reclamos"
    source_dir: str # absolute path of parent directory


class GenericMetadataParser:
    def __init__(self, file_path):
        self._path = Path(file_path)

    def parse(self) -> GenericPdfMeta:
        return GenericPdfMeta(
            title=self._path.stem,
            category=self._path.parent.name,
            source_dir=str(self._path.parent.resolve()),
        )
