import { tasks } from "./pilot.js?v=59e03dd3dc8c";
import { button, element } from "./ui.js?v=c2b703d71cf3";

const metrics = [
  ["tsr_pct", "Overall", "Overall TSR"],
  ["clean_tsr_pct", "Clean", "Clean TSR"],
  ["random_tsr_pct", "Random", "Random TSR"],
  ["combo_tsr_pct", "Composite", "Composite TSR"],
  ["atp_pct", "ATP", "Atomic task progress"],
  ["aps_pct", "APS", "Active perception"],
  ["mrs_pct", "MRS", "Manipulation reliability"],
];

// Only publish reviewed results. An empty list leaves the Coming Soon panel in place.
const rows = [];

const table = document.getElementById("board-table");
const sort = document.getElementById("board-sort");
const head = table.tHead.rows[0];

function taskTable(row) {
  const detail = element("table", "board-tasks");
  detail.createCaption().textContent = row.model + " · Task breakdown";
  const header = detail.createTHead().insertRow();
  const labels = ["Task", "Successes", "TSR", "Clean", "Random", "ATP", "APS", "MRS"];
  for (const label of labels) header.append(element("th", "", label));
  const body = detail.createTBody();
  for (const { id, title } of tasks) {
    const result = row.per_task[id];
    const tr = body.insertRow();
    const th = element("th");
    th.scope = "row";
    const link = element("a", "", title);
    link.href = "./challenge.html?task=" + encodeURIComponent(id) + "#tasks";
    th.append(element("span", "", id), link);
    tr.append(th);
    tr.insertCell().textContent = result.tsr_pct / 10 + "/10";
    for (const [key, label] of metrics) {
      if (key === "combo_tsr_pct") continue;
      const cell = tr.insertCell();
      cell.dataset.label = key === "tsr_pct" ? "TSR" : label;
      cell.textContent = key in result ? result[key] + "%" : "—";
    }
  }
  return detail;
}

function makeRow(row, index) {
  const group = table.createTBody();
  const tr = group.insertRow();
  if (row.rank === 1) tr.className = "board-first";
  tr.insertCell().textContent = row.rank;
  const model = element("th", "", row.model);
  model.scope = "row";
  model.append(element("small", "", row.team));
  tr.append(model);
  for (const [key, label] of metrics) {
    const cell = tr.insertCell();
    cell.dataset.label = label;
    cell.textContent = row[key] + "%";
    if (key === "tsr_pct") {
      cell.className = "board-overall";
      cell.style.setProperty("--share", row[key] + "%");
    }
  }
  const expand = button("Tasks", "board-expand");
  tr.insertCell().append(expand);
  const detail = group.insertRow();
  detail.id = "tasks-" + index;
  detail.hidden = true;
  const panel = detail.insertCell();
  panel.colSpan = head.cells.length;
  expand.setAttribute("aria-controls", detail.id);
  expand.setAttribute("aria-label", "Tasks for " + row.model);
  expand.setAttribute("aria-expanded", "false");
  expand.addEventListener("click", () => {
    if (!panel.firstChild) panel.append(taskTable(row));
    detail.hidden = !detail.hidden;
    expand.setAttribute("aria-expanded", String(!detail.hidden));
  });
  return { row, group };
}

function order(key, ascending = false) {
  sort.value = key;
  const selected = metrics.find(([field]) => field === key);
  metrics.forEach(([field], index) => {
    const cell = head.cells[index + 2];
    if (field === key) cell.setAttribute("aria-sort", ascending ? "ascending" : "descending");
    else cell.removeAttribute("aria-sort");
  });
  entries.sort(({ row: a }, { row: b }) =>
    (ascending ? a[key] - b[key] : b[key] - a[key]) || a.rank - b.rank);
  for (const { group } of entries) table.append(group);
  document.getElementById("board-update").textContent =
    "Sorted by " + selected[2] + (ascending ? ", lowest first." : ", highest first.");
}

const entries = [];
if (rows.length) {
  for (const [key, label, title] of metrics) {
    sort.add(new Option(title, key));
    const th = element("th");
    th.scope = "col";
    const control = button(label, "board-order");
    control.title = "Sort by " + title;
    control.addEventListener("click", () => order(key, th.getAttribute("aria-sort") === "descending"));
    th.append(control, element("span", "board-mobile-title", label));
    head.lastElementChild.before(th);
  }
  entries.push(...rows.map(makeRow));
  sort.addEventListener("change", () => order(sort.value));
  order("tsr_pct");
  sort.closest("label").hidden = false;
  table.hidden = false;
  document.getElementById("challenge-pending").remove();
  document.getElementById("challenge-results").hidden = false;
} else {
  document.getElementById("challenge-results").remove();
}
