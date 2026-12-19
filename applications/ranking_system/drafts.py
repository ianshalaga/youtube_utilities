"""Gestión de borradores humanos y conversión al contrato CSV v2."""

import csv
import tempfile
from collections import Counter
from pathlib import Path
from uuid import uuid4

from services.ranking.storage.models import (
    CharacterIdentity,
    Country,
    DuelType,
    Event,
    EventType,
    Franchise,
    Game,
    GameVersionPlatform,
    Platform,
    Player,
    RankingDraft,
    Region,
    Season,
    Stage,
    Team,
)
from services.ranking.storage.session import engine


V2_FIELDS = (
    "season", "event", "date", "event_type", "region", "game", "franchise",
    "version", "platform", "duel_order", "duel_type", "duel_video",
    "team_duel_order", "team_duel_type", "team_duel_winner", "battle_order",
    "stage", "round_order", "p1_name", "p1_country", "p1_country_iso", "p1_team",
    "p1_character", "p1_result", "p2_name", "p2_country", "p2_country_iso", "p2_team",
    "p2_character", "p2_result", "round_winner", "battle_winner",
    "duel_winner", "notes", "source",
)


def ensure_draft_table():
    RankingDraft.__table__.create(engine, checkfirst=True)


def create_draft(session, payload):
    draft = RankingDraft(
        id=uuid4().hex,
        title=payload["event"]["name"].strip(),
        payload=payload,
    )
    session.add(draft)
    session.commit()
    return draft


def list_drafts(session):
    return session.query(RankingDraft).order_by(RankingDraft.updated_at.desc()).all()


def get_draft(session, draft_id):
    return session.get(RankingDraft, draft_id)


def save_draft(session, draft, payload):
    draft.payload = payload
    draft.title = payload["event"]["name"].strip() or "Evento sin nombre"
    session.commit()


def delete_draft(session, draft):
    session.delete(draft)
    session.commit()


def autocomplete_catalog(session):
    """Listas para datalist: aceptan valores conocidos y también texto nuevo."""
    game_relationships = _game_relationships(session)
    country_relationships = _country_relationships(session)
    return {
        "seasons": _distinct(session, Season.name),
        "event_types": _distinct(session, EventType.name),
        "regions": _distinct(session, Region.name),
        "platforms": _distinct(session, Platform.name),
        "games": _distinct(session, Game.name),
        "franchises": _distinct(session, Franchise.name),
        "versions": _distinct(session, GameVersionPlatform.version),
        "duel_types": _distinct(session, DuelType.name),
        "players": _distinct(session, Player.display_name),
        "countries": _distinct(session, Country.name),
        "country_codes": _distinct(session, Country.iso_code),
        "teams": _distinct(session, Team.name),
        "characters": _distinct(session, CharacterIdentity.name),
        "stages": _distinct(session, Stage.name),
        "game_relationships": game_relationships,
        "country_relationships": country_relationships,
    }


def _distinct(session, column):
    return [value for (value,) in session.query(column).distinct().order_by(column)]


def _game_relationships(session):
    rows = (
        session.query(Franchise.name, Game.name, GameVersionPlatform.version)
        .join(Game, Game.franchise_id == Franchise.id)
        .outerjoin(GameVersionPlatform, GameVersionPlatform.game_id == Game.id)
        .order_by(Franchise.name, Game.name, GameVersionPlatform.version)
        .all()
    )
    franchises = {}
    games = {}
    for franchise_name, game_name, version in rows:
        franchise_entry = franchises.setdefault(franchise_name, {"games": []})
        if game_name not in franchise_entry["games"]:
            franchise_entry["games"].append(game_name)
        game_entry = games.setdefault(
            game_name.casefold(), {"name": game_name, "franchises": [], "versions": []}
        )
        if franchise_name not in game_entry["franchises"]:
            game_entry["franchises"].append(franchise_name)
        if version and version not in game_entry["versions"]:
            game_entry["versions"].append(version)
    return {"franchises": franchises, "games": games}


def _country_relationships(session):
    rows = session.query(Country.name, Country.iso_code).order_by(Country.name).all()
    return {
        "by_name": {name.casefold(): {"name": name, "iso_code": iso_code} for name, iso_code in rows},
        "by_iso": {iso_code.casefold(): {"name": name, "iso_code": iso_code} for name, iso_code in rows},
    }


