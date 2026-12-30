import { experiments, families, policies } from "./paper-results.js?v=03c21a0950f1";
import { catalog } from "./tasks.js?v=f6a1914b9fc8";
import { button, element } from "./ui.js?v=c2b703d71cf3";

const table = document.getElementById("paper-table");
const sorter = document.getElementById("paper-sort");
const atomic = ["Clean", "Random"];
const metrics = ["TSR", "ATP", "APS", "MRS"];
const groups = [
  { title: "Atomic", labels: atomic },
  { title: "Compositional", labels: metrics },
  { title: "Long-horizon", labels: metrics },
];
const columns = groups.flatMap(({ title, labels }, level) => labels.map((label, i) => ({
  label, level, full: title + " · " + label + (level === 0 ? " TSR" : ""), first: i === 0,
})));
const taskNames = new Map(catalog.flatMap(group => group.tasks.map(title => [
  title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""), title,
])));
const percent = (value, digits) => value.toFixed(digits) + "%";

function breakdown(policy, group) {
  const family = group === 0;
  const detail = element("table", "paper-breakdown");
  const names = family ? families : group === 1 ? experiments.slice(0, 10) : experiments.slice(10);
  const header = detail.createTHead().insertRow();
  for (const label of [family ? "Skill family" : "Task", ...groups[group].labels]) {
    const th = element("th", "", label);
    th.scope = "col";
    header.append(th);
  }
  const body = detail.createTBody();
  names.forEach((item, i) => {
    const row = body.insertRow();
    const th = element("th");
    th.scope = "row";
    if (family) th.textContent = item;
    else {
      const [id, slug] = item;
      const link = element("a", "", taskNames.get(slug));
      link.href = "./?task=" + slug + "#tasks";
      th.append(element("span", "", id), link);
    }
    row.append(th);
    const values = family ? policy.atomic[i] : policy.tasks[group === 1 ? i : i + 10];
    values.forEach((value, j) => {
      const cell = row.insertCell();
      cell.textContent = percent(value, family ? 1 : 2);
      cell.dataset.label = groups[group].labels[j];
    });
  });
  return detail;
}

function showDetails(panel, policy) {
  const list = element("div", "paper-options");
  list.setAttribute("role", "group");
  list.setAttribute("aria-label", "Breakdown for " + policy.name);
  const view = element("div");
  view.setAttribute("aria-live", "polite");
  function choose(index) {
    [...list.children].forEach((control, i) => control.setAttribute("aria-pressed", String(i === index)));
    const detail = breakdown(policy, index);
    detail.createCaption().textContent = policy.name + " · " + groups[index].title +
      (index === 0 ? " skill families · Fig. 3" : " tasks · Table II");
    view.replaceChildren(detail);
  }
  ["Atomic families", "Compositional", "Long-horizon"].forEach((label, index) => {
    const control = button(label);
    control.addEventListener("click", () => choose(index));
    list.append(control);
  });
  panel.append(list, view);
  choose(columns[sorter.selectedIndex].level);
}

function entry(policy, index) {
  const block = table.createTBody();
  const row = block.insertRow();
  row.className = "paper-model";
  const rank = row.insertCell();
  const heading = element("th");
  heading.scope = "row";
  const expand = button("", "paper-expand");
  if (policy.name === "π0.5") expand.append("π", element("sub", "", "0.5"));
  else expand.textContent = policy.name;
  heading.append(expand);
  row.append(heading);

  const cells = policy.means.map((value, i) => {
    const cell = row.insertCell();
    cell.dataset.label = columns[i].label;
    if (columns[i].first) cell.dataset.level = groups[columns[i].level].title;
    const number = element("span", "", percent(value, i < 2 ? 1 : 2));
    number.style.setProperty("--score", value + "%");
    cell.append(number);
    return cell;
  });

  const detail = block.insertRow();
  detail.hidden = true;
  detail.id = "paper-details-" + index;
  const panel = detail.insertCell();
  panel.colSpan = columns.length + 2;
  panel.className = "paper-panel";
  expand.setAttribute("aria-controls", detail.id);
  expand.setAttribute("aria-expanded", "false");
  expand.addEventListener("click", () => {
    if (!panel.firstChild) showDetails(panel, policy);
    detail.hidden = !detail.hidden;
    expand.setAttribute("aria-expanded", String(!detail.hidden));
  });
  return { block, row, rank, cells, policy };
}

function rankBy(index) {
  sorter.selectedIndex = index;
  columns.forEach((column, i) => {
    const header = table.tHead.rows[1].cells[i];
    if (index === i) header.setAttribute("aria-sort", "descending");
    else header.removeAttribute("aria-sort");
  });
  const sorted = [...entries].sort((a, b) => b.policy.means[index] - a.policy.means[index]);
  let currentRank = 0;
  sorted.forEach(({ block, row, rank, cells, policy }, position) => {
    if (!position || policy.means[index] !== sorted[position - 1].policy.means[index]) currentRank = position + 1;
    rank.textContent = currentRank;
    row.classList.toggle("board-first", currentRank === 1);
    cells.forEach((cell, i) => cell.classList.toggle("paper-ranked", i === index));
    table.append(block);
  });
  document.getElementById("paper-update").textContent = "Ranked by " + columns[index].full + ", highest first.";
}

columns.forEach(({ label, full, first }, i) => {
  sorter.add(new Option(full, String(i)));
  const header = element("th");
  header.scope = "col";
  if (first) header.className = "paper-start";
  const control = button(label, "board-order");
  control.title = "Rank by " + full;
  control.setAttribute("aria-label", control.title);
  control.addEventListener("click", () => rankBy(i));
  header.append(control);
  table.tHead.rows[1].append(header);
});
const entries = policies.map(entry);
sorter.addEventListener("change", () => rankBy(sorter.selectedIndex));
rankBy(0);
