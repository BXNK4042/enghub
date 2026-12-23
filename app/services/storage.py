"""Abstracted video storage backend (local disk default, swappable to B2/Supabase)."""

from abc import ABC, abstractmethod
from pathlib import Path
import shutil

from app.config import get_settings


class StorageBackend(ABC):
    """Interface for storing and retrieving compressed video files."""

    @abstractmethod
    def save_video(self, source_path: Path, filename: str) -> str:
        """Persist a compressed video file and return its storage key/path."""

    @abstractmethod
    def get_video_path(self, storage_key: str) -> Path:
        """Resolve a storage key to a readable local file path."""

    @abstractmethod
    def delete_video(self, storage_key: str) -> None:
        """Delete a stored video if it exists."""


class LocalStorageBackend(StorageBackend):
    """Stores compressed videos on local disk under `<STORAGE_DIR>/videos/`."""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = base_dir.resolve()
        self.videos_dir = self.base_dir / "videos"
        self.tmp_dir = self.base_dir / "tmp"
        self.videos_dir.mkdir(parents=True, exist_ok=True)
        self.tmp_dir.mkdir(parents=True, exist_ok=True)

    def save_video(self, source_path: Path, filename: str) -> str:
        safe_name = Path(filename).name
        destination = (self.videos_dir / safe_name).resolve()
        if not destination.is_relative_to(self.videos_dir):
            raise ValueError("Invalid destination filename.")

        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source_path), str(destination))
        return f"videos/{safe_name}"

    def get_video_path(self, storage_key: str) -> Path:
        resolved = (self.base_dir / storage_key).resolve()
        if not resolved.is_relative_to(self.base_dir):
            raise ValueError("Invalid storage key.")
        return resolved

    def delete_video(self, storage_key: str) -> None:
        path = self.get_video_path(storage_key)
        if path.exists() and path.is_file():
            path.unlink()


def get_storage() -> LocalStorageBackend:
    """Factory returning the active storage backend."""
    settings = get_settings()
    return LocalStorageBackend(settings.storage_path)
