(() => {
  const config = document.getElementById("task-progress-config");
  if (!config) return;

  const statusElement = document.getElementById("task-status");
  const messageElement = document.getElementById("task-message");
  const errorElement = document.getElementById("task-error");
  const eventsElement = document.getElementById("task-events");
  const returnLink = document.querySelector("#task-return-link a");
  const seenEvents = new Set();
  const videoCards = new Map();
  const operationEventNames = new Set([
    "operation_completed",
    "operation_deferred",
    "operation_attempt_failed",
    "job_failed_on_operation",
    "thumbnail_rate_limit_deferred",
  ]);
  const statusClasses = {
    queued: "status-badge-espera",
    running: "status-badge-proceso",
    completed: "status-badge-exito",
    failed: "status-badge-error",
  };

  const addDetails = (container, event) => {
    const details = document.createElement("div");
    details.className = "progress-event-details";
    (event.detail_items || []).forEach((detail) => {
      const wrapper = document.createElement("span");
      wrapper.className = "progress-event-detail";
      const label = document.createElement("span");
      label.className = "progress-event-detail-label";
      label.textContent = `${detail.label}:`;
      const value = document.createElement("span");
      value.className = detail.value_class || "progress-event-value";
      value.textContent = detail.value;
      wrapper.append(label, value);
      details.append(wrapper);
    });
    if (details.childElementCount) container.append(details);
  };

  const addOperationEvent = (event, parent) => {
    const item = document.createElement("li");
    item.className = `progress-operation-card ${event.event_class || ""}`;
    item.dataset.eventSequence = event.sequence;
    const title = document.createElement("strong");
    title.className = "progress-operation-label";
    if (event.operation_type_label) {
      const operationType = document.createElement("span");
      operationType.className = "progress-operation-type";
      operationType.textContent = `Operación: ${event.operation_type_label}`;
      const separator = document.createElement("span");
      separator.className = "progress-operation-separator";
      separator.textContent = " · ";
      const operationStatus = document.createElement("span");
      operationStatus.className = "progress-operation-state";
      operationStatus.textContent = event.operation_status_label;
      title.append(operationType, separator, operationStatus);
    } else {
      title.textContent = event.label || event.name;
    }
    item.append(title);
    addDetails(item, event);
    parent.querySelector(".progress-video-operation-list").append(item);
  };

  const addEvent = (event) => {
    if (seenEvents.has(event.sequence)) return;
    seenEvents.add(event.sequence);
    const empty = document.getElementById("task-events-empty");
    if (empty) empty.remove();

    if (operationEventNames.has(event.name)) {
      const parent = videoCards.get(event.video_id);
      if (parent) {
        addOperationEvent(event, parent);
        return;
      }
    }

    const item = document.createElement("li");
    item.className = "track-card progress-event-card";
    item.dataset.eventSequence = event.sequence;
    item.dataset.eventName = event.name;
    const title = document.createElement("strong");
    title.className = "progress-event-label";
    title.textContent = event.label || event.name;
    item.append(title);
    addDetails(item, event);

    if (event.name === "video_started") {
      item.classList.add("progress-video-card");
      item.dataset.eventVideoId = event.video_id || "";
      const operations = document.createElement("ol");
      operations.className = "progress-video-operation-list";
      item.append(operations);
      videoCards.set(event.video_id, item);
    }
    eventsElement.append(item);
  };

  eventsElement.querySelectorAll("[data-event-sequence]").forEach((item) => {
    seenEvents.add(Number(item.dataset.eventSequence));
  });
  eventsElement.querySelectorAll(".progress-video-card").forEach((item) => {
    if (item.dataset.eventVideoId) {
      videoCards.set(item.dataset.eventVideoId, item);
    }
  });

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
