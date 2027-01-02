// Preview only. Read a small SDK receipt locally, never the archive contents.
const form = document.querySelector("#eval-form");
const picker = form.querySelector("#eval-files");
const drop = form.querySelector(".eval-drop");
const list = form.querySelector(".eval-files");
const status = form.querySelector("#files-status");
const error = form.querySelector("#files-error");
form.addEventListener("submit", event => event.preventDefault());

const teamID = /^[a-zA-Z0-9][a-zA-Z0-9._-]{0,63}$/;
const hexSHA = /^[0-9a-f]{64}$/i;
const filename = /^[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,199}$/;
const repoPart = /^[a-zA-Z0-9_](?:[a-zA-Z0-9_.-]{0,94}[a-zA-Z0-9_])?$/;
const hasToken = /(?:hf_|gh[pousr]_|github_pat_)[a-z0-9_]{16,}/i;
const selected = new Map();
const imported = new Map();
let receipt = {};
let generation = 0;

// Accept one affiliation, including names like Texas A&M University or Example Co., Ltd.
function singleOrganization(value) {
  const name = value.normalize("NFKC").replace(/,\s*(?:inc|ltd|llc|plc|corp|limited)\.?$/i, "");
  return /[\p{L}\p{N}]/u.test(name) && !/[,;、|/\\+\r\n\t\u2028\u2029]|\s&\s|\b[A-Z]{2,}\s*(?:&| and )\s*[A-Z]/.test(name) &&
    !/(?:大学|学院|公司|研究所)\s*[和与及&]|\b(?:university|college|institute)\s+and\s+.*\b(?:university|college|institute)\b/i.test(name);
}

// Text inputs otherwise join lines silently when a list is pasted.
function checkOrganizationPaste(event) {
  const text = event.clipboardData?.getData("text/plain").trim();
  if (!text || !/[\r\n]/.test(text)) return;
  event.preventDefault();
  const input = event.currentTarget;
  input.setRangeText(text.replace(/[\r\n]+/g, "; "));
  validate(input);
}

function message(input) {
  const { name, required } = input;
  const value = input.value.trim();
  if (!value) return required ? "This field is required." : "";
  if (hasToken.test(value)) return "Remove the access token.";
  if (name === "organization" && (value.length > 140 || !singleOrganization(value))) {
    return "Enter one organization only. Use a shorter name if needed.";
  }
  if (["model", "team_id", "version"].includes(name) && /[@/\\<>]|[0-9a-f]{40}/i.test(value)) {
    return "Use a public label without addresses, paths or hashes.";
  }
  if (name === "email" && (input.validity.typeMismatch || !/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value))) {
    return "Enter a valid email address.";
  }
  if (name === "pr_url" && !/^https:\/\/github\.com\/YuZhaoshu\/activelab\/pull\/[1-9][0-9]*$/.test(input.value)) {
    return "Use https://github.com/YuZhaoshu/activelab/pull/ followed by the PR number.";
  }
  if (name === "repo") {
    const parts = value.split("/");
    if (parts.length !== 2 || !parts.every(p => repoPart.test(p)) || /\.\.|--|\.git$/.test(value)) {
      return "Use owner/model-name without a URL.";
    }
  }
  if ((name === "revision" || name === "pr_head") && !/^[a-f0-9]{40}$/i.test(input.value)) {
    return "Enter all 40 hexadecimal characters.";
  }
  if (name === "sha256" && !hexSHA.test(value)) return "Enter all 64 hexadecimal characters.";
  if (name.endsWith("_path")) {
    const parts = value.split("/");
    if (!parts.every(p => filename.test(p))) return "Enter a relative repository path without spaces.";
    if (name === "archive_path" && !value.endsWith(".tar")) return "Use a path ending in .tar.";
    if (name === "recheck_path" && parts.at(-1) !== "recheck.json") return "Use the path to recheck.json.";
  }
  if ((name === "team_id" || name === "version") && !teamID.test(value)) {
    return "Start with a letter or digit. Use only letters, digits, hyphens, dots and underscores.";
  }
  const entered = name === "sha256" ? value.toLowerCase() : value;
  if (receipt[name] && entered !== receipt[name]) return "This value differs from the selected SDK receipt.";
  return "";
}

function validate(input, msg = message(input)) {
  const feedback = document.getElementById(input.name + "-error");
  input.setCustomValidity(msg);
  input.setAttribute("aria-invalid", String(Boolean(msg)));
  const description = [input.dataset.hint, msg && feedback.id].filter(Boolean).join(" ");
  if (description) input.setAttribute("aria-describedby", description);
  else input.removeAttribute("aria-describedby");
  feedback.textContent = msg;
}

for (const input of form.querySelectorAll(".eval-grid input")) {
  const feedback = document.createElement("small");
  feedback.className = "eval-error";
  feedback.id = input.name + "-error";
  feedback.setAttribute("aria-live", "polite");
  input.dataset.hint = input.getAttribute("aria-describedby") || "";
  input.setAttribute("aria-invalid", "false");
  input.parentElement.append(feedback);
  if (input.name === "organization") input.addEventListener("paste", checkOrganizationPaste);
  input.addEventListener("blur", () => validate(input));
  input.addEventListener("input", () => {
    imported.delete(input.name);
    if (input.getAttribute("aria-invalid") === "true") validate(input);
  });
}

