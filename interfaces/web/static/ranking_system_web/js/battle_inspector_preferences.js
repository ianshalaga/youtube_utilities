document.addEventListener("DOMContentLoaded", () => {
    const form = document.querySelector(".ranking-controls");
    if (!form) return;

    const storageKey = "ranking-system:battle-inspector:preferences:v1";
    const columnInputs = [...form.querySelectorAll('input[name="columns"]')];
    const filterInputs = [...form.querySelectorAll("select[name], input[name]")]
        .filter((input) => input.name !== "columns" && input.type !== "hidden");

    function readPreferences() {
        try {
            const value = JSON.parse(window.localStorage.getItem(storageKey) || "null");
            return value && typeof value === "object" ? value : null;
        } catch {
            return null;
        }
    }

    function currentPreferences() {
        const filters = {};
        for (const input of filterInputs) {
            if (input.value) filters[input.name] = input.value;
        }
        return {
            filters,
            columns: columnInputs.filter((input) => input.checked).map((input) => input.value),
        };
    }

    function savePreferences() {
        try {
            window.localStorage.setItem(storageKey, JSON.stringify(currentPreferences()));
        } catch {
            // The inspector remains usable if browser storage is disabled or full.
        }
    }

    function restorePreferences(preferences) {
        const params = new URLSearchParams();
        if (preferences.filters && typeof preferences.filters === "object") {
            for (const [name, value] of Object.entries(preferences.filters)) {
                if (typeof value === "string" && value) params.set(name, value);
            }
        }
        if (Array.isArray(preferences.columns)) {
            for (const column of preferences.columns) {
                if (columnInputs.some((input) => input.value === column)) params.append("columns", column);
            }
        }
        if (params.size) {
            window.location.replace(`${window.location.pathname}?${params.toString()}`);
            return true;
        }
        return false;
    }

    if (!window.location.search) {
        const stored = readPreferences();
        if (stored && restorePreferences(stored)) return;
    } else {
        savePreferences();
    }

    form.addEventListener("input", savePreferences);
    form.addEventListener("change", savePreferences);
    form.addEventListener("submit", savePreferences);
});
