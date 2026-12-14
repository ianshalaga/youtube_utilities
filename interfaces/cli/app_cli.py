"""
CLI principal del proyecto YouTube Utilities.

Este módulo expone los distintos casos de uso del sistema
mediante comandos de consola.

La lógica de negocio permanece en:

    applications/

Este módulo solamente coordina la ejecución.
"""

import argparse
from pathlib import Path

from rich.console import Console

# CORE
from core.config_manager import ConfigManager
from domain.youtube.job import JobStatus

# APPLICATIONS
from applications.video_music.processor import VideoMusicProcessor
from applications.video_music.input import VideoMusicInput
from applications.video_joiner.processor import VideoJoinerProcessor
from applications.video_joiner.console import VideoJoinerConsole
from applications.video_joiner.input import VideoJoinerInput
from applications.video_music_joiner.input import VideoMusicJoinerInput
from applications.video_music_joiner.processor import VideoMusicJoinerProcessor
from applications.youtube_video_manager.input import (
    ContinuePendingJobInput,
    CreateJobInput,
    DeleteJobInput,
    GetJobInput,
    ListJobsInput,
    RecoverRunningJobInput,
    RetryFailedJobInput,
    StartCreatedJobInput,
    UpdateFailedThumbnailInput,
)
from applications.ranking_system.create_db import create_db
from applications.ranking_system.loaders.load_legacy import (
    run as load_legacy,
)
from applications.ranking_system.queries.builder import RankingQueryBuilder

# SERVICES
from services.media.audio.converter import AudioConverter
from services.media.ffprobe_provider import FFProbeProvider
from services.media.video.converter import VideoConverter
from services.media.video.mkvmerge_runner import MKVMergeRunner
from services.ranking.storage.session import SessionLocal
from services.system.process_runner import ProcessRunner
from services.youtube.console import YouTubeConsole
from services.youtube.storage.session import SessionLocal as YouTubeSessionLocal

# COMPOSITION
from composition.video_music import VideoMusicProcessorFactory
from composition.youtube_video_manager import (
    YouTubeVideoManagerProcessorFactory,
)

# INTERFACES
from interfaces.cli.presenters.video_music_result_presenter import (
    VideoMusicResultPresenter,
)
from interfaces.cli.builders.video_music_input_builder import (
    build_video_music_input,
)
from interfaces.cli.menus.youtube_video_manager_menu import (
    MenuAction,
    YouTubeVideoManagerMenu,
)
from interfaces.cli.menus.youtube_video_manager_prompts import (
    YouTubeVideoManagerPrompts,
)


def run_video_music(config: ConfigManager) -> None:
    input_data = build_video_music_input(config)

    processor = VideoMusicProcessorFactory.create_processor(config)
    result = processor.process(input_data)

    presenter = VideoMusicResultPresenter()
    presenter.display(result)


def run_video_joiner(config: ConfigManager) -> None:
    """
    Une múltiples vídeos en una compilación única.
    """

    process_runner = ProcessRunner()

    mkvmerge_runner = MKVMergeRunner(process_runner)
    ffprobe_provider = FFProbeProvider(process_runner)

    videos_dir = Path(config.video_joiner_default_videos_dir)

    output_dir = (
        videos_dir
        / Path(config.video_joiner_default_output_dir)
    )

    end_screens_dir = (
        Path(config.video_joiner_default_end_screens_dir)
        if config.video_joiner_default_end_screens_dir
        else None
    )

    input_data = VideoJoinerInput(
        videos_dir=videos_dir,
        output_dir=output_dir,
        base_name=config.video_joiner_default_video_name,
        max_items_per_dir=config.video_joiner_max_items_per_dir,
        target_duration=config.video_joiner_default_target_duration,
        end_screens_dir=end_screens_dir,
        random_end_screen=config.video_joiner_default_random_end_screen,
        timestamps_prefix=config.video_joiner_default_timestamps_prefix,
        timestamps_secuence=config.video_joiner_default_timestamps_secuence,
        extra_description=config.video_joiner_default_extra_description,
    )

    processor = VideoJoinerProcessor(
        mkvmerge_runner=mkvmerge_runner,
        ffprobe_provider=ffprobe_provider,
        console=VideoJoinerConsole(),
    )
    processor.process(input_data)


