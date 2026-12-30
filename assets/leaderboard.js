// Keep scores and ranking rules independent, including when following a shared URL.
const url = new URL(location.href);
const challenge = url.searchParams.get("board") === "challenge" ||
  (!url.searchParams.has("board") && url.hash === "#metrics");
const active = challenge ? "challenge" : "rss";
const get = id => document.getElementById(id);
get(challenge ? "rss-board" : "challenge-board").remove();
get(active + "-board").hidden = false;
get(challenge ? "pilot-link" : "paper-link").setAttribute("aria-current", "page");

if (challenge) {
  document.title = "Challenge leaderboard · ActiveLab";
  get("board-intro").textContent = "The Challenge ranks policies by task success across 16 tasks and 160 real-robot trials.";
  await import("./challenge-board.js?v=75e2be9574c1");
} else {
  document.title = "RSS paper leaderboard · ActiveLab";
  await import("./paper-board.js?v=94f37b1a0884");
}
if (challenge && url.hash === "#metrics") {
  get("metrics").open = true;
  get("metrics").scrollIntoView({ behavior: "instant" });
}
