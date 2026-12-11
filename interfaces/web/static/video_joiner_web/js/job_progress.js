(() => {
  const config = document.getElementById("job-progress-config");
  if (!config) return;
  const statusEl = document.getElementById("job-status");
  const statusText = {
    queued: ["⏳ En espera", "status-badge-espera"],
    running: ["🔄 En procesamiento", "status-badge-proceso"],
    completed: ["✅ Completado", "status-badge-exito"],
    failed: ["❌ Fallido", "status-badge-error"],
  };
  const partStatus = {
    pending: ["⏳ Pendiente", "track-status-pendiente"],
    running: ["🔄 En proceso", "track-status-proceso"],
    completed: ["✅ Completada", "track-status-exito"],
    failed: ["❌ Fallida", "track-status-error"],
  };

  function render(job) {
    const [label, badge] = statusText[job.status] || ["ℹ️ Desconocido", "status-badge-espera"];
    statusEl.textContent = label;
    statusEl.className = `status-badge ${badge}`;
    document.getElementById("job-message").textContent = job.message;
    document.getElementById("total-videos").textContent = job.total_videos;
    document.getElementById("completed-parts").textContent = job.completed_parts;
    document.getElementById("total-parts").textContent = job.total_parts;
    document.getElementById("failed-parts").textContent = job.failed_parts;
    if (job.error_message) {
      let error = document.getElementById("job-error");
      if (!error) {
        error = document.createElement("div");
        error.id = "job-error";
        error.className = "alert-error";
        error.setAttribute("role", "alert");
        document.querySelector(".page-container .panel").append(error);
      }
      error.textContent = `⚠️ Error: ${job.error_message}`;
    }
    const list = document.getElementById("part-list");
    const fragment = document.createDocumentFragment();
    for (const part of job.parts) {
      const item = document.createElement("li");
      item.className = "track-card";
      const [partLabel, partClass] = partStatus[part.status] || partStatus.pending;
      const title = document.createElement("div");
      title.className = `track-status-header ${partClass}`;
      title.textContent = `${partLabel} | Parte ${part.index}`;
      item.append(title);
      if (part.videos?.length) {
        const videos = document.createElement("p");
        videos.className = "track-message";
        videos.textContent = part.videos.join(", ");
        item.append(videos);
      }
      for (const [labelText, value] of [["📁 ", part.output_path], ["📝 ", part.timestamps_path]]) {
        if (!value) continue;
        const output = document.createElement("p");
        output.className = "track-output-path";
        output.textContent = labelText + value;
        item.append(output);
      }
      if (part.error_message) {
        const error = document.createElement("p");
        error.className = "track-error";
        error.textContent = `⚠️ ${part.error_message}`;
        item.append(error);
      }
      fragment.append(item);
    }
    list.replaceChildren(fragment);
  }

  async function poll() {
    try {
      const response = await fetch(config.dataset.statusUrl, { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const { job } = await response.json();
      render(job);
      if (["completed", "failed"].includes(job.status)) {
        window.location.assign(config.dataset.resultUrl);
        return;
      }
    } catch (error) {
      document.getElementById("job-message").textContent = `No se pudo actualizar el progreso: ${error.message}`;
    }
    window.setTimeout(poll, 1200);
  }
  poll();
})();
