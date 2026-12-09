const explorer = document.querySelector("#evaluation .results-explorer");

if (explorer) {
  const switcher = explorer.querySelector(".results-switch");
  const tabs = [...switcher.querySelectorAll('[role="tab"]')];
  const panels = tabs.map(tab => document.getElementById(tab.getAttribute("aria-controls")));

  function select(index) {
    tabs.forEach((tab, i) => {
      const selected = i === index;
      tab.setAttribute("aria-selected", String(selected));
      tab.tabIndex = selected ? 0 : -1;
      panels[i].hidden = !selected;
    });
  }

  tabs.forEach((tab, i) => {
    const panel = panels[i];
    panel.setAttribute("role", "tabpanel");
    panel.setAttribute("aria-labelledby", tab.id);
    panel.tabIndex = 0;
    tab.addEventListener("click", () => select(i));
    tab.addEventListener("keydown", event => {
      const next = {
        ArrowLeft: (i + tabs.length - 1) % tabs.length,
        ArrowRight: (i + 1) % tabs.length,
        Home: 0,
        End: tabs.length - 1,
      }[event.key];
      if (next === undefined) return;
      event.preventDefault();
      select(next);
      tabs[next].focus();
    });
  });

  explorer.querySelectorAll(".results-atomic td span").forEach(cell => {
    cell.style.setProperty("--result-share", cell.textContent + "%");
  });
  select(0);
  explorer.classList.add("is-ready");
  switcher.hidden = false;
}
