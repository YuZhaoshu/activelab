import { project } from "./content.js?v=c9ceab78e440";
import { renderTaskGallery } from "./task-gallery.js?v=4515b2cb6011";
import { button, element, media } from "./ui.js?v=c2b703d71cf3";
import { setupCoordination } from "./coordination.js?v=f9944b573722";

const get = (id) => document.getElementById(id);

function renderHero() {
  const { hero, authors, affiliations, links } = project;
  const meta = get("project-meta");
  if (authors.length) meta.append(element("p", "", authors.join(", ")));
  if (affiliations.length) meta.append(element("p", "affiliations", affiliations.join(" · ")));
  meta.hidden = !meta.childElementCount;

  const resources = get("project-links");
  resources.replaceChildren();
  resources.hidden = !links.length;
  for (const { label, url, purpose } of links) {
    const accessibleLabel = purpose ? label + " (" + purpose + ")" : label;
    if (url) {
      const link = element("a", "resource", label);
      link.href = url;
      link.setAttribute("aria-label", accessibleLabel);
      resources.append(link);
    } else {
      const placeholder = button(label, "resource");
      placeholder.disabled = true;
      placeholder.title = purpose ? purpose + " link pending" : "Link pending";
      placeholder.setAttribute("aria-label", accessibleLabel + " — link pending");
      resources.append(placeholder);
    }
  }

  const labelToggle = get("label-toggle");
  if (hero?.src) {
    get("hero-heading").textContent = "Project overview";
    get("hero-media").replaceChildren(media(hero, "ActiveLab overview video", "metadata").wrapper);
    get("hero-caption").textContent = hero.caption || "";
    get("hero-caption").hidden = !hero.caption;
  } else {
    if (hero?.task) setupCoordination(hero);
    const labels = get("arm-labels");
    if (!hero?.task) labelToggle.hidden = false;
    labelToggle.addEventListener("click", () => {
      const visible = labelToggle.getAttribute("aria-pressed") !== "true";
      labelToggle.setAttribute("aria-pressed", String(visible));
      labels.toggleAttribute("hidden", !visible);
    });
  }
}

function renderResearch(id, record) {
  const paragraphs = (record?.text || "").trim().split(/\n\s*\n/).filter(Boolean);
  if (!paragraphs.length && !record?.figure?.src) return;
  const target = get(id + "-content");
  if (!target) return;
  target.replaceChildren();
  for (const paragraph of paragraphs) {
    target.append(element("p", "", paragraph));
  }
  if (record.figure?.src) {
    const { src, alt, caption } = record.figure;
    const figure = element("figure", "research-figure");
    const image = element("img");
    image.src = src;
    image.alt = alt || "";
    image.loading = "lazy";
    figure.append(image);
    if (caption) figure.append(element("figcaption", "", caption));
    target.append(figure);
  }
}

function renderEntries(target, label, entries, renderEntry) {
  const body = element("div");
  target.replaceChildren();
  if (entries.length > 1) {
    const picker = element("div", "entry-picker");
    const name = element("label", "", label);
    const select = element("select");
    select.id = target.id + "-entry";
    name.htmlFor = select.id;
    entries.forEach(({ title }, index) => {
      const option = element("option", "", title);
      option.value = index;
      select.append(option);
    });
    select.addEventListener("change", () => update(Number(select.value)));
    picker.append(name, select);
    target.append(picker);
  }
  target.append(body);
  update(0);

  function update(index) {
    body.querySelectorAll("video").forEach((video) => video.pause());
    body.replaceChildren();
    renderEntry(body, entries[index]);
  }
}

function renderPair(target, comparison) {
  const grid = element("div", "comparison-grid");
  const videos = [comparison.fixed, comparison.active].map((clip, index) => {
    const label = clip.label || ["Fixed viewpoint", "Active viewpoint"][index];
    const card = element("figure", "media-card");
    const { wrapper, video } = media(clip, comparison.title + " — " + label);
    const caption = element("figcaption", "comparison-label");
    const dot = element("span", index ? "comparison-dot active-dot" : "comparison-dot");
    dot.setAttribute("aria-hidden", "true");
    caption.append(dot, label);
    card.append(caption, wrapper);
    grid.append(card);
    return video;
  });
  const tools = element("div", "compare-tools");
  const play = button("Play both from start", "control primary");
  const pause = button("Pause both");
  const status = element("span", "playback-status");
  status.setAttribute("role", "status");
  let playbackRequest = 0;
  play.addEventListener("click", async () => {
    const request = ++playbackRequest;
    status.textContent = "";
    try {
      await Promise.all(videos.map(async (video) => {
        video.currentTime = 0;
        await video.play();
      }));
    } catch {
      if (request !== playbackRequest) return;
      videos.forEach((video) => video.pause());
      status.textContent = "Could not start both videos. Check the clips and try again.";
    }
  });
  pause.addEventListener("click", () => {
    playbackRequest += 1;
    videos.forEach((video) => video.pause());
    status.textContent = "";
  });
  tools.append(play, pause, status);
  target.append(element("h4", "entry-title", comparison.title), grid, tools);
  if (comparison.caption) target.append(element("p", "media-note", comparison.caption));
}

