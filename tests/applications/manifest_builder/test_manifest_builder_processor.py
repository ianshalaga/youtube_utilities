from datetime import datetime
from pathlib import Path

from applications.manifest_builder.input import (
    ManifestBuilderLoadInput,
    ManifestBuilderSaveInput,
)
from applications.manifest_builder.processor import ManifestBuilderProcessor
from services.youtube.album_manifest.yaml_reader import YamlReader
from services.youtube.album_manifest.yaml_writer import YamlWriter


def write_manifest(path: Path) -> None:
    path.write_text(
        "\n".join(
            [
                "album: Existing Album",
                "name_prefix: Existing Prefix",
                "videos:",
                "  - 01 Existing Track",
                "description: Existing description",
                "thumbnail: null",
                "playlists:",
                "  - PL_EXISTING",
                "made_for_kids: true",
                "contains_synthetic_media: true",
                "tags:",
                "  - protected-tag",
                "game: protected-game",
                "publication:",
                "  first_publish_at: '2027-01-07T23:00:00'",
                "  timezone: Europe/Paris",
                "  interval_days: 1",
                "",
            ]
        ),
        encoding="utf-8",
    )


def create_processor() -> ManifestBuilderProcessor:
    return ManifestBuilderProcessor(
        manifest_reader=YamlReader(),
        manifest_writer=YamlWriter(),
    )


def test_save_updates_editable_fields_and_preserves_protected_values(tmp_path):
    manifest_path = tmp_path / "album_manifest.yaml"
    write_manifest(manifest_path)
    processor = create_processor()
    input_data = ManifestBuilderSaveInput(
        manifest_path=manifest_path,
        album="New Album",
        name_prefix="New Prefix",
        videos=("01 New Track", "New Compilation"),
        description="New description",
        thumbnail=Path("C:/images/new-cover.png"),
        playlists=("PL_NEW",),
        first_publish_at=datetime(2027, 2, 8, 14),
        timezone="America/Argentina/Buenos_Aires",
        interval_days=2,
    )

    saved = processor.save(input_data)
    restored = YamlReader().read(manifest_path)

    assert saved.manifest.name == "New Album"
    assert restored.name_prefix == "New Prefix"
    assert restored.videos == ("01 New Track", "New Compilation")
    assert restored.description == "New description"
    assert restored.thumbnail == Path("C:/images/new-cover.png")
    assert restored.playlists == ("PL_NEW",)
    assert restored.publication.first_publish_at.isoformat() == (
        "2027-02-08T14:00:00-03:00"
    )
    assert restored.publication.timezone.key == "America/Argentina/Buenos_Aires"
    assert restored.publication.interval_days == 2
    assert restored.made_for_kids is True
    assert restored.contains_synthetic_media is True
    assert restored.tags == ("protected-tag",)
    assert restored.game == "protected-game"


def test_load_returns_current_validated_manifest(tmp_path):
    manifest_path = tmp_path / "album_manifest.yaml"
    manifest_path.write_text(
        "\n".join(
            [
                "album: Album",
                "name_prefix: Prefix",
                "videos: []",
                "description: Description",
                "thumbnail: null",
                "playlists: []",
                "made_for_kids: false",
                "contains_synthetic_media: false",
                "tags: null",
                "game: ''",
                "publication:",
                "  first_publish_at: '2027-01-07T23:00:00'",
                "  timezone: Europe/Paris",
                "  interval_days: 1",
                "",
            ]
        ),
        encoding="utf-8",
    )

    result = create_processor().load(
        ManifestBuilderLoadInput(manifest_path=manifest_path)
    )

    assert result.manifest.name == "Album"
    assert result.manifest.videos == ()
