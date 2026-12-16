"""
Legacy Aggregate Persistence
============================

Responsabilidad:

- Traducir NormalizedSeasonAggregate a entidades ORM.
- Persistir árbol completo:
    Season → Event → Duel → Battle → Round → Participants
- Operar dentro de una sesión SQLAlchemy.

No:
- Ejecuta agregación.
- Valida dominio.
- Lee CSV.
- Deriva lógica.

Es una capa de infraestructura.
"""

from typing import Tuple, Any
from collections import Counter, defaultdict
from datetime import datetime

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from services.ranking.loaders.legacy.legacy_season_aggregator import NormalizedSeasonAggregate
from services.ranking.loaders.legacy.legacy_event_aggregator import NormalizedEventAggregate
from services.ranking.loaders.legacy.legacy_duel_aggregator import NormalizedDuelAggregate
from services.ranking.loaders.legacy.row_legacy_normalizer import (
    NormalizedParticipant, NormalizedBattleAggregate,
    NormalizedRoundContext
)

from services.ranking.storage.models import (
    Season, Event, Duel, Battle, Round,
    Region, Platform, EventType, Franchise,
    Game, GameVersionPlatform, DuelType,
    Country, Player, Team, Stage, RoundResult,
    CharacterIdentity, GameCharacter, PlayerAlias,
    DuelParticipant, TeamDuel, TeamDuelParticipant,
    BattleParticipant
)

_COUNTRY_NAME_ISO_CODE_3166_ALPHA_2_MAP = {
    "Argentina": "AR",
    "Chile": "CL",
    "Paraguay": "PY",
    "Brasil": "BR",
}


