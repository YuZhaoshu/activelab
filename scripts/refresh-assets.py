"""Refresh local CSS and module URLs so Pages visitors receive changed assets."""
import hashlib
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = re.compile(r'"(\./[^"?]+\.(?:css|js))(?:\?v=[\da-f]+)?"')
finished = set()


def refresh(path):
    if path in finished:
        return
    finished.add(path)
    source = path.read_text(encoding="utf-8")

    def version(match):
        child = path.parent / match[1]
        if child.suffix == ".js" and "vendor" not in child.parts:
            refresh(child)
        digest = hashlib.sha256(child.read_bytes()).hexdigest()[:12]
        return f'"{match[1]}?v={digest}"'

    updated = LINK.sub(version, source)
    if updated != source:
        path.write_text(updated, encoding="utf-8")
        print(path.relative_to(ROOT))


if __name__ == "__main__":
    for page in sorted(ROOT.glob("*.html")):
        refresh(page)
