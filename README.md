# Veeam B&R API for Checkmk — 2.0.1

Read-only Checkmk special agent for Veeam Backup & Replication REST API.

[Download veeam_native-2.0.1.mkp](releases/veeam_native-2.0.1.mkp) · [SHA-256 checksums](SHA256SUMS.txt) · [Changelog](CHANGELOG.md)

## Linux appliance monitoring

Enable **Appliance OS (Node Exporter)** in the existing **Veeam B&R API** rule. Configure HTTPS metrics sharing in Veeam and supply the separate metrics credentials if required. The site reads `https://HOST/metrics` on port 443. Use a trusted CA and a matching hostname. The REST and metrics endpoints have independent TLS verification settings. No additional appliance packages or Prometheus server are required.

- **Backup Viewer mode** skips server information, configuration backup and WAN accelerators. License monitoring remains independently selectable.
- **Veeam OS Services** groups the reported Veeam units. The summary lists up to five issues. Open the details for all unit states. Under **Veeam OS usage, services, disk latency and exporter**, set **Allowed stopped services** to comma-separated exact unit names including the `.service` suffix. Explicit failures and missing units still alert. A binary running indicator cannot distinguish stopped from failed.
- CPU, memory, swap, paging, load, uptime, filesystems, network and disk checks use the counters available on the appliance. Allow two samples for rates. Disk checks include IOPS, latency, busy time and queue depth when available.
- Device mapper and optical disks are excluded from new discovery by default. Enable them in the appliance rule if needed. Review failed collectors before listing any exact names in **Ignored exporter collectors**.

After upgrading, activate changes and rescan the host. Accept **Veeam OS Services** and check its details before removing old individual unit checks. Review vanished disks separately. Existing job and repository checks keep their names.

## Support

- Checkmk **2.4 and 2.5** (public v1/v2 plugin APIs; test with your exact patch level).
- Veeam B&R REST API at `https://HOST:9419`, API version configurable (`1.3-rev2` by default).
- Requires `requests` in the Python environment of the Checkmk site.
- Monitoring of VBR jobs returned by `/api/v1/jobs/states`, including VMware, Hyper-V, Backup Copy, and other job types exposed by VBR.
- CustomPlatform `PlatformBackupJob` execution sessions (e.g. HPE Morpheus VM Essentials backup jobs).
- CustomPlatform `PlatformSnapshotJob` sessions (including Kasten policies synchronized to VBR, when exposed there).
- Backup repositories: connectivity and free capacity (default WARN <=20%, CRIT <=10%).
- Optional inventory and per-object checks are **off by default**.

The plugin monitors **available REST data**. Unsupported workloads or restrictions such as `HTTP 400 - License restrictions apply` are reported as missing data, **not** success.

## Job status and age policy

`Veeam Job Monitoring` is a per-host/per-item Checkmk check-parameter rule. It supports:

| Age policy | WARN | CRIT |
|---|---:|---:|
| Disabled (default) | — | — |
| Daily | 30 hours | 48 hours |
| Weekly | 8 days | 10 days |
| Monthly | 35 days | 40 days |
| Custom | user-defined | user-defined |

A job's result `Failed` remains **CRIT** and `Warning` remains **WARN** regardless of the age setting. Running jobs are not treated as failed just because a previous result is absent. `Inactive` is not an error on its own. Disabled jobs and missing execution results have their own configurable severity.

**Why age monitoring is opt-in:** `/jobs/states` and CustomPlatform sessions do not consistently expose job schedules. A global 36/72-hour threshold produces false alarms for weekly/monthly jobs. Assign job-specific rules or groups by interval to detect missed scheduled executions. If you had previously stored explicit `age_warn_hours` / `age_crit_hours` without `age_policy`, the legacy values still apply.

For session-based jobs the last completion time is used where present; for jobs where only `lastRun` is supplied by VBR, the last start time is used and labelled as such.

## Installation

The package is available directly from this repository:

`https://raw.githubusercontent.com/pwladzinski/checkmk-veeam/main/releases/veeam_native-2.0.1.mkp`

Download and install as the Checkmk site user:

```bash
wget -O /tmp/veeam_native-2.0.1.mkp \
  https://raw.githubusercontent.com/pwladzinski/checkmk-veeam/main/releases/veeam_native-2.0.1.mkp
echo 'c720d3273edebf671c7fd0a36b02e9a6dc9d1400eadde54d82a574ec79576b53  /tmp/veeam_native-2.0.1.mkp' | sha256sum -c - || exit 1
mkp add /tmp/veeam_native-2.0.1.mkp
# Disable any previously enabled veeam_native version, for example:
# mkp disable veeam_native 1.0.0
mkp enable veeam_native 2.0.1
cmk -R
```

Then configure **Setup → Agents → Other integrations → Veeam B&R API** with address,
port (default 9419), username, password and TLS verification. Run service discovery on
the monitored Veeam host.

The default package is job-focused. Assign `Veeam Job Monitoring` check-parameter
rules to backup schedules (daily, weekly, monthly or custom) when you need stale
backup alerts. Failed jobs remain CRIT regardless of the age policy.

Existing configured Checkmk services keep their identities, except genuinely
duplicated job names may get a clearer suffix (`[backup]` or `[snapshot]`).

Installing the package from GitHub **does not enable automatic updates**.
You can re-download and install a newer MKP as it is published.

## Caveats

- Morpheus and Kasten job discovery is execution-history based (default look-back: 14 days); jobs with no session in this window are not discoverable. Increase look-back for less frequent jobs, mindful of collection time.
- CustomPlatform does not uniquely mean Morpheus or Kasten; metadata is preserved.
- `/api/v1/jobs/states` may not expose schedules or last completion time for every job type.
- A `Valid` license does not guarantee every REST endpoint is licensed or accessible to the API user.
- REST service probes show collection time and failed mandatory endpoints.
- SSL certificate validation should be enabled with a trusted CA in production.

## License

GPL-2.0-only. Copyright (c) 2026 Pawel Wladzinski.