class LegacyAggregatePersistence:
    """
    Servicio de persistencia de aggregates legacy.

    Traductor entre modelo normalizado y modelo ORM.
    """

    def __init__(self, session: Session) -> None:
        self._session = session
        self._cache = {}

    # ---------------------------------------------------------

    def persist(
        self,
        seasons: Tuple[NormalizedSeasonAggregate, ...]
    ) -> None:
        """
        Persiste el árbol completo de aggregates.

        Se asume que los aggregates son coherentes.
        """
        self._cache.clear()

        # SEASON → EVENT
        for season in seasons:
            season_model = self._persist_season(season)

            # EVENT → DUEL
            for event in season.events:
                region_model = self._persist_region(event)
                event_type_model = self._persist_event_type(event)
                platform_model = self._persist_platform(event)
                game_franchise_model = self._persist_game_franchise(event)

                game_model = self._persist_game(
                    event=event,
                    game_franchise_model=game_franchise_model
                )

                game_version_platform_model = self._persist_game_version_platform(
                    event=event,
                    game_model=game_model,
                    platform_model=platform_model
                )

                event_model = self._persist_event(
                    event=event,
                    season_model=season_model,
                    region_model=region_model,
                    event_type_model=event_type_model,
                    game_version_platform_model=game_version_platform_model
                )
                team_duels = self._persist_team_duels(
                    event.duels,
                    event_model,
                )

                # TEAM DUEL → PLAYER DUEL → BATTLE
                for duel in event.duels:
                    duel_type_model = self._persist_duel_type(duel)

                    team_duel_context = None
                    team_participant_by_name = {}
                    if duel.duel.is_team_duel:
                        team_duel_context = team_duels[
                            duel.duel.team_duel_sequence_number
                        ]
                        team_participant_by_name = team_duel_context[1]

                    players: set[Player] = set()
                    teams: set[Team] = set()
                    players_by_team: defaultdict[Team,
                                                 set[Player]] = defaultdict(set)
                    for battle in duel.battles:
                        for participant in battle.participants:
                            country_model = self._persist_country(participant)
                            player_model = self._persist_player(
                                participant, country_model)

                            # @@@@ TODO: Revisar si se necesita la asignación
                            player_alias_model = self._persist_player_alias(
                                participant, player_model)

                            character_identity_model = self._persist_character_identity(
                                participant,
                                game_franchise_model
                            )

                            # @@@@ TODO: Revisar si se necesita la asignación
                            game_character_model = self._persist_game_character(
                                character_identity_model,
                                game_version_platform_model
                            )

                            players.add(player_model)

                            if duel.duel.is_team_duel:
                                team_model = self._persist_team(participant)
                                teams.add(team_model)
                                players_by_team[team_model].add(player_model)

                    winner_player_model = None
                    for player in players:
                        if player.canonical_name == self._normalize_player_name(duel.winner_player_name):
                            winner_player_model = player
                            break

                    if winner_player_model is None:
                        raise ValueError(
                            f"Winner player not found: {duel.winner_player_name}")

                    duel_model = self._persist_duel(
                        duel,
                        event_model,
                        duel_type_model,
                        winner_player_model,
                        team_duel_context[0] if team_duel_context else None,
                    )

                    for player in players:
                        team_participant = None
                        if team_duel_context:
                            team = next(
                                (t for t in teams if player in players_by_team[t]),
                                None,
                            )
                            if team is None:
                                raise ValueError(
                                    f"No team found for player {player.display_name} "
                                    f"in team duel {duel.duel.team_duel_sequence_number}"
                                )
                            team_participant = team_participant_by_name[team.name]

                        self._persist_duel_participant(
                            duel_model,
                            player,
                            team_participant,
                        )

                    # BATTLE → ROUND
                    for battle in duel.battles:
                        stage_model = self._persist_stage(
                            battle, game_version_platform_model)

                        participant_1 = battle.participants[0]
                        participant_2 = battle.participants[1]

                        country_model_1 = self._persist_country(participant_1)
                        country_model_2 = self._persist_country(participant_2)

                        player_1_model = self._persist_player(
                            participant_1, country_model_1)
                        player_2_model = self._persist_player(
                            participant_2, country_model_2)

                        character_identity_1_model = self._persist_character_identity(
                            participant_1,
                            game_franchise_model
                        )
                        character_identity_2_model = self._persist_character_identity(
                            participant_2,
                            game_franchise_model
                        )

                        game_character_1_model = self._persist_game_character(
                            character_identity_1_model,
                            game_version_platform_model
                        )
                        game_character_2_model = self._persist_game_character(
                            character_identity_2_model,
                            game_version_platform_model
                        )

                        participant_1_name_normalized = self._normalize_player_name(
                            participant_1.player_name)
                        participant_2_name_normalized = self._normalize_player_name(
                            participant_2.player_name)
                        winner_player_name_normalized = self._normalize_player_name(
                            battle.battle.winner_player_name)

                        if battle.battle.is_draw:
                            winner_model = None
                            loser_model = None
                        elif participant_1_name_normalized == winner_player_name_normalized:
                            winner_model = player_1_model
                            loser_model = player_2_model
                        elif participant_2_name_normalized == winner_player_name_normalized:
                            winner_model = player_2_model
                            loser_model = player_1_model
                        else:
                            raise ValueError("Battle winner mismatch")

                        battle_model = self._persist_battle(
                            battle,
                            duel_model,
                            stage_model,
                            winner_model,
                            loser_model
                        )

                        # @@@@ TODO: Revisar si se necesita la asignación
                        battle_participant_1_model = self._persist_battle_participant(
                            position=1,
                            battle_model=battle_model,
                            player_model=player_1_model,
                            game_character_model=game_character_1_model,
                        )

                        # @@@@ TODO: Revisar si se necesita la asignación
                        battle_participant_2_model = self._persist_battle_participant(
                            position=2,
                            battle_model=battle_model,
                            player_model=player_2_model,
                            game_character_model=game_character_2_model,
                        )

                        # ROUND
                        for round in battle.rounds:
                            if round.is_draw:
                                winner_model = None
                                loser_model = None
                            elif round.winner_position == 1:
                                winner_model = player_1_model
                                loser_model = player_2_model
                            elif round.winner_position == 2:
                                winner_model = player_2_model
                                loser_model = player_1_model

                            round_model = self._persist_round(
                                round=round,
                                battle_model=battle_model,
                                winner_model=winner_model,
                                loser_model=loser_model
                            )

                            # @@@@ TODO: Revisar si se necesita la asignación
                            round_result_1_model = self._persist_round_result(
                                round.p1_result_code,
                                round_model,
                                player_1_model
                            )

                            # @@@@ TODO: Revisar si se necesita la asignación
                            round_result_2_model = self._persist_round_result(
                                round.p2_result_code,
                                round_model,
                                player_2_model
                            )

        self._session.flush()

    # ---------------------------------------------------------
    # Private persistence helpers
    # ---------------------------------------------------------

    def _normalize_player_name(self, name: str | None) -> str | None:
        """
        Normaliza el nombre de jugador para uso interno.

        - strip
        - lower

        Si el nombre es None (ej. empate), devuelve None.
        """
        if name is None:
            return None

        return name.strip().lower()

    def _get_or_create(
        self,
        model: type,
        defaults: dict[str, Any] | None = None,
        **kwargs
    ) -> object:
        """
        - Usa cache para evitar queries repetidas
        - Maneja automáticamente UNIQUE violations
        - Usa SAVEPOINT para no romper la transacción principal
        """

        key = (model, frozenset(kwargs.items()))

        if key in self._cache:
            return self._cache[key]

        instance = (
            self._session.query(model)
            .filter_by(**kwargs)
            .one_or_none()
        )

        if instance:
            self._cache[key] = instance
            return instance

        params = dict(kwargs)
        if defaults:
            params.update(defaults)

        try:
            with self._session.begin_nested():
                instance = model(**params)
                self._session.add(instance)
                self._session.flush()
        except IntegrityError:
            instance = (
                self._session.query(model)
                .filter_by(**kwargs)
                .one()
            )

        self._cache[key] = instance
        return instance

    # SEASON persistence
    def _persist_season(
        self,
        season: NormalizedSeasonAggregate
    ):
        return self._get_or_create(
            Season,
            name=season.season_name,
            defaults={
                "start_date": season.start_date,
                "end_date": season.end_date,
            }
        )

    # EVENT persistence
    def _persist_region(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate
    ):
        return self._get_or_create(
            Region,
            name=event.event.region_name
        )

    def _persist_event_type(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate
    ):
        return self._get_or_create(
            EventType,
            name=event.event.event_type_name
        )

    def _persist_platform(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate
    ):
        return self._get_or_create(
            Platform,
            name=event.event.platform_name
        )

    def _persist_game_franchise(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate
    ):
        return self._get_or_create(
            Franchise,
            name=event.event.game_franchise_name
        )

    def _persist_game(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate,
        game_franchise_model: Franchise
    ):
        return self._get_or_create(
            Game,
            name=event.event.game_name,
            franchise_id=game_franchise_model.id
        )

    def _persist_game_version_platform(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate,
        game_model: Game,
        platform_model: Platform
    ):
        return self._get_or_create(
            GameVersionPlatform,
            game_id=game_model.id,
            platform_id=platform_model.id,
            version=event.event.game_version
        )

    def _persist_event(
        self: LegacyAggregatePersistence,
        event: NormalizedEventAggregate,
        season_model: Season,
        region_model: Region,
        event_type_model: EventType,
        game_version_platform_model: GameVersionPlatform
    ):
        return self._get_or_create(
            Event,
            season_id=season_model.id,
            sequence_number=event.event_sequence_number,
            defaults={
                "name": event.event.event_name,
                "event_date": datetime.combine(
                    event.event.event_date,
                    datetime.min.time(),
                ),
                "region_id": region_model.id,
                "event_type_id": event_type_model.id,
                "game_version_platform_id": game_version_platform_model.id,
                "brackets_url": event.event.brackets_url,
                "playlist_url": event.event.playlist_url,
            }
        )

    # DUEL persistence
    def _persist_duel_type(self, duel: NormalizedDuelAggregate):
        return self._get_or_create(
            DuelType,
            name=duel.duel.normal_duel_type_name
        )

    def _persist_team_duels(
        self,
        duels: tuple[NormalizedDuelAggregate, ...],
        event_model: Event,
    ) -> dict[int, tuple[TeamDuel, dict[str, TeamDuelParticipant]]]:
        duels_by_team_sequence: defaultdict[
            int, list[NormalizedDuelAggregate]
        ] = defaultdict(list)

        for duel in duels:
            if duel.duel.is_team_duel:
                sequence = duel.duel.team_duel_sequence_number
                if sequence is None:
                    raise ValueError(
                        f"Team duel sequence missing for duel "
                        f"{duel.duel.normal_duel_sequence_number}"
                    )
                duels_by_team_sequence[sequence].append(duel)

        persisted: dict[
            int, tuple[TeamDuel, dict[str, TeamDuelParticipant]]
        ] = {}

        for sequence, child_duels in duels_by_team_sequence.items():
            team_names = {
                participant.team_name
                for duel in child_duels
                for battle in duel.battles
                for participant in battle.participants
                if participant.team_name
            }
            if len(team_names) != 2:
                raise ValueError(
                    f"Team duel {sequence} must contain exactly two teams; "
                    f"found {sorted(team_names)}"
                )

            team_types = {
                duel.duel.team_duel_type_name for duel in child_duels
            }
            if len(team_types) != 1 or None in team_types:
                raise ValueError(
                    f"Team duel {sequence} has inconsistent team duel types"
                )

            wins_by_team = Counter({name: 0 for name in team_names})
            for child_duel in child_duels:
                if child_duel.winner_team_name not in team_names:
                    raise ValueError(
                        f"Team duel {sequence} has a child duel without a "
                        "valid team winner"
                    )
                wins_by_team[child_duel.winner_team_name] += 1

            max_wins = max(wins_by_team.values())
            winners = [
                name for name, wins in wins_by_team.items()
                if wins == max_wins
            ]
            if len(winners) != 1:
                raise ValueError(
                    f"Team duel {sequence} has tied child duel wins: "
                    f"{dict(wins_by_team)}"
                )

            teams_by_name = {
                name: self._get_or_create(Team, name=name)
                for name in team_names
            }
            team_type = self._get_or_create(
                DuelType,
                name=next(iter(team_types)),
            )
            team_duel = self._persist_team_duel(
                event_model=event_model,
                sequence=sequence,
                duel_type=team_type,
                winner_team=teams_by_name[winners[0]],
            )

            participants_by_name = {}
            ordered_teams = sorted(
                teams_by_name.items(),
                key=lambda item: item[1].id,
            )
            for position, (name, team) in enumerate(ordered_teams, start=1):
                participants_by_name[name] = self._persist_team_duel_participant(
                    team_duel=team_duel,
                    team=team,
                    position=position,
                )

            persisted[sequence] = (team_duel, participants_by_name)

        return persisted

    def _persist_team_duel(
        self,
        *,
        event_model: Event,
        sequence: int,
        duel_type: DuelType,
        winner_team: Team,
    ) -> TeamDuel:
        team_duel = self._get_or_create(
            TeamDuel,
            event_id=event_model.id,
            sequence_number=sequence,
            defaults={
                "duel_type_id": duel_type.id,
                "winner_team_id": winner_team.id,
            },
        )
        team_duel.duel_type_id = duel_type.id
        team_duel.winner_team_id = winner_team.id
        return team_duel

    def _persist_team_duel_participant(
        self,
        *,
        team_duel: TeamDuel,
        team: Team,
        position: int,
    ) -> TeamDuelParticipant:
        participant = self._get_or_create(
            TeamDuelParticipant,
            team_duel_id=team_duel.id,
            team_id=team.id,
            defaults={"position": position},
        )
        participant.position = position
        return participant

    def _persist_country(self, participant: NormalizedParticipant):
        iso_code = _COUNTRY_NAME_ISO_CODE_3166_ALPHA_2_MAP.get(
            participant.country
        )

        if iso_code is None:
            raise ValueError(
                f"ISO code not defined for country: {participant.country}")

        return self._get_or_create(
            Country,
            name=participant.country,
            iso_code=iso_code
        )

    def _persist_player(
        self: LegacyAggregatePersistence,
        participant: NormalizedParticipant,
        country_model: Country
    ):
        canonical = self._normalize_player_name(participant.player_name)

        return self._get_or_create(
            Player,
            canonical_name=canonical,
            defaults={
                "country_id": country_model.id,
                "display_name": participant.player_name
            }
        )

    def _persist_player_alias(
        self: LegacyAggregatePersistence,
        participant: NormalizedParticipant,
        player_model: Player
    ):
        normalized = self._normalize_player_name(participant.player_name)
        return self._get_or_create(
            PlayerAlias,
            player_id=player_model.id,
            normalized_alias=normalized,
            defaults={
                "alias": participant.player_name
            }
        )

    def _persist_team(self: LegacyAggregatePersistence, participant: NormalizedParticipant):
        return self._get_or_create(
            Team,
            name=participant.team_name
        )

    def _persist_character_identity(
        self: LegacyAggregatePersistence,
        participant: NormalizedParticipant,
        game_franchise_model: Franchise
    ):
        return self._get_or_create(
            CharacterIdentity,
            franchise_id=game_franchise_model.id,
            name=participant.character_name
        )

    def _persist_game_character(
        self: LegacyAggregatePersistence,
        character_identity_model: CharacterIdentity,
        game_version_platform_model: GameVersionPlatform
    ):
        return self._get_or_create(
            GameCharacter,
            character_identity_id=character_identity_model.id,
            game_version_platform_id=game_version_platform_model.id
        )

    def _persist_duel(
        self: LegacyAggregatePersistence,
        duel: NormalizedDuelAggregate,
        event_model: Event,
        duel_type_model: DuelType,
        winner_player_model: Player,
        team_duel_model: TeamDuel | None,
    ):
        duel_model = self._get_or_create(
            Duel,
            event_id=event_model.id,
            sequence_number=duel.duel.normal_duel_sequence_number,
            defaults={
                "duel_type_id": duel_type_model.id,
                "team_duel_type_id": None,
                "is_team_duel": False,
                "team_duel_sequence_number": None,
                "video_url": duel.duel.duel_video_url,
                "winner_id": winner_player_model.id,
                "winner_team_id": None,
                "team_duel_id": team_duel_model.id if team_duel_model else None,
            },
        )
        duel_model.team_duel_id = team_duel_model.id if team_duel_model else None
        duel_model.winner_id = winner_player_model.id
        return duel_model

    def _persist_duel_participant(
        self,
        duel_model: Duel,
        player_model: Player,
        team_duel_participant: TeamDuelParticipant | None = None,
    ):
        participant = self._get_or_create(
            DuelParticipant,
            duel_id=duel_model.id,
            player_id=player_model.id,
            defaults={
                "team_duel_participant_id": (
                    team_duel_participant.id if team_duel_participant else None
                )
            },
        )
        participant.team_duel_participant_id = (
            team_duel_participant.id if team_duel_participant else None
        )
        return participant

    # BATTLE persistence
    def _persist_stage(
        self: LegacyAggregatePersistence,
        battle: NormalizedBattleAggregate,
        game_version_platform_model: GameVersionPlatform
    ):
        return (
            self._get_or_create(
                Stage,
                name=battle.battle.stage_name,
                game_version_platform_id=game_version_platform_model.id
            )
        )

    def _persist_battle(
            self: LegacyAggregatePersistence,
            battle: NormalizedBattleAggregate,
            duel_model: Duel,
            stage_model: Stage,
            winner_model: Player,
            loser_model: Player
    ):
        winner_id = winner_model.id if winner_model else None
        loser_id = loser_model.id if loser_model else None

        return self._get_or_create(
            Battle,
            duel_id=duel_model.id,
            sequence_number=battle.battle.battle_sequence_number,
            defaults={
                "stage_id": stage_model.id,
                "winner_id": winner_id,
                "loser_id": loser_id,
                "is_draw": battle.battle.is_draw
            }
        )

    def _persist_battle_participant(
        self: LegacyAggregatePersistence,
        position: int,
        battle_model: Battle,
        player_model: Player,
        game_character_model: GameCharacter,
    ):
        return self._get_or_create(
            BattleParticipant,
            battle_id=battle_model.id,
            position=position,
            defaults={
                "player_id": player_model.id,
                "game_character_id": game_character_model.id,
                "duel_team_id": None,
            }
        )

    # ROUND persistence
    def _persist_round(
        self: LegacyAggregatePersistence,
        round: NormalizedRoundContext,
        battle_model: Battle,
        winner_model: Player,
        loser_model: Player
    ):
        winner_id = winner_model.id if winner_model else None
        loser_id = loser_model.id if loser_model else None

        return self._get_or_create(
            Round,
            battle_id=battle_model.id,
            sequence_number=round.round_sequence_number,
            defaults={
                "winner_id": winner_id,
                "loser_id": loser_id,
                "is_draw": round.is_draw
            }
        )

    def _persist_round_result(
        self: LegacyAggregatePersistence,
        result_code: str,
        round_model: Round,
        player_model: Player,
    ):
        return self._get_or_create(
            RoundResult,
            round_id=round_model.id,
            player_id=player_model.id,
            defaults={
                "result_code": result_code
            }
        )