async function readReceipt(file) {
  if (file.size > 16 * 1024 ** 2 + 65536) throw new Error("Receipt exceeds the SDK size limit.");
  let r;
  try {
    r = JSON.parse(await file.text());
  } catch {
    throw new Error("Cannot read recheck.json. Choose the JSON receipt generated by the SDK.");
  }
  if (r?.schema !== "activelab.sdk.archive-recheck/1" || r.sdk !== "1.1.0" ||
      !["SMOKE_OK", "REVIEW"].includes(r.verdict) ||
      ![r.submission_id, r.policy, r.version, r.archive_sha256].every(v => typeof v === "string" && !hasToken.test(v)) ||
      !teamID.test(r.submission_id) || !teamID.test(r.version) || !hexSHA.test(r.archive_sha256) ||
      !r.policy.trim() || r.policy.length > 90 || /[\x00-\x1f\x7f]/.test(r.policy)) {
    throw new Error("Choose a recheck.json receipt from Participant SDK v1.1.");
  }
  return { team_id: r.submission_id, model: r.policy, version: r.version, sha256: r.archive_sha256.toLowerCase() };
}

// Preserve edits and repository subdirectories when files are replaced or removed.
function refreshFields() {
  const suggested = { ...receipt, archive_path: selected.get("archive")?.name, recheck_path: selected.get("receipt")?.name };
  for (const name of ["archive_path", "recheck_path", "team_id", "model", "version", "sha256"]) {
    const input = form.elements.namedItem(name);
    if (!input.value || input.value === imported.get(name)) {
      input.value = suggested[name] || "";
      if (input.value) imported.set(name, input.value);
      else imported.delete(name);
    }
    if (input.value) {
      validate(input);
    } else {
      validate(input, "");
    }
  }
}

function renderFiles() {
  list.replaceChildren();
  list.hidden = !selected.size;
  for (const [key, file] of selected) {
    const row = document.createElement("li");
    const name = document.createElement("code");
    name.textContent = file.name;
    const size = document.createElement("small");
    const scale = Math.min(3, Math.floor(Math.log10(file.size) / 3));
    size.textContent = Number((file.size / 1000 ** scale).toFixed(2)) + " " + ["B", "KB", "MB", "GB"][scale];
    const remove = document.createElement("button");
    remove.type = "button";
    remove.textContent = "Remove";
    remove.setAttribute("aria-label", "Remove " + file.name);
    remove.addEventListener("click", () => {
      generation++;
      selected.delete(key);
      if (key === "receipt") receipt = {};
      error.textContent = "";
      renderFiles();
      status.textContent = file.name + " removed.";
      picker.focus();
    });
    row.append(name, size, remove);
    list.append(row);
  }
  refreshFields();
}

async function choose(files) {
  if (!files.length) return;
  const current = ++generation;
  error.textContent = "";
  const batch = new Map();
  try {
    for (const file of files) {
      const key = file.name === "recheck.json" ? "receipt" : "archive";
      if (batch.has(key) || (key === "archive" && !file.name.endsWith(".tar"))) {
        throw new Error("Choose one .tar archive and one recheck.json receipt, together or separately.");
      }
      if (!file.size) throw new Error("Empty files cannot be used. Choose the SDK output files.");
      if (file.size > 65 * 1024 ** 3) throw new Error("Archive exceeds 65 GiB.");
      if (!filename.test(file.name) || hasToken.test(file.name)) throw new Error("Choose a valid SDK file name without spaces or tokens.");
      batch.set(key, { name: file.name, size: file.size });
    }
    const json = files.find(file => file.name === "recheck.json");
    const fields = json ? await readReceipt(json) : receipt;
    if (current !== generation) return;
    receipt = fields;
    for (const [key, file] of batch) selected.set(key, file);
    renderFiles();
    status.textContent = files.map(file => file.name).join(" and ") + " selected." + (json ? " Receipt fields imported." : "");
  } catch (e) {
    if (current === generation) error.textContent = e.message + (selected.size ? " Selection unchanged." : "");
  }
}

picker.addEventListener("change", () => {
  const files = Array.from(picker.files);
  picker.value = "";
  choose(files);
});
window.addEventListener("dragover", event => {
  if (!event.dataTransfer?.types.includes("Files")) return;
  event.preventDefault();
  const over = drop.contains(event.target);
  drop.classList.toggle("is-over", over);
  event.dataTransfer.dropEffect = over ? "copy" : "none";
});
drop.addEventListener("dragleave", () => drop.classList.remove("is-over"));
window.addEventListener("drop", event => {
  drop.classList.remove("is-over");
  if (!event.dataTransfer?.types.includes("Files")) return;
  event.preventDefault();
  if (drop.contains(event.target)) choose(Array.from(event.dataTransfer.files));
});
picker.disabled = false;
