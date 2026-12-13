from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

import yaml

from domain.youtube.album_manifest import AlbumManifest
from services.youtube.album_manifest.album_manifest_validator import (
    AlbumManifestValidator,
)
from services.youtube.album_manifest.exceptions import (
    ManifestConfigurationError,
    ManifestWriteError,
)


class YamlWriter:
    """Serialize an album manifest to YAML and replace the target atomically."""

    def write(self, path: Path, manifest: AlbumManifest) -> None:
        """Write a validated domain manifest to ``path``."""
        data = self._to_mapping(manifest)
        errors = AlbumManifestValidator().validate(data)

        if errors:
            raise ManifestConfigurationError(
                "Invalid manifest configuration:\n"
                + "\n".join(f"- {error}" for error in errors)
            )

        temporary_path: Path | None = None

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                newline="\n",
                dir=path.parent,
                prefix=f".{path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = Path(temporary_file.name)
                yaml.safe_dump(
                    data,
                    temporary_file,
                    allow_unicode=True,
                    sort_keys=False,
                    default_flow_style=False,
                )
                temporary_file.flush()
                os.fsync(temporary_file.fileno())

            os.replace(temporary_path, path)
            temporary_path = None
        except (OSError, yaml.YAMLError) as error:
            raise ManifestWriteError(
                f"Unable to write manifest '{path}': {error}"
            ) from error
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

    @staticmethod
    def _to_mapping(manifest: AlbumManifest) -> dict[str, Any]:
        publication = manifest.publication
        local_publish_at = publication.first_publish_at.replace(tzinfo=None)

        return {
            "album": manifest.name,
            "name_prefix": manifest.name_prefix,
            "videos": list(manifest.videos),
            "description": manifest.description,
            "thumbnail": (
                manifest.thumbnail.as_posix()
                if manifest.thumbnail is not None
                else None
            ),
            "playlists": list(manifest.playlists),
            "made_for_kids": manifest.made_for_kids,
            "contains_synthetic_media": manifest.contains_synthetic_media,
            "tags": list(manifest.tags) if manifest.tags is not None else None,
            "game": manifest.game,
            "publication": {
                "first_publish_at": local_publish_at.isoformat(
                    timespec="seconds"
                ),
                "timezone": publication.timezone.key,
                "interval_days": publication.interval_days,
            },
        }
