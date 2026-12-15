document.addEventListener("DOMContentLoaded", () => {
  const drivesButton = document.getElementById("file-browser-drives");
  const refreshButton = document.getElementById("file-browser-refresh");
  const pathDisplay = document.getElementById("file-browser-path");
  const selectedPathDisplay = document.getElementById(
    "file-browser-selected-path",
  );
  const statusElement = document.getElementById("file-browser-status");
  const entriesList = document.getElementById("file-browser-entries");
  const confirmButton = document.getElementById("file-browser-confirm");

  if (
    !drivesButton ||
    !refreshButton ||
    !pathDisplay ||
    !selectedPathDisplay ||
    !statusElement ||
    !entriesList ||
    !confirmButton ||
    !window.PathBadges
  ) {
    return;
  }

  const browserUrl = "/file-browser/";
  const selectionUrl = "/file-browser/select/";
  const audioExtensions = new Set([
    "aac", "aiff", "aif", "alac", "ape", "flac", "m4a", "mp3",
    "oga", "ogg", "opus", "wav", "wma",
  ]);
  const videoExtensions = new Set([
    "avi", "flv", "m2ts", "m4v", "mkv", "mov", "mp4", "mpeg",
    "mpg", "mts", "ts", "vob", "webm", "wmv",
  ]);
  const imageExtensions = new Set([
    "avif", "bmp", "gif", "heic", "ico", "jpeg", "jpg", "png",
    "svg", "tif", "tiff", "webp",
  ]);

  let activeTarget = null;

  let currentPath = "";
  let selectedEntry = null;

  async function requestJson(url, options = {}) {
    const response = await fetch(url, options);
    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      throw new Error(data.error || `Error HTTP ${response.status}`);
    }

    return data;
  }

  function setStatus(message) {
    statusElement.textContent = message;
    statusElement.classList.toggle("browser-status-error", /^Error\b/.test(message));
  }

  function clearSelection() {
    selectedEntry = null;
    window.PathBadges.render(selectedPathDisplay, "");
    confirmButton.disabled = true;
  }

  function clearEntries() {
    entriesList.replaceChildren();
  }

  function getEntryIcon(entry) {
    if (entry.type === "directory") {
      return "folder";
    }

    if (entry.type === "drive") {
      return "drive";
    }

    const extension = entry.name.split(".").pop().toLowerCase();
    if (audioExtensions.has(extension)) {
      return "audio";
    }

    if (videoExtensions.has(extension)) {
      return "video";
    }

    if (imageExtensions.has(extension)) {
      return "image-stack";
    }

    return "file";
  }

  function addParentEntry() {
    const parentPath = currentPath ? getParentPath(currentPath) : null;

    if (parentPath === null) {
      return false;
    }

    const item = document.createElement("li");
    item.className = "browser-entry-item browser-entry-parent-item";
    const button = document.createElement("button");
    button.type = "button";
    button.className = "browser-entry-parent-btn";
    button.append(window.UiIcons.create("folder"), document.createTextNode(" Directorio superior"));
    button.addEventListener("click", () => openDirectory(parentPath));
    item.appendChild(button);
    entriesList.appendChild(item);

    return true;
  }

  function renderEntries(entries) {
    clearEntries();
    const hasParentEntry = addParentEntry();

    if (entries.length === 0 && !hasParentEntry) {
      const item = document.createElement("li");
      item.className = "browser-entry-empty";
      item.textContent = "No hay elementos para mostrar.";
      entriesList.appendChild(item);
      return;
    }

    for (const entry of entries) {
      const item = document.createElement("li");
      item.className = "browser-entry-item";
      const imageEntry = activeTarget === "image" && entry.type === "file";
      if (imageEntry) item.classList.add("browser-entry-image-item");

      if (entry.type === "directory" || entry.type === "drive") {
        const openButton = document.createElement("button");
        openButton.type = "button";
        openButton.className = "browser-entry-open-btn";
        openButton.append(window.UiIcons.create("folder"));
        openButton.title = `Abrir ${entry.name}`;
        openButton.setAttribute("aria-label", `Abrir ${entry.name}`);
        openButton.addEventListener("click", () => openDirectory(entry.path));
        item.appendChild(openButton);
      }

      const selectButton = document.createElement("button");
      selectButton.type = "button";
      selectButton.className = "browser-entry-name-btn";
      if (imageEntry) {
        selectButton.classList.add("browser-entry-image-btn");
        const preview = document.createElement("img");
        const previewParams = new URLSearchParams({
          action: "preview",
          path: entry.path,
        });
        preview.className = "browser-entry-thumbnail";
        preview.src = `${browserUrl}?${previewParams.toString()}`;
        preview.alt = "";
        preview.loading = "lazy";
        selectButton.append(preview);
      } else {
        selectButton.append(window.UiIcons.create(getEntryIcon(entry)));
      }
      selectButton.append(document.createTextNode(` ${entry.name}`));
      selectButton.title = `Seleccionar ${entry.name}`;
      selectButton.setAttribute("aria-label", `Seleccionar ${entry.name}`);
      selectButton.addEventListener("click", () => selectEntry(entry));
      item.appendChild(selectButton);

      entriesList.appendChild(item);
    }
  }

  async function loadDrives() {
    clearSelection();
    clearEntries();
    setStatus("Cargando unidades…");

    try {
      const data = await requestJson(`${browserUrl}?action=drives`);

      currentPath = "";
      window.PathBadges.render(pathDisplay, currentPath);
      refreshButton.disabled = true;

      renderEntries(data.entries || []);
      setStatus("Selecciona una unidad para explorarla.");
    } catch (error) {
      setStatus(`Error al cargar las unidades: ${error.message}`);
    }
  }

  async function loadDefaultLocation(target) {
    clearSelection();
    clearEntries();
    setStatus("Cargando ubicación predeterminada…");

    try {
      const params = new URLSearchParams({
        action: "default",
        target,
      });

      const data = await requestJson(`${browserUrl}?${params.toString()}`);

      currentPath = data.path;
      window.PathBadges.render(pathDisplay, currentPath, {
        onSegmentClick: openDirectory,
      });

      refreshButton.disabled = false;

      renderEntries(data.entries || []);
      setStatus(
        `Ubicación predeterminada cargada. ` +
          `${(data.entries || []).length} elemento(s) encontrado(s).`,
      );
    } catch (error) {
      setStatus(
        `Error al cargar la ubicación predeterminada: ${error.message}`,
      );
    }
  }

  async function openDirectory(path) {
    clearSelection();
    clearEntries();
    setStatus("Cargando directorio…");

    try {
      const params = new URLSearchParams({
        action: "list",
        path: path,
      });
      if (activeTarget === "image") {
        params.set("filter", "images");
      }

      const data = await requestJson(`${browserUrl}?${params.toString()}`);

      currentPath = data.path || path;
      window.PathBadges.render(pathDisplay, currentPath, {
        onSegmentClick: openDirectory,
      });

      refreshButton.disabled = false;

      renderEntries(data.entries || []);
      setStatus(`${(data.entries || []).length} elemento(s) encontrado(s).`);
    } catch (error) {
      setStatus(`Error al abrir el directorio: ${error.message}`);
    }
  }

  function getParentPath(path) {
    const normalized = path.replace(/\\/g, "/");

    // En Windows, la unidad raíz debe conservarse como C:\.
    if (/^[a-zA-Z]:\/*$/.test(normalized)) {
      return null;
    }

    // En otros sistemas, la raíz es /.
    if (normalized === "/") {
      return null;
    }

    const trimmed = normalized.replace(/\/+$/, "");

    if (trimmed.startsWith("//")) {
      const uncParts = trimmed.slice(2).split("/").filter(Boolean);

      if (uncParts.length <= 2) {
        return null;
      }

      return `//${uncParts.slice(0, -1).join("/")}`;
    }

    const separatorIndex = trimmed.lastIndexOf("/");

    if (separatorIndex < 0) {
      return null;
    }

    // Conserva la barra final de la raíz de una unidad Windows.
    if (separatorIndex === 2 && /^[a-zA-Z]:/.test(trimmed)) {
      return trimmed.slice(0, 3);
    }

    if (separatorIndex === 0) {
      return "/";
    }

    return trimmed.slice(0, separatorIndex);
  }

  function selectEntry(entry) {
    selectedEntry =
      entry.type === "drive" ? { ...entry, type: "directory" } : entry;
    if (activeTarget === "image" && entry.type === "file") {
      selectedEntry = { ...entry, type: "image" };
    }
    window.PathBadges.render(selectedPathDisplay, entry.name);
    confirmButton.disabled = false;
    setStatus(`Seleccionado: ${entry.name}`);
  }

  async function confirmSelection() {
    if (!selectedEntry) {
      return;
    }

    confirmButton.disabled = true;
    setStatus("Validando selección…");

    try {
      const body = new URLSearchParams({
        path: selectedEntry.path,
        type: selectedEntry.type,
      });

      const csrfInput = document.querySelector("[name=csrfmiddlewaretoken]");

      const headers = {
        "Content-Type": "application/x-www-form-urlencoded",
      };

      if (csrfInput) {
        headers["X-CSRFToken"] = csrfInput.value;
      }

      const data = await requestJson(selectionUrl, {
        method: "POST",
        headers,
        body,
        credentials: "same-origin",
      });

      selectedEntry = data.selection;
      window.PathBadges.render(selectedPathDisplay, data.selection.name);
      setStatus("Selección validada correctamente.");

      const expectedType = activeTarget === "video"
        ? "file"
        : activeTarget === "image" ? "image" : "directory";

      if (data.selection.type !== expectedType) {
        confirmButton.disabled = false;

        setStatus(
          activeTarget === "image"
            ? "Debes seleccionar un archivo de imagen."
            : activeTarget === "video"
              ? "Debes seleccionar un archivo de vídeo."
              : "Debes seleccionar un directorio.",
        );

        return;
      }

      window.dispatchEvent(
        new CustomEvent("file-browser-selected", {
          detail: {
            target: activeTarget,
            path: data.selection.path,
          },
        }),
      );
    } catch (error) {
      confirmButton.disabled = false;
      setStatus(`Error al validar la selección: ${error.message}`);
    }
  }

  window.addEventListener("file-browser-open", (event) => {
    const { target, path, startAtDrives } = event.detail || {};

    if (!["audios", "video", "directory", "image"].includes(target)) {
      return;
    }

    activeTarget = target;
    if (typeof path === "string" && path.trim()) {
      openDirectory(path.trim());
    } else if (startAtDrives) {
      loadDrives();
    } else {
      loadDefaultLocation(target);
    }
  });

  drivesButton.addEventListener("click", loadDrives);

  refreshButton.addEventListener("click", () => {
    if (currentPath) {
      openDirectory(currentPath);
    }
  });

  confirmButton.addEventListener("click", confirmSelection);
});
