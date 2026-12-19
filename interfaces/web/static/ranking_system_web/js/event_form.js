(() => {
    const form = document.querySelector(".ranking-event-form");
    const relationsNode = document.getElementById("ranking-game-relations");
    if (!form || !relationsNode) return;

    const relations = JSON.parse(relationsNode.textContent);
    const franchiseInput = form.elements.franchise;
    const gameInput = form.elements.game;
    const versionInput = form.elements.version;
    const allGames = [...document.getElementById("opt-games").options].map(({value}) => value);
    let inferredVersion = "";

    function replaceOptions(id, values) {
        const list = document.getElementById(id);
        list.replaceChildren(...[...new Set(values)].map((value) => {
            const option = document.createElement("option");
            option.value = value;
            return option;
        }));
    }

    function findFranchise(value) {
        const key = Object.keys(relations.franchises || {}).find(
            (name) => name.toLocaleLowerCase() === String(value || "").trim().toLocaleLowerCase(),
        );
        return key ? relations.franchises[key] : null;
    }

    function updateGameOptions() {
        const franchise = findFranchise(franchiseInput.value);
        replaceOptions("opt-games", franchise ? franchise.games : allGames);
    }

    function updateGameDependencies() {
        const game = String(gameInput.value || "").trim();
        const entry = relations.games?.[game.toLocaleLowerCase()];
        if (!entry) {
            if (inferredVersion && versionInput.value === inferredVersion) versionInput.value = "";
            inferredVersion = "";
            replaceOptions("opt-versions", []);
            updateGameOptions();
            return;
        }

        const currentFranchise = franchiseInput.value.trim().toLocaleLowerCase();
        const franchise = entry.franchises.find(
            (name) => name.toLocaleLowerCase() === currentFranchise,
        ) || (entry.franchises.length === 1 ? entry.franchises[0] : "");
        if (franchise) franchiseInput.value = franchise;
        updateGameOptions();
        replaceOptions("opt-versions", entry.versions);

        if (inferredVersion && versionInput.value === inferredVersion
            && !entry.versions.includes(inferredVersion)) {
            versionInput.value = "";
            inferredVersion = "";
        }
        if (!versionInput.value && entry.versions.length === 1) {
            inferredVersion = entry.versions[0];
            versionInput.value = inferredVersion;
        }
    }

    franchiseInput.addEventListener("input", () => {
        const game = relations.games?.[gameInput.value.trim().toLocaleLowerCase()];
        const franchise = franchiseInput.value.trim().toLocaleLowerCase();
        if (game && franchise && !game.franchises.some((name) => name.toLocaleLowerCase() === franchise)) {
            gameInput.value = "";
            versionInput.value = "";
            inferredVersion = "";
        }
        updateGameOptions();
    });
    franchiseInput.addEventListener("change", updateGameDependencies);
    gameInput.addEventListener("input", updateGameDependencies);
    gameInput.addEventListener("change", updateGameDependencies);
    versionInput.addEventListener("input", () => { inferredVersion = ""; });

    updateGameDependencies();
})();
