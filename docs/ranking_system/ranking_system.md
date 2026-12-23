# Sistema de ranking

## Alcance y estado

Este documento define las entidades competitivas, la jerarquía de resultados,
los modos de ranking y los filtros que debe ofrecer el sistema. Describe el
contrato de datos acordado y el estado actual de sus interfaces. El cálculo de
ranking sigue pendiente.

La versión actual del contrato es **1.6**. Los cargadores legacy y v2 persisten
datos en la jerarquía descrita abajo; la carga legacy se conserva en `sse.db`.
Ranking System ofrece un inspector web y una primera versión del cargador
humano, que trabaja contra una copia de pruebas de esa base. El cálculo de
ranking queda para una etapa posterior.

## 1. Entidades rankeables y granularidad

El sistema expone cuatro entidades competitivas y tres modos de ranking:

| Entidad | Modo principal | Unidad contada | Modo adicional |
|---|---|---|---|
| Player | Duelos entre jugadores | Cada duelo individual en que participa, incluso si es hijo de un duelo de equipos | Ranking por batallas |
| Team | Duelos de equipos | Cada duelo de equipos una sola vez | — |
| Character | Batallas | Cada batalla en que se utiliza el personaje | — |
| PlayerCharacter | Batallas | Cada batalla de esa combinación jugador-personaje | — |

`PlayerCharacter` es la combinación de un `Player` y un `GameCharacter` usado
por ese jugador. `Character` se identifica por `GameCharacter`, es decir, por
una identidad de personaje dentro de una versión/plataforma de juego.

El ranking principal de players es por duelos. El ranking de batallas para
players es un modo distinto y no sustituye al modo por duelos.

## 2. Jerarquía competitiva

```text
Season → Event → TeamDuel → Duel (entre jugadores) → Battle → Round → RoundResult
                    └───────────────┘
Event → Duel (entre jugadores sin equipo) → Battle → Round → RoundResult
```

- Un `Event` puede contener duelos individuales independientes y duelos de
  equipos.
- Un `TeamDuel` enfrenta exactamente a dos equipos y contiene uno o más
  `Duel` individuales.
- Cada `Duel` representa un enfrentamiento entre exactamente dos players. Su
  relación con `TeamDuel` es opcional: si no tiene padre, es un duelo
  individual independiente.
- Cada `Duel` contiene una o más batallas.
- Cada `Battle` enfrenta exactamente a dos players y contiene uno o más rounds.
- Cada `Round` tiene dos resultados, uno por player.

## 3. Resultados y ganadores

### Round y batalla

Un round puede terminar en victoria, derrota o empate. Sus códigos (`W`, `PW`,
`LB`, `LY`, `PL`, `D`) conservan el resultado desde la perspectiva de cada
player. El cargador valida la pareja de resultados y conserva ambos valores.

Una batalla puede terminar en victoria, derrota o empate. El ganador de la
batalla se determina por la cantidad de rounds ganados; si ambos players ganan
la misma cantidad de rounds, la batalla es un empate. Los empates de batalla
son válidos y no deciden el ganador del duelo individual ni del duelo de
equipos.

### Duelo individual entre players

Todo duelo individual tiene exactamente dos players y un ganador único. Se
determina por la cantidad de batallas ganadas; las batallas empatadas no suman
victorias para ninguno. No existen empates de duelo individual. Si una carga
produce un empate o no permite determinar un ganador, debe rechazarse y
revertirse.

### Duelo de equipos

Todo duelo de equipos tiene exactamente dos equipos y uno o más duelos
individuales hijos. Gana el equipo cuyos integrantes ganan más duelos
individuales hijos. No existen empates de duelos de equipos. Si una carga
produce un empate o no permite determinar un ganador, debe rechazarse y
revertirse.

Los players pueden cambiar de posición entre batallas. Su equipo se obtiene de
la participación del player en el duelo de equipos, no de la posición P1/P2 de
una batalla.

## 4. Filtros competitivos

Los filtros definen el conjunto de datos antes de agregar resultados. Las
opciones discretas deben obtenerse de la base de datos; la interfaz no debe
pedir al usuario que escriba nombres o tipos conocidos. El filtro por fecha se
presenta como intervalo de fechas, porque un desplegable de cada fecha no es
práctico.

| Filtro | Dato de origen | Alcance |
|---|---|---|
| Season | `Season.name` | Todos los modos |
| Event | `Event.name` | Todos los modos |
| Fecha del event | `Event.event_date` | Todos los modos; intervalo desde/hasta |
| Tipo de event | `EventType.name` | Todos los modos |
| Región | `Region.name` | Todos los modos |
| Juego | `Game.name` | Todos los modos |
| Franquicia | `Franchise.name` | Todos los modos |
| Plataforma | `Platform.name` | Todos los modos |
| Versión | `GameVersionPlatform.version` | Todos los modos |
| Tipo de duelo individual | `DuelType` relacionado con `Duel` | Duelos, batallas y sus rankings descendientes |
| Tipo de duelo de equipos | `DuelType` relacionado con `TeamDuel` | Duelos de equipos y sus duelos/batallas hijos |
| Player | Participantes de `Duel`, `Battle` o `RoundResult` | Todos los modos |
| Team | Participantes de `TeamDuel` y asociación del player | Todos los modos que incluyan contexto de equipo |
| Character | `CharacterIdentity` / `GameCharacter` en `BattleParticipant` | Batallas y sus rankings |
| Stage | `Stage` de `Battle` | Batallas y sus rankings |
| País del player | `Player.country` | Filtra por los players participantes |
| Resultado de battle | Ganador, perdedor o empate | Batallas y sus rankings |
| Resultado de round | `RoundResult.result_code` | Batallas y sus rankings |

