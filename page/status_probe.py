#!/usr/bin/env python3
"""Probe the public cortex API and write status.json for the page server.

Reads the API key in place from the oMLX settings (never prints it),
asks https://cortex.jestats.io/v1/models what is actually live, and
records the answer next to this script so the developer page can show
a status line that cannot drift from reality.
"""
import json
import os
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "status.json")


def main():
    status = {"ok": False, "checked_at": int(time.time()), "models": [], "count": 0}
    try:
        with open("/Users/erichare/.omlx/settings.json") as f:
            key = json.load(f)["auth"]["api_key"]
        req = urllib.request.Request("https://cortex.jestats.io/v1/models")
        req.add_header("User-Agent", "curl/8.7.1")
        req.add_header("Authorization", "Bearer " + key)
        with urllib.request.urlopen(req, timeout=30) as r:
            data = json.loads(r.read())
        ids = [m.get("id") for m in data.get("data", []) if m.get("id")]
        status.update({"ok": True, "models": ids, "count": len(ids)})
    except Exception as e:
        status["error"] = type(e).__name__
    tmp = OUT + ".tmp"
    with open(tmp, "w") as f:
        json.dump(status, f)
    os.replace(tmp, OUT)


if __name__ == "__main__":
    main()
