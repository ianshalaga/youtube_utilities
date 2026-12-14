from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class ManifestBuilderLoadInput:
    """Input required to load a validated album manifest."""

    manifest_path: Path


@dataclass(frozen=True)
class ManifestBuilderSaveInput:
    """Input required to update an album manifest."""

    manifest_path: Path
    album: str
    name_prefix: str
    videos: tuple[str, ...]
    description: str
    thumbnail: Path | None
    playlists: tuple[str, ...]
    first_publish_at: datetime
    timezone: str
    interval_days: int
