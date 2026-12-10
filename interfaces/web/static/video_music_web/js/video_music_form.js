document.addEventListener("DOMContentLoaded", () => {
  const pathFieldNames = ["audios_dir", "video_path"];

  function renderPath(fieldName) {
    const field = document.getElementById(`id_${fieldName}`);
    const preview = document.getElementById(`path-preview-${fieldName}`);

    if (!field || !preview) {
      return;
    }

    window.PathBadges.render(preview, field.value);
  }

  pathFieldNames.forEach((fieldName) => {
    const field = document.getElementById(`id_${fieldName}`);

    if (!field) {
      return;
    }

    field.addEventListener("input", () => renderPath(fieldName));
    field.addEventListener("change", () => renderPath(fieldName));
    renderPath(fieldName);
  });

  document.querySelectorAll("[data-number-step]").forEach((button) => {
    button.addEventListener("click", () => {
      const field = document.getElementById(button.dataset.numberField);

      if (!field) {
        return;
      }

      if (button.dataset.numberStep === "up") {
        field.stepUp();
      } else {
        field.stepDown();
      }

      field.dispatchEvent(new Event("input", { bubbles: true }));
      field.dispatchEvent(new Event("change", { bubbles: true }));
    });
  });
});
