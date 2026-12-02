#!/usr/bin/env python3
"""Tiny static server for the cortex.jestats.io developer page.

Serves only the landing page and the setup scripts, on
127.0.0.1:8787, behind the Cloudflare tunnel. Everything else is a 404.
"""
import os
from http.server import BaseHTTPRequestHandler, HTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
ROUTES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/pi.sh": ("pi.sh", "text/plain; charset=utf-8"),
    "/codex.sh": ("codex.sh", "text/plain; charset=utf-8"),
    "/claude.sh": ("claude.sh", "text/plain; charset=utf-8"),
    "/opencode.sh": ("opencode.sh", "text/plain; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
    "/og-image.png": ("og-image.png", "image/png"),
    "/status.json": ("status.json", "application/json"),
}

VOICE_NAME = __import__("re").compile(r"^[A-Za-z0-9_-]+\.mp3$")


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/voices/"):
            name = path[len("/voices/"):]
            fpath = os.path.join(ROOT, "voices", name)
            if VOICE_NAME.match(name) and os.path.isfile(fpath):
                with open(fpath, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "audio/mpeg")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "public, max-age=86400")
                self.end_headers()
                self.wfile.write(body)
                return
        route = ROUTES.get(path)
        if route is None:
            body = b"not found\n"
            self.send_response(404)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        name, ctype = route
        with open(os.path.join(ROOT, name), "rb") as f:
            body = f.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8787), Handler).serve_forever()