function renderSkills(entries) {
  if (!entries.length) return;
  const target = get("skills-content");
  const filters = element("div", "filters");
  filters.setAttribute("role", "group");
  filters.setAttribute("aria-label", "Filter skill videos");
  const grid = element("div", "skills-grid");
  const cards = entries.map((skill) => {
    const card = element("article", "media-card");
    const { wrapper, video } = media(skill, skill.title);
    const body = element("div", "skill-body");
    body.append(element("h4", "", skill.title));
    if (skill.caption) body.append(element("p", "", skill.caption));
    card.append(wrapper, body);
    grid.append(card);
    return { card, video, category: skill.category };
  });
  const categories = [...new Set(entries.map(({ category }) => category).filter(Boolean))];
  const buttons = (categories.length ? [null, ...categories] : []).map((category) => {
    const filter = button(category || "All skills");
    filter.setAttribute("aria-pressed", String(category === null));
    filter.addEventListener("click", () => {
      buttons.forEach((other) => other.setAttribute("aria-pressed", String(other === filter)));
      for (const { card, video, category: cardCategory } of cards) {
        card.hidden = category !== null && cardCategory !== category;
        if (card.hidden) video.pause();
      }
    });
    filters.append(filter);
    return filter;
  });
  target.replaceChildren();
  if (buttons.length) target.append(filters);
  target.append(grid);
}

function renderRollout(target, rollout) {
  const { wrapper, video } = media(rollout, rollout.title, "metadata");
  const grid = element("div", "rollout-grid");
  const steps = [...(rollout.steps || [])]
    .filter(({ time, label }) => Number.isFinite(time) && time >= 0 && label)
    .sort((a, b) => a.time - b.time);
  grid.classList.toggle("no-chapters", !steps.length);
  const player = element("div", "rollout-player");
  player.append(wrapper);
  grid.append(player);

  if (steps.length) {
    const panel = element("div", "chapter-panel");
    const list = element("ol", "chapter-list");
    const notes = element("dl", "step-notes");
    notes.setAttribute("aria-label", "Current step annotations");
    notes.hidden = true;
    if (steps.some(({ observation, manipulation }) => observation || manipulation)) {
      player.append(notes);
    }

    let activeStep = -1;
    const chapters = steps.map(({ time, label }) => {
      const minute = Math.floor(time / 60);
      const second = String(Math.floor(time % 60)).padStart(2, "0");
      const control = button("", "chapter-button");
      control.append(element("span", "chapter-time", minute + ":" + second), element("span", "", label));
      control.addEventListener("click", () => {
        video.currentTime = time;
        video.play().catch(() => {});
        updateChapter(time);
      });
      const item = element("li");
      item.append(control);
      list.append(item);
      return control;
    });
    function updateChapter(currentTime) {
      let active = -1;
      steps.forEach(({ time }, index) => {
        if (time <= currentTime && !chapters[index].disabled) active = index;
      });
      if (active === activeStep) return;
      chapters[activeStep]?.removeAttribute("aria-current");
      chapters[active]?.setAttribute("aria-current", "step");
      activeStep = active;

      const step = steps[active];
      notes.replaceChildren();
      for (const [label, description] of [
        ["Observation", step?.observation],
        ["Manipulation", step?.manipulation],
      ]) {
        if (!description) continue;
        const row = element("div");
        row.append(element("dt", "", label), element("dd", "", description));
        notes.append(row);
      }
      notes.hidden = !notes.childElementCount;
    }
    video.addEventListener("timeupdate", () => updateChapter(video.currentTime));
    video.addEventListener("durationchange", () => {
      chapters.forEach((control, index) => {
        control.disabled = steps[index].time >= video.duration;
      });
      updateChapter(video.currentTime);
    });
    video.addEventListener("error", () => {
      chapters.forEach((control) => { control.disabled = true; });
      updateChapter(video.currentTime);
    });
    updateChapter(0);
    panel.append(element("h4", "", "Hand–eye timeline"), list);
    grid.append(panel);
  }
  target.append(element("h4", "entry-title", rollout.title), grid);
  if (rollout.caption) target.append(element("p", "media-note", rollout.caption));
}

renderHero();

get("abstract-summary").hidden = Boolean(project.overview?.text?.trim());
renderResearch("research", project.overview);
renderResearch("protocol", project.protocol);
renderResearch("results", project.results);

const pairs = project.comparisons.filter(({ fixed, active }) => fixed?.src && active?.src);
if (pairs.length) renderEntries(get("comparisons"), "Comparison", pairs, renderPair);
const skills = project.skills.filter(({ src }) => src);
renderSkills(skills);
const rollouts = project.rollouts.filter(({ src }) => src);
if (rollouts.length) renderEntries(get("rollouts-content"), "Experiment", rollouts, renderRollout);
const extraExamples = { perception: pairs.length, skills: skills.length, rollouts: rollouts.length };
for (const [section, count] of Object.entries(extraExamples)) {
  get(section).hidden = !count;
  if (count) get("task-examples").hidden = false;
}
for (const link of document.querySelectorAll("[data-example]")) {
  if (extraExamples[link.dataset.example]) link.href = "#" + link.dataset.example;
}
renderTaskGallery(get("task-gallery"), project.taskDemos || {});

const citation = get("bibtex");
if (project.bibtex.trim()) citation.textContent = project.bibtex.trim();

const copyCitation = get("copy-citation");
const citationFeedback = get("citation-feedback");
copyCitation.hidden = false;
copyCitation.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(citation.textContent);
    citationFeedback.textContent = "Copied to clipboard.";
  } catch {
    const selection = window.getSelection();
    const range = document.createRange();
    range.selectNodeContents(citation);
    selection.removeAllRanges();
    selection.addRange(range);
    citationFeedback.textContent = "Citation selected. Use your device’s copy command.";
  }
});