Un team no tiene un país propio en el modelo. El filtro de país se refiere al
país de los players participantes; no debe interpretarse como nacionalidad del
team. En un ranking de teams, se incluye un team cuando uno de sus players
participantes en el duelo de equipos coincide con el país seleccionado; no se
filtra por el país de los jugadores rivales.

Los filtros de tipo de duelo individual y de equipo son distintos aunque ambos
utilicen el catálogo `DuelType`. `TeamDuel` determina el tipo de enfrentamiento
de equipos; `Duel` determina el formato del enfrentamiento individual, por
ejemplo FT2 o FT3.

## 5. Presentación del control de datos

La futura aplicación web de ranking debe permitir:

- Listar las batallas persistidas y mostrar sus rounds, participantes,
  personajes, escenario y contexto de evento/duelo.
- Filtrar con desplegables alimentados por valores existentes en la base de
  datos; permitir selección múltiple cuando sea útil.
- Filtrar la fecha del evento mediante un rango de fechas.
- Ordenar por las columnas mostradas.
- Seleccionar qué columnas mostrar.

Los nombres, tipos, entidades participantes, resultados y contexto son buenos
filtros categóricos. Los números de secuencia, posiciones, URLs, UUID y valores
de orden son campos de presentación/ordenación y no necesitan desplegables de
filtro. La selección de columnas debe variar según el modo de ranking o el
listado de batallas.

El inspector web y la carga humana están disponibles como módulos de Ranking
System. El inspector consulta la base original `sse.db` y muestra una fila por
battle. La columna de rounds representa puntos con círculos SVG: un espacio por
punto objetivo, rellenos para los puntos obtenidos por rounds ganados o
empatados y vacíos para los restantes; los del primer player se ordenan de
afuera hacia el centro y los del segundo del centro hacia afuera. Como el modelo
no persiste el máximo configurado, el inspector lo infiere del mayor round
registrado en el evento. Si ningún battle llega al máximo configurado, la
cantidad de espacios puede quedar infravalorada. La carga mantiene sus
borradores en la base configurada para el servicio. La orquestación reside en
`applications/ranking_system`; Django actúa como adaptador de presentación.

## 6. Formatos de entrada

### Legacy

- Una fila representa una batalla.
- Las columnas `r1_p1` … `r5_p2` describen sus rounds; `0` representa una
  posición sin round jugado.
- `duel` identifica el duelo individual dentro del evento.
- `team_duel` identifica el duelo de equipos padre y agrupa varios valores de
  `duel`.
- `p1_team` y `p2_team` asignan a los jugadores a equipos; `t_duel_type` es el
  formato del duelo de equipos.
- El cargador infiere resultados de battle, duelo individual y duelo de
  equipos siguiendo las reglas de la sección 3.

### V2

- Una fila representa un round.
- Cada fila repite el contexto necesario para identificar season, event,
  duelo individual, battle, jugadores, personajes y round.
- Cada fila declara `round_winner`, `battle_winner` y `duel_winner`; en rounds
  empatados, `round_winner` usa `DRAW`.
- Para un duelo de equipos, cada fila declara además `team_duel_order`,
  `team_duel_type`, `team_duel_winner`, `p1_team` y `p2_team`.
- El cargador agrupa las filas, calcula ganadores desde los resultados y valida
  que coincidan con los valores explícitos declarados.
- El editor de carga usa un máximo común de rounds por batalla y no exporta las
  posiciones que no se jugaron.

Ambos cargadores escriben los mismos modelos relacionales. La diferencia de
formato no cambia la jerarquía de destino.

## 7. Carga humana

La aplicación presenta tarjetas para el inspector y el cargador. El cargador
crea un borrador por evento, permite organizar duelos, duelos de equipos,
batallas y rounds, y ofrece autocompletado con valores ya presentes sin
bloquear la escritura de valores nuevos. La carga final valida el evento y
persiste todos sus datos en una transacción; si falla, el borrador se conserva.
Tras una carga correcta, el borrador se elimina dentro de la misma transacción.
En esta etapa, el destino es una copia de prueba de `sse.db`, seleccionable con
`RANKING_DB_PATH`; la base legacy original no recibe las cargas de prueba.

## 8. Estado de cálculo

Los modos de ranking y sus unidades están definidos en este documento. La
implementación actual del cálculo no está conectada de extremo a extremo con
estos modelos y necesita una etapa posterior. Las fórmulas históricas de
score/rating no se consideran aquí un contrato ejecutable hasta que se
reconcilien con el motor y se validen con datos.