def run_video_music_joiner(config: ConfigManager) -> None:
    """Create music videos and join them into one compilation workflow."""
    audios_dir = Path(config.video_music_joiner_default_audios_dir)
    music_input = VideoMusicInput(
        max_items_per_dir=config.video_music_joiner_max_items_per_dir,
        audios_dir=audios_dir,
        video_path=Path(config.video_music_joiner_default_video_path),
        output_dir=audios_dir / config.video_music_joiner_default_output_dir,
    )
    videos_dir = music_input.output_dir
    end_screens_dir = (
        Path(config.video_music_joiner_end_screens_dir)
        if config.video_music_joiner_end_screens_dir
        else None
    )
    input_data = VideoMusicJoinerInput(
        video_music=music_input,
        joiner_output_dir=videos_dir / config.video_music_joiner_joiner_output_dir,
        video_name=config.video_music_joiner_video_name,
        joiner_max_items_per_dir=(
            config.video_music_joiner_joiner_max_items_per_dir
        ),
        target_duration=config.video_music_joiner_target_duration,
        end_screens_dir=end_screens_dir,
        random_end_screen=config.video_music_joiner_random_end_screen,
        timestamps_prefix=config.video_music_joiner_timestamps_prefix,
        timestamps_secuence=config.video_music_joiner_timestamps_secuence,
        extra_description=config.video_music_joiner_extra_description,
    )
    video_music_processor = VideoMusicProcessorFactory.create_processor(config)
    process_runner = ProcessRunner()
    video_joiner_processor = VideoJoinerProcessor(
        mkvmerge_runner=MKVMergeRunner(process_runner),
        ffprobe_provider=FFProbeProvider(process_runner),
        console=VideoJoinerConsole(),
    )
    VideoMusicJoinerProcessor(
        video_music_processor=video_music_processor,
        video_joiner_processor=video_joiner_processor,
    ).process(input_data)


def run_video_converter(config: ConfigManager) -> None:
    """
    Convierte vídeos utilizando una referencia de codificación.
    """

    probe_provider = FFProbeProvider()

    converter = VideoConverter(
        probe_provider=probe_provider,
    )

    converter.convert(
        src=Path(config.video_converter_src),
        dst_dir=Path(config.video_converter_dst_dir),
        output_format=config.video_converter_output_format,
        reference_video=Path(
            config.video_converter_reference_video,
        ),
    )


def run_create_db() -> None:
    """
    Crea la estructura de base de datos del sistema ranking.
    """

    create_db()


def run_load_legacy() -> None:
    """
    Importa datos históricos desde el CSV legado.
    """

    csv_path = Path(
        "F:/DESCARGAS/SSLEdb - SSLT.csv",
    )

    load_legacy(csv_path=csv_path)


def run_ranking(config: ConfigManager) -> None:
    """
    Ejecuta consultas del sistema de ranking.
    """

    session = SessionLocal()

    query = RankingQueryBuilder(
        session=session,
    ).build(
        filters=config.ranking_filters,
    )

    print(query)


def run_youtube_video_manager(config: ConfigManager) -> None:
    """
    Ejecuta el caso de uso de gestión de vídeos de YouTube.
    """

    youtube_session = YouTubeSessionLocal()

    try:
        terminal = Console()
        console = YouTubeConsole(terminal)
        processor = YouTubeVideoManagerProcessorFactory.create_processor(
            config=config,
            session=youtube_session,
            console=console,
        )

        manifest_path = Path(
            config.youtube_video_manager_album_manifest_path,
        )
        menu = YouTubeVideoManagerMenu(console=terminal)
        prompts = YouTubeVideoManagerPrompts(console=terminal)

        try:
            while True:
                jobs_result = processor.list_jobs(ListJobsInput())
                selection = menu.select(jobs_result.jobs)
                if selection is None:
                    return
                if selection.action is MenuAction.EXIT:
                    return

                if selection.action is MenuAction.CREATE_JOB:
                    try:
                        processor.create_and_save_job(
                            CreateJobInput(manifest_path=manifest_path)
                        )
                    except Exception as error:
                        console.job_creation_failed(error)
                    continue

                if selection.job_id is None:
                    continue

                job_result = processor.get_job(
                    GetJobInput(job_id=selection.job_id)
                )
                job = job_result.job
                if job is None:
                    console.job_not_found(selection.job_id)
                    continue

                try:
                    if job.status is JobStatus.CREATED:
                        publication = prompts.ask_created_job_publication(job)
                        if publication is not None:
                            processor.start_created_job(
                                StartCreatedJobInput(
                                    job_id=selection.job_id,
                                    publication=publication,
                                )
                            )
                    elif job.status is JobStatus.PENDING:
                        processor.continue_pending_job(
                            ContinuePendingJobInput(job_id=selection.job_id)
                        )
                    elif job.status is JobStatus.FAILED:
                        action = prompts.ask_failed_job_action(job)
                        if action == "retry":
                            processor.retry_failed_job(
                                RetryFailedJobInput(job_id=selection.job_id)
                            )
                        elif action == "update_thumbnail":
                            thumbnail_path = prompts.ask_thumbnail_path()
                            if thumbnail_path is not None:
                                processor.update_failed_thumbnail_and_retry(
                                    UpdateFailedThumbnailInput(
                                        job_id=selection.job_id,
                                        thumbnail_path=thumbnail_path,
                                    )
                                )
                        elif action == "delete":
                            processor.delete_job(
                                DeleteJobInput(job_id=selection.job_id)
                            )
                    elif job.status is JobStatus.RUNNING:
                        console.running_job_recovery_warning(job)
                        action = prompts.ask_running_job_action()
                        if action == "resume":
                            processor.recover_running_job(
                                RecoverRunningJobInput(job_id=selection.job_id)
                            )
                        elif action == "delete":
                            processor.delete_job(
                                DeleteJobInput(job_id=selection.job_id)
                            )
                except Exception as error:
                    console.job_action_failed(error)
        except KeyboardInterrupt:
            return
    finally:
        youtube_session.close()


