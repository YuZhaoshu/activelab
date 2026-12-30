import { tasks } from "./pilot.js?v=59e03dd3dc8c";
import { demoIndex } from "./demo-index.js?v=cfa767473882";
import { button, element, media } from "./ui.js?v=c2b703d71cf3";

const get = id => document.getElementById(id);
const toggle = get("label-toggle");
toggle.hidden = false;
toggle.addEventListener("click", () => {
  const visible = toggle.getAttribute("aria-pressed") !== "true";
  toggle.setAttribute("aria-pressed", String(visible));
  get("arm-labels").toggleAttribute("hidden", !visible);
});

const groups = [
  { key: "atomic", label: "Atomic skills", kind: "Atomic" },
  { key: "combination", label: "Compositional tasks", kind: "Compositional" },
  { key: "long", label: "Long-horizon experiments", kind: "Long-horizon" },
];
// Compact labels keep the time limit visible on small screens. The viewer
// and the desktop list use the full task title.
const shortTitles = {
  "019": "Get beaker",
  "029": "Put dish in box",
  "005": "Insert tube",
  "011": "Open bottle",
  "016": "Pass tube",
  "035": "Pour water",
  "037": "Scoop salt",
  "040": "Stir in dish",
  T3: "Store glassware",
  T4: "Open & scoop",
  T7: "Pour & store salt",
  T8: "Pass & insert tube",
  T10: "Pour & stir",
  "L-T1": "Dissolve NaCl",
  "L-T2": "Precipitation",
  "L-T3": "Dye diffusion",
};
const picker = get("task-picker");
const controls = new Map();
const stage = get("task-recording");
const previous = get("task-previous");
const next = get("task-next");
let current;

function renderVideo({ slug, title }) {
  const old = stage.querySelector("video");
  if (old) {
    old.pause();
    old.removeAttribute("src");
    old.load();
  }
  const clip = demoIndex[slug]?.embodiments.find(entry => entry.label === "PiperX robot")?.views[0];
  if (!clip) {
    stage.replaceChildren(element("p", "media-error", "This demonstration is currently unavailable."));
    return;
  }
  const { wrapper, video } = media(clip, title + " · PiperX demonstration");
  video.width = 720;
  video.height = 360;
  video.setAttribute("loading", "lazy");
  video.setAttribute("aria-describedby", "task-goal");
  video.muted = true;
  const error = wrapper.querySelector(".media-error");
  const retry = button("Retry");
  retry.addEventListener("click", () => {
    error.hidden = true;
    video.load();
    video.focus();
  });
  error.append(" ", retry);
  stage.replaceChildren(wrapper);
}

function selectTask(task, updateLink = true) {
  if (current === task) return;
  current = task;
  const { id, group, title, slug, goal, seconds, stages } = task;
  const index = tasks.indexOf(task);
  picker.value = id;
  for (const [key, control] of controls) {
    control.setAttribute("aria-pressed", String(key === id));
  }
  get("task-group").textContent = id + " · " + groups.find(g => g.key === group).kind;
  get("task-title").textContent = title;
  get("task-goal").textContent = goal;
  get("task-original").href = "./?task=" + encodeURIComponent(slug) + "#tasks";
  get("task-limit").textContent = seconds + " s";
  get("task-trials").textContent = group === "atomic" ? "5 clean + 5 randomized trials" : "10 trials";
  get("task-position").textContent = (index + 1) + " / " + tasks.length;
  const credit = get("stage-credit");
  credit.hidden = !stages;
  credit.replaceChildren();
  if (stages) {
    credit.append(element("strong", "", "Stage weights"));
    for (const [label, weight] of stages) {
      credit.append(element("span", "", label + " " + weight + "%"));
    }
  }
  renderVideo(task);
  if (updateLink) {
    const url = new URL(location.href);
    url.searchParams.set("task", id);
    url.hash = "tasks";
    history.replaceState(null, "", url);
  }
}

for (const group of groups) {
  const list = tasks.filter(task => task.group === group.key);
  const section = element("div", "task-family");
  const heading = element("h3", "", group.label);
  heading.id = "family-" + group.key;
  const limit = element("small", "", "Limit");
  limit.setAttribute("aria-hidden", "true");
  heading.append(limit);
  const options = element("ul");
  options.setAttribute("aria-labelledby", heading.id);
  options.setAttribute("role", "list");
  const mobileGroup = document.createElement("optgroup");
  mobileGroup.label = group.label;
  for (const task of list) {
    const item = button("", "task-choice");
    item.setAttribute("aria-controls", "task-viewer");
    item.append(element("span", "task-id", task.id), element("span", "", task.title),
      element("span", "time-value", task.seconds + " s"));
    item.addEventListener("click", () => selectTask(task));
    controls.set(task.id, item);
    const li = element("li");
    li.append(item);
    options.append(li);
    mobileGroup.append(new Option(task.id + " · " + (shortTitles[task.id] || task.title) + " · " + task.seconds + " s", task.id));
  }
  section.append(heading, options);
  get("task-options").append(section);
  picker.append(mobileGroup);
}
function step(direction) {
  selectTask(tasks[(tasks.indexOf(current) + direction + tasks.length) % tasks.length]);
}
previous.addEventListener("click", () => step(-1));
next.addEventListener("click", () => step(1));
picker.addEventListener("change", () => selectTask(tasks.find(task => task.id === picker.value)));

// Keep older preview links only where the exact task was retained.
const aliases = new Map([["A01", "019"], ["A03", "005"], ["A04", "011"],
  ["A06", "035"], ["A07", "037"], ["C02", "T8"]]);
const requested = new URLSearchParams(location.search).get("task");
const activeID = aliases.get(requested) || requested;
selectTask(tasks.find(task => task.id === activeID) || tasks[0], false);
get("pilot-gallery").hidden = false;
