from pathlib import Path

from config.exceptions import EmptyFolderError, FilePathError, IngestionPipelineError
from config.logger import logger


class FolderIngestion:
    def __init__(self, folder_path):
        self.folder_path = self._validate_path(folder_path)
        self.file_count = self._file_count()

    @staticmethod
    def _validate_path(folder_path: str) -> Path:

        path = Path(folder_path)

        if folder_path is None or not str(folder_path).strip():
            raise FilePathError("Folder path is empty")

        if not path.exists():
            raise FilePathError("Folder path does not exist")

        return path

    def _file_count(self) -> int:
        file_count = 0

        for item in self.folder_path.iterdir():
            file_count += 1

        if file_count == 0:
            raise EmptyFolderError("Folder does not contain any files")

        return file_count


# ---------------------------------------------------------------------------
# Local Test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    BASE_DIR = Path(__file__).resolve().parent.parent
    folder_path = BASE_DIR / "sap_docs"

    try:
        ingestion = FolderIngestion(folder_path=folder_path)
        logger.info(
            "Folder contains %s files in the path %s",
            ingestion.file_count,
            ingestion.folder_path,
        )
    except IngestionPipelineError as exc:
        logger.error("Ingestion failed: %s", exc)
