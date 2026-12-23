"""Consultas de lectura para la inspección web de batallas cargadas."""

from collections import defaultdict

from sqlalchemy import func

from services.ranking.storage.models import (  # noqa: F401
    Battle, BattleParticipant, CharacterIdentity, Country, Duel, DuelParticipant,
    DuelTeam, Event, Game, GameCharacter, GameVersionPlatform, Player, Region, Round,
    Season, Stage, Team, TeamDuel, TeamDuelParticipant,
)


FILTERS = {
    "season": "Temporada", "event": "Evento", "event_type": "Tipo de evento",
    "region": "Región", "platform": "Plataforma", "game": "Juego",
    "version": "Versión", "stage": "Escenario", "country": "País",
    "player": "Jugador", "character": "Personaje", "team": "Equipo",
    "duel_type": "Tipo de duelo", "team_duel_type": "Tipo de duelo de equipos",
}

DISPLAY_COLUMNS = {
    "date": "Fecha", "season": "Temporada", "event": "Evento",
    "team_duel": "Duelo de equipos", "duel": "Duelo", "battle": "Batalla",
    "duel_type": "Tipo de duelo", "team_duel_type": "Tipo de duelo de equipos",
    "event_type": "Tipo de evento", "platform": "Plataforma", "game": "Juego",
    "version": "Versión", "region": "Región", "stage": "Escenario",
    "player_1": "Jugador 1", "country_1": "País 1", "character_1": "Personaje 1",
    "team_1": "Equipo 1",
    "round_results": "Rounds",
    "player_2": "Jugador 2", "country_2": "País 2", "character_2": "Personaje 2",
    "team_2": "Equipo 2",
    "winner": "Ganador", "draw": "Empate",
}


def battle_catalog(session):
    """Devuelve opciones distintas de filtros a partir del contenido cargado."""
    from services.ranking.storage.models.duel_type import DuelType
    from services.ranking.storage.models.event_type import EventType
    from services.ranking.storage.models.platform import Platform

    base = (session.query(Event, Season, Region, GameVersionPlatform, Game, Platform)
            .join(Season, Event.season_id == Season.id)
            .join(Region, Event.region_id == Region.id)
            .join(GameVersionPlatform, Event.game_version_platform_id == GameVersionPlatform.id)
            .join(Game, GameVersionPlatform.game_id == Game.id)
            .join(Platform, GameVersionPlatform.platform_id == Platform.id))
    catalog = {
        "season": sorted({r[1].name for r in base.all()}),
        "event": sorted({r[0].name for r in base.all()}),
        "event_type": [r[0] for r in session.query(EventType.name).distinct().order_by(EventType.name)],
        "region": sorted({r[2].name for r in base.all()}),
        "platform": sorted({r[5].name for r in base.all()}),
        "game": sorted({r[4].name for r in base.all()}),
        "version": sorted({r[3].version for r in base.all()}),
        "stage": [r[0] for r in session.query(Stage.name).distinct().order_by(Stage.name)],
        "country": [r[0] for r in session.query(Country.name).distinct().order_by(Country.name)],
        "player": [r[0] for r in session.query(Player.display_name).distinct().order_by(Player.display_name)],
        "character": [r[0] for r in session.query(CharacterIdentity.name).distinct().order_by(CharacterIdentity.name)],
        "team": [r[0] for r in session.query(Team.name).distinct().order_by(Team.name)],
        "duel_type": [r[0] for r in session.query(DuelType.name).distinct().order_by(DuelType.name)],
        "team_duel_type": [r[0] for r in session.query(DuelType.name).distinct().order_by(DuelType.name)],
    }
    return catalog


