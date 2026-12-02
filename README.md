# Cortex

Configuration and source for [cortex.jestats.io](https://cortex.jestats.io), a
personal LLM API running on a Mac Studio (Apple M5 Ultra, 512 GB) and exposed
through a Cloudflare Tunnel. One API key, every protocol: OpenAI chat and
responses, Anthropic messages, embeddings, reranking, image generation,
speech to text, and text to speech.

## What runs where

Everything lives on the Studio under launchd, as user `erichare`.

| Piece | LaunchAgent | Local address | Source here |
| --- | --- | --- | --- |
| Developer page, status, voice samples | `io.jestats.cortex-page` | 127.0.0.1:8787 | `page/` → `~/.local/share/cortex-page/` |
| Image generation companion (mflux wrapper) | `io.jestats.cortex-images` | 127.0.0.1:8790 | `images/` → `~/.local/share/cortex-images/` |
| Status probe, every 4 minutes | `io.jestats.cortex-status` | writes `page/status.json` | `page/status_probe.py` |
| Cloudflare Tunnel | `io.jestats.cortex-cloudflared` | — | `tunnel/cortex.yml` → `~/.cloudflared/cortex.yml` |
| Model serving (oMLX app) | the app itself | 127.0.0.1:8000 | not in this repo |

## Public surface

Tunnel `cortex` (26df95d5-e263-4485-b374-469c7ebc0acc) with a path whitelist in
`tunnel/cortex.yml`:

- `/`, the four setup scripts, `/favicon.svg`, `/og-image.png`, `/status.json`,
  and `/voices/*.mp3` go to the page server on 8787.
- `/v1/images/generations` goes to the image companion on 8790.
- The rest of `/v1/*` goes to oMLX on 8000.
- Everything else is a 404.
- `cortex-admin.jestats.io` reaches the oMLX admin behind Cloudflare Access.

## Models, as of 2026-12-01

Inkling-2-Mini-oQ4e-mtp (the default), qwen3.8-27b, bge-m3, bge-reranker-v2-m3,
whisper-large-v3-turbo-local, and Kokoro-82M-bf16 for text to speech. Images
come from mflux: z-image-turbo works today; flux.1-schnell is wired but its
Hugging Face license acceptance is still pending. The live list is whatever
`https://cortex.jestats.io/status.json` says right now. The probe behind that
file exists so the page can never advertise a model the API is not serving.

## Working on it

Page edits: work in `page/`, where `index-v4-template.html` is the source and
`index.html` is the build (token replacement; see `page/DEPLOY-NOTES.md`).
Copy changed files into `~/.local/share/cortex-page/` on the Studio. The page
server reads files per request, so content edits land immediately; route
changes in `server.py` need a restart:

    launchctl kickstart -k gui/$(id -u)/io.jestats.cortex-page

Tunnel changes: edit `~/.cloudflared/cortex.yml`, validate, then restart:

    /opt/homebrew/bin/cloudflared tunnel --config ~/.cloudflared/cortex.yml ingress validate
    launchctl kickstart -k gui/$(id -u)/io.jestats.cortex-cloudflared

(YAML path regexes in the tunnel config must be single-quoted.)

Setup scripts (`page/pi.sh`, `codex.sh`, `claude.sh`, `opencode.sh`) are served
by the page server and run by visitors with their own key; they prompt for the
key and never carry one.

## Generated files, not in git

- `page/status.json`, rewritten by the probe every four minutes.
- `page/voices/*.mp3`, Kokoro samples. Regenerate with `page/gen_voices.py`.

One exception: `page/og-image.png`, the link-preview card, is committed on
purpose so a restore does not need the render step. Its source is
`page/og-image.svg`; re-render the PNG whenever the SVG changes.

## Not in this repo

Secrets and app state stay on the machine, by design:

- Tunnel credentials: `~/.cloudflared/26df95d5-e263-4485-b374-469c7ebc0acc.json`
- oMLX settings and API keys: `~/.omlx/settings.json` (the probe and the image
  service read the caller's key from there or from the request, in place)
- The oMLX model cache: `~/.omlx/`

Losing the machine means re-creating the tunnel credentials and re-issuing API
keys. Everything else restores from this repo plus the oMLX app.
