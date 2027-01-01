import { tube, rod, tracks, openings } from "./annotation-data.js?v=e92cc47116f9";
import { button, element } from "./ui.js?v=c2b703d71cf3";

const viewer = document.querySelector(".annotation-viewer");
const part = name => viewer.querySelector(".annotation-" + name);
const slider = viewer.querySelector("input");
const fps = 30;
const examples = {
  tube: {
    ...tube, poster: 460, episode: 0, views: ["Head camera", "Instance masks", "3D motion"],
    summary: "After a missed grasp, the right gripper picks up the test tube. The left gripper takes it and inserts it into the other rack.",
    caption: "Select an object to plot its valid tracked pixels. The heatmap shows the magnitude of 3D displacement between adjacent frames in relative units, with camera motion compensated. It fills gaps within masks by interpolation where possible. The plot excludes interpolated pixels.",
  },
  rod: {
    ...rod, poster: 146, episode: 74, views: ["Head camera", "Left wrist", "Right wrist"],
    summary: "The left gripper closes on the glass rod before the right gripper lets go. Both support the rod briefly.",
    caption: "The contact notes describe which gripper supports the rod. The curves show measured opening from 0% (closed) to 100% (open). The solid line represents the left gripper and the dashed line the right.",
  },
};

let example, video, selected, frame, last, raf;
const clamp = value => Math.max(0, Math.min(value, last));
const time = frame => (frame / fps).toFixed(2);
const span = segment => `Frames ${segment.start}–${segment.end}`;
const isTube = () => example === examples.tube;

// Plot pixel counts without interpolation. Both gripper curves share a fixed 0–100% scale.
function drawPlot(series, max, description) {
  const plot = part("plot");
  plot.setAttribute("aria-label", description);
  plot.replaceChildren(...series.map(values => {
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    const line = values.map((v, i) => `${(1000 * i / last).toFixed(2)},${(54 - 52 * v / max).toFixed(2)}`).join(" ");
    path.setAttribute("d", isTube() ? `M0 54 L${line} L1000 54 Z` : `M${line}`);
    return path;
  }));
}

function updateMeasurement() {
  if (isTube()) {
    const count = selected.counts[frame];
    part("value").textContent = count ? count.toLocaleString("en-US") + " tracked pixels" : "No valid tracks";
  } else {
    const percent = side => (openings[side][frame] / 10).toFixed(1) + "%";
    part("value").textContent = `Left ${percent(0)} · Right ${percent(1)}`;
  }
}

function selectTrack(track) {
  selected = track;
  Array.from(part("objects").children).forEach((node, i) =>
    node.setAttribute("aria-pressed", String(tracks[i] === track)));
  const valid = track.counts.filter(Boolean).length;
  const message = `Masked in ${track.masked} of ${last + 1} frames. Valid tracks in ${valid}.`;
  part("stat").textContent = track.name + " tracking";
  part("explanation").textContent = message;
  drawPlot([track.counts], Math.max(...track.counts), track.name + " tracked pixels per frame. " + message);
  if (frame >= 0) updateMeasurement();
}

function showSegment(row, segments) {
  const index = segments.findIndex(s => frame <= s.end);
  const current = row.children[index];
  if (current.hasAttribute("aria-current")) return;
  row.querySelector("[aria-current]")?.removeAttribute("aria-current");
  current.setAttribute("aria-current", "step");
  return segments[index];
}

function render(value) {
  if (value === frame) return;
  frame = value;
  slider.value = frame;
  slider.setAttribute("aria-valuetext", `Frame ${frame}, ${time(frame)} seconds`);
  part("timeline").style.setProperty("--position", (100 * frame / last) + "%");
  part("frame").textContent = `Frame ${frame} / ${last}`;
  part("clock").textContent = `${time(frame)} / ${time(last + 1)} s`;
  part("back").disabled = frame === 0;
  part("next").disabled = frame === last;
  showSegment(part("skills"), example.skills);
  const action = showSegment(part("actions"), example.primitives);
  if (action) {
    part("action").textContent = action.label;
    part("detail").textContent = `${action.arm} · ${span(action)} · Label confidence ${action.confidence.toFixed(2)}`;
    if (action.contact) part("explanation").textContent = action.contact;
  }
  updateMeasurement();
}

