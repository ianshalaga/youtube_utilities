from pathlib import Path
from threading import Thread

from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views import View

from applications.video_music.input import VideoMusicInput
from applications.video_music_joiner.input import VideoMusicJoinerInput
from core.config_manager import ConfigManager
from .forms import VideoMusicJoinerForm
from .progress.job_progress import ActiveVideoMusicJoinerJobError
from .progress.job_runner import run_video_music_joiner_job
from .progress.runtime import job_registry


class IndexView(View):
    template_name = "video_music_joiner_web/index.html"

    @staticmethod
    def _initial(config: ConfigManager) -> dict:
        return {
            "max_items_per_dir": config.video_music_joiner_max_items_per_dir,
            "audios_dir": config.video_music_joiner_default_audios_dir,
            "video_path": config.video_music_joiner_default_video_path,
            "output_dir": config.video_music_joiner_default_output_dir,
            "joiner_max_items_per_dir": config.video_music_joiner_joiner_max_items_per_dir,
            "joiner_output_dir": config.video_music_joiner_joiner_output_dir,
            "video_name": config.video_music_joiner_video_name,
        }

    def get(self, request, *args, **kwargs):
        form = VideoMusicJoinerForm(initial=self._initial(ConfigManager()))
        return render(request, self.template_name, {"form": form})

    def post(self, request, *args, **kwargs):
        form = VideoMusicJoinerForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})

        config = ConfigManager()
        data = form.cleaned_data
        audios_dir = Path(data["audios_dir"])
        output_dir_value = Path(data["output_dir"])
        videos_dir = (
            output_dir_value
            if output_dir_value.is_absolute()
            else audios_dir / output_dir_value
        )
        joiner_output_value = Path(data["joiner_output_dir"])
        joiner_output_dir = (
            joiner_output_value
            if joiner_output_value.is_absolute()
            else videos_dir / joiner_output_value
        )

        music_input = VideoMusicInput(
            max_items_per_dir=data["max_items_per_dir"],
            audios_dir=audios_dir,
            video_path=Path(data["video_path"]),
            output_dir=videos_dir,
        )
        input_data = VideoMusicJoinerInput(
            video_music=music_input,
            joiner_output_dir=joiner_output_dir,
            video_name=data["video_name"],
            joiner_max_items_per_dir=data["joiner_max_items_per_dir"],
            target_duration=config.video_music_joiner_target_duration,
            end_screens_dir=(
                Path(config.video_music_joiner_end_screens_dir)
                if config.video_music_joiner_end_screens_dir
                else None
            ),
            random_end_screen=config.video_music_joiner_random_end_screen,
            timestamps_prefix=config.video_music_joiner_timestamps_prefix,
            timestamps_secuence=config.video_music_joiner_timestamps_secuence,
            extra_description=config.video_music_joiner_extra_description,
        )

        try:
            job_id = job_registry.create_job(
                video_path=music_input.video_path,
                audios_dir=music_input.audios_dir,
                videos_dir=videos_dir,
                joiner_output_dir=joiner_output_dir,
                max_items_per_dir=music_input.max_items_per_dir,
            )
        except ActiveVideoMusicJoinerJobError as error:
            form.add_error(None, f"Ya hay un trabajo activo. Espera a que termine ({error.job_id}).")
            return render(request, self.template_name, {"form": form})

        try:
            config.update_video_music_joiner_defaults(
                max_items_per_dir=data["max_items_per_dir"],
                default_audios_dir=audios_dir,
                default_video_path=music_input.video_path,
                default_output_dir=data["output_dir"],
                video_joiner_max_items_per_dir=data["joiner_max_items_per_dir"],
                video_joiner_default_output_dir=data["joiner_output_dir"],
                video_joiner_default_video_name=data["video_name"],
            )
            Thread(
                target=run_video_music_joiner_job,
                args=(job_id, input_data),
                daemon=True,
            ).start()
        except Exception as error:
            job_registry.fail_job(job_id, error)

        return redirect("video_music_joiner:job_progress", job_id=job_id)


class JobProgressView(View):
    template_name = "video_music_joiner_web/job_progress.html"

    def get(self, request, job_id, *args, **kwargs):
        job = job_registry.get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        job["music"]["tracks"].sort(
            key=lambda track: track["status"] == "completed",
        )
        return render(request, self.template_name, {"job": job, "hide_home_navigation": True})


class JobResultView(View):
    template_name = "video_music_joiner_web/job_result.html"

    def get(self, request, job_id, *args, **kwargs):
        job = job_registry.get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        if job["status"] in {"queued", "running"}:
            return redirect("video_music_joiner:job_progress", job_id=job_id)
        return render(request, self.template_name, {"job": job})


class JobStatusView(View):
    def get(self, request, job_id, *args, **kwargs):
        job = job_registry.get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        return JsonResponse({"job": job})
