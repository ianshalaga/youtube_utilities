document.addEventListener("DOMContentLoaded", () => {
  const fieldTargets = { audios_dir: "directory", video_path: "video" };
  const panel = document.getElementById("file-browser-panel");
  const close = document.getElementById("file-browser-close");
  const description = document.getElementById("file-browser-description");
  let activeField = null;

  Object.keys(fieldTargets).forEach((name) => {
    const field = document.getElementById(`id_${name}`);
    const preview = document.getElementById(`path-preview-${name}`);
    if (!field || !preview || !window.PathBadges) return;
    const renderPath = () => window.PathBadges.render(preview, field.value);
    field.addEventListener("input", renderPath);
    field.addEventListener("change", renderPath);
    renderPath();
  });

  document.querySelectorAll("[data-file-picker]").forEach((button) => {
    button.addEventListener("click", () => {
      activeField = button.dataset.filePicker;
      const field = document.getElementById(`id_${activeField}`);
      const container = document.querySelector(`[data-file-picker-container="${activeField}"]`);
      const target = fieldTargets[activeField];
      if (!field || !container || !target) return;
      container.insertAdjacentElement("afterend", panel);
      description.textContent = activeField === "audios_dir"
        ? "Selecciona el directorio que contiene las pistas de audio."
        : "Selecciona el archivo de vídeo base.";
      panel.hidden = false;
      panel.classList.remove("is-hidden");
      panel.scrollIntoView({ behavior: "smooth", block: "start" });
      const currentPath = field.value.replace(/\\/g, "/");
      let startPath = currentPath;
      if (target === "video" && currentPath) {
        const separator = currentPath.lastIndexOf("/");
        startPath = separator < 0
          ? ""
          : separator === 2 && /^[a-zA-Z]:/.test(currentPath)
            ? currentPath.slice(0, 3)
            : currentPath.slice(0, separator);
      }
      window.dispatchEvent(new CustomEvent("file-browser-open", {
        detail: { target, path: startPath },
      }));
    });
  });

  close?.addEventListener("click", () => {
    panel.hidden = true;
    panel.classList.add("is-hidden");
    activeField = null;
  });

  window.addEventListener("file-browser-selected", (event) => {
    const { target, path } = event.detail || {};
    if (!activeField || fieldTargets[activeField] !== target || !path) return;
    const field = document.getElementById(`id_${activeField}`);
    if (!field) return;
    field.value = path;
    field.dispatchEvent(new Event("input", { bubbles: true }));
    field.dispatchEvent(new Event("change", { bubbles: true }));
    close?.click();
    field.focus();
  });
});