// A single encoded strip keeps all three panels on the same frame, even when seeking.
function loadVideo() {
  if (video.hasAttribute("src")) return;
  part("loading").hidden = false;
  video.preload = "auto";
  video.src = video.dataset.src;
  video.load();
}

function seek(value) {
  video.pause();
  part("play").textContent = "Play";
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

function showExample(key) {
  video?.pause();
  cancelAnimationFrame(raf);
  example = examples[key];
  frame = -1;
  last = example.primitives.at(-1).end;
  slider.max = last;
  viewer.dataset.mode = key;
  viewer.querySelectorAll("[data-example]").forEach(b =>
    b.setAttribute("aria-pressed", String(b.dataset.example === key)));
  part("meta").textContent = `PiperX · Episode ${example.episode} · ${fps} Hz`;
  part("summary").textContent = example.summary;
  part("caption").textContent = example.caption;
  part("error").hidden = true;
  part("loading").hidden = true;
  part("play").textContent = "Play";
  const film = part("film");
  const views = part("views");
  function setView(index) {
    film.style.setProperty("--offset", -100 * index + "%");
    Array.from(views.children).forEach((b, i) => b.setAttribute("aria-pressed", String(index === i)));
  }
  views.replaceChildren(...example.views.map((name, index) => {
    const b = button(name, "control");
    b.addEventListener("click", () => setView(index));
    return b;
  }));
  setView(isTube() ? 1 : 0);

  const player = element("video");
  video = player;
  player.muted = true;
  player.playsInline = true;
  player.preload = "none";
  player.poster = `./assets/media/annotations/${key}.webp`;
  player.dataset.src = `./assets/media/annotations/${key}.mp4`;
  player.setAttribute("aria-label", example.views.join(", ") + ". " + example.summary);
  player.addEventListener("loadedmetadata", () => {
    if (player === video) player.currentTime = (frame + .5) / fps;
  });
  player.addEventListener("canplay", () => {
    if (player === video) part("loading").hidden = true;
  });
  player.addEventListener("ended", () => {
    if (player !== video) return;
    render(last);
    part("play").textContent = "Replay";
  });
  player.addEventListener("play", () => {
    if (player !== video) return;
    document.querySelectorAll("#overview-video video, #task-gallery video").forEach(v => v.pause());
    part("play").textContent = "Pause";
    part("error").hidden = true;
    showTime();
  });
  player.addEventListener("pause", () => {
    if (player !== video) return;
    cancelAnimationFrame(raf);
    if (!player.seeking && player.readyState >= 2) render(clamp(Math.floor(player.currentTime * fps)));
    part("play").textContent = player.ended ? "Replay" : "Play";
  });
  player.addEventListener("error", () => {
    if (player !== video) return;
    part("loading").hidden = true;
    part("error").hidden = false;
  });
  film.replaceChildren(player, ...example.views.map(v => element("span", "", v)));
  part("skills").replaceChildren(...makeRow(example.skills, false));
  part("actions").replaceChildren(...makeRow(example.primitives, true));
  part("key").hidden = !isTube();
  if (isTube()) {
    part("objects").replaceChildren(...tracks.map(track => {
      const b = button(track.name, "annotation-object");
      b.style.setProperty("--mask", track.color);
      b.addEventListener("click", () => selectTrack(track));
      return b;
    }));
    part("metric").textContent = "Tracks";
    selectTrack(tracks[0]);
  } else {
    part("metric").textContent = "Opening";
    part("stat").textContent = "Gripper opening";
    drawPlot(openings, 1000, "The left gripper closes before the right opens. Solid line for left, dashed for right.");
  }
  render(example.poster);
}

viewer.querySelectorAll("[data-example]").forEach(b =>
  b.addEventListener("click", () => { if (example !== examples[b.dataset.example]) showExample(b.dataset.example); }));
part("play").addEventListener("click", () => {
  if (!video.paused) return video.pause();
  if (frame === last) seek(0);
  if (video.error) video.removeAttribute("src");
  loadVideo();
  const current = video;
  current.play().catch(error => {
    if (current === video && error.name !== "AbortError") part("error").hidden = false;
  });
});
slider.addEventListener("input", () => seek(slider.valueAsNumber));
part("back").addEventListener("click", () => seek(frame - 1));
part("next").addEventListener("click", () => seek(frame + 1));
document.addEventListener("play", event => {
  if (event.target.closest("#overview-video, #task-gallery")) video.pause();
}, true);
showExample("tube");
viewer.hidden = false;
