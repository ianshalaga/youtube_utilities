# Relaciones del modelo de ranking

## Season, event y contexto

- Una `Season` contiene cero o muchos `Event`; cada `Event` pertenece a una
  `Season`.
- Cada `Event` tiene fecha, `EventType`, `Region` y una combinación
  `GameVersionPlatform`.
- `GameVersionPlatform` relaciona un `Game`, una `Platform` y una versión.
- Un `Game` pertenece a una `Franchise`.
- `Event` contiene duelos individuales y duelos de equipos.

## Duelos individuales y de equipos

- Un `Event` contiene cero o muchos `TeamDuel`; cada `TeamDuel` pertenece a un
  único `Event`.
- Un `TeamDuel` tiene un tipo (`DuelType`), dos
  `TeamDuelParticipant` y un ganador (`Team`).
- Cada `TeamDuelParticipant` asocia exactamente un `Team` al `TeamDuel` y
  tiene una posición lógica única dentro de ese duelo.
- Un `TeamDuel` contiene uno o más `Duel` individuales.
- Un `Duel` individual pertenece a un `Event` y puede pertenecer a cero o un
  `TeamDuel`.
- Cada `Duel` tiene un tipo (`DuelType`), exactamente dos
  `DuelParticipant` y un ganador (`Player`).
- Un `DuelParticipant` enlaza un `Player` con su `Duel`. Si el duelo tiene
  padre `TeamDuel`, enlaza también con el `TeamDuelParticipant` que representa.
- Los dos participantes del duelo individual deben representar equipos
  distintos cuando el duelo pertenece a un `TeamDuel`.

## Batallas y rounds

- Un `Duel` contiene una o más `Battle`; cada `Battle` pertenece a un único
  `Duel`.
- Cada `Battle` tiene exactamente dos `BattleParticipant` en posiciones 1 y 2.
- Cada `BattleParticipant` relaciona un `Player` con un `GameCharacter`.
- Una `Battle` contiene uno o más `Round`; cada `Round` pertenece a una
  `Battle`.
- Cada `Round` tiene exactamente dos `RoundResult`, uno por player.
- Un `RoundResult` almacena el código de resultado original de ese player.

## Catálogos e identidad

- Un `Player` pertenece a un `Country` y puede tener aliases y cuentas
  sociales.
- Un `CharacterIdentity` pertenece a una `Franchise` y puede tener varias
  instancias `GameCharacter`.
- Cada `GameCharacter` pertenece a una `GameVersionPlatform` y se utiliza en
  `BattleParticipant`.
- Cada `Stage` pertenece a una `GameVersionPlatform` y puede utilizarse en
  muchas battles.

## Invariantes de resultado

- Una `Battle` puede ganar, perder o empatar.
- Un `Duel` individual siempre tiene un ganador único.
- Un `TeamDuel` siempre tiene un ganador único.
- El ganador de `Duel` se infiere de las battles ganadas; los empates no suman
  victorias.
- El ganador de `TeamDuel` se infiere de los `Duel` hijos ganados.
- Los empates en `Duel` o `TeamDuel` hacen fallar la carga; no se persisten
  como resultado competitivo válido.

## Filtros derivados de relaciones

Season, event, fecha, tipo de evento, región, juego, franquicia, plataforma y
versión se resuelven desde `Event`. Los tipos de duelo individual y de equipo
se filtran en sus respectivas tablas. Players, teams, personajes, escenarios,
resultados de rounds y batallas se filtran desde las tablas participantes y
resultados asociadas. El país corresponde al atributo de los players; el modelo
no asigna país propio a un team.
