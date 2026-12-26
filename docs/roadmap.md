# Grafana NOC Platform · delivery plan

Status — design proposal. Build a standalone service first. Inventory controllers, application panels, probes and notification providers are replaceable integrations. No SSH keys, deployment privileges, Ansible checkout or Telegram identity are required by the core stack.

## N0 · Recoverable baseline

- Track compose, scrape configuration and synthetic targets. Record actual image digests on the source host before any upgrade. Pin the tested pair. Preserve the existing job name until queries, variables and rules have migration tests.
- Inventory dashboards, data-source UIDs, alert groups, templates, policies and mute windows through authorized exports. Remove addresses, tokens, private labels and contact identifiers. Replace organization-specific values with configuration. Keep encrypted backups of actual volumes and secrets outside Git.
- Test compose validation, promtool config/rules, JSON schemas, secret scanning and an isolated restore. Verify a fresh node's metrics, no data when absent, and a dashboard loading with a different data-source UID.
- Exit when a clean host can reproduce the baseline without Ansible and a restore rehearsal preserves history. Revert to pinned prior images and compatible snapshots on migration failure.

## N1 · Coverage and data quality

- Retain standalone file discovery. Add optional HTTP discovery using the local contract, with an explicit switch and one active source per target. Measure stale discovery, duplicate IDs, missing targets and scrape gaps.
- Audit CPU modes, steal, PSI, memory available, OOM, uptime, filesystem, socket states, listen overflow, resets, conntrack, softnet, physical links and application health. Detect unavailable collectors explicitly. Missing metrics must never display as zero.
- Compare actual oldest sample and sample coverage per instance. Measure daily storage growth and disk headroom before selecting 30–45 days of detailed retention. Use recording rules for longer-term rates and capacity. A longer retention setting cannot restore missing data.
- Exit when a lab rename preserves logical identity and an unavailable collector is visibly distinguished from a failed host. Roll back by restoring the last validated discovery source and labels.

## N2 · Four operator dashboards

| View | Decisions and evidence |
| --- | --- |
| Overview | Available services, expected vs reporting targets, incidents and throughput by provider, role, country and pool. Count service traffic at one defined boundary. |
| Network | Per-interface RX/TX, PPS, normalized drops, errors, softnet, qdisc when collected, latency and external probes. Separate local TCP retransmits from transit traffic. |
| Linux and capacity | CPU by core, steal, PSI, available RAM, OOM, container restarts, FD usage, conntrack headroom and queue pressure. Display P95/P99 next to present value and sample coverage. |
| Operations | Deployments, maintenance, version changes, certificate and backup age, incident timeline, acknowledgement and recovery time. External integrations may be absent. |

Use stable dashboard UIDs and data-source variables. Verify every panel with a single target, several pools, an empty range and an exporter outage. Archive previous dashboards before replacement.

## N3 · Actionable alerts

Audit live rules before migration. Preserve changes already made by operators. Treat CPU and RAM above 80% across the fleet as rapid-warning candidates. Test a 50% sustained traffic fall for 5 minutes on a designated high-impact node and 15 minutes on others with a prior load floor of 50 Mbps. Monitor scrape failure separately over 5 minutes. Document evaluation cadence, query window, pending duration and notification delay independently.

Add OOM increments, persistent listen overflow, conntrack failures, memory pressure, sudden restarts, disappearing targets and a missing external heartbeat. Route by severity and pool, inhibit dependent noise, notify recovery and expire maintenance windows. Keep credentials external. Test healthy, short spike, sustained fault, data loss, reset and recovery fixtures. Replay on historical data before enabling live delivery. Keep one alert owner during cutover. Roll back to the exported rules when notifications duplicate or fail.

## N4 · Incident investigation and independent checks

Add controlled service probes from two independent locations. Keep exporter reachability, service readiness and measured application availability distinct. Capture deployment annotations and read-only application summaries using optional adapters. Build runbooks for resource pressure, queue overflow, failed scrapes and missing targets. Each names the evidence, escalation owner, safe next step and recovery test. Never trigger a restart solely from a dashboard alert.

Test a healthy exporter with an unhealthy service, one bad probe location and a complete NOC outage. An independent heartbeat receiver must report loss of monitoring without relying on this Grafana instance.

## N5 · Operations and acceptance

Track detection time, recovery time, duplicate notifications, percentage of expected samples and capacity headroom by role. Compare similar traffic windows before and after a canary. Require an operator decision for production remediation. Test upgrades and restores on clean volumes, including an installation with no controller, panel or Telegram. Ship in small versioned releases with a rollback note, owner and test evidence for each phase.

The optional discovery consumer and its health templates are available on development. See [setup](discovery-v1.md). Other milestones retain their existing acceptance criteria.
