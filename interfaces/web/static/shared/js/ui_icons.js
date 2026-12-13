(() => {
  const sprite = document.body?.dataset.iconSprite;
  if (!sprite) return;

  window.UiIcons = {
    create(name, className = "ui-icon") {
      const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      svg.setAttribute("class", `${className} ui-icon-${name}`);
      svg.setAttribute("data-icon", name);
      svg.setAttribute("aria-hidden", "true");
      svg.setAttribute("focusable", "false");
      svg.setAttribute("fill", "none");
      svg.setAttribute("stroke", "currentColor");
      svg.setAttribute("stroke-width", "1.8");
      svg.setAttribute("stroke-linecap", "round");
      svg.setAttribute("stroke-linejoin", "round");
      const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
      use.setAttribute("href", `${sprite}#icon-${name}`);
      svg.append(use);
      return svg;
    },
  };
})();
