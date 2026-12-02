# pineap

> **On-device verified (2026-11-24).** The command surface below was confirmed by running `/usr/bin/pineap help` (read-only) on this Mark VII. Reported engine: **PineAP Version 5.0 — Copyright 2022 Hak5 LLC**. This supersedes the earlier best-effort doc that was based on Hak5's 6th-Gen NANO/TETRA CLI page.

## Purpose
`pineap` (daemon: `pineapd`) is Hak5's proprietary PineAP engine: the core WiFi recon/rogue-AP subsystem of the WiFi Pineapple. It collects nearby SSID/probe-request information, maintains an SSID pool, and can impersonate access points (Karma-style: answering probe requests for SSIDs clients are looking for), broadcast a pool of SSIDs, run allow/deny filtering of SSIDs and client MACs, send deauthentication frames, and capture WPA handshakes. The `pineap` binary is a thin CLI client that sends commands to the running `pineapd` daemon over a local UNIX socket (`/var/run/pineapd.sock`); `help` and `version` work standalone, but state-changing/query commands require `pineapd` to be running.

## Synopsis
```
/usr/bin/pineap [command] [options]
```
- **No config-file argument** — the Mark VII build is invoked directly as `pineap <command> [args]` (unlike the older NANO/TETRA `pineap <config_file> <command>` form).
- `help` and `version` print without the daemon. All other commands require `pineapd` running (see Notes).

## Daemon lifecycle
```
/etc/init.d/pineapd start      # start the engine (procd service, launches /usr/sbin/pineapd_wrapper)
/etc/init.d/pineapd stop       # removes /var/run/pineapd.sock + .lock, killall -9 pineapd
/etc/init.d/pineapd restart
/etc/init.d/pineapd status
```
`START=99`, `respawn 0` (procd does not auto-respawn). Socket: `/var/run/pineapd.sock`; lock: `/var/run/pineapd.lock`. Internal config name referenced by the binary: `pineap.conf`.

## Key options (commands) — verified from on-device `pineap help`
| Command | Argument | Description |
|---|---|---|
| `help` | — | Lists available commands (works without daemon). |
| `version` | — | Prints PineAP engine version (works without daemon). |
| `karma` | `on`/`off` | Toggles Karma-style behavior (answering probe requests / impersonating requested SSIDs). |
| `add_ssid` | `[ssid]` | Adds a single SSID to the impersonation pool. |
| `add_ssid_file` | `[file]` | Bulk-adds SSIDs from a file (one per line). |
| `del_ssid` | `[ssid]` | Removes a single SSID from the pool. |
| `del_ssid_file` | `[file]` | Bulk-removes SSIDs listed in a file. |
| `list_ssids` | — | Lists SSIDs currently in the pool. |
| `list_probes` | `[mac]` | Lists SSIDs seen in client probe requests; optional client MAC filter. |
| `capture_ssids` | `on`/`off` | Toggles auto-capturing probed/observed SSIDs into the pool. |
| `connect_notifications` | `on`/`off` | Toggles notifications on client connect events. |
| `disconnect_notifications` | `on`/`off` | Toggles notifications on client disconnect events. |
| `beacon_responses` | `on`/`off` | Toggles sending probe/beacon responses for pool SSIDs. |
| `broadcast_pool` | `on`/`off` | Toggles actively broadcasting (beaconing) the SSID pool. |
| `broadcast_pool random` | `on`/`off` | Toggles broadcasting the pool with randomized/pseudo-random BSSIDs. |
| `ssid_filter` | `black`/`white` | Sets SSID filter mode (deny-list vs. allow-list). |
| `mac_filter` | `black`/`white` | Sets client MAC filter mode (deny-list vs. allow-list). |
| `auto_ssid_filter` | `on`/`off` | Toggles automatic SSID filtering. |
| `auto_mac_filter` | `on`/`off` | Toggles automatic client-MAC filtering. |
| `add_filter_ssid` | `[ssid]` | Adds an SSID to the SSID filter list. |
| `del_filter_ssid` | `[ssid]` | Removes an SSID from the SSID filter list. |
| `clear_filter_ssids` | — | Clears the SSID filter list. |
| `add_filter_mac` | `[mac]` | Adds a client MAC to the MAC filter list. |
| `del_filter_mac` | `[mac]` | Removes a client MAC from the MAC filter list. |
| `clear_filter_macs` | — | Clears the MAC filter list. |
| `beacon_interval` | `LOW`/`NORMAL`/`AGGRESSIVE` | Sets beacon transmission rate/aggressiveness. |
| `beacon_response_interval` | `LOW`/`NORMAL`/`AGGRESSIVE` | Sets probe-response rate/aggressiveness. |
| `set_source` | `[mac]` | Sets the source MAC used for PineAP frames. |
| `set_target` | `[mac]` | Sets a target client MAC. |
| `logging` | `on`/`off` | Toggles PineAP event logging. |
| `clear_logs` | — | Clears PineAP event logs. |
| `deauth` | `[mac] [bssid] [channel] [multiplier]` | **Sends deauthentication frames** at a client (`mac`) on an AP (`bssid`)/`channel`; `multiplier` scales the burst. |
| `ap_channel` | `[channel]` | Sets the operating channel for the AP radio. |
| `run_scan` | `[duration_sec] [frequencies] [auto_handshake_capture]` | Runs a recon scan. `duration` `0` = continuous. `frequencies`: `0`=2.4GHz, `1`=5GHz, `2`=both. Third arg enables automatic handshake capture during the scan. |
| `pause_scan` / `unpause_scan` / `stop_scan` | — | Pause / resume / stop a running recon scan. |
| `clear_ssids` | — | Clears the SSID pool. |
| `inject` | `[file] [channel] [multiplier] [delay]` | Injects raw frames from a file on a channel. |
| `get_status` | — | Reports current PineAP engine status. |
| `pause` / `unpause` | — | Pause / resume channel hopping. |
| `handshake_capture_start` | `[bssid] [channel]` | Starts WPA handshake capture against a target BSSID/channel. |
| `handshake_capture_stop` | — | Stops handshake capture. |
| `set_interface` | `[interface]` | Sets the wireless interface PineAP operates on. |