def build_v2_rows(payload):
    event = payload.get("event", {})
    _require_fields(event, (
        "season", "name", "date", "event_type", "region", "game", "version", "platform",
    ), "evento")
    maximum_rounds = int(payload.get("maximum_rounds", 0))
    if maximum_rounds < 1:
        raise ValueError("El máximo de rounds debe ser al menos 1.")

    rows = []
    next_duel_order = 1
    for duel in payload.get("duels", []):
        duel_rows, next_duel_order = _build_duel_rows(
            event, duel, maximum_rounds, next_duel_order, None
        )
        rows.extend(duel_rows)

    next_team_order = 1
    for team_duel in payload.get("team_duels", []):
        _require_fields(team_duel, ("type", "team_1", "team_2"), "duelo de equipos")
        team_duel["type"] = team_duel["type"].strip()
        team_duel["team_1"] = team_duel["team_1"].strip()
        team_duel["team_2"] = team_duel["team_2"].strip()
        if team_duel["team_1"].strip().casefold() == team_duel["team_2"].strip().casefold():
            raise ValueError("Un duelo de equipos debe tener dos equipos distintos.")
        children = team_duel.get("duels", [])
        if not children:
            raise ValueError("Cada duelo de equipos debe contener al menos un duelo de jugadores.")

        team_duel_order = int(team_duel.get("order") or next_team_order)
        next_team_order = max(next_team_order, team_duel_order + 1)
        group_rows = []
        for duel in children:
            duel_rows, next_duel_order = _build_duel_rows(
                event,
                duel,
                maximum_rounds,
                next_duel_order,
                {
                    "order": team_duel_order,
                    "type": team_duel["type"],
                    "team_1": team_duel["team_1"].strip(),
                    "team_2": team_duel["team_2"].strip(),
                },
            )
            group_rows.extend(duel_rows)

        team_wins = Counter({team_duel["team_1"].strip(): 0, team_duel["team_2"].strip(): 0})
        for duel in children:
            winner = _duel_winner(duel, maximum_rounds)
            winner_team = duel.get("players", [{}, {}])[0].get("team")
            other_team = duel.get("players", [{}, {}])[1].get("team")
            if winner == duel.get("players", [{}, {}])[0].get("name"):
                winning_team = winner_team
            else:
                winning_team = other_team
            if winning_team not in team_wins:
                raise ValueError("Los equipos de cada jugador deben coincidir con los del duelo de equipos.")
            team_wins[winning_team] += 1
        team_winner, winner_count = team_wins.most_common(1)[0]
        if sum(1 for count in team_wins.values() if count == winner_count) > 1:
            raise ValueError(f"El duelo de equipos {team_duel_order} queda empatado.")
        for row in group_rows:
            row["team_duel_winner"] = team_winner
        rows.extend(group_rows)

    if not rows:
        raise ValueError("Añade al menos un duelo con una batalla y rounds jugados.")
    duel_orders = {row["duel_order"] for row in rows}
    expected_duels = len(payload.get("duels", [])) + sum(
        len(team_duel.get("duels", [])) for team_duel in payload.get("team_duels", [])
    )
    if len(duel_orders) != expected_duels:
        raise ValueError("El número de orden de cada duelo debe ser único en el evento.")
    team_orders = {
        row["team_duel_order"] for row in rows if row["team_duel_order"]
    }
    if len(team_orders) != len(payload.get("team_duels", [])):
        raise ValueError("El número de orden de cada duelo de equipos debe ser único.")
    return rows


