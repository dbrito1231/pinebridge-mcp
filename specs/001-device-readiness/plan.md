# 001 — Plan: Device Readiness

- **Spec:** [`spec.md`](spec.md) · **Status:** Implemented & verified (2026-11-24)
- **Evidence:** [`../../wp-upgrades-2026.md`](../../wp-upgrades-2026.md), `scan.sh`, `scan-*.txt`, `impl-log-20261124.txt`

## Approach
Two separable work items under one feature: a **read-only scan** (R1) and a
**change set** (R2–R4). The scan is performed by the operator/reviewer directly;
the change set is delegated to a Sonnet subagent and independently reviewed
(Constitution Art. IV).

## Environment / platform (confirmed by the scan)
- Hak5 WiFi Pineapple Mark VII; OpenWrt 21.02.1; kernel 5.4.154; BusyBox 1.33.1.
- SoC MediaTek MT7628AN, MIPS 24KEc (`mipsel_24kc`, little-endian, soft-float).
- Python 3.9.7 present; **no pip, no compiler**.
- Radios: `phy0` 2.4 GHz (host APs), `phy1` (`wlan1`/`wlan1mon`), `phy2`
  (`wlan2`, client uplink), `phy3` 5 GHz (`wlan3`/`wlan3mon`).
- Networks: management `br-lan` 172.16.42.1; uplink `wlan2` = 192.168.68.50/22
  (client of SSID `<redacted-SSID>`), in the `wan` zone.

## Access method
- OpenSSH from Windows (`ssh`, `scp`). Key-based, non-interactive.
- Remote execution pattern: `ssh root@192.168.68.50 'sh -s' < local-script.sh`
  (POSIX/BusyBox `sh`). Scripts are **streamed via stdin**, never written to the
  device. PowerShell is avoided for this (quoting/redirection/UTF-16 issues); Git
  Bash is used.

## Design — R1 read-only scan (`scan.sh`)
A single POSIX `sh` script with five sections: (1) platform, (2) packages & tools,
(3) processes, (4) network, (5) Wi-Fi pentest tools. It:
- queries state only (`opkg list-installed`, `ps`, `ip`, `iw`, `/proc`, `uci show`
  with secrets masked);
- never executes a pentest tool, never runs `pip`, never writes to the device;
- is validated with `sh -n` before use; output is redirected to a timestamped
  file in the repo.

## Design — R2/R3 change set
- **Change A (install):** `opkg update` then `opkg install` the agreed tool list,
  resolving dependencies from the already-configured feeds only. Tool list fixed
  in the spec (AC-001.5). Offline dependency/size pre-computation done in
  `scratchpad/resolve.py` to predict package count and footprint before touching
  the device.
- **Change B (remove):** `opkg remove` the docker stack (docker, containerd, runc,
  libseccomp) with dependency safety; clear the zombie by restarting the owning
  `pineapple` service (least-disruptive over a kill).

## Safety design (R4)
- Take a UCI/config backup first → `backups/backup-2026-11-24.tar.gz`
  (**sensitive: contains SSH host private keys + Wi-Fi keys — keep private**).
- Log every command + output → `impl-log-20261124.txt`.
- Capture `scan-before-impl.txt` / `scan-after-impl.txt`; the reviewer diffs them
  independently and classifies each change SUCCESS/UNSUCCESSFUL, not trusting the
  implementer's report.
- Stop-on-block throughout.

## Interfaces / deliverables
- `scan.sh`, `SCAN_PLAN.md`, timestamped `scan-*.txt`.
- Updated `REPORT.md` (device inventory, post-change).
- `wp-upgrades-2026.md` (the executed change plan + results).

## Risks & mitigations
| Risk | Mitigation |
|---|---|
| Removing a package other software depends on | `opkg` dependency check; review before commit; backup taken first |
| Killing the zombie destabilises PineAP | Restart the owning service instead of `kill -9` |
| Flash wear from writes | Scan is read-only; captures stored in the repo, not the device |
| ABI mismatch | Install only from feeds built for `mipsel_24kc` |
