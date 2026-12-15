document.addEventListener("DOMContentLoaded", () => {
  const field = document.getElementById("id_source_path");
  const panel = document.getElementById("file-browser-panel");
  const button = document.querySelector('[data-file-picker="source_path"]');
  const close = document.getElementById("file-browser-close");
  const description = document.getElementById("file-browser-description");
  const preview = document.getElementById("path-preview-source_path");
  if (!field || !panel || !button || !close || !description) return;

  const renderPath = () => window.PathBadges?.render(preview, field.value);
  field.addEventListener("input", renderPath);
  renderPath();

  button.addEventListener("click", () => {
    panel.hidden = false;
    panel.classList.remove("is-hidden");
    description.textContent = "Selecciona el archivo de audio que quieres convertir.";
    window.dispatchEvent(new CustomEvent("file-browser-open", {
      detail: { target: "video", path: field.value, startAtDrives: !field.value },
    }));
  });
  close.addEventListener("click", () => {
    panel.hidden = true;
    panel.classList.add("is-hidden");
  });
  window.addEventListener("file-browser-selected", (event) => {
    if (event.detail?.target !== "video") return;
    field.value = event.detail.path;
    field.dispatchEvent(new Event("input", { bubbles: true }));
    panel.hidden = true;
    panel.classList.add("is-hidden");
    field.focus();
  });
});
