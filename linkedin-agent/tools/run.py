from __future__ import annotations

import sys
import os
import webbrowser
import threading
from pathlib import Path

# Ensure project root is on sys.path so `tools.*` imports work
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent.parent / ".env")


def _open_browser(port: int) -> None:
    import time
    time.sleep(0.8)
    webbrowser.open(f"http://localhost:{port}")


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))

    # Ensure output dirs exist
    output = Path(__file__).parent.parent / "output" / "images"
    output.mkdir(parents=True, exist_ok=True)

    threading.Thread(target=_open_browser, args=(port,), daemon=True).start()

    from tools.server import start_server
    start_server(port)
