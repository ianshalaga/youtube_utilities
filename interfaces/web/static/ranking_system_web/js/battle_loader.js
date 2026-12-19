(() => {
    const root = document.getElementById("battle-loader-editor");
    const form = document.getElementById("battle-loader-form");
    const payloadField = document.getElementById("draft-payload");
    const actionField = document.getElementById("draft-action");
    const stateNode = document.getElementById("draft-initial-state");
    const gameRelationsNode = document.getElementById("ranking-game-relations");
    const countryRelationsNode = document.getElementById("ranking-country-relations");
    if (!root || !form || !payloadField || !actionField || !stateNode) return;

    const state = JSON.parse(stateNode.textContent);
    const gameRelations = gameRelationsNode ? JSON.parse(gameRelationsNode.textContent) : {franchises: {}, games: {}};
    const countryRelations = countryRelationsNode ? JSON.parse(countryRelationsNode.textContent) : {by_name: {}, by_iso: {}};
    const allGameSuggestions = [...(document.getElementById("opt-games")?.options || [])].map((option) => option.value);
    const allVersionSuggestions = [...(document.getElementById("opt-versions")?.options || [])].map((option) => option.value);
    state.event ||= {};
    state.duels ||= [];
    state.team_duels ||= [];
    state.maximum_rounds = Number(state.maximum_rounds || 5);
    let inferredVersion = "";
    const inferredCountryValues = new WeakMap();

    const esc = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);

    function getPath(path) {
        return path.split(".").reduce((value, part) => value?.[part], state);
    }

    function setPath(path, value) {
        const parts = path.split(".");
        const key = parts.pop();
        const target = parts.reduce((object, part) => object[part], state);
        target[key] = value;
    }

    function allDuels() {
        return [...state.duels, ...state.team_duels.flatMap((teamDuel) => teamDuel.duels || [])];
    }

    function reindexDuels() {
        allDuels().forEach((duel, index) => { duel.order = index + 1; });
    }

    function reindexTeamDuels() {
        state.team_duels.forEach((teamDuel, index) => { teamDuel.order = index + 1; });
    }

    function nextDuelOrder() {
        return Math.max(0, ...allDuels().map((duel) => Number(duel.order) || 0)) + 1;
    }

    function updateCountryPair(path) {
        const match = path.match(/^(.*\.players\.\d+)\.(country|country_iso)$/);
        if (!match) return;
        const player = getPath(match[1]);
        if (!player) return;
        const inferred = inferredCountryValues.get(player) || {};
        if (match[2] === "country") {
            const country = countryRelations.by_name[String(player.country || "").trim().toLocaleLowerCase()];
            if (country) {
                player.country = country.name;
                player.country_iso = country.iso_code;
                inferredCountryValues.set(player, {name: country.name, iso: country.iso_code});
            } else {
                if (inferred.iso && player.country_iso === inferred.iso) player.country_iso = "";
                inferredCountryValues.delete(player);
            }
        } else {
            const country = countryRelations.by_iso[String(player.country_iso || "").trim().toLocaleLowerCase()];
            if (country) {
                player.country = country.name;
                player.country_iso = country.iso_code;
                inferredCountryValues.set(player, {name: country.name, iso: country.iso_code});
            } else {
                if (inferred.name && player.country === inferred.name) player.country = "";
                inferredCountryValues.delete(player);
            }
        }
        const countryInput = root.querySelector(`[data-path="${match[1]}.country"]`);
        const isoInput = root.querySelector(`[data-path="${match[1]}.country_iso"]`);
        if (countryInput) countryInput.value = player.country || "";
        if (isoInput) isoInput.value = player.country_iso || "";
    }

    function findFranchise(name) {
        const key = Object.keys(gameRelations.franchises || {}).find(
            (candidate) => candidate.toLocaleLowerCase() === String(name || "").trim().toLocaleLowerCase(),
        );
        return key ? gameRelations.franchises[key] : null;
    }

    function replaceDatalist(id, values) {
        const datalist = document.getElementById(id);
        if (!datalist) return;
        datalist.replaceChildren(...[...new Set(values)].map((value) => {
            const option = document.createElement("option");
            option.value = value;
            return option;
        }));
    }

    function updateGameSuggestions() {
        const franchise = state.event.franchise || "";
        const franchiseEntry = findFranchise(franchise);
        if (franchiseEntry) {
            replaceDatalist("opt-games", franchiseEntry.games);
        } else if (!franchise) {
            replaceDatalist("opt-games", allGameSuggestions);
        } else {
            replaceDatalist("opt-games", []);
        }
    }

    function updateGameDependencies() {
        const gameName = String(state.event.game || "").trim();
        const entry = gameRelations.games?.[gameName.toLocaleLowerCase()];
        if (!gameName) {
            const versionInput = root.querySelector('[data-path="event.version"]');
            if (inferredVersion && state.event.version === inferredVersion) {
                state.event.version = "";
                if (versionInput) versionInput.value = "";
            }
            inferredVersion = "";
            replaceDatalist("opt-versions", allVersionSuggestions);
            updateGameSuggestions();
            return;
        }
        const currentFranchise = String(state.event.franchise || "").toLocaleLowerCase();
        const selectedFranchise = entry?.franchises.find(
            (franchise) => franchise.toLocaleLowerCase() === currentFranchise,
        ) || (entry?.franchises.length === 1 ? entry.franchises[0] : null);
        if (!entry || !selectedFranchise) {
            const versionInput = root.querySelector('[data-path="event.version"]');
            if (inferredVersion && state.event.version === inferredVersion) {
                state.event.version = "";
                if (versionInput) versionInput.value = "";
            }
            inferredVersion = "";
            replaceDatalist("opt-versions", []);
            updateGameSuggestions();
            return;
        }

        const franchise = selectedFranchise;
        if (state.event.franchise !== franchise) {
            state.event.franchise = franchise;
            const franchiseInput = root.querySelector('[data-path="event.franchise"]');
            if (franchiseInput) franchiseInput.value = franchise;
        }
        updateGameSuggestions();
        replaceDatalist("opt-versions", entry.versions);

        const versionInput = root.querySelector('[data-path="event.version"]');
        if (inferredVersion && state.event.version === inferredVersion && !entry.versions.includes(inferredVersion)) {
            state.event.version = "";
            if (versionInput) versionInput.value = "";
            inferredVersion = "";
        }
        if (!state.event.version && entry.versions.length === 1) {
            inferredVersion = entry.versions[0];
            state.event.version = inferredVersion;
            if (versionInput) versionInput.value = inferredVersion;
        }
    }

    function applyFranchiseSelection() {
        const franchiseEntry = findFranchise(state.event.franchise);
        const selectedFranchise = String(state.event.franchise || "").trim();
        const gameName = String(state.event.game || "").trim();
        const gameEntry = gameRelations.games?.[gameName.toLocaleLowerCase()];
        if (gameEntry && selectedFranchise && !gameEntry.franchises.some(
            (franchise) => franchise.toLocaleLowerCase() === selectedFranchise.toLocaleLowerCase(),
        )) {
            state.event.game = "";
            state.event.version = "";
            const gameInput = root.querySelector('[data-path="event.game"]');
            const versionInput = root.querySelector('[data-path="event.version"]');
            if (gameInput) gameInput.value = "";
            if (versionInput) versionInput.value = "";
            inferredVersion = "";
        }
        updateGameSuggestions();
        if (!selectedFranchise && gameName) updateGameDependencies();
    }

    function input(path, label, {list = "", type = "text", value = "", min = "", className = ""} = {}) {
        const current = getPath(path) ?? value;
        return `<label class="form-group ${esc(className)}"><span>${esc(label)}</span><input type="${type}" data-path="${esc(path)}" value="${esc(current)}" ${list ? `list="${esc(list)}"` : ""} ${min ? `min="${esc(min)}"` : ""}></label>`;
    }

    function select(path, label, choices, current = "") {
        const value = getPath(path) ?? current;
        return `<label class="form-group"><span>${esc(label)}</span><select data-path="${esc(path)}">${choices.map(([key, text]) => `<option value="${esc(key)}" ${String(value) === String(key) ? "selected" : ""}>${esc(text)}</option>`).join("")}</select></label>`;
    }

    function newDuel(order, withTeams = false) {
        return {
            order,
            type: "",
            video: "",
            players: [
                {name: "", country: "", team: withTeams ? "" : ""},
                {name: "", country: "", team: withTeams ? "" : ""},
            ],
            battles: [newBattle()],
        };
    }

    function newBattle() {
        return {stage: "", characters: ["", ""], rounds: Array(state.maximum_rounds).fill(0).map(() => ({p1: "", p2: ""}))};
    }

    function normalizeRounds() {
        const allDuels = [
            ...state.duels,
            ...state.team_duels.flatMap((teamDuel) => teamDuel.duels || []),
        ];
        for (const duel of allDuels) {
            duel.players ||= [{name: "", country: "", team: ""}, {name: "", country: "", team: ""}];
            duel.battles ||= [newBattle()];
            for (const battle of duel.battles) {
                battle.characters ||= ["", ""];
                battle.rounds ||= [];
                while (battle.rounds.length < state.maximum_rounds) battle.rounds.push({p1: "", p2: ""});
                battle.rounds.length = state.maximum_rounds;
            }
        }
    }

    function roundWinner(round, duel) {
        const p1 = round.p1 || "", p2 = round.p2 || "";
        if (!p1 || !p2) return "Pendiente";
        if (p1 === "D" && p2 === "D") return "Empate";
        if (["W", "PW"].includes(p1)) return duel.players[0].name || "Jugador 1";
        if (["W", "PW"].includes(p2)) return duel.players[1].name || "Jugador 2";
        return "Inválido";
    }

    function battleResult(battle, duel) {
        const counts = [0, 0];
        const target = Math.floor((state.maximum_rounds || 1) / 2) + 1;
        const rounds = battle.rounds || [];
        const names = [duel.players[0].name || "Jugador 1", duel.players[1].name || "Jugador 2"];
        for (let index = 0; index < rounds.length; index += 1) {
            const result = roundWinner(rounds[index], duel);
            if (result === "Pendiente" || result === "Inválido") break;
            if (result === "Empate") {
                counts[0] += 1;
                counts[1] += 1;
            } else if (result === names[0]) counts[0] += 1;
            else if (result === names[1]) counts[1] += 1;
            if (counts[0] >= target || counts[1] >= target) {
                const winner = counts[0] >= target && counts[1] >= target
                    ? "Empate"
                    : counts[0] >= target ? (duel.players[0].name || "Jugador 1") : (duel.players[1].name || "Jugador 2");
                return {winner, completedAt: index};
            }
        }
        const played = rounds.filter((round) => round.p1 && round.p2).length;
        if (played === state.maximum_rounds) {
            const winner = counts[0] === counts[1]
                ? "Empate"
                : counts[0] > counts[1] ? (duel.players[0].name || "Jugador 1") : (duel.players[1].name || "Jugador 2");
            return {winner, completedAt: rounds.length - 1};
        }
        return {winner: "Pendiente", completedAt: null};
    }

    function battleWinner(battle, duel) {
        return battleResult(battle, duel).winner;
    }

    function duelWinner(duel) {
        const counts = [0, 0];
        const names = [duel.players[0].name || "Jugador 1", duel.players[1].name || "Jugador 2"];
        for (const battle of duel.battles || []) {
            const winner = battleWinner(battle, duel);
            if (winner === names[0]) counts[0] += 1;
            else if (winner === names[1]) counts[1] += 1;
        }
        if (counts[0] === counts[1]) return counts[0] === 0 ? "Pendiente" : "Duelo empatado (inválido)";
        return counts[0] > counts[1] ? (duel.players[0].name || "Jugador 1") : (duel.players[1].name || "Jugador 2");
    }

    function teamWinner(teamDuel) {
        const counts = {[teamDuel.team_1]: 0, [teamDuel.team_2]: 0};
        for (const duel of teamDuel.duels || []) {
            const winner = duelWinner(duel);
            const player = duel.players?.find((item) => item.name === winner);
            if (player?.team in counts) counts[player.team] += 1;
        }
        const values = Object.entries(counts);
        if (!teamDuel.team_1 || !teamDuel.team_2
            || teamDuel.team_1.trim().toLocaleLowerCase() === teamDuel.team_2.trim().toLocaleLowerCase()
            || values[0][1] === values[1][1]) {
            return values.some((entry) => entry[1] > 0) ? "Duelo de equipos empatado (inválido)" : "Pendiente";
        }
        return values[0][1] > values[1][1] ? values[0][0] : values[1][0];
    }

    function derived(path, label, value) {
        return `<div class="ranking-derived"><span>${esc(label)}</span><strong data-derived-path="${esc(path)}">${esc(value)}</strong></div>`;
    }

    function winnerIndicator(path, value) {
        return `<div class="ranking-card-winner"><span>Ganador</span><strong data-derived-path="${esc(path)}">${esc(value)}</strong></div>`;
    }

    function renderPlayer(duel, duelPath, side, teams) {
        const player = duel.players[side];
        const path = `${duelPath}.players.${side}`;
        const teamControl = teams
            ? input(`${path}.team`, `Equipo del jugador ${side + 1}`, {list: "opt-teams"})
            : "";
        return `<div class="ranking-player-card"><h4>Jugador ${side + 1}</h4><div class="ranking-player-fields ${teams ? "ranking-player-fields-team" : ""}">${input(`${path}.name`, "Jugador", {list: "opt-players"})}${input(`${path}.country`, "País", {list: "opt-countries"})}${input(`${path}.country_iso`, "ISO de país (opcional)", {list: "opt-country-codes", className: "ranking-country-iso"})}${teamControl}</div></div>`;
    }

    function renderBattle(duel, duelPath, battleIndex) {
        const battle = duel.battles[battleIndex];
        const path = `${duelPath}.battles.${battleIndex}`;
        const outcome = battleResult(battle, duel);
        const roundHeader = `<div class="ranking-round-header"><span>Round</span><span>${esc(duel.players[0].name || "Jugador 1")}</span><span aria-hidden="true"></span><span>${esc(duel.players[1].name || "Jugador 2")}</span></div>`;
        const rounds = battle.rounds.map((round, roundIndex) => {
            const p1Path = `${path}.rounds.${roundIndex}.p1`;
            const p2Path = `${path}.rounds.${roundIndex}.p2`;
            const loaded = Boolean(round.p1 && round.p2);
            return `<div class="ranking-round-row" data-round-index="${roundIndex}" data-round-loaded="${loaded}"><span class="ranking-round-number">${roundIndex + 1}</span>${roundSelect(p1Path, p2Path, round.p1)}<button type="button" class="ranking-round-reset" data-reset-round="${path}.rounds.${roundIndex}" aria-label="Restablecer resultados del round ${roundIndex + 1}" title="Restablecer resultados"><svg class="ui-icon ui-icon-refresh" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><use href="${esc(document.body.dataset.iconSprite)}#icon-refresh"></use></svg><span>Restablecer</span></button>${roundSelect(p2Path, p1Path, round.p2)}</div>`;
        }).join("");
        return `<article class="ranking-battle-card"><div class="ranking-card-heading ranking-battle-heading"><h4>Batalla ${battleIndex + 1}</h4>${winnerIndicator(`${path}.winner`, outcome.winner)}<button type="button" class="ranking-remove-button" data-remove-battle="${duelPath}" data-index="${battleIndex}">Quitar batalla</button></div><div class="ranking-battle-characters">${input(`${path}.characters.0`, `Personaje de ${duel.players[0].name || "Jugador 1"}`, {list: "opt-characters"})}${input(`${path}.characters.1`, `Personaje de ${duel.players[1].name || "Jugador 2"}`, {list: "opt-characters"})}</div>${roundHeader}<div class="ranking-round-list" data-battle-rounds="${path}">${rounds}</div><div class="ranking-battle-stage">${input(`${path}.stage`, "Escenario", {list: "opt-stages"})}</div></article>`;
    }

    function roundSelect(path, pairPath, current) {
        const choices = [["", "Sin jugar"], ["PW", "PW"], ["PL", "PL"], ["W", "W"], ["LB", "LB"], ["LY", "LY"], ["D", "D"]];
        return `<select class="ranking-round-select" data-path="${esc(path)}" data-round-result="1" data-pair-path="${esc(pairPath)}" aria-label="Resultado de round">${choices.map(([value, label]) => `<option value="${value}" ${current === value ? "selected" : ""}>${label}</option>`).join("")}</select>`;
    }

    function renderDuel(duel, path, teams = null) {
        duel.players ||= [{name: "", country: "", team: ""}, {name: "", country: "", team: ""}];
        duel.battles ||= [newBattle()];
        const battles = duel.battles.map((_, index) => renderBattle(duel, path, index)).join("");
        return `<section class="ranking-duel-card"><div class="ranking-card-heading ranking-duel-heading"><h3>Duelo ${esc(duel.order || "")}</h3>${winnerIndicator(`${path}.winner`, duelWinner(duel))}<button type="button" class="ranking-remove-button" data-remove-duel="${path}">Quitar duelo</button></div><div class="ranking-duel-meta ranking-duel-header-fields">${input(`${path}.order`, "Orden del duelo", {type: "number", min: "1"})}${input(`${path}.type`, "Tipo de duelo", {list: "opt-duel-types"})}${input(`${path}.video`, "URL de vídeo (opcional)", {className: "ranking-duel-video"})}</div><div class="ranking-player-grid">${renderPlayer(duel, path, 0, teams)}${renderPlayer(duel, path, 1, teams)}</div><div class="ranking-battle-list">${battles}</div><button type="button" class="ranking-secondary-button" data-add-battle="${path}">Añadir batalla</button></section>`;
    }

    function renderTeamDuel(teamDuel, index) {
        const path = `team_duels.${index}`;
        teamDuel.duels ||= [];
        const teams = [teamDuel.team_1, teamDuel.team_2];
        return `<section class="ranking-team-duel-card"><div class="ranking-card-heading"><h3>Duelo de equipos ${esc(teamDuel.order || "")}</h3><button type="button" class="ranking-remove-button" data-remove-team-duel="${index}">Quitar duelo de equipos</button></div><div class="ranking-duel-meta">${input(`${path}.order`, "Orden", {type: "number", min: "1"})}${input(`${path}.type`, "Tipo de duelo de equipos", {list: "opt-duel-types"})}${input(`${path}.team_1`, "Equipo 1", {list: "opt-teams"})}${input(`${path}.team_2`, "Equipo 2", {list: "opt-teams"})}</div><div class="ranking-child-duels">${teamDuel.duels.map((duel, duelIndex) => renderDuel(duel, `${path}.duels.${duelIndex}`, teams)).join("")}</div><button type="button" class="ranking-secondary-button" data-add-child-duel="${index}">Añadir duelo entre jugadores</button>${derived(`${path}.winner`, "Ganador calculado del duelo de equipos", teamWinner(teamDuel))}</section>`;
    }

    function renderEvent() {
        const datalists = {
            season: "opt-seasons", event_type: "opt-event-types", region: "opt-regions",
            platform: "opt-platforms", game: "opt-games", version: "opt-versions",
            franchise: "opt-franchises",
        };
        const rows = [
            {className: "ranking-event-row-primary", fields: [
                ["name", "Evento", "text"], ["event_type", "Tipo de evento", "text"], ["date", "Fecha", "date"],
            ]},
            {className: "ranking-event-row-game", fields: [
                ["franchise", "Franquicia (opcional)", "text"], ["game", "Juego", "text"],
                ["version", "Versión", "text"], ["platform", "Plataforma", "text"],
            ]},
            {className: "ranking-event-row-context", fields: [
                ["season", "Temporada", "text"], ["region", "Región", "text"],
                ["maximum_rounds", "Máximo de rounds por batalla", "number"],
            ]},
        ];
        const rowInputs = rows.map(({className, fields}) => (
            `<div class="ranking-event-row ${className}">${fields.map(([key, label, type]) => (
                key === "maximum_rounds"
                    ? input(key, label, {type, min: "1"})
                    : input(`event.${key}`, label, {type, list: datalists[key] || ""})
            )).join("")}</div>`
        )).join("");
        return `<section class="ranking-event-card"><h2>Datos del evento</h2><div class="ranking-event-fields">${rowInputs}</div></section>`;
    }

    function render() {
        normalizeRounds();
        root.innerHTML = `${renderEvent()}<section class="ranking-duels-section"><h2>Duelos individuales</h2>${state.duels.map((duel, index) => renderDuel(duel, `duels.${index}`)).join("") || `<p class="ranking-empty">Aún no hay duelos individuales fuera de duelos de equipos.</p>`}</section><section class="ranking-team-duels-section"><h2>Duelos de equipos</h2>${state.team_duels.map(renderTeamDuel).join("") || `<p class="ranking-empty">Aún no hay duelos de equipos.</p>`}</section>`;
        updateGameDependencies();
        syncRoundOptions();
        syncDerived();
    }

    function syncRoundOptions() {
        const all = ["", "PW", "PL", "W", "LB", "LY", "D"];
        const allowed = {"": all, PW: ["PL"], PL: ["PW"], W: ["LB", "LY"], LB: ["W"], LY: ["W"], D: ["D"]};
        for (const control of root.querySelectorAll("select[data-round-result]")) {
            const opposite = getPath(control.dataset.pairPath) || "";
            const value = getPath(control.dataset.path) || "";
            const choices = allowed[opposite] || all;
            control.innerHTML = choices.map((item) => `<option value="${item}" ${item === value ? "selected" : ""}>${item || "Sin jugar"}</option>`).join("");
        }
    }

    function syncDerived() {
        for (const node of root.querySelectorAll("[data-round-winner]")) {
            const roundPath = node.dataset.roundWinner;
            const round = getPath(roundPath);
            const duel = getPath(roundPath.split(".").slice(0, -4).join("."));
            node.textContent = round && duel ? roundWinner(round, duel) : "Pendiente";
        }
        for (const node of root.querySelectorAll("[data-derived-path]")) {
            const path = node.dataset.derivedPath.split(".");
            const kind = path.pop();
            if (kind !== "winner") continue;
            const object = getPath(path.join("."));
            let winner = "Pendiente";
            if (object?.rounds) {
                const duel = getPath(path.slice(0, -2).join("."));
                winner = battleWinner(object, duel);
            } else if (object?.duels) {
                winner = teamWinner(object);
            } else if (object?.battles) {
                winner = duelWinner(object);
            }
            node.textContent = winner;
        }
        syncBattleRounds();
    }

    function syncBattleRounds() {
        for (const list of root.querySelectorAll("[data-battle-rounds]")) {
            const battlePath = list.dataset.battleRounds;
            const battle = getPath(battlePath);
            const duel = getPath(battlePath.split(".").slice(0, -2).join("."));
            if (!battle || !duel) continue;
            const outcome = battleResult(battle, duel);
            for (const row of list.querySelectorAll("[data-round-index]")) {
                const index = Number(row.dataset.roundIndex);
                const round = battle.rounds[index];
                row.hidden = outcome.completedAt !== null && index > outcome.completedAt;
                if (row.hidden && (round.p1 || round.p2)) {
                    round.p1 = "";
                    round.p2 = "";
                    for (const side of ["p1", "p2"]) {
                        const control = row.querySelector(`[data-path$=".${side}"]`);
                        if (control) control.value = "";
                    }
                }
                row.dataset.roundLoaded = Boolean(round?.p1 && round?.p2);
            }
        }
    }

    function applyRoundPair(control) {
        const value = getPath(control.dataset.path) || "";
        const otherPath = control.dataset.pairPath;
        const opposite = getPath(otherPath) || "";
        const forced = {PW: "PL", PL: "PW", D: "D", LB: "W", LY: "W"};
        if (forced[value]) setPath(otherPath, forced[value]);
        else if (value === "W" && !["LB", "LY"].includes(opposite)) setPath(otherPath, "");
        syncRoundOptions();
    }

    function updateMaxRounds() {
        const max = Math.max(1, Number(state.maximum_rounds || 1));
        state.maximum_rounds = max;
        normalizeRounds();
    }

    function addDuel(target, teams = null) {
        const duel = newDuel(nextDuelOrder(), Boolean(teams));
        if (teams) {
            duel.players[0].team = teams[0] || "";
            duel.players[1].team = teams[1] || "";
            target.push(duel);
        } else {
            state.duels.push(duel);
        }
    }

    root.addEventListener("input", (event) => {
        const control = event.target.closest("[data-path]");
        if (!control) return;
        const value = control.type === "number" ? Number(control.value) : control.value;
        setPath(control.dataset.path, value);
        updateCountryPair(control.dataset.path);
        if (control.dataset.path === "maximum_rounds") {
            return;
        }
        if (control.dataset.path === "event.franchise") updateGameSuggestions();
        if (control.dataset.path === "event.game") updateGameDependencies();
        if (control.dataset.path === "event.version") inferredVersion = "";
        syncDerived();
    });

    root.addEventListener("change", (event) => {
        const control = event.target.closest("[data-path]");
        if (!control) return;
        setPath(control.dataset.path, control.type === "number" ? Number(control.value) : control.value);
        updateCountryPair(control.dataset.path);
        if (control.dataset.path === "maximum_rounds") {
            updateMaxRounds();
            render();
            return;
        }
        if (control.dataset.path === "event.franchise") applyFranchiseSelection();
        if (control.dataset.path === "event.game") updateGameDependencies();
        if (control.dataset.path === "event.version") inferredVersion = "";
        if (control.matches("[data-round-result]")) applyRoundPair(control);
        syncDerived();
    });

    form.addEventListener("click", (event) => {
        const button = event.target.closest("button");
        if (!button) return;
        if (button.dataset.resetRound) {
            const roundPath = button.dataset.resetRound;
            setPath(`${roundPath}.p1`, "");
            setPath(`${roundPath}.p2`, "");
            for (const side of ["p1", "p2"]) {
                const control = root.querySelector(`[data-path="${roundPath}.${side}"]`);
                if (control) control.value = "";
            }
            syncRoundOptions();
            syncDerived();
            return;
        }
        if (button.dataset.action === "add-duel") addDuel(state.duels);
        else if (button.dataset.action === "add-team-duel") {
            const order = Math.max(0, ...state.team_duels.map((teamDuel) => Number(teamDuel.order) || 0)) + 1;
            state.team_duels.push({order, type: "", team_1: "", team_2: "", duels: []});
        } else if (button.dataset.addChildDuel !== undefined) {
            const group = state.team_duels[Number(button.dataset.addChildDuel)];
            addDuel(group.duels, [group.team_1, group.team_2]);
        } else if (button.dataset.addBattle) {
            const duel = getPath(button.dataset.addBattle);
            duel.battles.push(newBattle());
        } else if (button.dataset.removeBattle) {
            const duel = getPath(button.dataset.removeBattle);
            duel.battles.splice(Number(button.dataset.index), 1);
        } else if (button.dataset.removeDuel) {
            const path = button.dataset.removeDuel.split(".");
            const index = Number(path.pop());
            getPath(path.join("." )).splice(index, 1);
            reindexDuels();
        } else if (button.dataset.removeTeamDuel !== undefined) {
            state.team_duels.splice(Number(button.dataset.removeTeamDuel), 1);
            reindexTeamDuels();
            reindexDuels();
        } else return;
        render();
    });

    form.addEventListener("click", (event) => {
        const button = event.target.closest("[data-submit-action]");
        if (button) actionField.value = button.dataset.submitAction;
    });
    form.addEventListener("submit", () => {
        normalizeRounds();
        payloadField.value = JSON.stringify(state);
    });

    render();
})();
