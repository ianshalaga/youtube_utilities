# Modelo y arquitectura del sistema de ranking

## Propósito

El modelo conserva resultados competitivos verificables y su contexto para
permitir auditoría, filtros y recálculos posteriores. El modelo no persiste un
ranking calculado como sustituto de los resultados originales.

## Jerarquía temporal y competitiva

```text
Season → Event → TeamDuel → Duel → Battle → Round → RoundResult
                    Event → Duel independiente → Battle → Round → RoundResult
```

`Duel` representa siempre el enfrentamiento individual entre dos players. Un
duelo individual puede ser independiente o pertenecer a un `TeamDuel`. Un
`TeamDuel` agrupa varios duelos individuales entre miembros de los dos equipos
participantes.

## Cuatro entidades de ranking

- **Player:** ranking principal por duelos individuales; también puede
  consultarse por batallas.
- **Team:** ranking por duelos de equipos.
- **Character:** ranking por batallas en las que se utilizó el personaje.
- **PlayerCharacter:** ranking por batallas de una combinación player-personaje.

Los empates solo son válidos en `Battle`. Un `Duel` individual tiene un
ganador por mayoría de battles ganadas; un `TeamDuel`, por mayoría de duelos
individuales hijos ganados. En caso de empate o datos insuficientes para
resolver cualquiera de esos niveles, el cargador aborta la transacción.

## Datos de origen y resultados derivados

Se conservan los códigos de resultado de cada player en cada round. Desde ellos
se derivan el resultado de battle, el ganador del duelo individual y el
ganador del duelo de equipos. Esas derivaciones son repetibles y deben poder
verificarse contra las filas de origen.

El CSV legacy contiene una battle por fila con columnas de rounds. El CSV v2
contiene un round por fila y repite las claves/contexto necesarios. Ambos
formatos terminan en los mismos modelos relacionales.

## Contexto consultable

El modelo relaciona resultados con season, event, fecha, tipo de evento,
región, juego, franquicia, plataforma, versión, tipos de duelo, players,
teams, personajes, escenarios y países de los players. La documentación de
filtros y las unidades contadas por entidad está en
[`ranking_system.md`](ranking_system.md).

## Estado de implementación

Los cargadores legacy y v2 están adaptados para persistir esta jerarquía. El
archivo legacy se cargó en `sse.db`: 2 seasons, 28 events, 23 team duels, 393
duelos individuales, 1.105 battles y 4.432 rounds. El cálculo de puntuaciones
y la interfaz web de auditoría todavía no están conectados a estos modelos. La
futura interfaz debe delegar la consulta y la selección de campos a casos de
uso de aplicación y servicios, con filtros de catálogo alimentados desde la
base de datos.

El ORM conserva tablas y columnas de la representación anterior de los equipos
(`DuelTeam`, `DuelTeamMember`, `BattleParticipant.duel_team_id` y campos de
equipo en `Duel`). Los cargadores nuevos no las usan. Se retirarán cuando se
adapten los consumidores de consultas/ranking que todavía dependen de ellas.
