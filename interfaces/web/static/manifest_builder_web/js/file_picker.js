document.addEventListener("DOMContentLoaded", () => {
  const buttons = document.querySelectorAll("[data-file-picker]");
  const panel = document.getElementById("file-browser-panel");
  const closeButton = document.getElementById("file-browser-close");
  const description = document.getElementById("file-browser-description");
  if (!panel || !closeButton || !description) return;

  let activeField = null;

  function getParentDirectory(path) {
    const normalized = String(path || "").replace(/\\/g, "/");
    const separator = normalized.lastIndexOf("/");
    if (separator < 0) return "";
    if (separator === 2 && /^[a-zA-Z]:/.test(normalized)) {
      return normalized.slice(0, 3);
    }
    return normalized.slice(0, separator) || (normalized.startsWith("/") ? "/" : "");
  }

  function closeBrowser() {
    panel.hidden = true;
    panel.classList.add("is-hidden");
    activeField = null;
  }

  buttons.forEach((button) => {
    button.addEventListener("click", () => {
      const fieldName = button.dataset.filePicker;
      if (fieldName !== "thumbnail") return;
      const field = document.getElementById("id_thumbnail");
      const container = document.querySelector(
        `[data-file-picker-container="${fieldName}"]`,
      );
      if (!field || !container) return;

      activeField = fieldName;
      container.insertAdjacentElement("afterend", panel);
      description.textContent = "Selecciona una imagen compatible para la miniatura.";
      panel.dataset.target = "image";
      panel.hidden = false;
      panel.classList.remove("is-hidden");
      panel.scrollIntoView({ behavior: "smooth", block: "start" });

      const directory = getParentDirectory(field.value);
      window.dispatchEvent(new CustomEvent("file-browser-open", {
        detail: {
          target: "image",
          path: directory,
          startAtDrives: !directory,
        },
      }));
    });
  });

  closeButton.addEventListener("click", closeBrowser);

  window.addEventListener("file-browser-selected", (event) => {
    const { target, path } = event.detail || {};
    if (activeField !== "thumbnail" || target !== "image" || !path) return;

    const field = document.getElementById("id_thumbnail");
    if (!field) return;
    field.value = path;
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.dispatchEvent(new Event("change", { bubbles: true }));
    closeBrowser();
    field.focus();
  });
});
