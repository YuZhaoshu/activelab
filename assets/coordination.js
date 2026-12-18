import { demoIndex } from "./demo-index.js?v=cfa767473882";
import { button, element } from "./ui.js?v=c2b703d71cf3";

function clock(seconds, precise = false) {
  const stamp = Math.floor(seconds / 60) + ":" + String(Math.floor(seconds % 60)).padStart(2, "0");
  return precise && !Number.isInteger(seconds) ? stamp + seconds.toFixed(1).slice(-2) : stamp;
}

// One composited recording keeps the head and both wrists on the same frame.
export function setupCoordination({ task, title, description, tracks }) {
  const get = (id) => document.getElementById(id);
  const demo = get("coordination");
  const setup = get("hero-media");
  const switcher = get("view-switch");
  const labels = get("label-toggle");
  const video = get("coordination-video");
  const play = get("hero-play");
  const seek = get("hero-seek");
  const time = get("hero-time");
  const rows = get("motion-rows");
  const recording = demoIndex[task]?.embodiments[0]?.views[0];
  if (!recording?.src) {
    labels.hidden = false;
    return;
  }

  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const saveData = navigator.connection?.saveData;
  let wantsPlay = !reduced.matches && !saveData;
  let inView = !("IntersectionObserver" in window);
  let showingDemo = true;
  let duration = Math.max(...tracks.flatMap(({ cues }) => cues.map(([, end]) => end)));
  const cues = [];

  for (const track of tracks) {
    const name = element("span", "motion-name", track.arm);
    const lane = element("div", "motion-lane");
    for (const [start, end, label, action] of track.cues) {
      const control = button("", "motion-cue");
      control.append(element("span", "", label));
      control.title = clock(start, true) + " · " + action;
      control.setAttribute("aria-label", track.arm + " · " + label + ". " + action + " at " + clock(start, true));
      control.addEventListener("click", () => {
        video.currentTime = start;
        renderTime();
        wantsPlay = true;
        syncPlayback();
      });
      lane.append(control);
      cues.push({ start, end, control });
    }
    rows.append(name, lane);
  }

  function sizeGuide() {
    for (const { start, end, control } of cues) {
      control.style.left = start / duration * 100 + "%";
      control.style.width = (Math.min(end, duration) - start) / duration * 100 + "%";
    }
    seek.max = duration;
  }

  function renderTime() {
    const t = video.currentTime;
    const stamp = clock(t);
    if (time.textContent !== stamp) {
      time.textContent = stamp;
      seek.setAttribute("aria-valuetext", stamp + " of " + clock(duration));
    }
    seek.value = t;
    demo.style.setProperty("--elapsed", Math.min(1, t / duration));
    for (const { start, end, control } of cues) {
      control.classList.toggle("current", t >= start && t < end);
    }
  }

  function togglePlayback() {
    wantsPlay = video.paused;
    syncPlayback();
  }

  function setPlaying(isPlaying) {
    play.classList.toggle("is-playing", isPlaying);
    play.setAttribute("aria-label", isPlaying ? "Pause demonstration" : "Play demonstration");
  }

  function syncPlayback() {
    if (!wantsPlay || !inView || document.hidden || !showingDemo) {
      video.pause();
      return;
    }
    video.play().catch((error) => {
      // A pending play() can be interrupted by scrolling or switching views.
      if (error.name === "AbortError") return;
      wantsPlay = false;
      setPlaying(false);
    });
  }

  function showDemo(visible) {
    showingDemo = visible;
    setup.classList.toggle("inactive-view", visible);
    demo.classList.toggle("inactive-view", !visible);
    labels.hidden = visible;
    get("hero-heading").textContent = visible ? "Active Eye-Hand Coordination" : "Laboratory setup";
    get("hero-subject").textContent = visible ? title : "Three-arm workstation";
    get("hero-subject").classList.toggle("robot-demo", visible);
    switcher.querySelector("span").textContent = visible ? "Setup" : "Demo";
    switcher.setAttribute("aria-label", visible ? "Show workstation setup" : "Show demonstration");
    syncPlayback();
  }

  switcher.addEventListener("click", () => showDemo(!showingDemo));
  play.addEventListener("click", togglePlayback);
  video.addEventListener("click", togglePlayback);
  seek.addEventListener("input", () => {
    video.currentTime = Number(seek.value);
    renderTime();
  });

  video.addEventListener("loadedmetadata", () => {
    duration = video.duration;
    sizeGuide();
    seek.disabled = false;
    renderTime();
  });
  // A frame callback advances the shared cursor even between timeupdate events.
  if ("requestVideoFrameCallback" in video) {
    const step = () => {
      renderTime();
      video.requestVideoFrameCallback(step);
    };
    video.requestVideoFrameCallback(step);
  } else {
    video.addEventListener("timeupdate", renderTime);
  }
  video.addEventListener("seeked", renderTime);
  video.addEventListener("play", () => setPlaying(true));
  video.addEventListener("pause", () => setPlaying(false));
  video.addEventListener("error", () => {
    showDemo(false);
    demo.hidden = switcher.hidden = true;
  });
  reduced.addEventListener("change", () => {
    if (reduced.matches) {
      wantsPlay = false;
      syncPlayback();
    }
  });
  document.addEventListener("visibilitychange", syncPlayback);
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(([entry]) => {
      inView = entry.isIntersecting && entry.intersectionRatio >= .2;
      syncPlayback();
    }, { threshold: .2 });
    observer.observe(demo);
  }

  sizeGuide();
  renderTime();
  video.setAttribute("aria-label", title + ". " + description);
  video.muted = true;
  video.preload = saveData ? "none" : "metadata";
  video.poster = recording.poster;
  video.src = recording.src;
  demo.hidden = switcher.hidden = false;
  showDemo(true);
}