def run_web(
    host: str = "127.0.0.1",
    port: int = 8000,
    open_browser: bool = True,
) -> None:
    """
    Inicia el servidor web local y abre la aplicación en el navegador predeterminado.
    """
    from interfaces.web.launcher import launch_web_server

    launch_web_server(
        host=host,
        port=port,
        open_browser=open_browser,
    )


def run_export_context(
    target: str = "all",
    *,
    include_tests: bool = True,
    output_format: str = "md",
) -> None:
    """
    Exporta el contexto del proyecto o de una aplicación para modelos LLM.
    """
    from tools.export_context import ContextExporter

    exporter = ContextExporter()
    output_file = exporter.export(
        target=target,
        include_tests=include_tests,
        output_format=output_format,
    )
    print(f"Contexto exportado exitosamente en: {output_file}")


def build_parser() -> argparse.ArgumentParser:
    """
    Construye el parser principal del CLI.
    """

    parser = argparse.ArgumentParser(
        prog="youtube_utilities",
        description="Herramientas multimedia y ranking.",
    )

    parser.add_argument(
        "command",
        choices=[
            "video_music",
            "video_joiner",
            "video_music_joiner",
            "video_converter",
            "create_db",
            "load_legacy",
            "ranking",
            "midi_mapper",
            "youtube_video_manager",
            "web",
            "export_context",
        ],
    )

    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="Dirección de enlace para el servidor web (por defecto: 127.0.0.1).",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Puerto TCP para el servidor web (por defecto: 8000).",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="No abrir automáticamente el navegador web.",
    )

    parser.add_argument(
        "target",
        nargs="?",
        default="all",
        choices=[
            "all",
            "video_music",
            "video_joiner",
            "youtube_video_manager",
            "ranking_system",
            "video_converter",
            "web",
        ],
        help="Aplicación u objetivo para exportar contexto (por defecto: all).",
    )
    parser.add_argument(
        "--no-tests",
        action="store_true",
        help="Excluye los archivos de pruebas del volcado de contexto.",
    )
    parser.add_argument(
        "--format",
        choices=["md", "txt"],
        default="md",
        help="Formato de exportación del contexto (md o txt, por defecto: md).",
    )

    return parser


def main() -> None:
    """
    Punto de entrada principal del CLI.
    """
    config = ConfigManager()

    parser = build_parser()

    args = parser.parse_args()

    commands = {
        "video_music": lambda: run_video_music(config),
        "video_joiner": lambda: run_video_joiner(config),
        "video_music_joiner": lambda: run_video_music_joiner(config),
        "video_converter": lambda: run_video_converter(config),
        "create_db": run_create_db,
        "load_legacy": run_load_legacy,
        "ranking": lambda: run_ranking(config),
        "youtube_video_manager": lambda: run_youtube_video_manager(config),
        "web": lambda: run_web(
            host=getattr(args, "host", "127.0.0.1"),
            port=getattr(args, "port", 8000),
            open_browser=not getattr(args, "no_browser", False),
        ),
        "export_context": lambda: run_export_context(
            target=getattr(args, "target", "all"),
            include_tests=not getattr(args, "no_tests", False),
            output_format=getattr(args, "format", "md"),
        ),
    }

    commands[args.command]()


if __name__ == "__main__":
    main()
