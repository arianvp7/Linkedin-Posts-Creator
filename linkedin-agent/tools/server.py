from __future__ import annotations

import json
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

from tools.app import build_app_html

# Shared pipeline state
state: dict = {"status": "idle", "step": "idle", "error": None}
state_lock = threading.Lock()


def _update_state(**kwargs: object) -> None:
    with state_lock:
        state.update(kwargs)


def _run_pipeline(config: dict) -> None:
    try:
        _update_state(status="running", step="research", error=None)

        from tools.research import run_research
        competitors_raw = config.get("competitors", "")
        if isinstance(competitors_raw, str):
            competitor_urls = [u.strip() for u in competitors_raw.splitlines() if u.strip()]
        else:
            competitor_urls = competitors_raw

        topic = config.get("topic", "")
        research_brief = run_research(competitor_urls, topic)

        _update_state(step="writing")

        from tools.writer import write_posts
        posts = write_posts(
            research_brief=research_brief,
            user_profile=config,
            topic=topic,
            post_count=int(config.get("post_count", 3)),
        )

        _update_state(step="images")

        from tools.images import generate_all_images
        image_files = generate_all_images(posts)

        # Persist image list alongside posts
        output_dir = Path(__file__).parent.parent / "output"
        (output_dir / "images_manifest.json").write_text(
            json.dumps(image_files, indent=2)
        )

        _update_state(status="done", step="done")

    except Exception as exc:
        _update_state(status="error", step="error", error=str(exc))
        import traceback
        traceback.print_exc()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt: str, *args: object) -> None:  # silence default logs
        pass

    def _send_json(self, data: object, code: int = 200) -> None:
        body = json.dumps(data).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html: str) -> None:
        body = html.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path) -> None:
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._send_html(build_app_html())

        elif path == "/api/status":
            with state_lock:
                self._send_json(dict(state))

        elif path == "/api/results":
            output_dir = Path(__file__).parent.parent / "output"
            research = None
            posts = []
            images = []

            brief_file = output_dir / "research_brief.json"
            if brief_file.exists():
                research = json.loads(brief_file.read_text())

            posts_file = output_dir / "posts.json"
            if posts_file.exists():
                posts = json.loads(posts_file.read_text())

            manifest = output_dir / "images_manifest.json"
            if manifest.exists():
                images = json.loads(manifest.read_text())

            self._send_json({"research": research, "posts": posts, "images": images})

        elif path.startswith("/images/"):
            filename = path[len("/images/"):]
            if ".." in filename or "/" in filename:
                self.send_response(400)
                self.end_headers()
                return
            img_path = Path(__file__).parent.parent / "output" / "images" / filename
            if img_path.exists():
                self._send_file(img_path)
            else:
                self.send_response(404)
                self.end_headers()

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/api/generate":
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length)
            try:
                config = json.loads(body)
            except json.JSONDecodeError:
                self._send_json({"error": "Invalid JSON"}, 400)
                return

            with state_lock:
                if state["status"] == "running":
                    self._send_json({"error": "Pipeline already running"}, 409)
                    return

            thread = threading.Thread(target=_run_pipeline, args=(config,), daemon=True)
            thread.start()
            self._send_json({"ok": True})

        else:
            self.send_response(404)
            self.end_headers()


def start_server(port: int = 3000) -> None:
    server = HTTPServer(("", port), Handler)
    print(f"LinkedIn Agent running at http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
