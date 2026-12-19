# Modelos del sistema de ranking

Este documento resume el modelo relacional utilizado por
`services/ranking/storage/models/`. La jerarquía competitiva es:

```text
Season → Event → TeamDuel → Duel → Battle → Round → RoundResult
                    Event → Duel (independiente) → Battle → Round → RoundResult
```

## Competición

- **Season** agrupa eventos en un período.
- **Event** define fecha, tipo, región, juego, plataforma y versión.
- **TeamDuel** representa un enfrentamiento de equipos y registra su tipo,
  secuencia, equipos participantes y ganador.
- **Duel** representa exclusivamente un enfrentamiento entre dos jugadores.
  Su relación opcional con `TeamDuel` permite que sea independiente o hijo de
  un duelo de equipos.
- **DuelParticipant** asocia cada player al duelo individual y, cuando
  corresponde, al lado/equipo que representa en el `TeamDuel`.
- **TeamDuelParticipant** registra un equipo y su posición lógica en el duelo
  de equipos. La posición no indica P1/P2 de las batallas.
- **Battle** registra el enfrentamiento entre dos players y puede ser empate.
- **BattleParticipant** asocia cada player y posición con su `GameCharacter`.
- **Round** registra la resolución estructural de un round.
- **RoundResult** guarda el código de resultado de cada player en el round.

## Dominio y contexto

`Player`, `Team`, `Country`, `Region`, `EventType`, `DuelType`, `Franchise`,
`Game`, `Platform`, `GameVersionPlatform`, `CharacterIdentity`,
`GameCharacter` y `Stage` aportan identidad o contexto a los registros
competitivos. Un `PlayerCharacter` de ranking no es una tabla independiente:
es la agrupación de un player con el personaje de juego usado en sus batallas.

`RankingDraft` almacena temporalmente el borrador JSON de un evento preparado
desde la interfaz web. No forma parte de los resultados competitivos. Se
elimina dentro de la transacción que confirma una carga correcta y se conserva
si la validación o la persistencia fallan.

## Ganadores y validaciones

- Una battle empatada almacena `is_draw = true` y no tiene ganador ni perdedor.
- Un `Duel` individual y un `TeamDuel` tienen ganador único. El cargador
  calcula el ganador antes de confirmar la transacción y rechaza empates.
- El ganador individual se determina por la mayoría de battles ganadas; los
  empates de battle no cuentan como victoria.
- El ganador de equipo se determina por la mayoría de duelos individuales
  hijos ganados.
- Los cargadores validan que los participantes, la relación con el team padre,
  los resultados y la secuencia sean coherentes.

## Compatibilidad pendiente de retirar

El ORM todavía registra las tablas `DuelTeam` y `DuelTeamMember`, la columna
`BattleParticipant.duel_team_id` y campos antiguos de equipo en `Duel`. Los
cargadores adaptados no escriben esas relaciones: usan `TeamDuel`,
`TeamDuelParticipant` y `DuelParticipant.team_duel_participant_id`. Esos
elementos antiguos permanecen por consumidores de ranking que aún deben
adaptarse; no forman parte de la jerarquía lógica definida aquí.

La creación de tablas con `Base.metadata.create_all()` no altera tablas de una
base ya existente. La interfaz usa una copia de pruebas del histórico legacy;
su ruta se configura mediante `RANKING_DB_PATH`. No se define una migración de
los datos anteriores.
