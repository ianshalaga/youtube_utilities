document.addEventListener("DOMContentLoaded", () => {
  const form = document.getElementById("manifest-builder-form");
  if (!form) return;

  function dispatchFieldChange(field) {
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.dispatchEvent(new Event("change", { bubbles: true }));
  }

  document.querySelectorAll("[data-clear-target]").forEach((button) => {
    button.addEventListener("click", () => {
      const field = document.getElementById(button.dataset.clearTarget);
      if (!field) return;
      field.value = "";
      dispatchFieldChange(field);
      field.focus();
    });
  });

  document.querySelectorAll("[data-clear-group]").forEach((button) => {
    button.addEventListener("click", () => {
      document.querySelectorAll(button.dataset.clearGroup).forEach((field) => {
        field.value = "";
        dispatchFieldChange(field);
      });
    });
  });

  document.querySelectorAll("[data-number-step]").forEach((button) => {
    button.addEventListener("click", () => {
      const field = document.getElementById(button.dataset.numberField);
      if (!field || !field.value) return;
      if (button.dataset.numberStep === "up") field.stepUp();
      else field.stepDown();
      dispatchFieldChange(field);
    });
  });

  const thumbnailField = document.getElementById("id_thumbnail");
  const thumbnailPreview = document.getElementById("thumbnail-preview");
  const thumbnailEmpty = document.getElementById("thumbnail-preview-empty");
  const previewConfig = document.getElementById("thumbnail-preview-config");
  const thumbnailPath = document.getElementById("path-preview-thumbnail");

  function renderThumbnail() {
    if (!thumbnailField || !thumbnailPreview || !thumbnailEmpty || !previewConfig) return;
    const path = thumbnailField.value.trim();
    if (thumbnailPath && window.PathBadges) {
      window.PathBadges.render(thumbnailPath, path);
    }
    if (!path) {
      thumbnailPreview.hidden = true;
      thumbnailPreview.removeAttribute("src");
      thumbnailEmpty.hidden = false;
      thumbnailEmpty.textContent = "Selecciona una imagen para ver su vista previa.";
      return;
    }

    const previewUrl = new URL(previewConfig.dataset.browserUrl, window.location.origin);
    previewUrl.searchParams.set("action", "preview");
    previewUrl.searchParams.set("path", path);
    thumbnailPreview.hidden = true;
    thumbnailEmpty.hidden = false;
    thumbnailEmpty.textContent = "Cargando vista previa…";
    thumbnailPreview.onload = () => {
      thumbnailPreview.hidden = false;
      thumbnailEmpty.hidden = true;
    };
    thumbnailPreview.onerror = () => {
      thumbnailPreview.hidden = true;
      thumbnailEmpty.hidden = false;
      thumbnailEmpty.textContent = "No se pudo cargar la vista previa de esta imagen.";
    };
    thumbnailPreview.src = previewUrl.toString();
  }

  thumbnailField?.addEventListener("input", renderThumbnail);
  thumbnailField?.addEventListener("change", renderThumbnail);
  renderThumbnail();

  const playlistCards = document.getElementById("playlist-cards");
  const playlistHiddenValues = document.getElementById("playlist-hidden-values");
  const playlistEditor = document.getElementById("playlist-editor");
  const playlistAddButton = document.getElementById("playlist-add");
  const playlistClearButton = document.getElementById("playlist-clear");
  const playlistMessage = document.getElementById("playlist-message");

  if (!playlistCards || !playlistHiddenValues || !playlistEditor) return;

  function showPlaylistMessage(message) {
    if (!playlistMessage) return;
    playlistMessage.textContent = message;
    playlistMessage.hidden = !message;
  }

  function syncPlaylistInputs() {
    playlistHiddenValues.replaceChildren();
    playlistCards.querySelectorAll(".playlist-card").forEach((card) => {
      const input = document.createElement("input");
      input.type = "hidden";
      input.name = "playlists";
      input.value = card.dataset.playlistValue;
      playlistHiddenValues.append(input);
    });
  }

  function bindRemoveButton(button) {
    button.addEventListener("click", () => {
      button.closest(".playlist-card")?.remove();
      syncPlaylistInputs();
      showPlaylistMessage("");
    });
  }

  function createSolidifiedCard(value) {
    const card = document.createElement("li");
    card.className = "playlist-card";
    card.dataset.playlistValue = value;
    const label = document.createElement("span");
    label.className = "playlist-card-value";
    label.textContent = value;
    const remove = document.createElement("button");
    remove.type = "button";
    remove.className = "btn-neutral playlist-remove-button";
    remove.setAttribute("aria-label", `Eliminar playlist ${value}`);
    remove.append(window.UiIcons.create("circle-x"));
    bindRemoveButton(remove);
    card.append(label, remove);
    return card;
  }

  function addPlaylistEditor() {
    if (playlistEditor.childElementCount) return;
    showPlaylistMessage("");
    playlistEditor.hidden = false;
    const input = document.createElement("input");
    input.type = "text";
    input.maxLength = 100;
    input.autocomplete = "off";
    input.placeholder = "Identificador de playlist";
    input.setAttribute("aria-label", "Nuevo identificador de playlist");
    const confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "btn-secondary";
    confirm.append(window.UiIcons.create("check"), document.createTextNode(" Confirmar"));
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "btn-neutral";
    cancel.textContent = "Cancelar";
    playlistEditor.append(input, confirm, cancel);

    function confirmPlaylist() {
      const value = input.value.trim();
      if (!value) {
        showPlaylistMessage("Escribe un identificador antes de confirmar.");
        input.focus();
        return;
      }
      const exists = [...playlistCards.querySelectorAll(".playlist-card")]
        .some((card) => card.dataset.playlistValue === value);
      if (exists) {
        showPlaylistMessage("Ese identificador ya está en la lista.");
        input.focus();
        return;
      }
      playlistCards.append(createSolidifiedCard(value));
      playlistEditor.replaceChildren();
      playlistEditor.hidden = true;
      syncPlaylistInputs();
      showPlaylistMessage("");
    }

    confirm.addEventListener("click", confirmPlaylist);
    input.addEventListener("keydown", (event) => {
      if (event.key === "Enter") {
        event.preventDefault();
        confirmPlaylist();
      }
    });
    cancel.addEventListener("click", () => {
      playlistEditor.replaceChildren();
      playlistEditor.hidden = true;
      showPlaylistMessage("");
    });
    input.focus();
  }

  playlistCards.querySelectorAll(".playlist-remove-button").forEach(bindRemoveButton);
  playlistAddButton?.addEventListener("click", addPlaylistEditor);
  playlistClearButton?.addEventListener("click", () => {
    playlistCards.replaceChildren();
    playlistEditor.replaceChildren();
    playlistEditor.hidden = true;
    syncPlaylistInputs();
    showPlaylistMessage("");
  });
  syncPlaylistInputs();
});