## Common usage examples
```bash
# Confirm the engine is up (start if needed)
/etc/init.d/pineapd status || /etc/init.d/pineapd start

# Engine status / version (safe, read-only)
pineap get_status
pineap version

# Passive recon: list SSIDs seen in client probe requests
pineap list_probes

# Run a continuous recon scan across both bands, no auto-handshake
pineap run_scan 0 2 0

# Add a target SSID to the pool and enable Karma
pineap add_ssid "Free_WiFi"
pineap karma on

# Broadcast the pool with randomized BSSIDs
pineap broadcast_pool random on
```

## Dangerous / disruptive flags
PineAP's purpose is rogue-AP/impersonation/RF-injection, so most commands are inherently disruptive and legally sensitive outside an authorized test:
- `deauth [mac] [bssid] [channel] [multiplier]` — **actively transmits 802.11 deauthentication frames**, forcibly disconnecting the target client (and, with a high `multiplier`, flooding). Directly disrupts legitimate connectivity; classic precursor to handshake capture / forced reconnection. Most immediately harmful command in the set.
- `karma on` — impersonates whatever SSID a nearby client probes for, luring it to associate with the Pineapple (MITM enabler).
- `broadcast_pool on` / `broadcast_pool random on` + `beacon_responses on` — transmits beacons/probe responses advertising pool SSIDs, making fake networks visible/connectable to anyone nearby.
- `inject [file] [channel] [multiplier] [delay]` — raw frame injection; deauth floods, beacon floods, arbitrary 802.11 frames; collateral disruption to nearby networks.
- `handshake_capture_start` / `run_scan ... 1` (auto handshake) — captures WPA handshakes for offline cracking (often paired with `deauth`).
- `capture_ssids on` — passively harvests SSIDs from surrounding clients' probe requests (privacy-sensitive recon).
- `beacon_interval AGGRESSIVE` / `beacon_response_interval AGGRESSIVE` / `ap_channel` — raises transmit aggressiveness/airtime, increasing detectability and RF disruption.
- `set_target [mac]` with Active/Karma mode — focuses impersonation/capture on a specific client.

## Output
- `get_status`, `list_ssids`, `list_probes`, `version` print plain text to stdout. There is **no documented JSON/structured output** — the MCP wrapper must return the raw text (or parse it line-by-line).
- PineAP event logging (`logging on`) writes to the system event log (viewable in the web UI "Event Log"); `clear_logs` empties it.
- Captured WPA handshakes from `handshake_capture_start` / `run_scan` auto-capture are written as pcap/.cap files (exact loot path not confirmed from `help`; verify on-device before relying on a fixed path).

## Notes for this device
- **Daemon dependency:** at probe time `pineapd` was **not running** (empty `ps` match). `help`/`version` worked anyway; any other command needs `pineapd` up (`/etc/init.d/pineapd start`) and the socket `/var/run/pineapd.sock` present. The MCP wrapper's pineap tools should surface daemon state (e.g. run `get_status` and detect the "not running"/socket-missing condition) rather than assume it's live, and should treat "start the daemon" as an explicit, state-changing action.
- **No config-file arg on this build** — call `pineap <command>` directly. Do **not** replicate the NANO/TETRA `pineap <config_file> <command>` pattern.
- Radio conflicts: PineAP owns a radio when active. Running aircrack-ng/airodump-ng/hcxdumptool against the same interface will fight PineAP. Use `pineap get_status` / `set_interface` awareness and check which radio PineAP holds before pointing other tools at it.
- The pineap STOP-protocol flag from the original doc is **resolved**: the command surface is now verified on-device. No remaining gaps block building the pineap wrapper, aside from confirming the handshake-capture loot path at build/test time.

## Sources
- **On-device `/usr/bin/pineap help` (PineAP 5.0), captured 2026-11-24** — authoritative for this Mark VII.
- `/etc/init.d/pineapd` on-device (service definition, socket/lock paths).
- https://documentation.hak5.org/wifi-pineapple/ui-overview/pineap (web-UI concepts: Passive/Active/Advanced modes, SSID pool, filters, Evil WPA/Enterprise — context only).
