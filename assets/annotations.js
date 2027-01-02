import { tube, tracks, openings } from "./annotation-data.js?v=6a811ec75dd7";
import { button } from "./ui.js?v=c2b703d71cf3";

const viewer = document.querySelector(".annotation-viewer");
const part = name => viewer.querySelector(".annotation-" + name);
const slider = viewer.querySelector("input");
const video = viewer.querySelector("video");
const fps = 30;
const last = tube.primitives.at(-1).end;
const clamp = value => Math.max(0, Math.min(value, last));
const time = frame => (frame / fps).toFixed(2);
const span = segment => `Frames ${segment.start}–${segment.end}`;
let frame = -1;
let selected;
let raf;

function updateMeasurement() {
  part("left").textContent = `Left ${(openings[0][frame] / 10).toFixed(1)}%`;
  part("right").textContent = `Right ${(openings[1][frame] / 10).toFixed(1)}%`;
  const count = selected.counts[frame];
  part("value").textContent = count ? count.toLocaleString("en-US") + " tracked pixels" : "No valid tracks";
}

function curve(values, max, filled = false) {
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  const line = values.map((v, i) => `${(1000 * i / last).toFixed(2)},${(54 - 52 * v / max).toFixed(2)}`).join(" ");
  path.setAttribute("d", filled ? `M0 54 L${line} L1000 54 Z` : `M${line}`);
  return path;
}

function selectTrack(track) {
  selected = track;
  Array.from(part("objects").children).forEach((node, i) =>
    node.setAttribute("aria-pressed", String(tracks[i] === track)));
  const valid = track.counts.filter(Boolean).length;
  const message = `Masked in ${track.masked} of ${last + 1} frames. Valid tracks in ${valid}.`;
  part("stat").textContent = track.name + " tracking";
  part("explanation").textContent = message;
  const plot = part("plot");
  plot.setAttribute("aria-label", track.name + " tracked pixels per frame. " + message);
  plot.replaceChildren(curve(track.counts, Math.max(1, ...track.counts), true));
  if (frame >= 0) updateMeasurement();
}

function showSegment(row, segments) {
  const index = segments.findIndex(s => frame <= s.end);
  const current = row.children[index];
  if (!current.hasAttribute("aria-current")) {
    row.querySelector("[aria-current]")?.removeAttribute("aria-current");
    current.setAttribute("aria-current", "step");
  }
  return index;
}

function render(value) {
  if (value === frame) return;
  frame = value;
  slider.value = frame;
  part("timeline").style.setProperty("--position", (100 * frame / last) + "%");
  part("frame").textContent = `Frame ${frame} / ${last}`;
  part("clock").textContent = `${time(frame)} / ${time(last + 1)} s`;
  part("back").disabled = frame === 0;
  part("next").disabled = frame === last;
  const skill = tube.skills[showSegment(part("skills"), tube.skills)];
  const index = showSegment(part("actions"), tube.primitives);
  const action = tube.primitives[index];
  slider.setAttribute("aria-valuetext", `Frame ${frame}, ${time(frame)} seconds. ${skill.label}, ${action.label}.`);
  if (part("action").textContent !== action.label) {
    part("step").textContent = `${skill.label} · Primitive ${index + 1} of ${tube.primitives.length}`;
    part("action").textContent = action.label;
    part("detail").textContent = `${action.arm} · ${span(action)} · Label confidence ${action.confidence.toFixed(2)}`;
  }
  updateMeasurement();
}

// All views share a video stream. Only fetch it on playback or a frame change.
function loadVideo() {
  if (video.hasAttribute("src") && !video.error) return;
  part("loading").hidden = false;
  part("error").hidden = true;
  video.preload = "auto";
  video.src = video.dataset.src;
  video.load();
}

function seek(value) {
  video.pause();
  render(clamp(value));
  loadVideo();
  if (video.readyState >= 1) video.currentTime = (frame + .5) / fps;
}

function showTime() {
  if (!video.seeking && video.readyState >= 2) render(clamp(Math.floor(video.currentTime * fps)));
  if (!video.paused) raf = requestAnimationFrame(showTime);
}

function makeRow(segments, primitive) {
  return segments.map((s, i) => {
    const item = button(primitive ? String(i + 1) : s.label, "annotation-segment");
    const label = [s.label, s.arm, span(s)].filter(Boolean).join(" · ");
    item.title = label;
    item.setAttribute("aria-label", primitive ? `${i + 1}. ${label}` : label);
    item.style.setProperty("--frames", s.end + 1 - s.start);
    item.addEventListener("click", () => seek(s.start));
    return item;
  });
}

const film = part("film");
const views = part("views");
function setView(index) {
  film.style.setProperty("--offset", -100 * index + "%");
  Array.from(views.children).forEach((b, i) => b.setAttribute("aria-pressed", String(index === i)));
}
film.querySelectorAll("span").forEach((label, index) => {
  const b = button(label.textContent);
  b.addEventListener("click", () => setView(index));
  views.append(b);
});
setView(1);
part("skills").replaceChildren(...makeRow(tube.skills, false));
part("actions").replaceChildren(...makeRow(tube.primitives, true));
part("objects").replaceChildren(...tracks.map(track => {
  const b = button(track.name, "annotation-object");
  b.style.setProperty("--mask", track.color);
  b.addEventListener("click", () => selectTrack(track));
  return b;
}));
part("grip").replaceChildren(...openings.map(values => curve(values, 1000)));
part("summary").querySelectorAll("button[data-frame]").forEach(b => {
  const target = Number(b.dataset.frame);
  b.title = `Go to frame ${target}`;
  b.setAttribute("aria-label", `${b.textContent} — go to frame ${target}`);
  b.addEventListener("click", () => seek(target));
});
selectTrack(tracks[0]);
slider.max = last;
render(460); // Match the handoff shown in the poster.

function showError() {
  part("loading").hidden = true;
  part("error").hidden = false;
  part("play").textContent = "Play";
}
video.addEventListener("loadedmetadata", () => { video.currentTime = (frame + .5) / fps; });
video.addEventListener("canplay", () => { part("loading").hidden = true; });
video.addEventListener("ended", () => {
  render(last);
  part("play").textContent = "Replay";
});
video.addEventListener("play", () => {
  document.querySelectorAll("#overview-video video, #task-gallery video").forEach(v => v.pause());
  part("play").textContent = "Pause";
  part("error").hidden = true;
  cancelAnimationFrame(raf);
  showTime();
});
video.addEventListener("pause", () => {
  cancelAnimationFrame(raf);
  if (!video.seeking && video.readyState >= 2) render(clamp(Math.floor(video.currentTime * fps)));
  part("play").textContent = video.ended ? "Replay" : "Play";
});
video.addEventListener("error", showError);
part("play").addEventListener("click", () => {
  if (!video.paused) return video.pause();
  if (frame === last) seek(0);
  loadVideo();
  video.play().catch(error => {
    if (error.name !== "AbortError") showError();
  });
});
slider.addEventListener("input", () => seek(slider.valueAsNumber));
part("back").addEventListener("click", () => seek(frame - 1));
part("next").addEventListener("click", () => seek(frame + 1));
document.addEventListener("play", event => {
  if (event.target.closest("#overview-video, #task-gallery")) video.pause();
}, true);
viewer.hidden = false;