def _build_duel_rows(event, duel, maximum_rounds, assigned_order, team_context):
    _require_fields(duel, ("type",), "duelo")
    players = duel.get("players", [])
    if len(players) != 2:
        raise ValueError("Cada duelo debe tener exactamente dos jugadores.")
    for player in players:
        _require_fields(player, ("name", "country"), "jugador")
        player["name"] = player["name"].strip()
        player["country"] = player["country"].strip()
        if player.get("team"):
            player["team"] = player["team"].strip()
    if players[0]["name"].strip().casefold() == players[1]["name"].strip().casefold():
        raise ValueError("Un jugador no puede enfrentarse a sí mismo.")

    if team_context:
        for player in players:
            if player.get("team") not in {team_context["team_1"], team_context["team_2"]}:
                raise ValueError("Cada jugador debe pertenecer a uno de los equipos del duelo.")
    elif any(player.get("team") for player in players):
        raise ValueError("Los equipos de jugadores requieren un duelo de equipos contenedor.")

    battles = duel.get("battles", [])
    if not battles:
        raise ValueError("Cada duelo debe contener al menos una batalla.")
    duel_order = int(duel.get("order") or assigned_order)
    assigned_order = max(assigned_order, duel_order + 1)
    battle_outcomes = []
    pending = []
    for index, battle in enumerate(battles, start=1):
        _require_fields(battle, ("stage", "characters"), "batalla")
        if len(battle["characters"]) != 2:
            raise ValueError("Cada batalla debe especificar dos personajes.")
        rounds = battle.get("rounds", [])
        if len(rounds) != maximum_rounds:
            raise ValueError(
                f"La batalla {index} debe tener exactamente {maximum_rounds} "
                "casillas de rounds; deja vacías las que no se jugaron."
            )
        played = []
        blank_seen = False
        for round_number, result in enumerate(rounds, start=1):
            p1_result = (result.get("p1") or "").strip().upper()
            p2_result = (result.get("p2") or "").strip().upper()
            if not p1_result and not p2_result:
                blank_seen = True
                continue
            if blank_seen:
                raise ValueError("Los rounds jugados deben ser consecutivos desde el round 1.")
            if not p1_result or not p2_result:
                raise ValueError("Selecciona un resultado para ambos jugadores en cada round jugado.")
            winner_position = _round_winner(p1_result, p2_result)
            round_winner = (
                "DRAW" if winner_position == "DRAW"
                else players[0]["name"].strip() if winner_position == "P1"
                else players[1]["name"].strip()
            )
            played.append((round_number, p1_result, p2_result, round_winner))
        if not played:
            raise ValueError(f"La batalla {index} no tiene rounds jugados.")
        p1_name, p2_name = players[0]["name"].strip(), players[1]["name"].strip()
        counts = Counter(winner for _, _, _, winner in played if winner != "DRAW")
        p1_wins, p2_wins = counts[p1_name], counts[p2_name]
        battle_winner = "DRAW" if p1_wins == p2_wins else (p1_name if p1_wins > p2_wins else p2_name)
        battle_outcomes.append(battle_winner)
        pending.append((battle, index, played, battle_winner))

    duel_wins = Counter(winner for winner in battle_outcomes if winner != "DRAW")
    p1_name, p2_name = players[0]["name"].strip(), players[1]["name"].strip()
    p1_wins, p2_wins = duel_wins[p1_name], duel_wins[p2_name]
    if p1_wins == p2_wins:
        raise ValueError(f"El duelo {duel_order} queda empatado en batallas.")
    duel_winner = p1_name if p1_wins > p2_wins else p2_name

    result_rows = []
    for battle, battle_index, played, battle_winner in pending:
        for round_number, p1_result, p2_result, round_winner in played:
            row = {field: "" for field in V2_FIELDS}
            row.update({
                "season": event["season"].strip(), "event": event["name"].strip(),
                "date": event["date"], "event_type": event["event_type"].strip(),
                "region": event["region"].strip(), "game": event["game"].strip(),
                "franchise": (event.get("franchise") or "").strip(),
                "version": event["version"].strip(), "platform": event["platform"].strip(),
                "duel_order": str(duel_order), "duel_type": duel["type"].strip(),
                "duel_video": (duel.get("video") or "").strip(),
                "team_duel_order": str(team_context["order"]) if team_context else "",
                "team_duel_type": team_context["type"] if team_context else "",
                "team_duel_winner": "" if team_context else "",
                "battle_order": str(battle_index), "stage": battle["stage"].strip(),
                "round_order": str(round_number),
                "p1_name": p1_name, "p1_country": players[0]["country"].strip(),
                "p1_country_iso": (players[0].get("country_iso") or "").strip().upper(),
                "p1_team": (players[0].get("team") or "").strip(),
                "p1_character": battle["characters"][0].strip(), "p1_result": p1_result,
                "p2_name": p2_name, "p2_country": players[1]["country"].strip(),
                "p2_country_iso": (players[1].get("country_iso") or "").strip().upper(),
                "p2_team": (players[1].get("team") or "").strip(),
                "p2_character": battle["characters"][1].strip(), "p2_result": p2_result,
                "round_winner": round_winner,
                "battle_winner": battle_winner,
                "duel_winner": duel_winner,
                "notes": (event.get("notes") or "").strip(),
                "source": (event.get("source") or "").strip(),
            })
            result_rows.append(row)
    return result_rows, assigned_order


