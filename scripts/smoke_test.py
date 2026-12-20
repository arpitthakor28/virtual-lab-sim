#!/usr/bin/env python3
"""Headless Chromium runtime smoke test for Virtual Lab Sim.

Serves the repository locally and loads every HTML lab page to catch:
  - Uncaught JavaScript runtime exceptions (pageerror)
  - console.error logs
  - Missing local assets (HTTP >= 400 on localhost)

Requires: playwright (`pip install playwright && playwright install chromium`)
"""

from __future__ import annotations

import functools
import http.server
import socketserver
import sys
import threading
from pathlib import Path
from urllib.parse import quote

REPO_ROOT = Path(__file__).resolve().parent.parent
SKIP_DIRS = {".git", ".github", "scripts", "templates", "node_modules"}


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


def discover_html_files() -> list[Path]:
    files: list[Path] = []
    for p in REPO_ROOT.rglob("*.html"):
        rel = p.relative_to(REPO_ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        files.append(rel)
    return sorted(files, key=lambda x: x.as_posix().lower())


def main() -> int:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright not installed. Run: pip install playwright && playwright install chromium")
        return 1

    handler = functools.partial(QuietHandler, directory=str(REPO_ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()

    failures: list[str] = []
    labs = discover_html_files()
    base_url = f"http://127.0.0.1:{port}"

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            context = browser.new_context(viewport={"width": 1280, "height": 800})
            page = context.new_page()

            for rel in labs:
                url = f"{base_url}/{quote(rel.as_posix(), safe='/')}"
                page_errors: list[str] = []
                console_errors: list[str] = []
                local_404s: list[str] = []

                def on_page_error(err: Exception, _errs: list[str] = page_errors) -> None:
                    _errs.append(str(err))

                def on_console(msg: object, _cerrs: list[str] = console_errors) -> None:
                    if getattr(msg, "type", "") == "error":
                        text = getattr(msg, "text", "")
                        if "favicon.ico" not in text:
                            _cerrs.append(text)

                def on_response(resp: object, _r404s: list[str] = local_404s) -> None:
                    r_url = getattr(resp, "url", "")
                    status = getattr(resp, "status", 200)
                    if r_url.startswith(base_url) and status >= 400 and "favicon.ico" not in r_url:
                        _r404s.append(f"{status} {r_url}")

                page.on("pageerror", on_page_error)
                page.on("console", on_console)
                page.on("response", on_response)

                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=20000)
                    page.wait_for_timeout(400)
                except Exception as exc:
                    failures.append(f"{rel.as_posix()}: Navigation error -> {exc}")
                finally:
                    page.remove_listener("pageerror", on_page_error)
                    page.remove_listener("console", on_console)
                    page.remove_listener("response", on_response)

                if page_errors or console_errors or local_404s:
                    for e in page_errors:
                        failures.append(f"{rel.as_posix()}: [pageerror] {e}")
                    for e in console_errors:
                        failures.append(f"{rel.as_posix()}: [console.error] {e}")
                    for e in local_404s:
                        failures.append(f"{rel.as_posix()}: [http] {e}")
                else:
                    print(f"  OK    {rel.as_posix()}")

            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    print(f"\nSmoke-tested {len(labs)} pages.")
    if failures:
        print(f"\nFailures ({len(failures)}):")
        for f in failures:
            print(f"  FAIL  {f}")
        return 1

    print("All pages loaded with 0 runtime errors and 0 local 404s.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
