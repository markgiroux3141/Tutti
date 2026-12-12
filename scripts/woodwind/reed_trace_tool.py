"""A local tool to trace the oboe reed's high-speed frames by hand (the user, 2026-12-10: "It shows
each frame, I draw the curves ... then I can click submit or something to save in this repo").

Serves the PNGs of a folder and a page to draw on them; Save writes ``traces.json`` beside the
frames (points in each image's own pixels). Per frame: four curves (the upper and lower blade's
outer and inner edges) and the two corners.

    uv run python scripts/woodwind/reed_trace_tool.py
    -> open http://127.0.0.1:8765

    --dir "docs/woodwind/double_reed/high speed camera oboe reed"  (the default)
"""

from __future__ import annotations

import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DIR = ROOT / "docs/woodwind/double_reed/high speed camera oboe reed"

PAGE = Path(__file__).with_suffix(".html")  # the page (kept apart: its lines are long)


def make_handler(folder: Path):
    out = folder / "traces.json"

    def frames() -> list[str]:
        return sorted(
            (p.name for p in folder.glob("*.png")),
            key=lambda n: (int(m.group()) if (m := re.match(r"\d+", n)) else 1 << 30, n),
        )

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802 (http.server's name)
            path = self.path.split("?")[0]
            if path == "/":
                self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
            elif path == "/frames":
                self._send(200, json.dumps(frames()).encode(), "application/json")
            elif path == "/traces":
                d = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
                body = json.dumps(d.get("frames", {})).encode()
                self._send(200, body, "application/json")
            elif path.startswith("/img/"):
                from urllib.parse import unquote

                name = unquote(path[5:])
                if name not in frames():  # only the folder's own PNGs
                    self._send(404, b"no", "text/plain")
                    return
                self._send(200, (folder / name).read_bytes(), "image/png")
            else:
                self._send(404, b"no", "text/plain")

        def do_POST(self) -> None:  # noqa: N802
            if self.path != "/save":
                self._send(404, b"no", "text/plain")
                return
            n = int(self.headers.get("Content-Length", 0))
            try:
                data = json.loads(self.rfile.read(n).decode("utf-8"))
            except ValueError:
                self._send(400, b"bad json", "text/plain")
                return
            doc = {
                "about": "Hand traces of the frames in this folder (scripts/woodwind/"
                "reed_trace_tool.py). Points [x, y] in each image's own pixels, y down; edges "
                "drawn left corner to right; corners [left, right].",
                "frames": data.get("frames", data),
            }
            out.write_text(json.dumps(doc, indent=1), encoding="utf-8", newline="\n")
            self._send(200, b"ok", "text/plain")

        def log_message(self, *a) -> None:  # quiet
            pass

    return Handler


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--dir", type=Path, default=DEFAULT_DIR)
    ap.add_argument("--port", type=int, default=8765)
    a = ap.parse_args()
    folder = a.dir.resolve()
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(folder))
    print(f"tracing {folder}\nopen http://127.0.0.1:{a.port}  (Ctrl+C to stop)")
    srv.serve_forever()


if __name__ == "__main__":
    main()
