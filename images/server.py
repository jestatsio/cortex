#!/usr/bin/env python3
"""Image generation for cortex.jestats.io, wrapping mflux on this machine.

Serves POST /v1/images/generations in the OpenAI shape on 127.0.0.1:8790,
behind the Cloudflare tunnel. oMLX has no image endpoints, so this small
service fills that one gap. It holds no keys of its own: the caller's
bearer key is checked against oMLX (GET /v1/models on 127.0.0.1:8000)
before any work starts.

Models:
  z-image-turbo    mflux-generate-z-image-turbo (works today)
  flux.1-schnell   mflux-generate --model schnell (needs the FLUX license
                   accepted on this machine's Hugging Face account)

One generation runs at a time. A second caller gets a 429.
"""
import base64
import json
import os
import subprocess
import tempfile
import threading
import time
import urllib.request
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

OMLX_MODELS_URL = "http://127.0.0.1:8000/v1/models"
GEN_LOCK = threading.Lock()
SUBPROCESS_PATH = "/opt/homebrew/bin:/Users/erichare/.local/bin:/usr/local/bin:/usr/bin:/bin"
TIMEOUT_SECONDS = 900

MODELS = ("z-image-turbo", "flux.1-schnell")


def error_body(message, err_type, code=None):
    err = {"message": message, "type": err_type}
    if code:
        err["code"] = code
    return {"error": err}


def check_key(auth_header):
    """True when oMLX accepts the caller's key."""
    if not auth_header:
        return False
    req = urllib.request.Request(OMLX_MODELS_URL, headers={"Authorization": auth_header})
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status == 200
    except urllib.error.HTTPError:
        return False
    except Exception:
        return False


def parse_size(size):
    if not size:
        return 1024, 1024
    try:
        w, h = str(size).lower().split("x")
        w, h = int(w), int(h)
    except Exception:
        return None
    if not (256 <= w <= 2048 and 256 <= h <= 2048):
        return None
    return w, h


def generate(model, prompt, width, height, seed, steps):
    """Run mflux. Returns (png_bytes, None) or (None, (status, message))."""
    tmpdir = tempfile.mkdtemp(prefix="cortex-img-")
    out = os.path.join(tmpdir, "image.png")
    env = dict(os.environ)
    env["PATH"] = SUBPROCESS_PATH
    env["HOME"] = "/Users/erichare"
    if model == "z-image-turbo":
        cmd = ["mflux-generate-z-image-turbo", "--prompt", prompt,
               "--width", str(width), "--height", str(height), "--output", out]
    else:
        cmd = ["mflux-generate", "--model", "schnell", "--prompt", prompt,
               "--steps", str(steps or 4), "--quantize", "4",
               "--width", str(width), "--height", str(height), "--output", out]
    if seed is not None:
        cmd += ["--seed", str(seed)]
    if model == "z-image-turbo" and steps is not None:
        cmd += ["--steps", str(steps)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True,
                              timeout=TIMEOUT_SECONDS, env=env)
    except subprocess.TimeoutExpired:
        return None, (504, "Generation took too long and was stopped.")
    if proc.returncode != 0 or not os.path.exists(out):
        tail = (proc.stderr or proc.stdout or "").strip()
        if "GatedRepoError" in tail or "authorized list" in tail or "restricted" in tail:
            return None, (502, "FLUX.1-schnell is not available yet. Its license "
                               "has not been accepted on this machine's "
                               "Hugging Face account.")
        print("mflux failed:", tail[-2000:], flush=True)
        return None, (502, "The image model failed on this machine. "
                           "The error has been logged.")
    with open(out, "rb") as f:
        data = f.read()
    try:
        os.remove(out)
        os.rmdir(tmpdir)
    except OSError:
        pass
    return data, None


class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/health":
            self.send_json(200, {"ok": True})
        else:
            self.send_json(404, error_body("Not found.", "invalid_request_error"))

    def do_POST(self):
        if self.path.split("?")[0] != "/v1/images/generations":
            self.send_json(404, error_body("Not found.", "invalid_request_error"))
            return
        if not check_key(self.headers.get("Authorization")):
            self.send_json(401, error_body(
                "Missing or invalid API key.", "invalid_request_error",
                "invalid_api_key"))
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("bad length")
            payload = json.loads(self.rfile.read(length))
        except Exception:
            self.send_json(400, error_body(
                "The request body must be JSON.", "invalid_request_error"))
            return

        model = payload.get("model") or "z-image-turbo"
        if model not in MODELS:
            self.send_json(400, error_body(
                "Unknown image model. Use z-image-turbo or flux.1-schnell.",
                "invalid_request_error"))
            return
        prompt = payload.get("prompt")
        if not prompt or not isinstance(prompt, str):
            self.send_json(400, error_body(
                "A prompt is required.", "invalid_request_error"))
            return
        if payload.get("n", 1) != 1:
            self.send_json(400, error_body(
                "Only one image per request (n=1).", "invalid_request_error"))
            return
        if payload.get("response_format", "b64_json") != "b64_json":
            self.send_json(400, error_body(
                "Only response_format b64_json is supported.",
                "invalid_request_error"))
            return
        size = parse_size(payload.get("size"))
        if size is None:
            self.send_json(400, error_body(
                "size must look like 1024x1024, each side between 256 and 2048.",
                "invalid_request_error"))
            return
        width, height = size
        seed = payload.get("seed")
        if seed is not None and not isinstance(seed, int):
            self.send_json(400, error_body(
                "seed must be an integer.", "invalid_request_error"))
            return
        steps = payload.get("steps")
        if steps is not None and not isinstance(steps, int):
            self.send_json(400, error_body(
                "steps must be an integer.", "invalid_request_error"))
            return

        if not GEN_LOCK.acquire(blocking=False):
            self.send_json(429, error_body(
                "The Studio is already generating an image. "
                "Try again in a few seconds.", "rate_limit_error", "busy"))
            return
        try:
            data, failure = generate(model, prompt, width, height, seed, steps)
        finally:
            GEN_LOCK.release()
        if failure is not None:
            status, message = failure
            self.send_json(status, error_body(message, "server_error"))
            return
        self.send_json(200, {
            "created": int(time.time()),
            "data": [{"b64_json": base64.b64encode(data).decode()}],
        })

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8790), Handler).serve_forever()
