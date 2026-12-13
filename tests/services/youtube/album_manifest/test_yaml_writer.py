from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from domain.youtube.album_manifest import AlbumManifest
from domain.youtube.publication_settings import PublicationSettings
from services.youtube.album_manifest.exceptions import (
    ManifestConfigurationError,
)
from services.youtube.album_manifest.yaml_reader import YamlReader
from services.youtube.album_manifest.yaml_writer import YamlWriter


def build_manifest() -> AlbumManifest:
    return AlbumManifest(
        name="Updated Album",
        name_prefix="Updated Prefix",
        videos=["01 First Track", "Compilation"],
        description="Description with unicode: música",
        thumbnail=Path("C:/images/cover.png"),
        playlists=["PL_ONE", "PL_TWO"],
        made_for_kids=False,
        contains_synthetic_media=True,
        tags=["music", "album"],
        game="Example Game",
        publication=PublicationSettings(
            first_publish_at=datetime(2027, 1, 7, 23, 0),
            timezone="Europe/Paris",
            interval_days=3,
        ),
    )


def test_yaml_writer_serializes_manifest_and_can_be_read_again(tmp_path):
    manifest_path = tmp_path / "album_manifest.yaml"
    manifest = build_manifest()

    YamlWriter().write(manifest_path, manifest)
    restored = YamlReader().read(manifest_path)

    assert restored.name == manifest.name
    assert restored.name_prefix == manifest.name_prefix
    assert restored.videos == manifest.videos
    assert restored.description == manifest.description
    assert restored.thumbnail == manifest.thumbnail
    assert restored.playlists == manifest.playlists
    assert restored.made_for_kids is manifest.made_for_kids
    assert restored.contains_synthetic_media is manifest.contains_synthetic_media
    assert restored.tags == manifest.tags
    assert restored.game == manifest.game
    assert restored.publication.first_publish_at == datetime(
        2027, 1, 7, 23, 0, tzinfo=ZoneInfo("Europe/Paris")
    )
    assert restored.publication.timezone == ZoneInfo("Europe/Paris")
    assert restored.publication.interval_days == 3
    assert list(tmp_path.glob("*.tmp")) == []


def test_yaml_writer_replaces_existing_manifest(tmp_path):
    manifest_path = tmp_path / "album_manifest.yaml"
    manifest_path.write_text("old: value\n", encoding="utf-8")

    YamlWriter().write(manifest_path, build_manifest())

    assert "old: value" not in manifest_path.read_text(encoding="utf-8")
    assert YamlReader().read(manifest_path).name == "Updated Album"


def test_yaml_writer_rejects_invalid_manifest_without_changing_file(tmp_path):
    manifest_path = tmp_path / "album_manifest.yaml"
    manifest_path.write_text("old: value\n", encoding="utf-8")
    manifest = build_manifest()
    invalid_manifest = AlbumManifest(
        name=123,
        name_prefix=manifest.name_prefix,
        videos=list(manifest.videos),
        description=manifest.description,
        thumbnail=manifest.thumbnail,
        playlists=list(manifest.playlists),
        made_for_kids=manifest.made_for_kids,
        contains_synthetic_media=manifest.contains_synthetic_media,
        tags=list(manifest.tags),
        game=manifest.game,
        publication=manifest.publication,
    )

    with pytest.raises(ManifestConfigurationError) as error:
        YamlWriter().write(manifest_path, invalid_manifest)

    assert "'album' must be a string." in str(error.value)
    assert manifest_path.read_text(encoding="utf-8") == "old: value\n"
