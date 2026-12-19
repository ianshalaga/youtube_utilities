from django.apps import AppConfig


class RankingSystemWebConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.ranking_system_web"
    label = "ranking_system_web"

    def ready(self):
        from services.ranking.storage.models.ranking_draft import RankingDraft
        from services.ranking.storage.session import engine

        RankingDraft.__table__.create(engine, checkfirst=True)