def _duel_winner(duel, maximum_rounds):
    """Resolve a child duel independently for the team result aggregation."""
    players = duel.get("players", [])
    battle_winners = []
    for battle in duel.get("battles", []):
        round_wins = Counter()
        for result in battle.get("rounds", [])[:maximum_rounds]:
            p1, p2 = (result.get("p1") or "").strip().upper(), (result.get("p2") or "").strip().upper()
            if p1 and p2:
                position = _round_winner(p1, p2)
                if position != "DRAW":
                    round_wins[players[0]["name"].strip() if position == "P1" else players[1]["name"].strip()] += 1
        if not players:
            raise ValueError("El duelo no tiene jugadores.")
        p1_name, p2_name = players[0]["name"].strip(), players[1]["name"].strip()
        battle_winners.append(
            "DRAW" if round_wins[p1_name] == round_wins[p2_name]
            else p1_name if round_wins[p1_name] > round_wins[p2_name]
            else p2_name
        )
    battle_wins = Counter(winner for winner in battle_winners if winner != "DRAW")
    first, second = players[0]["name"].strip(), players[1]["name"].strip()
    if battle_wins[first] == battle_wins[second]:
        raise ValueError("Un duelo de equipos no puede incluir duelos de jugadores empatados.")
    return first if battle_wins[first] > battle_wins[second] else second


def _round_winner(p1_result, p2_result):
    codes = {"PW": "PL", "PL": "PW", "W": {"LB", "LY"}, "LB": "W", "LY": "W", "D": "D"}
    if p1_result not in codes or p2_result not in codes:
        raise ValueError("Resultados de round válidos: PW, PL, W, LB, LY y D.")
    expected = codes[p1_result]
    if isinstance(expected, set):
        valid = p2_result in expected
    else:
        valid = p2_result == expected
    if not valid:
        raise ValueError(f"Resultados de round incompatibles: {p1_result} / {p2_result}.")
    if p1_result == "D":
        return "DRAW"
    return "P1" if p1_result in {"PW", "W"} else "P2"


def _require_fields(mapping, fields, label):
    for field in fields:
        value = mapping.get(field)
        if value is None or not str(value).strip():
            raise ValueError(f"Falta el campo obligatorio '{field}' en {label}.")


def write_v2_csv(rows, target):
    writer = csv.DictWriter(target, fieldnames=V2_FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)


def publish_draft(draft_id):
    """Carga el evento y elimina el borrador en la misma transacción."""
    from sqlalchemy.orm import Session

    from services.ranking.loaders.v2.loader import CSVLoaderV2
    from services.ranking.storage.models import RankingDraft
    from services.ranking.storage.session import SessionLocal

    session: Session = SessionLocal()
    csv_path = None
    try:
        with session.begin():
            draft = session.get(RankingDraft, draft_id)
            if draft is None:
                raise ValueError("El borrador ya no existe.")
            rows = build_v2_rows(draft.payload)
            existing = (
                session.query(Event)
                .join(Season, Event.season_id == Season.id)
                .filter(Season.name == draft.payload["event"]["season"].strip())
                .filter(Event.name == draft.payload["event"]["name"].strip())
                .first()
            )
            if existing is not None:
                raise ValueError("Ya existe un evento con ese nombre en esa temporada.")
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8-sig", newline="", suffix=".csv", delete=False
            ) as source:
                csv_path = Path(source.name)
                write_v2_csv(rows, source)
            loader = CSVLoaderV2(csv_path)
            loader.load(session=session)
            session.delete(draft)
        return len(rows)
    finally:
        session.close()
        if csv_path is not None:
            csv_path.unlink(missing_ok=True)
