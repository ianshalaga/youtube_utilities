"""Carga idempotente del CSV v2, con un round por fila."""

import csv
from collections import Counter
from datetime import datetime
from pathlib import Path

from sqlalchemy import func
from sqlalchemy.orm import Session

from domain.ranking.scoring.scoring_v1 import RoundScoringV1
from services.ranking.loaders.base import DataLoader
from services.ranking.loaders.mappers.country_mapper import country_name_to_iso
from services.ranking.loaders.v2.mapper import RowV2Mapper
from services.ranking.storage.models import (
    Battle,
    BattleParticipant,
    CharacterIdentity,
    Country,
    Duel,
    DuelParticipant,
    DuelType,
    Event,
    EventType,
    Franchise,
    Game,
    GameCharacter,
    GameVersionPlatform,
    Platform,
    Player,
    Region,
    Round,
    RoundResult,
    Season,
    Stage,
    Team,
    TeamDuel,
    TeamDuelParticipant,
)
from services.ranking.storage.session import SessionLocal


class CSVLoaderV2(DataLoader):
    """Persiste la jerarquía evento → duelos → batallas → rounds."""

    def __init__(self, csv_path: Path):
        if not csv_path.exists():
            raise FileNotFoundError(csv_path)
        self._csv_path = csv_path
        self._country_cache: dict[str, Country] = {}
        self._scoring = RoundScoringV1()
        self._declared_winners = {"battle": {}, "duel": {}, "team_duel": {}}

    def load(self, session: Session | None = None) -> None:
        if session is not None:
            self._country_cache.clear()
            self._declared_winners = {"battle": {}, "duel": {}, "team_duel": {}}
            self._load_csv(session)
            return
        session = SessionLocal()
        try:
            with session.begin():
                self._country_cache.clear()
                self._declared_winners = {"battle": {}, "duel": {}, "team_duel": {}}
                self._load_csv(session)
            print("Carga v2 completada correctamente.")
        except Exception:
            print("Error durante la carga v2. Rollback aplicado.")
            raise
        finally:
            session.close()

    def _load_csv(self, session: Session) -> None:
        touched_duel_ids: set[int] = set()
        touched_team_duel_ids: set[int] = set()

        with self._csv_path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            if not reader.fieldnames:
                raise ValueError("El CSV v2 no contiene encabezados.")

            for row_number, raw_row in enumerate(reader, start=2):
                row = RowV2Mapper(raw_row)
                self._validate_row(row, row_number)

                season = self._get_or_create_season(session, row)
                event, game_version_platform = self._get_or_create_event(
                    session,
                    row,
                    season,
                )
                player_1 = self._get_or_create_player(
                    session,
                    row.player_1_name,
                    row.player_1_country,
                    row.player_1_country_iso,
                )
                player_2 = self._get_or_create_player(
                    session,
                    row.player_2_name,
                    row.player_2_country,
                    row.player_2_country_iso,
                )

                team_duel, team_participants = self._get_or_create_team_duel(
                    session,
                    row,
                    event,
                )
                duel = self._get_or_create_duel(
                    session,
                    row,
                    event,
                    team_duel,
                )

                team_participant_1 = self._team_participant_for_player(
                    row.player_1_team,
                    team_participants,
                )
                team_participant_2 = self._team_participant_for_player(
                    row.player_2_team,
                    team_participants,
                )
                self._attach_duel_participant(
                    session, duel, player_1, team_participant_1
                )
                self._attach_duel_participant(
                    session, duel, player_2, team_participant_2
                )

                battle = self._get_or_create_battle(
                    session,
                    row,
                    duel,
                    game_version_platform,
                    player_1,
                    player_2,
                )
                self._get_or_create_round(
                    session,
                    row,
                    battle,
                    player_1,
                    player_2,
                )
                self._remember_winner("battle", battle.id, row.battle_winner, row_number)
                self._remember_winner("duel", duel.id, row.duel_winner, row_number)
                if team_duel is not None:
                    self._remember_winner(
                        "team_duel", team_duel.id, row.team_duel_winner, row_number
                    )
                touched_duel_ids.add(duel.id)
                if team_duel is not None:
                    touched_team_duel_ids.add(team_duel.id)

        self._finalize_battle_and_duel_results(session, touched_duel_ids)
        self._finalize_team_duel_results(session, touched_team_duel_ids)

    @staticmethod
    def _required(value: str | None, field: str, row_number: int) -> str:
        if value is None or not value.strip():
            raise ValueError(f"Fila {row_number}: falta el campo '{field}'.")
        return value.strip()

    def _remember_winner(self, level: str, object_id: int, value: str, row_number: int) -> None:
        declared = self._required(value, f"{level}_winner", row_number)
        previous = self._declared_winners[level].get(object_id)
        if previous is not None and previous.casefold() != declared.casefold():
            raise ValueError(
                f"Fila {row_number}: {level}_winner cambia dentro de la misma entidad."
            )
        self._declared_winners[level][object_id] = declared

    def _validate_row(self, row: RowV2Mapper, row_number: int) -> None:
        required_fields = (
            (row.season_name, "season"),
            (row.event_name, "event"),
            (row.event_date, "date"),
            (row.event_type, "event_type"),
            (row.region_name, "region"),
            (row.game_name, "game"),
            (row.game_version, "version"),
            (row.platform_name, "platform"),
            (row.duel_order, "duel_order"),
            (row.duel_type, "duel_type"),
            (row.battle_order, "battle_order"),
            (row.round_order, "round_order"),
            (row.round_winner, "round_winner"),
            (row.battle_winner, "battle_winner"),
            (row.duel_winner, "duel_winner"),
            (row.stage_name, "stage"),
            (row.player_1_name, "p1_name"),
            (row.player_2_name, "p2_name"),
            (row.character_1_name, "p1_character"),
            (row.character_2_name, "p2_character"),
            (row.player_1_result, "p1_result"),
            (row.player_2_result, "p2_result"),
            (row.player_1_country, "p1_country"),
            (row.player_2_country, "p2_country"),
        )
        for value, name in required_fields:
            self._required(value, name, row_number)

        try:
            sequences = (
                int(row.duel_order),
                int(row.battle_order),
                int(row.round_order),
            )
            self._parse_date(row.event_date)
        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Fila {row_number}: orden o fecha inválidos."
            ) from error
        if any(sequence < 1 for sequence in sequences):
            raise ValueError(f"Fila {row_number}: los órdenes deben ser positivos.")

        team_names = (row.player_1_team, row.player_2_team)
        has_team_data = any(team_names)
        has_team_duel_key = row.team_duel_order is not None
        if has_team_data != has_team_duel_key:
            raise ValueError(
                f"Fila {row_number}: los equipos y team_duel_order deben "
                "estar informados juntos."
            )
        if has_team_data and (not all(team_names) or not row.team_duel_type):
            raise ValueError(
                f"Fila {row_number}: un duelo de equipos requiere dos equipos "
                "y team_duel_type."
            )
        if has_team_data and not row.team_duel_winner:
            raise ValueError(
                f"Fila {row_number}: un duelo de equipos requiere team_duel_winner."
            )
        if not has_team_data and row.team_duel_winner:
            raise ValueError(
                f"Fila {row_number}: team_duel_winner requiere datos de duelo de equipos."
            )
        if row.team_duel_order is not None:
            try:
                team_sequence = int(row.team_duel_order)
            except ValueError as error:
                raise ValueError(
                    f"Fila {row_number}: team_duel_order inválido."
                ) from error
            if team_sequence < 1:
                raise ValueError(
                    f"Fila {row_number}: team_duel_order debe ser positivo."
                )
        if row.player_1_name.casefold() == row.player_2_name.casefold():
            raise ValueError(f"Fila {row_number}: un jugador no puede enfrentarse a sí mismo.")

        round_winner_position = self._resolve_round_winner(
            row.player_1_result,
            row.player_2_result,
            row_number=row_number,
        )
        expected_round_winner = (
            "DRAW" if round_winner_position is None
            else row.player_1_name if round_winner_position == 1
            else row.player_2_name
        )
        if row.round_winner.strip().casefold() != expected_round_winner.casefold():
            raise ValueError(
                f"Fila {row_number}: round_winner no coincide con los resultados."
            )

    def _get_or_create_season(self, session: Session, row: RowV2Mapper):
        event_date = self._parse_date(row.event_date)
        season = session.query(Season).filter_by(name=row.season_name).one_or_none()
        if season is None:
            season = Season(name=row.season_name, start_date=event_date)
            session.add(season)
        elif event_date < season.start_date:
            season.start_date = event_date
        if season.end_date is None or event_date > season.end_date:
            season.end_date = event_date
        session.flush()
        return season

    def _get_or_create_event(self, session: Session, row: RowV2Mapper, season):
        event_type = self._get_or_create_simple(
            session, EventType, row.event_type
        )
        region = self._get_or_create_simple(session, Region, row.region_name)
        platform = self._get_or_create_simple(
            session, Platform, row.platform_name
        )
        franchise_name = row.franchise_name or row.game_name.split()[0]
        franchise = self._get_or_create_simple(
            session, Franchise, franchise_name
        )
        game = session.query(Game).filter_by(
            name=row.game_name,
            franchise_id=franchise.id,
        ).one_or_none()
        if game is None:
            game = Game(name=row.game_name, franchise=franchise)
            session.add(game)
        session.flush()
        game_version_platform = self._get_or_create_game_version_platform(
            session,
            game,
            platform,
            row.game_version,
        )

        event = session.query(Event).filter_by(
            name=row.event_name,
            season_id=season.id,
        ).one_or_none()
        event_date = datetime.combine(self._parse_date(row.event_date), datetime.min.time())
        if event is None:
            next_sequence = (
                session.query(func.max(Event.sequence_number))
                .filter_by(season_id=season.id)
                .scalar()
                or 0
            ) + 1
            event = Event(
                name=row.event_name,
                event_date=event_date,
                sequence_number=next_sequence,
                season=season,
                event_type=event_type,
                region=region,
                game_version_platform=game_version_platform,
            )
            session.add(event)
        else:
            event.event_date = event_date
            event.event_type = event_type
            event.region = region
            event.game_version_platform = game_version_platform
        session.flush()
        return event, game_version_platform

    def _get_or_create_team_duel(self, session: Session, row: RowV2Mapper, event):
        if row.team_duel_order is None:
            if row.player_1_team or row.player_2_team:
                raise ValueError("Los equipos requieren team_duel_order.")
            return None, {}

        if not row.player_1_team or not row.player_2_team:
            raise ValueError("El duelo de equipos requiere ambos equipos.")

        duel_type = self._get_or_create_simple(
            session, DuelType, row.team_duel_type
        )
        sequence = int(row.team_duel_order)
        team_duel = session.query(TeamDuel).filter_by(
            event_id=event.id,
            sequence_number=sequence,
        ).one_or_none()
        if team_duel is None:
            team_duel = TeamDuel(
                event=event,
                duel_type=duel_type,
                sequence_number=sequence,
            )
            session.add(team_duel)
            session.flush()
        elif team_duel.duel_type_id != duel_type.id:
            raise ValueError(
                f"Tipo inconsistente en duelo de equipos {sequence}."
            )

        teams = {
            name: self._get_or_create_team(session, name)
            for name in {row.player_1_team, row.player_2_team}
        }
        if len(teams) != 2:
            raise ValueError("Un duelo de equipos debe enfrentar dos equipos distintos.")
        participants = {}
        ordered_teams = sorted(teams.values(), key=lambda team: team.id)
        for position, team in enumerate(ordered_teams, start=1):
            participant = session.query(TeamDuelParticipant).filter_by(
                team_duel_id=team_duel.id,
                team_id=team.id,
            ).one_or_none()
            if participant is None:
                participant = TeamDuelParticipant(
                    team_duel=team_duel,
                    team=team,
                    position=position,
                )
                session.add(participant)
            participants[team.name] = participant
        session.flush()
        return team_duel, participants

    @staticmethod
    def _team_participant_for_player(team_name, participants):
        if team_name is None:
            return None
        try:
            return participants[team_name]
        except KeyError as error:
            raise ValueError(
                f"El equipo {team_name!r} no pertenece al duelo de equipos."
            ) from error

    def _get_or_create_duel(self, session, row, event, team_duel):
        duel_type = self._get_or_create_simple(session, DuelType, row.duel_type)
        sequence = int(row.duel_order)
        duel = session.query(Duel).filter_by(
            event_id=event.id,
            sequence_number=sequence,
        ).one_or_none()
        if duel is None:
            duel = Duel(
                event=event,
                duel_type=duel_type,
                sequence_number=sequence,
                video_url=row.duel_video,
                team_duel=team_duel,
                is_team_duel=False,
                team_duel_type_id=None,
                team_duel_sequence_number=None,
                winner_team_id=None,
                winner_id=None,
            )
            session.add(duel)
        else:
            if duel.duel_type_id != duel_type.id:
                raise ValueError(f"Tipo inconsistente en duelo {sequence}.")
            if duel.team_duel_id != (team_duel.id if team_duel else None):
                raise ValueError(
                    f"El duelo {sequence} aparece con distinto duelo de equipos."
                )
        session.flush()
        return duel

    @staticmethod
    def _attach_duel_participant(
        session: Session,
        duel: Duel,
        player: Player,
        team_participant: TeamDuelParticipant | None,
    ) -> None:
        participant = session.query(DuelParticipant).filter_by(
            duel_id=duel.id,
            player_id=player.id,
        ).one_or_none()
        team_participant_id = (
            team_participant.id if team_participant is not None else None
        )
        if participant is None:
            session.add(DuelParticipant(
                duel=duel,
                player=player,
                team_duel_participant=team_participant,
            ))
        elif participant.team_duel_participant_id != team_participant_id:
            raise ValueError(
                f"Equipo inconsistente para {player.display_name} "
                f"en el duelo {duel.sequence_number}."
            )

    def _get_or_create_battle(
        self, session, row, duel, game_version_platform, player_1, player_2
    ):
        stage = self._get_or_create_stage(
            session,
            row.stage_name,
            game_version_platform,
        )
        sequence = int(row.battle_order)
        battle = session.query(Battle).filter_by(
            duel_id=duel.id,
            sequence_number=sequence,
        ).one_or_none()
        if battle is None:
            battle = Battle(
                duel=duel,
                stage=stage,
                sequence_number=sequence,
                is_draw=True,
            )
            session.add(battle)
            character_1 = self._get_or_create_character(
                session, row.character_1_name, game_version_platform
            )
            character_2 = self._get_or_create_character(
                session, row.character_2_name, game_version_platform
            )
            session.add_all((
                BattleParticipant(
                    battle=battle,
                    player=player_1,
                    game_character=character_1,
                    position=1,
                ),
                BattleParticipant(
                    battle=battle,
                    player=player_2,
                    game_character=character_2,
                    position=2,
                ),
            ))
        else:
            if battle.stage_id != stage.id:
                raise ValueError(f"Escenario inconsistente en battle {sequence}.")
            participants = {
                participant.player_id: participant
                for participant in battle.battle_participants
            }
            if set(participants) != {player_1.id, player_2.id}:
                raise ValueError(f"Participantes inconsistentes en battle {sequence}.")
        session.flush()
        return battle

    def _get_or_create_round(self, session, row, battle, player_1, player_2):
        sequence = int(row.round_order)
        winner_position = self._resolve_round_winner(
            row.player_1_result,
            row.player_2_result,
        )
        round_model = session.query(Round).filter_by(
            battle_id=battle.id,
            sequence_number=sequence,
        ).one_or_none()
        winner = None
        loser = None
        if winner_position == 1:
            winner, loser = player_1, player_2
        elif winner_position == 2:
            winner, loser = player_2, player_1
        if round_model is None:
            round_model = Round(
                battle=battle,
                sequence_number=sequence,
                is_draw=winner_position is None,
                winner=winner,
                loser=loser,
            )
            session.add(round_model)
            session.flush()
            session.add_all((
                RoundResult(
                    round=round_model,
                    player=player_1,
                    result_code=row.player_1_result,
                ),
                RoundResult(
                    round=round_model,
                    player=player_2,
                    result_code=row.player_2_result,
                ),
            ))
        else:
            actual_results = {
                result.player_id: result.result_code
                for result in round_model.round_results
            }
            expected_results = {
                player_1.id: row.player_1_result,
                player_2.id: row.player_2_result,
            }
            if actual_results != expected_results:
                raise ValueError(
                    f"Resultados inconsistentes en round {sequence} "
                    f"de battle {battle.sequence_number}."
                )

    def _finalize_battle_and_duel_results(
        self,
        session: Session,
        duel_ids: set[int],
    ) -> None:
        for duel_id in duel_ids:
            duel = session.get(Duel, duel_id)
            if duel is None:
                raise ValueError(f"No se encontró el duelo {duel_id}.")
            duel_wins = Counter()
            duel_participant_ids = {
                participant.player_id for participant in duel.duel_participants
            }
            if len(duel_participant_ids) != 2:
                raise ValueError(
                    f"El duelo {duel.sequence_number} debe tener dos jugadores."
                )
            battles = sorted(duel.battles, key=lambda battle: battle.sequence_number)
            if not battles:
                raise ValueError(f"El duelo {duel.sequence_number} no tiene battles.")

            for battle in battles:
                if not battle.rounds:
                    raise ValueError(
                        f"La battle {battle.sequence_number} no tiene rounds."
                    )
                round_wins = Counter(
                    round_model.winner_id
                    for round_model in battle.rounds
                    if round_model.winner_id is not None
                )
                player_ids = {
                    participant.player_id
                    for participant in battle.battle_participants
                }
                if player_ids != duel_participant_ids:
                    raise ValueError(
                        f"Participantes inconsistentes en battle "
                        f"{battle.sequence_number}."
                    )
                first_id, second_id = sorted(player_ids)
                first_wins = round_wins.get(first_id, 0)
                second_wins = round_wins.get(second_id, 0)
                if first_wins == second_wins:
                    battle.is_draw = True
                    battle.winner_id = None
                    battle.loser_id = None
                    calculated_battle_winner = "DRAW"
                else:
                    winner_id, loser_id = (
                        (first_id, second_id)
                        if first_wins > second_wins
                        else (second_id, first_id)
                    )
                    battle.is_draw = False
                    battle.winner_id = winner_id
                    battle.loser_id = loser_id
                    duel_wins[winner_id] += 1
                    calculated_battle_winner = session.get(Player, winner_id).display_name
                self._assert_declared_winner(
                    "battle", battle.id, calculated_battle_winner,
                    f"battle {battle.sequence_number}",
                )

            for player_id in duel_participant_ids:
                duel_wins.setdefault(player_id, 0)
            max_wins = max(duel_wins.values())
            winners = [player_id for player_id, wins in duel_wins.items() if wins == max_wins]
            if len(winners) != 1:
                raise ValueError(
                    f"El duelo {duel.sequence_number} terminó empatado "
                    f"en battles: {dict(duel_wins)}"
                )
            duel.winner_id = winners[0]
            self._assert_declared_winner(
                "duel", duel.id, session.get(Player, winners[0]).display_name,
                f"duel {duel.sequence_number}",
            )
            duel.is_team_duel = False
            duel.winner_team_id = None
            duel.team_duel_type_id = None
            duel.team_duel_sequence_number = None

    def _finalize_team_duel_results(
        self,
        session: Session,
        team_duel_ids: set[int],
    ) -> None:
        for team_duel_id in team_duel_ids:
            team_duel = session.get(TeamDuel, team_duel_id)
            if team_duel is None:
                raise ValueError(f"No se encontró el duelo de equipos {team_duel_id}.")
            participants = list(team_duel.participants)
            if len(participants) != 2:
                raise ValueError(
                    f"El duelo de equipos {team_duel.sequence_number} "
                    "debe tener dos equipos."
                )
            team_wins = Counter({p.id: 0 for p in participants})
            if not team_duel.duels:
                raise ValueError(
                    f"El duelo de equipos {team_duel.sequence_number} "
                    "no contiene duelos individuales."
                )

            for duel in team_duel.duels:
                winner_participants = [
                    participant
                    for participant in duel.duel_participants
                    if participant.player_id == duel.winner_id
                ]
                if len(winner_participants) != 1:
                    raise ValueError(
                        f"No se pudo asociar el ganador del duelo "
                        f"{duel.sequence_number} a un equipo."
                    )
                winner_team_participant = winner_participants[0].team_duel_participant
                if (
                    winner_team_participant is None
                    or winner_team_participant.team_duel_id != team_duel.id
                ):
                    raise ValueError(
                        f"Participante de equipo incoherente en duelo "
                        f"{duel.sequence_number}."
                    )
                team_wins[winner_team_participant.id] += 1

            max_wins = max(team_wins.values())
            winners = [participant_id for participant_id, wins in team_wins.items() if wins == max_wins]
            if len(winners) != 1:
                raise ValueError(
                    f"El duelo de equipos {team_duel.sequence_number} "
                    f"terminó empatado en duelos individuales: {dict(team_wins)}"
                )
            winning_participant = next(
                participant for participant in participants
                if participant.id == winners[0]
            )
            team_duel.winner_team_id = winning_participant.team_id
            winning_team = session.get(Team, winning_participant.team_id)
            self._assert_declared_winner(
                "team_duel", team_duel.id, winning_team.name,
                f"team duel {team_duel.sequence_number}",
            )

    def _assert_declared_winner(
        self, level: str, object_id: int, calculated: str, label: str
    ) -> None:
        declared = self._declared_winners[level].get(object_id)
        if declared is None or declared.strip().casefold() != calculated.strip().casefold():
            raise ValueError(
                f"El ganador declarado de {label} ({declared!r}) no coincide "
                f"con el ganador calculado ({calculated!r})."
            )

    def _get_or_create_player(
        self,
        session,
        name: str,
        country_name: str,
        country_iso_code: str | None = None,
    ):
        iso_code = (country_iso_code or "").strip().upper()
        if iso_code:
            if len(iso_code) != 2 or not iso_code.isalpha():
                raise ValueError(f"Código ISO de país inválido: {country_iso_code!r}.")
        else:
            iso_code = country_name_to_iso(country_name)
        country = self._get_or_create_country(
            session,
            iso_code,
            country_name,
        )
        canonical_name = name.strip().casefold()
        player = session.query(Player).filter_by(
            canonical_name=canonical_name,
        ).one_or_none()
        if player is None:
            player = Player(
                canonical_name=canonical_name,
                display_name=name.strip(),
                country=country,
            )
            session.add(player)
        elif player.country_id != country.id:
            raise ValueError(f"El país del jugador {name!r} es inconsistente.")
        session.flush()
        return player

    def _get_or_create_country(self, session, iso_code: str, name: str):
        country = self._country_cache.get(iso_code)
        if country is None:
            country = session.query(Country).filter_by(iso_code=iso_code).one_or_none()
            if country is None:
                country = Country(iso_code=iso_code, name=name.strip())
                session.add(country)
            self._country_cache[iso_code] = country
        session.flush()
        return country

    def _get_or_create_team(self, session, name: str):
        team = session.query(Team).filter_by(name=name).one_or_none()
        if team is None:
            team = Team(name=name)
            session.add(team)
        session.flush()
        return team

    def _get_or_create_character(self, session, name, game_version_platform):
        identity = session.query(CharacterIdentity).filter_by(
            name=name,
            franchise_id=game_version_platform.game.franchise_id,
        ).one_or_none()
        if identity is None:
            identity = CharacterIdentity(
                name=name,
                franchise_id=game_version_platform.game.franchise_id,
            )
            session.add(identity)
            session.flush()
        character = session.query(GameCharacter).filter_by(
            character_identity_id=identity.id,
            game_version_platform_id=game_version_platform.id,
        ).one_or_none()
        if character is None:
            character = GameCharacter(
                character_identity=identity,
                game_version_platform=game_version_platform,
            )
            session.add(character)
        session.flush()
        return character

    def _get_or_create_stage(self, session, name, game_version_platform):
        stage = session.query(Stage).filter_by(
            name=name,
            game_version_platform_id=game_version_platform.id,
        ).one_or_none()
        if stage is None:
            stage = Stage(
                name=name,
                game_version_platform=game_version_platform,
            )
            session.add(stage)
        session.flush()
        return stage

    def _get_or_create_game_version_platform(self, session, game, platform, version):
        gvp = session.query(GameVersionPlatform).filter_by(
            game_id=game.id,
            platform_id=platform.id,
            version=version,
        ).one_or_none()
        if gvp is None:
            gvp = GameVersionPlatform(
                game=game,
                platform=platform,
                version=version,
            )
            session.add(gvp)
        session.flush()
        return gvp

    @staticmethod
    def _get_or_create_simple(session, model, name):
        if not name:
            raise ValueError(f"Nombre requerido para {model.__name__}.")
        instance = session.query(model).filter_by(name=name).one_or_none()
        if instance is None:
            instance = model(name=name)
            session.add(instance)
            session.flush()
        return instance

    @staticmethod
    def _parse_date(value: str | None):
        if not value:
            raise ValueError("La fecha del evento es obligatoria.")
        for date_format in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(value.strip(), date_format).date()
            except ValueError:
                pass
        raise ValueError(f"Formato de fecha no reconocido: {value}")

    def _resolve_round_winner(
        self,
        player_1_code: str,
        player_2_code: str,
        *,
        row_number: int | None = None,
    ) -> int | None:
        valid_codes = self._scoring.valid_codes()
        if player_1_code not in valid_codes or player_2_code not in valid_codes:
            raise ValueError(
                f"Resultado de round inválido en fila {row_number}: "
                f"{player_1_code!r}, {player_2_code!r}"
            )
        if player_1_code == "D" or player_2_code == "D":
            if player_1_code == player_2_code == "D":
                return None
            raise ValueError(
                f"Empate de round incoherente en fila {row_number}."
            )
        compatible_pairs = {
            ("PW", "PL"),
            ("PL", "PW"),
            ("W", "LB"),
            ("W", "LY"),
            ("LB", "W"),
            ("LY", "W"),
        }
        if (player_1_code, player_2_code) not in compatible_pairs:
            raise ValueError(
                f"Resultados de round incompatibles en fila {row_number}: "
                f"{player_1_code!r}, {player_2_code!r}"
            )
        return 1 if player_1_code in {"PW", "W"} else 2
