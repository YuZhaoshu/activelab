import { demoIndex } from "./demo-index.js?v=03d4162eb5f9";
import { catalog } from "./tasks.js?v=f6a1914b9fc8";
import { button, element, media } from "./ui.js?v=c2b703d71cf3";

function tasksWithMedia(demos) {
  return catalog.flatMap(({ label: category, kind = "atomic", keywords = "", tasks }) => tasks.map((title) => {
    const id = title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
    const demo = demos[id];
    const groups = [];
    for (const recording of demoIndex[id]?.embodiments || []) {
      const views = recording.views.filter((view) => view.src);
      if (views.length) groups.push({ label: recording.label, views, embodiment: true });
    }
    const views = (demo?.views || []).filter((view) => view.src || view.image);
    if (views.length) {
      groups.push({ label: views.some((view) => view.src) ? "Task recording" : "Demonstration stills", views });
    }
    if (demo?.frames?.length) {
      groups.push({ label: "Experiment stills", views: demo.frames, sequence: true, credit: demo.credit });
    }
    return {
      id,
      title: title.charAt(0).toUpperCase() + title.slice(1),
      category,
      searchText: [title, category, keywords].join(" ").toLowerCase(),
      kind,
      groups,
      thumbnail: groups.flatMap((group) => group.views).map((view) => view.poster || view.image).find(Boolean),
      hasVideo: groups.some((group) => group.views.some((view) => view.src)),
      featured: Boolean(demo?.featured),
      steps: demo?.steps || [],
    };
  })).sort((left, right) => Number(Boolean(right.groups.length)) - Number(Boolean(left.groups.length)));
}

