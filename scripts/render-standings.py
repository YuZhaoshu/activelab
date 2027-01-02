"""Render a reviewed public standings export locally. Never fetch data or publish."""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

PAGE = Path(__file__).resolve().parents[1] / "leaderboard.html"
START, END = "<!-- standings:start -->", "<!-- standings:end -->"
METRICS = ("tsr", "atp", "aps", "mrs")
FIELDS = {"rank", "team", "model", "version", "pr", *METRICS}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
PRIVATE = re.compile(r"[@/\\<>]|[0-9a-f]{40}|(?:hf_|gh[pousr]_|github_pat_)[a-z0-9_]{16,}", re.I)


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(pairs):
    obj = dict(pairs)
    check(len(obj) == len(pairs), "Duplicate field")
    return obj


def render(data, approved):
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    check(sha256(encoded.encode()).hexdigest() == approved, "Unapproved export digest")
    check(isinstance(data, dict) and data.keys() == {"schema", "rows"} and
          data["schema"] == "activelab.standings/1" and isinstance(data["rows"], list)
          and data["rows"], "Expected a nonempty public standings export")
    seen, previous, rows = set(), None, []
    for i, row in enumerate(data["rows"], 1):
        check(isinstance(row, dict) and row.keys() == FIELDS, "Unexpected fields")
        team, name, version = row["team"], row["model"], row["version"]
        check(all(isinstance(s, str) and s.strip() and s.isprintable() and not PRIVATE.search(s)
                  for s in (team, name, version)), "Unsafe public label")
        check(ID.fullmatch(team) and ID.fullmatch(version) and len(name) <= 90 and team not in seen,
              "Invalid or repeated team or model")
        seen.add(team)
        check(type(row["pr"]) is int and 0 < row["pr"] < 2**53, "Invalid PR number")
        check(all(type(row[k]) in (int, float) and 0 <= row[k] <= 1 for k in METRICS),
              "Invalid metric")
        points = (row["tsr"] * 160, row["atp"] * 5000)
        key = tuple(round(p) for p in points)
        check(all(abs(p - k) < 1e-8 for p, k in zip(points, key)), "Inconsistent trial counts")
        check(previous is None or key <= previous, "Wrong score order")
        if key != previous:
            rank = i
        check(type(row["rank"]) is int and row["rank"] == rank, "Inconsistent rank")
        previous = key
        metrics = "".join(f"<td>{row[k]:.2%}</td>" for k in METRICS)
        rows.append(f'          <tr><td>{rank}</td><th scope="row">{escape(team)}</th>'
                    f'<td>{escape(name)} <small>{escape(version)}</small></td>{metrics}</tr>')
    headings = "".join(f'<th scope="col">{k}</th>' for k in ("Rank", "Team", "Model", "TSR", "ATP", "APS", "MRS"))
    return "\n".join([
        '    <div class="shell standings-results" role="region" aria-label="Challenge results" tabindex="0">',
        '      <table><caption>160 trials per model · <a href="./challenge.html#scoring">Scoring</a></caption>',
        f'        <thead><tr>{headings}</tr></thead>', '        <tbody>', *rows,
        '        </tbody>', '      </table>', '    </div>'
    ])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    parser.add_argument("--approved-sha256", required=True)
    parser.add_argument("--output", type=Path, default=PAGE)
    args = parser.parse_args()
    try:
        data = json.loads(args.export.read_text(encoding="utf-8"), object_pairs_hook=unique)
        table = render(data, args.approved_sha256)
        page = PAGE.read_text(encoding="utf-8")
        check(page.count(START) == page.count(END) == 1 and page.index(START) < page.index(END),
              "Missing standings area")
        before, after = page.split(START)[0], page.split(END)[1]
        before = before.replace("ActiveLab Challenge leaderboard. Coming soon.", "ActiveLab Challenge leaderboard.")
        before = before.replace('  <meta name="robots" content="noindex">\n', '')
        args.output.write_text(f"{before}{START}\n{table}\n    {END}{after}", encoding="utf-8")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
