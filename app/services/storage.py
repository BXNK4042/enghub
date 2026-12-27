"""Local disk storage for uploaded and compressed video files."""

from pathlib import Path
import shutil

from app.config import get_settings


class LocalStorage:
    """Stores compressed videos under `<STORAGE_DIR>/videos/` and temp files under `tmp/`."""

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


def get_storage() -> LocalStorage:
    """Return local storage rooted at the configured storage directory."""
    return LocalStorage(get_settings().storage_path)