def list_battles(session, filters, *, sort="date", direction="desc", page=1, page_size=50):
    from sqlalchemy.orm import aliased
    from services.ranking.storage.models.duel_type import DuelType
    from services.ranking.storage.models.event_type import EventType
    from services.ranking.storage.models.platform import Platform

    p1, p2 = aliased(Player), aliased(Player)
    c1, c2 = aliased(CharacterIdentity), aliased(CharacterIdentity)
    gc1, gc2 = aliased(GameCharacter), aliased(GameCharacter)
    duel_participant1, duel_participant2 = aliased(DuelParticipant), aliased(DuelParticipant)
    team_participant1, team_participant2 = aliased(TeamDuelParticipant), aliased(TeamDuelParticipant)
    team1, team2 = aliased(Team), aliased(Team)
    country2, team_duel_type = aliased(Country), aliased(DuelType)
    gvp, platform = GameVersionPlatform, Platform
    from services.ranking.storage.models.battle_participant import BattleParticipant as BP
    bp1, bp2 = aliased(BP), aliased(BP)
    query = (session.query(Battle, Duel, Event, Season, TeamDuel, Stage,
                           p1, c1, p2, c2, gvp, platform, Game, Region,
                           DuelType, Country, EventType, team_duel_type, country2,
                           team1, team2)
             .join(Duel, Battle.duel_id == Duel.id)
             .join(Event, Duel.event_id == Event.id)
             .join(Season, Event.season_id == Season.id)
             .outerjoin(TeamDuel, Duel.team_duel_id == TeamDuel.id)
             .join(Stage, Battle.stage_id == Stage.id)
             .join(gvp, Event.game_version_platform_id == gvp.id)
             .join(platform, gvp.platform_id == platform.id)
             .join(Game, gvp.game_id == Game.id)
             .join(Region, Event.region_id == Region.id)
             .join(DuelType, Duel.duel_type_id == DuelType.id)
             .join(EventType, Event.event_type_id == EventType.id)
             .outerjoin(team_duel_type, TeamDuel.duel_type_id == team_duel_type.id)
             .join(bp1, (bp1.battle_id == Battle.id) & (bp1.position == 1))
             .outerjoin(duel_participant1, (duel_participant1.duel_id == Duel.id)
                        & (duel_participant1.player_id == bp1.player_id))
             .outerjoin(team_participant1,
                        duel_participant1.team_duel_participant_id == team_participant1.id)
             .outerjoin(team1, team_participant1.team_id == team1.id)
             .join(p1, bp1.player_id == p1.id)
             .join(Country, p1.country_id == Country.id)
             .join(gc1, bp1.game_character_id == gc1.id)
             .join(c1, gc1.character_identity_id == c1.id)
             .join(bp2, (bp2.battle_id == Battle.id) & (bp2.position == 2))
             .outerjoin(duel_participant2, (duel_participant2.duel_id == Duel.id)
                        & (duel_participant2.player_id == bp2.player_id))
             .outerjoin(team_participant2,
                        duel_participant2.team_duel_participant_id == team_participant2.id)
             .outerjoin(team2, team_participant2.team_id == team2.id)
             .join(p2, bp2.player_id == p2.id)
             .join(country2, p2.country_id == country2.id)
             .join(gc2, bp2.game_character_id == gc2.id)
             .join(c2, gc2.character_identity_id == c2.id))

    for key, value in filters.items():
        if not value:
            continue
        if key == "date_from": query = query.filter(Event.event_date >= value)
        elif key == "date_to": query = query.filter(Event.event_date < value + " 23:59:59.999999")
        elif key == "season": query = query.filter(Season.name == value)
        elif key == "event": query = query.filter(Event.name == value)
        elif key == "event_type": query = query.filter(EventType.name == value)
        elif key == "region": query = query.filter(Region.name == value)
        elif key == "platform": query = query.filter(platform.name == value)
        elif key == "game": query = query.filter(Game.name == value)
        elif key == "version": query = query.filter(gvp.version == value)
        elif key == "stage": query = query.filter(Stage.name == value)
        elif key == "country": query = query.filter((Country.name == value) | (country2.name == value))
        elif key == "player": query = query.filter((p1.display_name == value) | (p2.display_name == value))
        elif key == "character": query = query.filter((c1.name == value) | (c2.name == value))
        elif key == "team":
            query = query.filter((team1.name == value) | (team2.name == value))
        elif key == "duel_type": query = query.filter(DuelType.name == value)
        elif key == "team_duel_type": query = query.filter(team_duel_type.name == value)

    sort_columns = {
        "date": Event.event_date, "season": Season.name, "event": Event.name,
        "team_duel": TeamDuel.sequence_number, "duel": Duel.sequence_number,
        "battle": Battle.sequence_number, "stage": Stage.name,
        "player_1": p1.display_name, "player_2": p2.display_name,
        "duel_type": DuelType.name, "team_duel_type": team_duel_type.name,
        "platform": platform.name, "game": Game.name, "version": gvp.version,
        "region": Region.name, "event_type": EventType.name,
        "character_1": c1.name, "character_2": c2.name,
        "team_1": team1.name, "team_2": team2.name,
        "winner": Battle.winner_id, "draw": Battle.is_draw,
        "country_1": Country.name, "country_2": country2.name,
    }
    order_column = sort_columns.get(sort, Event.event_date)
    query = query.order_by(order_column.desc() if direction == "desc" else order_column.asc(), Battle.id)
    total = query.count()
    page = max(1, page)
    records = query.offset((page - 1) * page_size).limit(page_size).all()
    rounds_by_battle = defaultdict(list)
    max_rounds_by_event = {}
    if records:
        battle_ids = [record[0].id for record in records]
        event_ids = {record[2].id for record in records}
        rounds = (session.query(Round)
                  .filter(Round.battle_id.in_(battle_ids))
                  .order_by(Round.battle_id, Round.sequence_number)
                  .all())
        for round_record in rounds:
            rounds_by_battle[round_record.battle_id].append(round_record)
        max_rounds = (session.query(Duel.event_id, func.max(Round.sequence_number))
                      .join(Battle, Battle.duel_id == Duel.id)
                      .join(Round, Round.battle_id == Battle.id)
                      .filter(Duel.event_id.in_(event_ids))
                      .group_by(Duel.event_id)
                      .all())
        max_rounds_by_event = {event_id: maximum for event_id, maximum in max_rounds}

    rows = []
    for (b, d, e, s, td, stage, player1, char1, player2, char2, version, plat,
         game, region, duel_type, country, event_type, team_type, country_player2,
         team_name1, team_name2) in records:
        round_results_player_1 = []
        round_results_player_2 = []
        for round_record in rounds_by_battle[b.id]:
            if round_record.is_draw or round_record.winner_id == player1.id:
                round_results_player_1.append(round_record)
            if round_record.is_draw or round_record.winner_id == player2.id:
                round_results_player_2.append(round_record)
        maximum_rounds = max_rounds_by_event.get(
            d.event_id,
            max((round.sequence_number for round in rounds_by_battle[b.id]), default=1),
        )
        target_score = maximum_rounds // 2 + 1
        score_player_1 = min(target_score, len(round_results_player_1))
        score_player_2 = min(target_score, len(round_results_player_2))
        round_slots_player_1 = [
            {"sequence": slot + 1, "result": "filled" if slot < score_player_1 else "empty"}
            for slot in range(target_score)
        ]
        round_slots_player_2 = [
            {"sequence": slot + 1, "result": "filled" if slot < score_player_2 else "empty"}
            for slot in range(target_score)
        ]
        rows.append({
            "date": e.event_date.strftime("%Y-%m-%d"), "season": s.name, "event": e.name,
            "team_duel": td.sequence_number if td else "—", "duel": d.sequence_number,
            "battle": b.sequence_number, "duel_type": duel_type.name,
            "team_duel_type": team_type.name if team_type else "—",
            "event_type": event_type.name, "platform": plat.name,
            "game": game.name, "version": version.version, "region": region.name,
            "stage": stage.name, "player_1": player1.display_name, "character_1": char1.name,
            "player_2": player2.display_name, "character_2": char2.name,
            "team_1": team_name1.name if team_name1 else "—",
            "team_2": team_name2.name if team_name2 else "—",
            "winner": "Empate" if b.is_draw else (player1.display_name if b.winner_id == player1.id else player2.display_name),
            "draw": "Sí" if b.is_draw else "No",
            "country_1": country.name, "country_2": country_player2.name,
            "round_results_player_1": round_slots_player_1,
            "round_results_player_2": round_slots_player_2,
        })
    return rows, total, page, page_size
