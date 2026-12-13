
import tempfile
from pathlib import Path
from unittest.mock import patch

from django.test import TestCase

from .services import FileBrowserService


class FileBrowserViewTests(TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_dir.name)
        (self.directory / "songs").mkdir()
        (self.directory / "track.mp3").write_text("test")
        (self.directory / "cover.png").write_bytes(b"not-a-real-png")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_list_drives(self):
        response = self.client.get(
            "/file-browser/",
            {"action": "drives"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("entries", response.json())

    def test_drive_names_include_volume_label_and_letter(self):
        with (
            patch(
                "interfaces.web.features.file_browser.services.os.name",
                "nt",
            ),
            patch(
                "interfaces.web.features.file_browser.services.Path.exists",
                autospec=True,
                side_effect=lambda drive: drive.drive in {"C:", "D:"},
            ),
            patch.object(
                FileBrowserService,
                "_get_volume_label",
                side_effect=lambda drive: {
                    "C:": "Windows",
                    "D:": "Media",
                }.get(drive.drive, ""),
            ),
        ):
            entries = FileBrowserService().list_drives()

        self.assertEqual(
            [entry["name"] for entry in entries],
            ["Windows (C:)", "Media (D:)"],
        )

    def test_browser_page_uses_route_badges_and_icon_toolbar(self):
        response = self.client.get("/file-browser/")
        content = response.content

        self.assertEqual(response.status_code, 200)
        self.assertIn(b'id="file-browser-path"', content)
        self.assertIn(b'id="file-browser-selected-path"', content)
        self.assertIn(">Selecci\u00f3n</span>".encode(), content)
        self.assertNotIn(b"Ruta seleccionada", content)
        self.assertLess(
            content.index(b'id="file-browser-path"'),
            content.index(b'id="file-browser-selected-path"'),
        )
        self.assertIn(b'data-tooltip="Unidades"', content)
        self.assertIn(b'data-tooltip="Actualizar"', content)
        self.assertIn(b'data-tooltip="Confirmar selecci', content)
        self.assertNotIn(b'id="file-browser-parent"', content)
        self.assertLess(
            content.index(b'id="file-browser-drives"'),
            content.index(b'id="file-browser-refresh"'),
        )
        self.assertLess(
            content.index(b'id="file-browser-refresh"'),
            content.index(b'id="file-browser-confirm"'),
        )

    def test_list_directory(self):
        response = self.client.get(
            "/file-browser/",
            {
                "action": "list",
                "path": str(self.directory),
            },
        )

        self.assertEqual(response.status_code, 200)

        entries = response.json()["entries"]
        names = {entry["name"] for entry in entries}

        self.assertEqual(names, {"songs", "track.mp3", "cover.png"})

    def test_list_image_filter_keeps_directories_and_only_image_files(self):
        response = self.client.get(
            "/file-browser/",
            {
                "action": "list",
                "path": str(self.directory),
                "filter": "images",
            },
        )

        self.assertEqual(response.status_code, 200)
        entries = response.json()["entries"]
        self.assertEqual(
            {(entry["name"], entry["type"]) for entry in entries},
            {("songs", "directory"), ("cover.png", "file")},
        )

    def test_list_directories_only(self):
        response = self.client.get(
            "/file-browser/",
            {
                "action": "list",
                "path": str(self.directory),
                "show_files": "false",
            },
        )

        self.assertEqual(response.status_code, 200)

        entries = response.json()["entries"]

        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["name"], "songs")

    def test_invalid_directory(self):
        response = self.client.get(
            "/file-browser/",
            {
                "action": "list",
                "path": str(self.directory / "does-not-exist"),
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_select_directory(self):
        response = self.client.post(
            "/file-browser/select/",
            {
                "path": str(self.directory),
                "type": "directory",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["selection"]["path"],
            str(self.directory.resolve()),
        )

    def test_select_file(self):
        file_path = self.directory / "track.mp3"

        response = self.client.post(
            "/file-browser/select/",
            {
                "path": str(file_path),
                "type": "file",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["selection"]["path"],
            str(file_path.resolve()),
        )

    def test_select_image_rejects_non_image_files(self):
        response = self.client.post(
            "/file-browser/select/",
            {
                "path": str(self.directory / "track.mp3"),
                "type": "image",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_select_image_and_preview(self):
        image_path = self.directory / "cover.png"
        selection = self.client.post(
            "/file-browser/select/",
            {"path": str(image_path), "type": "image"},
        )
        preview = self.client.get(
            "/file-browser/",
            {"action": "preview", "path": str(image_path)},
        )

        self.assertEqual(selection.status_code, 200)
        self.assertEqual(selection.json()["selection"]["type"], "image")
        self.assertEqual(preview.status_code, 200)
        self.assertEqual(preview["Content-Type"], "image/png")
        self.assertEqual(b"".join(preview.streaming_content), b"not-a-real-png")
        preview.close()

    def test_reject_wrong_selection_type(self):
        response = self.client.post(
            "/file-browser/select/",
            {
                "path": str(self.directory),
                "type": "file",
            },
        )

        self.assertEqual(response.status_code, 400)
