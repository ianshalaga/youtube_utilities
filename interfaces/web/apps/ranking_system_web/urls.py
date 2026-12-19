from django.urls import path

from .views import BattleListView, DraftEditorView, DraftListView, RankingSystemHomeView

app_name = "ranking_system"

urlpatterns = [
    path("", RankingSystemHomeView.as_view(), name="index"),
    path("battles/", BattleListView.as_view(), name="battles"),
    path("loader/", DraftListView.as_view(), name="loader"),
    path("loader/drafts/<str:draft_id>/", DraftEditorView.as_view(), name="draft"),
]