export function renderTaskGallery(gallery, demos) {
  const tasks = tasksWithMedia(demos);
  const get = (id) => gallery.querySelector("#" + id);
  const kinds = [...gallery.querySelectorAll("[data-kind]")];
  const search = get("task-search");
  const category = get("task-category");
  const embodiment = get("task-embodiment");
  const withMedia = get("task-media-filter");
  withMedia.closest("label").hidden = tasks.every((task) => task.groups.length > 0);
  if (embodiment) {
    const labels = new Set(tasks.flatMap((task) => task.groups.filter((group) => group.embodiment).map((group) => group.label)));
    embodiment.replaceChildren(new Option("All embodiments", ""));
    for (const label of labels) embodiment.add(new Option(label, label));
    embodiment.hidden = labels.size < 2;
  }
  const toolbar = get("gallery-toolbar");
  const toggle = get("gallery-toggle");
  const listTitle = get("gallery-list-title");
  const results = get("gallery-results");
  const status = get("gallery-status");
  const title = get("gallery-task-title");
  const stage = get("gallery-stage");
  const hoverPreview = get("gallery-hover-preview");
  const recordingOptions = get("gallery-recording-options");
  const viewOptions = get("gallery-view-options");
  const note = get("gallery-media-note");
  const steps = get("gallery-steps");
  const previous = get("gallery-previous");
  const next = get("gallery-next");
  const position = get("gallery-position");
  const mobile = window.matchMedia("(max-width: 820px)");
  const hoverPointer = window.matchMedia("(hover: hover) and (pointer: fine)");
  const withPreviews = tasks.filter((task) => task.groups.length).sort((left, right) =>
    Number(right.hasVideo) - Number(left.hasVideo) || Number(right.featured) - Number(left.featured)
  );
  const levels = new Map();
  for (const task of withPreviews) {
    if (!levels.has(task.kind)) levels.set(task.kind, task);
  }
  const byLevel = ["atomic", "composed", "experiment"].map((level) => levels.get(level)).filter(Boolean);
  const featured = [...new Set([...byLevel, ...withPreviews, ...tasks])].slice(0, 3);

  const requested = new URLSearchParams(window.location.search).get("task");
  let kind = "all";
  let selected = tasks.find(({ id }) => id === requested);
  let displayed;
  let displayedGroup;
  let pendingPlayback;
  let expanded = Boolean(selected && !featured.includes(selected));
  let hoverTimer;
  let matches = [];
  const rows = new Map();

  function chooseKind(value) {
    if (kind === value && category.options.length) return;
    kind = value;
    for (const control of kinds) {
      control.setAttribute("aria-pressed", String(control.dataset.kind === kind));
    }
    const categories = [...new Set(tasks
      .filter((task) => kind === "all" || task.kind === kind)
      .map((task) => task.category))].sort((a, b) => a.localeCompare(b));
    category.replaceChildren(new Option("All categories", ""));
    if (categories.length > 1) {
      for (const name of categories) category.add(new Option(name));
    }
    category.disabled = categories.length < 2;
    updateList();
  }

  function updateList() {
    const query = search.value.trim().toLowerCase();
    const featuredSelection = selected && !featured.includes(selected) ? [selected, ...featured.slice(0, 2)] : featured;
    matches = expanded ? tasks.filter((task) =>
      (kind === "all" || task.kind === kind) &&
      (!category.value || task.category === category.value) &&
      (!embodiment?.value || task.groups.some((group) => group.embodiment && group.label === embodiment.value)) &&
      (!withMedia.checked || task.groups.length) &&
      task.searchText.includes(query)
    ) : featuredSelection;

    clearHover();
    rows.clear();
    results.replaceChildren(...matches.map(createRow));
    if (!matches.length) {
      results.append(element("li", "gallery-no-results", "No matching tasks. Try changing the filters."));
    }
    const available = matches.filter(({ groups }) => groups.length).length;
    status.textContent = expanded
      ? matches.length + (matches.length === 1 ? " task" : " tasks") +
        (available < matches.length ? " · " + available + " with media" : "")
      : tasks.length + " tasks in the library";
    results.scrollTop = 0;
    selectTask(matches.includes(selected) ? selected : matches[0]);
    revealSelectedRow();
  }

  function createRow(task) {
    const item = element("li");
    const control = button("", "gallery-task");
    const thumbnail = task.thumbnail;
    if (thumbnail) {
      const image = element("img", "gallery-thumbnail");
      image.src = thumbnail;
      image.alt = "";
      image.loading = "lazy";
      control.append(image);
    } else {
      const icon = element("span", "gallery-thumbnail gallery-thumbnail-blank");
      icon.setAttribute("aria-hidden", "true");
      control.append(icon);
    }
    const text = element("span", "gallery-task-text");
    text.append(element("strong", "", task.title), element("span", "", task.category));
    control.append(text);
    if (thumbnail) {
      control.addEventListener("pointerenter", (event) => {
        if (!hoverPointer.matches || event.pointerType !== "mouse" || task === selected) return;
        hoverTimer = window.setTimeout(() => {
          const video = stage.querySelector("video");
          if (video && !video.paused) return;
          const frame = element("img");
          frame.alt = "";
          frame.src = thumbnail;
          hoverPreview.replaceChildren(frame, element("p", "gallery-hover-label", task.title));
          hoverPreview.hidden = false;
        }, 300);
      });
      control.addEventListener("pointerleave", clearHover);
    }
    control.addEventListener("click", () => {
      selectTask(task, true);
      if (mobile.matches) {
        title.focus({ preventScroll: true });
        title.scrollIntoView({ block: "start" });
      }
    });
    rows.set(task, control);
    item.append(control);
    return item;
  }

  function clearHover() {
    window.clearTimeout(hoverTimer);
    hoverPreview.hidden = true;
    hoverPreview.replaceChildren();
  }

  function selectTask(task, updateAddress = false) {
    clearHover();
    rows.get(selected)?.removeAttribute("aria-current");
    selected = task;
    rows.get(selected)?.setAttribute("aria-current", "true");
    const index = matches.indexOf(task);
    previous.disabled = index < 1;
    next.disabled = index < 0 || index >= matches.length - 1;
    position.textContent = index < 0 ? "0 tasks" : (index + 1) + " of " + matches.length;

    if (task && updateAddress) {
      const url = new URL(window.location.href);
      url.searchParams.set("task", task.id);
      url.hash = "tasks";
      window.history.replaceState(window.history.state, "", url);
    }
    if (task === displayed && (!embodiment?.value || displayedGroup?.label === embodiment.value)) return;
    displayed = task;

    get("gallery-category").textContent = task?.category || "";
    title.textContent = task?.title || "No matching tasks";
    const groups = task?.groups || [];
    const matchingGroup = groups.findIndex((group) => group.embodiment && group.label === embodiment?.value);
    options(recordingOptions, "Source", groups.map((group) => group.label), (index) => {
      const group = groups[index];
      const labels = (group?.views || []).map((view, i) => group.sequence
        ? "Step " + (i + 1) : view.label || "View " + (i + 1));
      viewOptions.setAttribute("aria-label", group?.sequence ? "Experiment steps" : "Camera views");
      options(viewOptions, group?.sequence ? "Step" : "Camera", labels, (i) => {
        showView(group?.views[i], task, group, i);
      }, group?.sequence ? group.views.map((view, i) => labels[i] + " — " + view.label) : []);
    }, [], Math.max(0, matchingGroup));

    const sequence = task?.steps || [];
    steps.hidden = !sequence.length;
    steps.querySelector("ol").replaceChildren(...sequence.map((step) => element("li", "", step)));
  }

  function options(container, heading, labels, select, accessibleLabels = [], selectedIndex = 0) {
    container.replaceChildren();
    container.hidden = labels.length < 2;
    if (!container.hidden) {
      container.append(element("span", "gallery-picker-label", heading));
      const controls = labels.map((label, index) => {
        const control = button(label);
        if (accessibleLabels[index]) control.setAttribute("aria-label", accessibleLabels[index]);
        control.setAttribute("aria-controls", stage.id);
        control.setAttribute("aria-pressed", String(index === selectedIndex));
        control.addEventListener("click", () => {
          if (control.getAttribute("aria-pressed") === "true") return;
          for (const item of controls) item.setAttribute("aria-pressed", String(item === control));
          select(index);
        });
        return control;
      });
      container.append(...controls);
    }
    select(selectedIndex);
  }

  function showView(view, task, group, viewIndex) {
    const previousVideo = stage.querySelector("video");
    // A second switch can arrive while the first video's metadata is still loading.
    const playback = previousVideo && view?.src && group === displayedGroup
      ? pendingPlayback || {
        time: previousVideo.currentTime,
        playing: !previousVideo.paused && !previousVideo.ended,
        rate: previousVideo.playbackRate,
        muted: previousVideo.muted,
      } : null;
    displayedGroup = group;
    pendingPlayback = playback;
    if (previousVideo) {
      previousVideo.pause();
      previousVideo.removeAttribute("src");
      previousVideo.load();
    }
    stage.replaceChildren();
    note.hidden = !view;
    if (!view) {
      stage.append(element("p", "gallery-empty", task ? "No recording is linked for this task." : "Adjust the filters to find a task."));
      return;
    }
    const label = view.label || "Task view";
    const type = view.src ? "Video" : "Demonstration frame";
    const source = group.sequence ? "Step " + (viewIndex + 1) + " of " + group.views.length : (view.src ? group.label : "");
    note.textContent = [source, label, type, group.credit, view.caption].filter(Boolean).join(" · ");
    if (view.src) {
      const description = view.alt || [task.title, group.label, label].join(" — ");
      const { video, wrapper } = media(view, description, "metadata");
      stage.append(wrapper);
      if (playback) {
        video.muted = playback.muted;
        video.playbackRate = playback.rate;
        video.addEventListener("loadedmetadata", () => {
          if (!stage.contains(video)) return;
          const end = Number.isFinite(video.duration) ? video.duration : playback.time;
          if (playback.time > 0) video.currentTime = Math.min(playback.time, end);
          pendingPlayback = null;
        }, { once: true });
        // Request playback during the camera-button gesture. Metadata restores the time before playback starts.
        if (playback.playing) video.play().catch(() => {});
      }
    } else {
      const image = element("img");
      image.alt = view.alt || (group.sequence ? task.title + " — " + label : task.title);
      image.src = view.image;
      image.addEventListener("error", () => {
        if (image.parentNode === stage) {
          stage.replaceChildren(element("p", "gallery-empty", "This image could not be loaded."));
        }
      });
      stage.append(image);
    }
  }

  function revealSelectedRow() {
    const row = rows.get(selected);
    if (!row) return;
    const viewport = results.getBoundingClientRect();
    const rect = row.getBoundingClientRect();
    if (rect.top < viewport.top) results.scrollTop -= viewport.top - rect.top;
    if (rect.bottom > viewport.bottom) results.scrollTop += rect.bottom - viewport.bottom;
  }

  function move(delta) {
    const task = matches[matches.indexOf(selected) + delta];
    if (!task) return;
    selectTask(task, true);
    revealSelectedRow();
  }

  function setExpanded(value) {
    expanded = value;
    toolbar.hidden = !expanded;
    results.toggleAttribute("data-lenis-prevent", expanded);
    toggle.setAttribute("aria-expanded", String(expanded));
    toggle.textContent = expanded ? "Show featured" : "Browse all tasks";
    listTitle.textContent = expanded ? "Task library" : "Featured tasks";
  }

  toggle.addEventListener("click", () => {
    setExpanded(!expanded);
    updateList();
  });
  hoverPointer.addEventListener("change", clearHover);

  for (const control of kinds) {
    control.addEventListener("click", () => chooseKind(control.dataset.kind));
  }
  for (const link of document.querySelectorAll('[data-task-kind][href="#tasks"]')) {
    link.addEventListener("click", () => {
      setExpanded(true);
      search.value = "";
      withMedia.checked = false;
      category.value = "";
      if (embodiment) embodiment.value = "";
      if (kind === link.dataset.taskKind) updateList();
      else chooseKind(link.dataset.taskKind);
    });
  }

  search.addEventListener("input", updateList);
  category.addEventListener("change", updateList);
  embodiment?.addEventListener("change", updateList);
  withMedia.addEventListener("change", updateList);
  previous.addEventListener("click", () => move(-1));
  next.addEventListener("click", () => move(1));
  setExpanded(expanded);
  chooseKind("all");
}
