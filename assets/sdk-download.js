// Assemble the SDK only on request. The ZIP headers and compressed code come
// from prepare-sdk.py. The public sample files can be cached and retried individually.
const button = document.querySelector("[data-sdk]");
const status = document.querySelector("[data-sdk-status]");
const root = new URL("./media/sdk-v1.1.0/", import.meta.url);

async function read(file, signal, hash) {
  for (let attempt = 0; ; attempt++) {
    signal.throwIfAborted();
    try {
      const response = await fetch(new URL(file, root), {
        signal, mode: "same-origin", cache: attempt ? "reload" : "default"
      });
      if (!response.ok) throw new Error(file);
      const bytes = new Uint8Array(await response.arrayBuffer());
      if (hash) {
        const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        const hex = Array.from(digest, b => b.toString(16).padStart(2, "0")).join("");
        if (hash !== hex) throw new Error(file);
      }
      return bytes;
    } catch (error) {
      if (signal.aborted || attempt >= 2) throw error;
      await new Promise(resolve => setTimeout(resolve, 500 * (attempt + 1)));
    }
  }
}

async function buildArchive(signal) {
  const index = await read("index.json" + new URL(import.meta.url).search, signal);
  const { name, size, parts, framingHash } = JSON.parse(new TextDecoder().decode(index));
  const framing = await read("archive.bin?v=" + framingHash.slice(0, 12), signal, framingHash);
  const archive = new Uint8Array(size);
  let cursor = 0, start = 0;
  for (const [, offset, length] of parts) {
    const end = start + offset - cursor;
    archive.set(framing.subarray(start, end), cursor);
    start = end;
    cursor = offset + length;
  }
  archive.set(framing.subarray(start), cursor);

  let next = 0, done = 0;
  async function worker() {
    while (next < parts.length) {
      const [file, offset, length, hash] = parts[next++];
      const sample = await read(file, signal, hash);
      if (sample.length !== length) throw new Error(file);
      archive.set(sample, offset);
      done++;
      if (done % 5 === 0) status.textContent = Math.floor(100 * done / parts.length) + "%";
    }
  }
  await Promise.all(Array.from({ length: 6 }, worker));
  return { name, archive };
}

let active;
button.hidden = false;
button.addEventListener("click", async () => {
  if (active) {
    active.abort();
    return;
  }
  active = new AbortController();
  const label = button.querySelector("span");
  const original = label.textContent;
  label.textContent = "Cancel download";
  status.textContent = "0%";
  try {
    const { name, archive } = await buildArchive(active.signal);
    active.signal.throwIfAborted();
    const link = document.createElement("a");
    link.href = URL.createObjectURL(new Blob([archive], { type: "application/zip" }));
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    status.textContent = "Ready";
  } catch {
    status.textContent = active.signal.aborted ? "ZIP" : "Retry";
    active.abort();
  } finally {
    label.textContent = original;
    active = null;
  }
});
