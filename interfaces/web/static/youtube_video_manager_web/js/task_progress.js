(() => {
  const config = document.getElementById("task-progress-config");
  if (!config) return;

  const statusElement = document.getElementById("task-status");
  const messageElement = document.getElementById("task-message");
  const errorElement = document.getElementById("task-error");
  const eventsElement = document.getElementById("task-events");
  const returnLink = document.querySelector("#task-return-link a");
  const seenEvents = new Set();
  const statusClasses = {
    queued: "status-badge-espera",
    running: "status-badge-proceso",
    completed: "status-badge-exito",
    failed: "status-badge-error",
  };

  const addEvent = (event) => {
    if (seenEvents.has(event.sequence)) return;
    seenEvents.add(event.sequence);
    const item = document.createElement("li");
    item.className = "track-card";
    const title = document.createElement("strong");
    title.textContent = event.label || event.name;
    item.append(title);
    (event.detail_items || []).forEach((detail) => {
      const text = document.createElement("span");
      text.textContent = ` · ${detail.label}: ${detail.value}`;
      item.append(text);
    });
    const empty = document.getElementById("task-events-empty");
    if (empty) empty.remove();
    eventsElement.append(item);
  };

  const poll = async () => {
    try {
      const response = await fetch(config.dataset.statusUrl, {
        headers: { Accept: "application/json" },
      });
      if (!response.ok) throw new Error("No se pudo consultar el progreso.");
      const task = await response.json();
      statusElement.textContent = task.status_label || task.status;
      statusElement.className = `status-badge ${statusClasses[task.status] || statusClasses.queued}`;
      messageElement.textContent = task.message;
      errorElement.hidden = !task.error_message;
      errorElement.textContent = task.error_message || "";
      task.events.forEach(addEvent);
      returnLink.href = task.redirect_url || config.dataset.indexUrl;
      returnLink.textContent = task.job_id ? "Volver al trabajo" : "Volver a los trabajos";

      if (task.status === "completed") {
        window.setTimeout(() => window.location.assign(returnLink.href), 1400);
        return;
      }
      if (task.status === "failed") return;
      window.setTimeout(poll, 1200);
    } catch (error) {
      messageElement.textContent = error.message;
      window.setTimeout(poll, 3000);
    }
  };

  poll();
})();
