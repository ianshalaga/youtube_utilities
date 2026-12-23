import json

from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render
from django.shortcuts import redirect
from django.urls import reverse
from django.views import View

from applications.ranking_system.battle_inspection import (
    DISPLAY_COLUMNS,
    FILTERS,
    battle_catalog,
    list_battles,
)
from services.ranking.storage.session import OriginalSessionLocal, SessionLocal
from applications.ranking_system.drafts import (
    autocomplete_catalog,
    create_draft,
    delete_draft,
    get_draft,
    list_drafts,
    publish_draft,
    save_draft,
)


class RankingSystemHomeView(View):
    template_name = "ranking_system_web/index.html"

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name)


class BattleListView(View):
    template_name = "ranking_system_web/battles.html"

    def get(self, request, *args, **kwargs):
        filters = {key: request.GET.get(key, "") for key in FILTERS}
        filters["date_from"] = request.GET.get("date_from", "")
        filters["date_to"] = request.GET.get("date_to", "")
        selected = request.GET.getlist("columns") or list(DISPLAY_COLUMNS)
        selected = list(dict.fromkeys(key for key in selected if key in DISPLAY_COLUMNS))
        column_choices = [(key, DISPLAY_COLUMNS[key]) for key in selected]
        column_choices.extend(
            (key, label) for key, label in DISPLAY_COLUMNS.items() if key not in selected
        )
        clear_query = request.GET.copy()
        clear_query.clear()
        clear_query.setlist("columns", selected)
        column_move_urls = {}
        for index, key in enumerate(selected):
            column_move_urls[key] = {"left": "", "right": ""}
            for direction_key, target_index in (("left", index - 1), ("right", index + 1)):
                if 0 <= target_index < len(selected):
                    reordered = selected.copy()
                    reordered[index], reordered[target_index] = reordered[target_index], reordered[index]
                    query = request.GET.copy()
                    query.setlist("columns", reordered)
                    query["page"] = "1"
                    column_move_urls[key][direction_key] = f"?{query.urlencode()}"
        sort = request.GET.get("sort", "date")
        if sort not in DISPLAY_COLUMNS or sort == "round_results":
            sort = "date"
        direction = "asc" if request.GET.get("direction") == "asc" else "desc"
        try:
            page = max(1, int(request.GET.get("page", "1")))
        except ValueError:
            page = 1
        session = OriginalSessionLocal()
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
            "column_choices": column_choices,
            "clear_filters_url": f"?{clear_query.urlencode()}",
            "selected_columns": selected,
            "column_move_urls": column_move_urls,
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


class DraftListView(View):
    template_name = "ranking_system_web/drafts.html"

    def get(self, request, *args, **kwargs):
        session = SessionLocal()
        try:
            drafts = list_drafts(session)
            options = autocomplete_catalog(session)
        except Exception as error:
            drafts, options = [], {}
            page_error = str(error)
        else:
            page_error = ""
        finally:
            session.close()
        return render(request, self.template_name, {
            "drafts": drafts,
            "options": options,
            "page_error": page_error,
            "success": request.GET.get("loaded") == "1",
        })

    def post(self, request, *args, **kwargs):
        event = {
            "season": request.POST.get("season", "").strip(),
            "name": request.POST.get("name", "").strip(),
            "date": request.POST.get("date", "").strip(),
            "event_type": request.POST.get("event_type", "").strip(),
            "region": request.POST.get("region", "").strip(),
            "platform": request.POST.get("platform", "").strip(),
            "game": request.POST.get("game", "").strip(),
            "version": request.POST.get("version", "").strip(),
            "franchise": request.POST.get("franchise", "").strip(),
        }
        try:
            maximum_rounds = int(request.POST.get("maximum_rounds", "0"))
            if maximum_rounds < 1:
                raise ValueError("El máximo de rounds debe ser al menos 1.")
            for key, value in event.items():
                if key != "franchise" and not value:
                    raise ValueError(f"El campo {key} es obligatorio.")
            payload = {
                "event": event,
                "maximum_rounds": maximum_rounds,
                "duels": [],
                "team_duels": [],
            }
            session = SessionLocal()
            try:
                draft = create_draft(session, payload)
                draft_id = draft.id
            finally:
                session.close()
            return redirect("ranking_system:draft", draft_id=draft_id)
        except (ValueError, TypeError) as error:
            session = SessionLocal()
            try:
                drafts = list_drafts(session)
                options = autocomplete_catalog(session)
            finally:
                session.close()
            return render(request, self.template_name, {
                "drafts": drafts,
                "options": options,
                "page_error": str(error),
                "event_values": event,
            }, status=400)


class DraftEditorView(View):
    template_name = "ranking_system_web/draft_editor.html"

    def get(self, request, draft_id, *args, **kwargs):
        session = SessionLocal()
        try:
            draft = get_draft(session, draft_id)
            if draft is None:
                raise Http404("No existe ese borrador.")
            payload = draft.payload
            options = autocomplete_catalog(session)
        finally:
            session.close()
        return render(request, self.template_name, {
            "draft_id": draft_id,
            "payload": payload,
            "options": options,
            "page_error": "",
        })

    def post(self, request, draft_id, *args, **kwargs):
        action = request.POST.get("action", "save")
        session = SessionLocal()
        try:
            draft = get_draft(session, draft_id)
            if draft is None:
                raise Http404("No existe ese borrador.")
            if action == "delete":
                delete_draft(session, draft)
                return redirect("ranking_system:loader")
            payload = None
            try:
                payload = json.loads(request.POST.get("payload", "{}"))
                if action == "publish":
                    save_draft(session, draft, payload)
                    row_count = publish_draft(draft_id)
                    return HttpResponseRedirect(
                        f"{reverse('ranking_system:loader')}?loaded=1&rows={row_count}"
                    )
                save_draft(session, draft, payload)
                return redirect("ranking_system:draft", draft_id=draft_id)
            except (ValueError, TypeError, json.JSONDecodeError) as error:
                if not isinstance(payload, dict):
                    payload = draft.payload
                options = autocomplete_catalog(session)
                return render(request, self.template_name, {
                    "draft_id": draft_id,
                    "payload": payload,
                    "options": options,
                    "page_error": str(error),
                }, status=400)
        finally:
            session.close()
