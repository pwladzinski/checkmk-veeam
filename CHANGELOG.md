# Changelog

## 2.0.1 (2026-12-21)

- Add optional Linux appliance monitoring over HTTPS, with dedicated graph and Perf-O-Meter definitions.
- Group service states under Veeam OS Services with per-unit stopped exceptions and missing-unit detection.
- Add disk latency, IOPS, queue depth, utilization, swap activity and per-resource thresholds.
- Add Backup Viewer mode and separate server, configuration and license settings.
- List job names in REST check details and support selective exporter collector exclusions.

## 1.0.0 (2026-11-24)

- Standalone Checkmk 2.4/2.5 Veeam B&R REST monitoring integration.
- Veeam jobs and selected CustomPlatform sessions (HPE Morpheus and Kasten).
- Default job-focused discovery, optional VM/object-level checks.
- Per-job backup-age policies: off, daily, weekly, monthly, custom.
- No false daily-age alerts for weekly or monthly jobs by default.
- Repository availability and free-capacity monitoring.
- Mandatory endpoint and licensing failure reporting.
