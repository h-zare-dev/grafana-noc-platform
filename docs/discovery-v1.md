# Optional target discovery v1

Optional interoperable interface. Each project ships this specification locally and tests using fixtures. No cross-repository imports, shared database, credentials or synchronous deployment dependency.

Standalone mode uses file_sd_configs with a local JSON file. Integrated mode uses an authenticated private HTTPS GET /api/v1/discovery/node-exporters with a suggested 60-second refresh. A producer returns a complete JSON array, HTTP 200 and application/json. No write operation or command execution is exposed. Example:

```json
[{"targets":["192.0.2.10:9100"],"labels":{"server_id":"demo-01","instance":"demo-node","provider":"lab","country":"de","role":"linux","pool":"lab-a","environment":"lab"}}]
```

Use one record per endpoint. Require unique server_id and instance, valid address and port, all labels strings, no secrets. server_id is immutable for a host lifetime. Rename or IP changes start new Prometheus series; correlate with server_id. A replacement gets a new identity. Keep arbitrary user groups out of labels. Do not mix an old and new source in the same job. Optional additional labels may be ignored.

Publish validated snapshots atomically. Reject conflicting identities and invalid endpoints. Persist a last-known-good snapshot for recovery. A broken source returns a non-success status, never a successful empty list. Require explicit administrative approval for intentional removal of all targets. Alert separately on freshness and missing expected hosts. On failure restore the previous file discovery configuration and verify target parity and scrape health.

Test without the other repository using local JSON, a stub HTTP endpoint and synthetic series. Include add, rename, IP change, deletion, duplicate ID, empty list, bad TLS, stale source and restart during outage. Monitor counts, expected labels and discovery age. Optional annotations carry UTC timestamps, operation ID, server ID and outcome only. Failure of an annotation must not fail the deployment.

## Enable the optional pull client

Use Python 3.10+ and a private HTTPS origin. Provision a separate read token (24–512 printable ASCII characters without spaces, owner only, mode 0600) via a secret manager. Require a trusted server certificate. The producer must supply X-Snapshot-Unix in whole UTC epoch seconds. Synchronize clocks. The default maximum age is 180s. This client enforces exactly the seven labels above and canonical addresses, including bracketed IPv6. Use persistent IDs, plain names and codes. It rejects redirects, oversized and empty responses. Keep output directories writable only by trusted operators.

Run once into a separate file first. Compare target counts and IDs with your expected list. Stop other writers and preserve the original file outside the mounted directory before switching. Schedule the second command once a minute with a single service account from this checkout.

```bash
python3 scripts/discovery.py https://discovery.example.org:9443 --token-file /run/secrets/discovery --ca /etc/noc/ca.pem --output targets/preview.json
python3 scripts/discovery.py https://discovery.example.org:9443 --token-file /run/secrets/discovery --ca /etc/noc/ca.pem --metrics /var/lib/node_exporter/textfile_collector/discovery.prom
python3 -m unittest discover -s tests -v
```

Omit --ca with a system-trusted CA. Omit --metrics unless a local node exporter is configured to read that directory and is itself scraped. The client locks the full refresh and writes targets atomically. The last distinct file remains in targets/targets.json.previous. Source failures exit nonzero and leave the working snapshot in place. A metrics write failure can occur after publication. Retry the sync alone. To revert, stop the timer, atomically restore the saved standalone file and verify up and Targets. Do not mix pull with a delegated writer.

Import dashboards/discovery.json in Grafana and select Prometheus. The age and missing panels are fleet-wide. The other panels use the five metadata filters. Optionally mount ./rules at /etc/prometheus/rules read-only and add the top-level rule_files list containing /etc/prometheus/rules/discovery.yml. Validate with promtool check rules and check config before reloading. Enable freshness and expected-series alerts only after verifying the textfile metrics. Route alerts separately. No notification channel or remediation is installed.
