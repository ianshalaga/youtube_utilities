(() => {
  const colors = [
    "#3730a3",
    "#075985",
    "#166534",
    "#9a3412",
    "#6b21a8",
    "#9f1239",
    "#115e59",
    "#854d0e",
  ];

  for (let index = colors.length - 1; index > 0; index -= 1) {
    const randomIndex = Math.floor(Math.random() * (index + 1));
    [colors[index], colors[randomIndex]] = [
      colors[randomIndex],
      colors[index],
    ];
  }

  function getSegments(pathValue) {
    const path = String(pathValue || "")
      .trim()
      .replace(/\\/g, "/");

    if (!path) {
      return [];
    }

    const driveMatch = path.match(/^([a-zA-Z]:)(?:\/|$)/);

    if (driveMatch) {
      const rootPath = `${driveMatch[1]}/`;
      const segments = [{ name: driveMatch[1], path: rootPath }];
      let prefix = rootPath;
      const rest = path.slice(driveMatch[0].length).split("/").filter(Boolean);

      for (const name of rest) {
        prefix = `${prefix}${name}/`;
        segments.push({ name, path: prefix });
      }

      return segments;
    }

    if (path.startsWith("//")) {
      const parts = path.slice(2).split("/").filter(Boolean);

      if (parts.length >= 2) {
        const rootName = `//${parts[0]}/${parts[1]}`;
        const rootPath = `${rootName}/`;
        const segments = [{ name: rootName, path: rootPath }];
        let prefix = rootPath;

        for (const name of parts.slice(2)) {
          prefix = `${prefix}${name}/`;
          segments.push({ name, path: prefix });
        }

        return segments;
      }

      return parts.map((name) => ({ name: `//${name}`, path: `//${name}` }));
    }

    const isPosixRooted = path.startsWith("/");
    const parts = path.split("/").filter(Boolean);
    const segments = [];
    let prefix = "";

    if (isPosixRooted) {
      segments.push({ name: "/", path: "/" });
      prefix = "/";
    }

    for (const name of parts) {
      prefix = prefix ? `${prefix}${name}/` : `${name}/`;
      segments.push({ name, path: prefix });
    }

    return segments;
  }

  function render(container, path, { onSegmentClick } = {}) {
    if (!container) {
      return;
    }

    container.replaceChildren();
    const segments = getSegments(path);

    if (segments.length === 0) {
      if (container.dataset.placeholder) {
        const placeholder = document.createElement("span");
        placeholder.className = "path-placeholder";
        placeholder.textContent = container.dataset.placeholder;
        container.append(placeholder);
      }

      return;
    }

    segments.forEach((segment, index) => {
      if (index > 0) {
        const separator = document.createElement("span");
        separator.className = "path-separator";
        separator.setAttribute("aria-hidden", "true");
        separator.textContent = "›";
        container.append(separator);
      }

      const badge = onSegmentClick
        ? document.createElement("button")
        : document.createElement("span");
      badge.className = onSegmentClick
        ? "path-segment path-segment-button"
        : "path-segment";
      badge.textContent = segment.name;
      badge.style.backgroundColor = colors[index % colors.length];

      if (onSegmentClick) {
        badge.type = "button";
        badge.title = `Ir a ${segment.path}`;
        badge.setAttribute("aria-label", `Ir a ${segment.path}`);
        badge.addEventListener("click", () => onSegmentClick(segment.path));
      }

      if (index === segments.length - 1) {
        badge.setAttribute("aria-current", "location");
      }

      container.append(badge);
    });
  }

  window.PathBadges = { render };
})();
