from domain.youtube.album_manifest import AlbumManifest
from domain.youtube.publication_settings import PublicationSettings
from services.youtube.album_manifest.yaml_reader import YamlReader
from services.youtube.album_manifest.yaml_writer import YamlWriter

from applications.manifest_builder.input import (
    ManifestBuilderLoadInput,
    ManifestBuilderSaveInput,
)
from applications.manifest_builder.output import ManifestBuilderResult


class ManifestBuilderProcessor:
    """Load and update album manifests through typed application contracts."""

    def __init__(
        self,
        manifest_reader: YamlReader,
        manifest_writer: YamlWriter,
    ) -> None:
        self._manifest_reader = manifest_reader
        self._manifest_writer = manifest_writer

    def load(self, input_data: ManifestBuilderLoadInput) -> ManifestBuilderResult:
        """Return the current validated manifest."""
        manifest = self._manifest_reader.read(input_data.manifest_path)
        return ManifestBuilderResult(manifest=manifest)

    def save(self, input_data: ManifestBuilderSaveInput) -> ManifestBuilderResult:
        """Update editable values while retaining protected manifest fields."""
        current = self._manifest_reader.read(input_data.manifest_path)
        updated = AlbumManifest(
            name=input_data.album,
            name_prefix=input_data.name_prefix,
            videos=list(input_data.videos),
            description=input_data.description,
            thumbnail=input_data.thumbnail,
            playlists=list(input_data.playlists),
            made_for_kids=current.made_for_kids,
            contains_synthetic_media=current.contains_synthetic_media,
            tags=list(current.tags) if current.tags is not None else None,
            game=current.game,
            publication=PublicationSettings(
                first_publish_at=input_data.first_publish_at,
                timezone=input_data.timezone,
                interval_days=input_data.interval_days,
            ),
        )
        self._manifest_writer.write(input_data.manifest_path, updated)
        return ManifestBuilderResult(manifest=updated)
