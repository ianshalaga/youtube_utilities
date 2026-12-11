document.addEventListener("DOMContentLoaded", () => {
  const buttons = document.querySelectorAll("[data-file-picker]");
  const panel = document.getElementById("file-browser-panel");
  const close = document.getElementById("file-browser-close");
  const description = document.getElementById("file-browser-description");
  if (!panel || !close || !description) return;

  let activeField = null;

  ["videos_dir", "end_screens_dir"].forEach((fieldName) => {
    const field = document.getElementById(`id_${fieldName}`);
    const preview = document.getElementById(`path-preview-${fieldName}`);
    if (!field || !preview || !window.PathBadges) return;

    const renderPath = () => window.PathBadges.render(preview, field.value);
    field.addEventListener("input", renderPath);
    field.addEventListener("change", renderPath);
    renderPath();
  });

  buttons.forEach((button) => button.addEventListener("click", () => {
    activeField = button.dataset.filePicker;
    const container = document.querySelector(`[data-file-picker-container="${activeField}"]`);
    if (!container) return;
    const field = document.getElementById(`id_${activeField}`);
    container.insertAdjacentElement("afterend", panel);
    description.textContent = activeField === "videos_dir"
      ? "Selecciona el directorio que contiene los vídeos que quieres unir."
      : "Selecciona el directorio que contiene las pantallas finales.";
    panel.hidden = false;
    panel.classList.remove("is-hidden");
    panel.scrollIntoView({ behavior: "smooth", block: "start" });
    window.dispatchEvent(new CustomEvent("file-browser-open", {
      detail: {
        target: "directory",
        path: field?.value || "",
        startAtDrives: activeField === "end_screens_dir" && !field?.value,
      },
    }));
  }));

  close.addEventListener("click", () => {
    panel.hidden = true;
    panel.classList.add("is-hidden");
    activeField = null;
  });

  window.addEventListener("file-browser-selected", (event) => {
    const { target, path } = event.detail || {};
    if (!activeField || target !== "directory" || typeof path !== "string") return;
    const field = document.getElementById(`id_${activeField}`);
    if (!field) return;
    field.value = path;
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.dispatchEvent(new Event("change", { bubbles: true }));
    close.click();
    field.focus();
  });
});
