# Cortex page — deploy notes

- Source of truth: this folder (~/workspace/cortex-page). Build: python token
  replacement from index-v4-template.html into index.html (logos from
  /tmp/logos/logos.json; refetch brand SVGs if that file is gone).
- Deployed on the Studio (since 2026-12-01, moved out of Eric's home folder
  at his request after he trashed the originals and the site 502'd):
  - Page service files: ~/.local/share/cortex-page/ on the Studio
    (launchd io.jestats.cortex-page, 127.0.0.1:8787, plist backups
    .bak-20261201-move in ~/Library/LaunchAgents/).
  - Image service files: ~/.local/share/cortex-images/
    (launchd io.jestats.cortex-images, 127.0.0.1:8790).
- Deploy a page edit: scp index.html to ~/.local/share/cortex-page/index.html
  on the Studio (server reads files per request, no restart needed).
  ROUTES changes in server.py need a kickstart of io.jestats.cortex-page.
- Tunnel: ~/.cloudflared/cortex.yml on the Studio (agent
  io.jestats.cortex-cloudflared). Whitelisted paths: /, the four .sh
  installers, /favicon.svg, /og-image.png -> :8787; /v1/images/generations
  -> :8790; /v1/* API -> oMLX :8000; everything else 404.
- SSH from the VM: flags inline, never via a shell variable (the
  ProxyCommand breaks): -i /home/hatch/.ssh/id_ed25519
  -o UserKnownHostsFile=/home/hatch/.ssh/known_hosts
  -o "ProxyCommand=python3 /home/hatch/workspace/bin/proxy-connect.py %h %p"
  erichare@100.125.72.55

## Also relocated 2026-12-01 (same cleanup)
- ~/studio-monitor -> ~/.local/share/studio-monitor (OrbStack compose stack;
  data in named volumes prom-data/grafana-data, folder holds config only;
  Grafana 127.0.0.1:3001, Prometheus 127.0.0.1:9090; docker binary at
  ~/.orbstack/bin/docker, always pass --context orbstack).
- ~/whisper-out -> ~/.local/share/whisper-out (one test transcript, no refs).
