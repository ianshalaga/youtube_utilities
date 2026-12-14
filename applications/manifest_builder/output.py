from dataclasses import dataclass

from domain.youtube.album_manifest import AlbumManifest


@dataclass(frozen=True)
class ManifestBuilderResult:
    """Validated manifest loaded or saved by the application."""

    manifest: AlbumManifest
