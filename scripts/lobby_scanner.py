"""Local Windows WIA adapter for one lobby scanner. Run with --help."""
import argparse
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import subprocess
import threading
from urllib.parse import urlsplit

ADDRESS = ("127.0.0.1", 17653)
MAX_BYTES = 12 * 1024 * 1024


def acquire():
    command = Path(__file__).with_name("scan_page.ps1").read_text(encoding="utf-8")
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-Command", command],
        capture_output=True, check=True, timeout=90,
    )
    image = base64.b64decode(result.stdout.strip(), validate=True)
    if not image.startswith(b"\xff\xd8") or len(image) > MAX_BYTES:
        raise ValueError("Invalid scanner output")
    return image


def make_handler(origin, scan=acquire):
    busy = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def reply(self, status, body=b"", allowed=False):
            self.send_response(status)
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            if allowed:
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Methods", "POST")
                self.send_header("Access-Control-Allow-Headers", "X-Lobby-Scan")
                self.send_header("Access-Control-Allow-Private-Network", "true")
            if body:
                self.send_header("Content-Type", "image/jpeg")
            self.end_headers()
            if body:
                self.wfile.write(body)

        def trusted(self):
            return (
                self.path == "/scan"
                and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
                and self.headers.get("Origin") == origin
            )

        def do_OPTIONS(self):
            if self.trusted():
                self.reply(204, allowed=True)
            else:
                self.reply(403)

        def do_POST(self):
            if not self.trusted() or self.headers.get("X-Lobby-Scan") != "1":
                return self.reply(403)
            if not busy.acquire(blocking=False):
                return self.reply(409, allowed=True)
            try:
                try:
                    data = scan()
                except (OSError, subprocess.SubprocessError, ValueError):
                    return self.reply(503, allowed=True)
                self.reply(200, data, allowed=True)
            finally:
                busy.release()

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True, help="Exact school website origin")
    origin = parser.parse_args().origin
    url = urlsplit(origin)
    if (not url.hostname or url.username or url.password or
        origin != f"{url.scheme}://{url.netloc}" or
        not (url.scheme == "https" or
             (url.scheme == "http" and url.hostname in {"127.0.0.1", "localhost"}))):
        parser.error("Use the exact HTTPS origin, or localhost for a demo")
    ThreadingHTTPServer(ADDRESS, make_handler(origin)).serve_forever()
