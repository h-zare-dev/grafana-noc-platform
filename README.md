# Grafana NOC Platform

Self-hosted Linux and network monitoring with Prometheus and Grafana. Runs independently of Ansible, Telegram and any application panel.

## What this snapshot contains

The supplied Docker Compose topology, Prometheus configuration and a synthetic file-discovery example. The example expects a Linux node exporter on the same host. The private target list is deliberately absent. Named volumes, time series, users, data sources, dashboards, alert rules and notification channels are **not included**. This is a configuration baseline, not a backup or an upstream Grafana fork.

## First run in an isolated Linux lab

Use a fresh directory, a Linux host with Docker Compose v2, no conflicting container names or ports, and an existing exporter. The baseline uses host networking and floating image tags. Restrict access to ports 3000, 9090 and 9100 before starting. Never point a test installation at existing production volumes. Pin reviewed images before production.

```bash
cp -n targets/targets.example.json targets/targets.json
docker compose config --quiet
docker compose run --rm --no-deps --entrypoint /bin/promtool prometheus check config /etc/prometheus/prometheus.yml
docker compose up -d
docker compose ps
```

Open Grafana at http://127.0.0.1:3000 from the host or a secure administrative connection. Complete the administrator setup. Add a Prometheus data source pointing at http://127.0.0.1:9090 and test it. In Explore, query `up{job="marzban_nodes"}`. Expect one series equal to 1 if the example exporter is reachable. If missing, inspect Targets in Prometheus, the JSON and the mounted directory. A zero indicates a failed scrape.

Replace the local ignored target file with validated JSON via an atomic rename. Keep the last working copy. Do not commit machine addresses or secrets. Stop a lab with `docker compose down` without deleting volumes. The original 15-second scrape interval, 15-day retention and legacy job label remain for compatibility.

## Design documents

- [Independent NOC roadmap](docs/roadmap.md)
- [Optional discovery contract](docs/discovery-v1.md)

Optional HTTPS discovery, a dashboard and alert templates are available. Follow the discovery guide to opt in. Standalone file discovery remains the default.
