(() => {
  const config = document.getElementById("job-progress-config");
  if (!config) return;
  const terminal = new Set(["completed", "failed"]);
  const statusLabels = {
    queued: ["⏳ En espera", "status-badge-espera"],
    running: ["🔄 En procesamiento", "status-badge-proceso"],
    completed: ["✅ Completado", "status-badge-exito"],
    failed: ["❌ Fallido", "status-badge-error"],
  };

  function setText(id, value) {
    const element = document.getElementById(id);
    if (element) element.textContent = value ?? "";
  }

  function renderMusic(job) {
    setText("music-message", job.message);
    setText("music-current-directory", job.current_directory);
    setText("music-total-directories", job.total_directories);
    setText("music-completed", job.completed_tracks);
    setText("music-total", job.total_tracks);
    setText("music-running", job.running_tracks);
    setText("music-failed", job.failed_tracks);
    const list = document.getElementById("music-track-list");
    const fragment = document.createDocumentFragment();
    const tracks = job.tracks || [];
    if (tracks.length === 0) {
      const empty = document.createElement("li");
      empty.id = "music-no-tracks";
      empty.className = "track-empty";
      empty.textContent = "🎵 Todavía no hay pistas registradas.";
      list.replaceChildren(empty);
      return;
    }
    const labels = {
      pending: ["⏳ Pendiente", "track-status-pendiente"],
      running: ["🔄 En procesamiento", "track-status-proceso"],
      completed: ["✅ Completada", "track-status-exito"],
      failed: ["❌ Fallida", "track-status-error"],
    };
    const orderedTracks = [...tracks].sort(
      (left, right) => Number(left.status === "completed") - Number(right.status === "completed"),
    );
    for (const track of orderedTracks) {
      const item = document.createElement("li");
      item.className = "track-card";
      const status = document.createElement("div");
      const [label, style] = labels[track.status] || ["ℹ️ Estado desconocido", "track-status-pendiente"];
      status.className = `track-status-header ${style}`;
      status.append(document.createTextNode(`${label} | `));
      const name = document.createElement("strong");
      name.className = "track-title";
      name.textContent = track.name || "Pista";
      status.append(name);
      if (track.duration) {
        const separator = document.createElement("span");
        separator.className = "track-separator";
        separator.textContent = " | ";
        const duration = document.createElement("span");
        duration.className = "track-meta";
        duration.textContent = track.duration;
        status.append(separator, duration);
      }
      item.append(status);
      const defaults = { pending: "Pendiente", running: "Procesando", completed: "Completada", failed: "Fallida" };
      if (track.message && track.message !== defaults[track.status] && (!track.duration || !track.message.startsWith("Duración detectada:"))) {
        const message = document.createElement("p");
        message.className = "track-message";
        message.textContent = track.message;
        item.append(message);
      }
      if (track.error_message) {
        const error = document.createElement("p");
        error.className = "track-error";
        error.textContent = track.error_message;
        item.append(error);
      }
      fragment.append(item);
    }
    list.replaceChildren(fragment);
  }

  function renderJoiner(job) {
    setText("joiner-message", job.message);
    setText("joiner-total-videos", job.total_videos);
    setText("joiner-completed", job.completed_parts);
    setText("joiner-total-parts", job.total_parts);
    setText("joiner-failed", job.failed_parts);
    const list = document.getElementById("joiner-part-list");
    const fragment = document.createDocumentFragment();
    for (const part of job.parts || []) {
      const item = document.createElement("li");
      item.className = "track-card";
      const title = document.createElement("div");
      title.className = `track-status-header ${part.status === "completed" ? "track-status-exito" : part.status === "failed" ? "track-status-error" : "track-status-proceso"}`;
      title.textContent = `Parte ${part.index} · ${part.status}`;
      item.append(title);
      if (part.output_path) {
        const output = document.createElement("p");
        output.className = "track-output-path";
        output.textContent = part.output_path;
        item.append(output);
      }
      if (part.error_message) {
        const error = document.createElement("p");
        error.className = "track-error";
        error.textContent = part.error_message;
        item.append(error);
      }
      fragment.append(item);
    }
    list.replaceChildren(fragment);
  }

  function render(job) {
    const [label, className] = statusLabels[job.status] || statusLabels.queued;
    const status = document.getElementById("job-status");
    status.textContent = label;
    status.className = `status-badge ${className}`;
    const stageLabel = job.stage === "video_joiner"
      ? job.status === "failed" ? "Etapa 2 de 2 · La unión ha fallado" : "Etapa 2 de 2 · Uniendo vídeos"
      : job.stage === "completed" ? "Etapas completadas"
        : job.status === "failed" ? "Etapa 1 de 2 · La generación ha fallado"
          : "Etapa 1 de 2 · Generando vídeos";
    setText("job-stage", stageLabel);
    setText("job-message", job.message);
    renderMusic(job.music);
    renderJoiner(job.joiner);
    if (job.error_message) setText("job-error", `⚠️ ${job.error_message}`);
  }

  async function poll() {
    try {
      const response = await fetch(config.dataset.statusUrl, { cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const { job } = await response.json();
      render(job);
      if (terminal.has(job.status)) {
        window.location.assign(config.dataset.resultUrl);
        return;
      }
    } catch (error) {
      setText("job-message", `No se pudo actualizar el progreso: ${error.message}`);
    }
    window.setTimeout(poll, 1200);
  }
  poll();
})();
