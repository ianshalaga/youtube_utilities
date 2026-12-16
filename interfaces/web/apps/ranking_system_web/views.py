from django.shortcuts import render
from django.views import View

from applications.ranking_system.battle_inspection import (
    DISPLAY_COLUMNS,
    FILTERS,
    battle_catalog,
    list_battles,
)
from services.ranking.storage.session import SessionLocal


class BattleListView(View):
    template_name = "ranking_system_web/battles.html"

    def get(self, request, *args, **kwargs):
        filters = {key: request.GET.get(key, "") for key in FILTERS}
        filters["date_from"] = request.GET.get("date_from", "")
        filters["date_to"] = request.GET.get("date_to", "")
        selected = request.GET.getlist("columns") or list(DISPLAY_COLUMNS)
        selected = [key for key in selected if key in DISPLAY_COLUMNS]
        sort = request.GET.get("sort", "date")
        if sort not in DISPLAY_COLUMNS:
            sort = "date"
        direction = "asc" if request.GET.get("direction") == "asc" else "desc"
        try:
            page = max(1, int(request.GET.get("page", "1")))
        except ValueError:
            page = 1
        session = SessionLocal()
        try:
            options = battle_catalog(session)
            rows, total, page, page_size = list_battles(
                session, filters, sort=sort, direction=direction, page=page
            )
            error = ""
        except Exception as exc:
            options, rows, total = {}, [], 0
            error = f"No se pudieron consultar las batallas: {exc}"
        finally:
            session.close()
        return render(request, self.template_name, {
            "filters": FILTERS,
            "filter_values": filters,
            "date_from": filters["date_from"],
            "date_to": filters["date_to"],
            "options": options,
            "columns": DISPLAY_COLUMNS,
            "selected_columns": selected,
            "rows": rows,
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_previous": page > 1,
            "has_next": page * page_size < total,
            "sort": sort,
            "direction": direction,
            "error": error,
        })
