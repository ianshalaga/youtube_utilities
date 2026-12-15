from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase

from applications.manifest_builder.processor import ManifestBuilderProcessor
from services.youtube.album_manifest.yaml_reader import YamlReader
from services.youtube.album_manifest.yaml_writer import YamlWriter

from apps.manifest_builder_web.forms import ManifestBuilderForm
from apps.manifest_builder_web.views import IndexView


class ManifestBuilderFormTests(TestCase):
    def valid_data(self, **overrides):
        values = {
            "album": "Example Album",
            "name_prefix": "Example Prefix",
            "videos": "01 First Track\n\n02 Second Track\nCompilation",
            "description": "Description",
            "thumbnail": "C:/images/cover.png",
            "first_publish_day": "7",
            "first_publish_month": "1",
            "first_publish_year": "2027",
            "first_publish_hour": "23",
            "timezone": "Europe/Paris",
            "interval_days": "2",
            "playlists": ["PL_ONE", "PL_TWO"],
        }
        values.update(overrides)
        return values

    def test_form_maps_text_fields_to_manifest_values(self):
        form = ManifestBuilderForm(data=self.valid_data())

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(
            form.cleaned_data["videos"],
            ("01 First Track", "02 Second Track", "Compilation"),
        )
        self.assertEqual(form.cleaned_data["playlists"], ("PL_ONE", "PL_TWO"))
        self.assertEqual(form.cleaned_data["thumbnail"], Path("C:/images/cover.png"))
        self.assertEqual(
            form.cleaned_data["first_publish_at"],
            datetime(2027, 1, 7, 23, 0),
        )

    def test_form_rejects_invalid_calendar_date_and_non_image_thumbnail(self):
        form = ManifestBuilderForm(
            data=self.valid_data(
                first_publish_day="31",
                first_publish_month="2",
                thumbnail="C:/images/cover.txt",
            )
        )

        self.assertFalse(form.is_valid())
        self.assertIn("La fecha indicada no existe en el calendario.", form.errors["first_publish_day"])
        self.assertIn("La miniatura debe tener un formato de imagen compatible.", form.errors["thumbnail"])


class ManifestBuilderWebViewTests(TestCase):
    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.manifest_path = Path(self.temp_dir.name) / "album_manifest.yaml"
        self.manifest_path.write_text(
            "\n".join(
                [
                    "album: Existing Album",
                    "name_prefix: Existing Prefix",
                    "videos:",
                    "  - 01 Existing Track",
                    "description: Existing description",
                    "thumbnail: null",
                    "playlists: []",
                    "made_for_kids: true",
                    "contains_synthetic_media: false",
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
        self.processor = ManifestBuilderProcessor(
            manifest_reader=YamlReader(),
            manifest_writer=YamlWriter(),
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_get_loads_manifest_values_and_registers_home_card(self):
        with (
            patch.object(IndexView, "_manifest_path", return_value=self.manifest_path),
            patch.object(IndexView, "_create_processor", return_value=self.processor),
        ):
            response = self.client.get("/manifest-builder/")
            home = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Existing Album")
        self.assertContains(response, "Existing Prefix")
        self.assertContains(response, 'id="playlist-add"')
        self.assertEqual(home.status_code, 200)
        self.assertContains(home, "Manifest Builder")

    def test_post_saves_editable_fields_and_redirects(self):
        with (
            patch.object(IndexView, "_manifest_path", return_value=self.manifest_path),
            patch.object(IndexView, "_create_processor", return_value=self.processor),
        ):
            response = self.client.post(
                "/manifest-builder/",
                {
                    "album": "New Album",
                    "name_prefix": "New Prefix",
                    "videos": "01 New Track\nNew Compilation",
                    "description": "New description",
                    "thumbnail": "C:/images/new-cover.webp",
                    "playlists": ["PL_NEW"],
                    "first_publish_day": "8",
                    "first_publish_month": "2",
                    "first_publish_year": "2027",
                    "first_publish_hour": "14",
                    "timezone": "America/Argentina/Buenos_Aires",
                    "interval_days": "3",
                },
            )

        self.assertRedirects(response, "/manifest-builder/")
        manifest = YamlReader().read(self.manifest_path)
        self.assertEqual(manifest.name, "New Album")
        self.assertEqual(manifest.videos, ("01 New Track", "New Compilation"))
        self.assertEqual(manifest.playlists, ("PL_NEW",))
        self.assertIs(manifest.made_for_kids, True)
        self.assertEqual(manifest.tags, ("protected-tag",))
        self.assertEqual(manifest.game, "protected-game")

    def test_post_returns_to_youtube_video_manager_when_requested(self):
        with (
            patch.object(IndexView, "_manifest_path", return_value=self.manifest_path),
            patch.object(IndexView, "_create_processor", return_value=self.processor),
        ):
            response = self.client.post(
                "/manifest-builder/",
                {
                    "return_to": "youtube_video_manager:index",
                    "album": "Updated Album",
                    "name_prefix": "Updated Prefix",
                    "videos": "01 Updated Track",
                    "description": "Updated description",
                    "thumbnail": "",
                    "playlists": [],
                    "first_publish_day": "9",
                    "first_publish_month": "2",
                    "first_publish_year": "2027",
                    "first_publish_hour": "16",
                    "timezone": "Europe/Paris",
                    "interval_days": "2",
                },
            )

        self.assertRedirects(response, "/youtube-video-manager/")

    def test_post_rejects_unrecognized_return_destination(self):
        with (
            patch.object(IndexView, "_manifest_path", return_value=self.manifest_path),
            patch.object(IndexView, "_create_processor", return_value=self.processor),
        ):
            response = self.client.post(
                "/manifest-builder/",
                {
                    "return_to": "https://example.com/",
                    "album": "Updated Album",
                    "name_prefix": "Updated Prefix",
                    "videos": "01 Updated Track",
                    "description": "Updated description",
                    "thumbnail": "",
                    "playlists": [],
                    "first_publish_day": "9",
                    "first_publish_month": "2",
                    "first_publish_year": "2027",
                    "first_publish_hour": "16",
                    "timezone": "Europe/Paris",
                    "interval_days": "2",
                },
            )

        self.assertRedirects(response, "/manifest-builder/")
