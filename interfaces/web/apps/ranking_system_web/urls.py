from django.urls import path

from .views import BattleListView

app_name = "ranking_system"

urlpatterns = [path("", BattleListView.as_view(), name="index")]
