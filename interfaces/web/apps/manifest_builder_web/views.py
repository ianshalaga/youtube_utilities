from pathlib import Path

from django.contrib import messages
from django.shortcuts import redirect, render
from django.views import View

from applications.manifest_builder.input import (
    ManifestBuilderLoadInput,
    ManifestBuilderSaveInput,
)
from applications.manifest_builder.processor import ManifestBuilderProcessor
from core.config_manager import ConfigManager
from services.youtube.album_manifest.exceptions import ManifestError
from services.youtube.album_manifest.yaml_reader import YamlReader
from services.youtube.album_manifest.yaml_writer import YamlWriter

from .forms import ManifestBuilderForm


class IndexView(View):
    template_name = "manifest_builder_web/index.html"
    _YOUTUBE_VIDEO_MANAGER_RETURN = "youtube_video_manager:index"

    @staticmethod
    def _create_processor() -> ManifestBuilderProcessor:
        return ManifestBuilderProcessor(
            manifest_reader=YamlReader(),
            manifest_writer=YamlWriter(),
        )

    @staticmethod
    def _manifest_path() -> Path:
        return Path(ConfigManager().youtube_video_manager_album_manifest_path)

    @staticmethod
    def _initial(manifest) -> dict:
        publication = manifest.publication
        first_publish_at = publication.first_publish_at

        return {
            "album": manifest.name,
            "name_prefix": manifest.name_prefix,
            "videos": "\n".join(manifest.videos),
            "description": manifest.description,
            "thumbnail": str(manifest.thumbnail or ""),
            "first_publish_day": first_publish_at.day,
            "first_publish_month": str(first_publish_at.month),
            "first_publish_year": first_publish_at.year,
            "first_publish_hour": first_publish_at.hour,
            "timezone": publication.timezone.key,
            "interval_days": publication.interval_days,
        }

    @staticmethod
    def _playlist_values(request, form: ManifestBuilderForm) -> tuple[str, ...]:
        if form.is_bound:
            raw_values = request.POST.getlist("playlists")
            return tuple(value.strip() for value in raw_values if value.strip())
        return ()

    def _render_form(
        self,
        request,
        form,
        *,
        playlists=(),
        page_error="",
        return_to="",
    ):
        thumbnail_path = form["thumbnail"].value() if form.is_bound else ""
        return render(
            request,
            self.template_name,
            {
                "form": form,
                "playlists": playlists,
                "thumbnail_path": thumbnail_path or "",
                "page_error": page_error,
                "return_to": return_to,
            },
        )

    @classmethod
    def _validated_return_to(cls, value: str) -> str:
        if value == cls._YOUTUBE_VIDEO_MANAGER_RETURN:
            return value
        return ""

    def get(self, request, *args, **kwargs):
        return_to = self._validated_return_to(
            request.GET.get("return_to", "")
        )
        try:
            processor = self._create_processor()
            result = processor.load(
                ManifestBuilderLoadInput(manifest_path=self._manifest_path())
            )
            manifest = result.manifest
        except (ManifestError, OSError, ValueError) as error:
            return self._render_form(
                request,
                ManifestBuilderForm(),
                page_error=str(error),
                return_to=return_to,
            )

        form = ManifestBuilderForm(initial=self._initial(manifest))
        return self._render_form(
            request,
            form,
            playlists=manifest.playlists,
            return_to=return_to,
        )

    def post(self, request, *args, **kwargs):
        return_to = self._validated_return_to(
            request.POST.get("return_to", "")
        )
        form = ManifestBuilderForm(request.POST)
        playlists = self._playlist_values(request, form)

        if not form.is_valid():
            return self._render_form(
                request,
                form,
                playlists=playlists,
                return_to=return_to,
            )

        values = form.cleaned_data
        input_data = ManifestBuilderSaveInput(
            manifest_path=self._manifest_path(),
            album=values["album"],
            name_prefix=values["name_prefix"],
            videos=values["videos"],
            description=values["description"],
            thumbnail=values["thumbnail"],
            playlists=values["playlists"],
            first_publish_at=values["first_publish_at"],
            timezone=values["timezone"],
            interval_days=values["interval_days"],
        )

        try:
            self._create_processor().save(input_data)
        except (ManifestError, OSError, TypeError, ValueError) as error:
            form.add_error(None, str(error))
            return self._render_form(
                request,
                form,
                playlists=playlists,
                return_to=return_to,
            )

        messages.success(request, "El manifiesto del álbum se guardó correctamente.")
        if return_to:
            return redirect("youtube_video_manager:index")
        return redirect("manifest_builder:index")
