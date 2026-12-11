import json
from pathlib import Path

from services.ranking.config.filters import (
    RankingFilters, ScopeFilters, DuelFilters,
    ParticipantFilters, BattleFilters, PlayerFilters
)


class ConfigManager:
    PROJECT_ROOT = Path(__file__).resolve().parent.parent
    CONFIG_FILE = PROJECT_ROOT / "config.json"

    def __init__(self):
        if not self.CONFIG_FILE.exists():
            raise FileNotFoundError(
                f"No se encontró el archivo de configuración: "
                f"{self.CONFIG_FILE}"
            )

        with self.CONFIG_FILE.open("r", encoding="utf-8") as f:
            self._config = json.load(f)

    def save(self):
        self.CONFIG_FILE.write_text(
            json.dumps(self._config, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )

    # ───────────────────────────────
    # PATHS @@@@
    # ───────────────────────────────
    @property
    def paths_mkvmerge(self) -> str:
        return self._config["paths"]["mkvmerge"]

    @property
    def paths_ffmpeg(self) -> str:
        return self._config["paths"]["ffmpeg"]

    @property
    def paths_probe(self) -> str:
        return self._config["paths"]["probe"]

    # ───────────────────────────────
    # AUDIO @@@@
    # ───────────────────────────────
    @property
    def audio_target_codec(self) -> str:
        return self._config["audio"]["target_codec"]

    @property
    def audio_target_container(self) -> str:
        return self._config["audio"]["target_container"]

    @property
    def audio_target_bitrate(self) -> str:
        return self._config["audio"]["target_bitrate"]

    @property
    def audio_target_samplerate(self) -> int:
        return self._config["audio"]["target_samplerate"]

    @property
    def audio_lufs_target(self) -> int:
        return self._config["audio"]["lufs_target"]

    @property
    def audio_true_peak(self) -> int:
        return self._config["audio"]["true_peak"]

    @property
    def audio_lra(self) -> int:
        return self._config["audio"]["lra"]

    @property
    def audio_supported_extensions(self) -> list:
        return self._config["audio"]["supported_extensions"]

    # ───────────────────────────────
    # VIDEO @@@@
    # ───────────────────────────────
    @property
    def video_supported_extensions(self) -> list:
        return self._config["video"]["supported_extensions"]

    # ───────────────────────────────
    # APPS @@@@
    # ───────────────────────────────

    # ───────────────────────────────
    # YOUTUBE VIDEO MANAGER @@@@
    # ───────────────────────────────
    @property
    def youtube_video_manager_album_manifest_path(self) -> Path:
        return Path(
            self._config["apps"]["youtube_video_manager"]["album_manifest_path"]
        )

    @property
    def youtube_video_manager_video_id_overrides_path(self) -> Path:
        return Path(
            self._config["apps"]["youtube_video_manager"][
                "video_id_overrides_path"
            ]
        )

    @property
    def youtube_video_manager_max_attempts(self) -> int:
        return self._config["apps"]["youtube_video_manager"]["max_attempts"]

    @property
    def youtube_video_manager_client_secrets_path(self) -> Path:
        return self._config["apps"]["youtube_video_manager"]["client_secrets_path"]
    
    @property
    def youtube_video_manager_token_path(self) -> Path:
        return self._config["apps"]["youtube_video_manager"]["token_path"]

    # ───────────────────────────────
    # VIDEO MUSIC @@@@
    # ───────────────────────────────
    @property
    def video_music_max_items_per_dir(self) -> int:
        return self._config["apps"]["video_music"]["max_items_per_dir"]

    @property
    def video_music_default_video_path(self) -> str:
        return self._config["apps"]["video_music"]["default_video_path"]

    @property
    def video_music_default_audios_dir(self) -> str:
        return self._config["apps"]["video_music"]["default_audios_dir"]

    @property
    def video_music_default_output_dir(self) -> str:
        return self._config["apps"]["video_music"]["default_output_dir"]

    def update_video_music_defaults(
        self,
        *,
        max_items_per_dir: int,
        default_audios_dir: str | Path,
        default_video_path: str | Path,
        default_output_dir: str | Path,
    ) -> None:
        """Update and persist Video Music default settings."""
        settings = self._config["apps"]["video_music"]

        settings["max_items_per_dir"] = max_items_per_dir
        settings["default_audios_dir"] = Path(default_audios_dir).as_posix()
        settings["default_video_path"] = Path(default_video_path).as_posix()
        settings["default_output_dir"] = Path(default_output_dir).as_posix()

        self.save()


    # ───────────────────────────────
    # VIDEO JOINER @@@@
    # ───────────────────────────────

    @property
    def video_joiner_max_items_per_dir(self) -> int:
        return self._config["apps"]["video_joiner"]["max_items_per_dir"]

    @property
    def video_joiner_default_videos_dir(self) -> str:
        return self._config["apps"]["video_joiner"]["default_videos_dir"]

    @property
    def video_joiner_default_output_dir(self) -> str:
        return self._config["apps"]["video_joiner"]["default_output_dir"]

    @property
    def video_joiner_default_video_name(self) -> str:
        return self._config["apps"]["video_joiner"]["default_video_name"]

    @property
    def video_joiner_default_target_duration(self) -> int | None:
        return self._config["apps"]["video_joiner"]["default_target_duration"]

    @property
    def video_joiner_default_end_screens_dir(self) -> str | None:
        return self._config["apps"]["video_joiner"]["default_end_screens_dir"]

    @property
    def video_joiner_default_random_end_screen(self) -> bool:
        return self._config["apps"]["video_joiner"]["default_random_end_screen"]

    @property
    def video_joiner_default_timestamps_prefix(self) -> str:
        return self._config["apps"]["video_joiner"]["default_timestamps_prefix"]

    @property
    def video_joiner_default_extra_description(self) -> str:
        return self._config["apps"]["video_joiner"]["default_extra_description"]

    @property
    def video_joiner_default_timestamps_secuence(self) -> bool:
        return self._config["apps"]["video_joiner"]["default_timestamps_secuence"]

    def update_video_joiner_defaults(
        self,
        *,
        max_items_per_dir: int,
        default_videos_dir: str | Path,
        default_output_dir: str | Path,
        default_video_name: str,
        default_target_duration: int | None,
        default_end_screens_dir: str | Path | None,
        default_random_end_screen: bool,
        default_timestamps_prefix: str,
        default_timestamps_secuence: bool,
        default_extra_description: str,
    ) -> None:
        """Update and persist Video Joiner defaults."""
        settings = self._config["apps"]["video_joiner"]
        settings.update({
            "max_items_per_dir": max_items_per_dir,
            "default_videos_dir": Path(default_videos_dir).as_posix(),
            "default_output_dir": Path(default_output_dir).as_posix(),
            "default_video_name": default_video_name,
            "default_target_duration": default_target_duration,
            "default_end_screens_dir": (
                Path(default_end_screens_dir).as_posix()
                if default_end_screens_dir else None
            ),
            "default_random_end_screen": default_random_end_screen,
            "default_timestamps_prefix": default_timestamps_prefix,
            "default_timestamps_secuence": default_timestamps_secuence,
            "default_extra_description": default_extra_description,
        })
        self.save()

    # ───────────────────────────────
    # VIDEO MUSIC JOINER @@@@
    # ───────────────────────────────
    @property
    def video_music_joiner_max_items_per_dir(self) -> int:
        return self._config["apps"]["video_music_joiner"]["max_items_per_dir"]

    @property
    def video_music_joiner_default_audios_dir(self) -> str:
        return self._config["apps"]["video_music_joiner"]["default_audios_dir"]

    @property
    def video_music_joiner_default_video_path(self) -> str:
        return self._config["apps"]["video_music_joiner"]["default_video_path"]

    @property
    def video_music_joiner_default_output_dir(self) -> str:
        return self._config["apps"]["video_music_joiner"]["default_output_dir"]

    @property
    def video_music_joiner_joiner_max_items_per_dir(self) -> int:
        return self._config["apps"]["video_music_joiner"]["video_joiner_max_items_per_dir"]

    @property
    def video_music_joiner_joiner_output_dir(self) -> str:
        return self._config["apps"]["video_music_joiner"]["video_joiner_default_output_dir"]

    @property
    def video_music_joiner_video_name(self) -> str:
        return self._config["apps"]["video_music_joiner"]["video_joiner_default_video_name"]

    @property
    def video_music_joiner_target_duration(self) -> int:
        return self._config["apps"]["video_music_joiner"]["default_target_duration"]

    @property
    def video_music_joiner_end_screens_dir(self) -> str | None:
        return self._config["apps"]["video_music_joiner"]["default_end_screens_dir"]

    @property
    def video_music_joiner_random_end_screen(self) -> bool:
        return self._config["apps"]["video_music_joiner"]["default_random_end_screen"]

    @property
    def video_music_joiner_timestamps_prefix(self) -> str:
        return self._config["apps"]["video_music_joiner"]["default_timestamps_prefix"]

    @property
    def video_music_joiner_timestamps_secuence(self) -> bool:
        return self._config["apps"]["video_music_joiner"]["default_timestamps_secuence"]

    @property
    def video_music_joiner_extra_description(self) -> str:
        return self._config["apps"]["video_music_joiner"]["default_extra_description"]

    def update_video_music_joiner_defaults(
        self,
        *,
        max_items_per_dir: int,
        default_audios_dir: str | Path,
        default_video_path: str | Path,
        default_output_dir: str | Path,
        video_joiner_max_items_per_dir: int,
        video_joiner_default_output_dir: str | Path,
        video_joiner_default_video_name: str,
    ) -> None:
        """Update the editable settings for the combined web workflow."""
        settings = self._config["apps"]["video_music_joiner"]
        settings.update({
            "max_items_per_dir": max_items_per_dir,
            "default_audios_dir": Path(default_audios_dir).as_posix(),
            "default_video_path": Path(default_video_path).as_posix(),
            "default_output_dir": Path(default_output_dir).as_posix(),
            "video_joiner_max_items_per_dir": video_joiner_max_items_per_dir,
            "video_joiner_default_output_dir": Path(
                video_joiner_default_output_dir
            ).as_posix(),
            "video_joiner_default_video_name": video_joiner_default_video_name,
        })
        self.save()

    # ───────────────────────────────
    # VIDEO CONVERTER @@@@
    # ───────────────────────────────

    @property
    def video_formats(self) -> dict:
        return self._config["apps"]["video_converter"]["video_formats"]

    @property
    def video_converter_src(self) -> str:
        return self._config["apps"]["video_converter"]["src"]

    @property
    def video_converter_dst_dir(self) -> str:
        return self._config["apps"]["video_converter"]["dst_dir"]

    @property
    def video_converter_output_format(self) -> str:
        return self._config["apps"]["video_converter"]["output_format"]

    @property
    def video_converter_reference_video(self) -> str:
        return self._config["apps"]["video_converter"]["reference_video"]

    # ───────────────────────────────
    # RANKING SYSTEM  @@@@
    # ───────────────────────────────
    @property
    def ranking_entity(self) -> str:
        return self._config["apps"]["ranking_system"]["entity"]

    @property
    def ranking_filters(self) -> RankingFilters:
        raw = self._config["apps"]["ranking_system"]["filters"]

        return RankingFilters(
            scope=ScopeFilters(**raw["scope"]),
            duel=DuelFilters(**raw["duel"]),
            participant=ParticipantFilters(**raw["participant"]),
            battle=BattleFilters(**raw["battle"]),
            player=PlayerFilters(**raw["player"]),
        )

    @property
    def ranking_export_format(self) -> str:
        return self._config["apps"]["ranking_system"]["export"]["format"]

    @property
    def ranking_export_output(self) -> str:
        return self._config["apps"]["ranking_system"]["export"]["output"]
