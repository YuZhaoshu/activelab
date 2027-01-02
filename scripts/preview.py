"""Preview local site edits with published media from GitHub Pages."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "/activelab/"
PAGES = {"index.html", "challenge.html", "leaderboard.html", "eval.html", "submit.html"}
PAGES_HOST = "yuzhaoshu.github.io"


class PreviewServer(ThreadingHTTPServer):
    # Browsers may open several tabs and request modules and media concurrently.
    request_queue_size = 64


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self):
        # SimpleHTTPRequestHandler uses send_head for both GET and HEAD.
        request = urlsplit(self.path)
        path = unquote(request.path)
        if not path.startswith(PREFIX) or "\x00" in path:
            return self.send_error(404)

        name = path[len(PREFIX):] or "index.html"
        parts = name.split("/")
        if name not in PAGES and parts[0] != "assets":
            return self.send_error(404)
        if any(not part or part.startswith(".") for part in parts):
            return self.send_error(404)

        local = (ROOT / name).resolve()
        if not (local.parent == ROOT and local.name in PAGES) and ROOT / "assets" not in local.parents:
            return self.send_error(404)
        if local.is_file():
            self.path = "/" + quote(local.relative_to(ROOT).as_posix())
            return super().send_head()
        if parts[:2] == ["assets", "media"]:
            url = urlunsplit(("https", PAGES_HOST, PREFIX + quote(name), request.query, ""))
            self.send_response(307)
            self.send_header("Location", url)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None
        return self.send_error(404)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    options = parser.parse_args()
    handler = partial(PreviewHandler, directory=str(ROOT))
    with PreviewServer(("127.0.0.1", options.port), handler) as server:
        print(f"http://127.0.0.1:{server.server_port}{PREFIX}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
