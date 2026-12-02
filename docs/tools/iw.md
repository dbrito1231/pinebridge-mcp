# iw

## Purpose
`iw` is the modern Linux tool for configuring and inspecting wireless devices via the kernel's nl80211 interface (replacing the deprecated Wireless Extensions ioctl API). It is used to list wireless PHYs/interfaces, trigger scans, inspect link/station state, create or delete virtual interfaces (including monitor-mode interfaces), and manage regulatory domain settings. `iwconfig`/`iwlist` (from the older `wireless-tools` package) provide legacy equivalents for some of the same read/inspect operations on drivers that still support the old ioctl API.

## Synopsis
```
iw [options] command ...
iw help                 # list supported commands
iw dev                  # list wireless interfaces
iw phy                  # list wireless physical devices (radios)
iw list                 # show full capability details for all phys

# legacy wireless-tools equivalents (where supported by the driver)
iwconfig [interface]
iwlist [interface] scan
```

## Key options

| Command | Argument | Description |
|---|---|---|
| `iw help` | — | Lists all supported commands and subcommands. |
| `iw list` | — | Shows device/radio capabilities: supported bands (2.4/5 GHz), rates, HT/VHT capabilities, interface combinations, etc. |
| `iw phy phy0 info` | — | Per-phy detailed capability info (e.g. coalesce support), equivalent to part of `iw list` scoped to one radio. |
| `iw dev` | — | Lists all wireless interfaces and which phy they belong to. |
| `iw dev <if> link` | — | Shows the connected AP's address, SSID, frequency, RX/TX counters, signal, TX bitrate — or "Not connected." |
| `iw dev <if> scan` | — | Triggers an active scan and lists discovered BSSes (SSID, BSSID, frequency, signal, capability IEs). |
| `iw dev <if> station dump` | — | Per-station statistics for all associated peers: inactive time, RX/TX bytes & packets, signal, TX bitrate. |
| `iw dev <if> station get <mac>` | `<peer MAC>` | Same statistics for a single station/peer. |
| `iw dev <if> set txpower <mode> <mBm>` | — | Sets transmit power. |
| `iw phy <phy> interface add <name> type <type>` | `type`: `monitor`, `managed`/`station`, `wds`, `mesh`/`mp`, `ibss`/`adhoc` | Creates a new virtual interface of the given type on a phy — this is how a monitor-mode capture interface (e.g. `wlan1mon`) is normally created. Optional: `4addr on` (4-address mode, managed only), `mesh_id <id>` (mesh, up to 32 bytes), `flags <flag...>` for monitor interfaces: `none`, `fcsfail`, `plcpfail`, `control`, `otherbss`, `cook`, `active`. |
| `iw dev <ifname> del` | — | Deletes a virtual interface (e.g. removes a monitor interface). |
| `iw reg set <alpha2>` | `<ISO 3166 alpha-2 code>` | Sets the regulatory domain (country code), which affects allowed channels/power. |
| `iw event` | `-f` (also show auth/assoc/deauth/disassoc frames), `-t` (add timestamps) | Streams nl80211 wireless events as they occur. |

Notes: the monitor type/flags on a new interface are set only at creation time via `interface add ... type monitor`; there is no separately documented `set type monitor` subcommand. udev may rename a newly created interface, so verify its final name with `ip link`. Mesh points default to channel 1. `iw` does not document a standalone `dev info` or `reg get` subcommand or `survey dump` command in the sources reviewed — use `iw help` on-device to confirm the exact subcommand set shipped with the installed `iw` build, since subcommands vary by version.

### Legacy wireless-tools (read/inspect)

| Command | Description |
|---|---|
| `iwconfig <if>` | Shows ESSID, mode, frequency/channel, bit rate, TX power, link quality, signal level for a given interface (legacy ioctl API; works only with drivers that still support it). |
| `iwlist <if> scan` | Lists nearby APs (legacy equivalent of `iw dev <if> scan`). |
| `iwlist <if> channel` | Lists channels/frequencies supported by the interface. |
| `iwlist <if> freq` | Lists supported frequencies. |

## Common usage examples
- `iw dev` — list all wireless interfaces and their phys (e.g. confirm `wlan0`, `wlan1mon` exist).
- `iw phy phy0 interface add wlan1mon type monitor` then `ip link set wlan1mon up` — create and bring up a monitor-mode capture interface.
- `iw dev wlan1mon scan` — trigger an active scan and list nearby networks and their info elements.
- `iw dev wlan0 link` — check current association state/signal of a managed interface.
- `iw dev wlan0 station dump` — list all clients currently associated when the interface is acting as an AP.
- `iw event -f -t` — watch live auth/assoc/deauth/disassoc events with timestamps (useful for recon/monitoring).
- `iwconfig wlan0` — quick legacy-style status line (ESSID, channel, signal) if supported by the driver.

## Dangerous / disruptive flags
- `iw dev <if> scan` — triggers active probe-request transmission from the radio (not purely passive); frequent/aggressive scanning can disrupt an interface that is simultaneously serving as an AP or associated client, and generates RF noise/visible probe traffic.
- `iw phy <phy> interface add ... type monitor` / `iw dev <if> del` — changes the device's interface topology; deleting the wrong interface can tear down the Pineapple's own AP or management link.
- `iw reg set <alpha2>` — changes the regulatory domain, altering which channels/transmit power are legally permitted; setting an incorrect country code can cause the radio to transmit on channels not authorized in the actual jurisdiction.
- `iw dev <if> set txpower` — raising transmit power beyond regulatory/hardware limits can be disruptive/non-compliant.
- Monitor interface flags `active` / `cook` — "active" monitor mode causes the kernel to ack frames addressed to the monitor interface, which is non-passive behavior unusual for a sniffing interface.

## Output
- All `iw` output is plain text to stdout, structured as indented key/value blocks per interface/BSS/station (not JSON/CSV) — a wrapper must parse it with text patterns (e.g. regex per line) rather than a structured format.
- `iw dev <if> scan` output: one block per BSS beginning with `BSS <bssid>(...)`, followed by indented fields like `SSID:`, `freq:`, `signal:`, `capability:`, information elements.
- `iw dev <if> station dump` output: one block per station beginning with `Station <mac> (on <if>)`, followed by indented fields (`inactive time:`, `rx bytes:`, `tx bytes:`, `signal:`, `tx bitrate:`, etc.).
- `iw event` streams one event per line/block as they occur (not a fixed-length command — intended to run continuously until killed).
- `iwconfig`/`iwlist` output is also plain text, legacy formatting distinct from `iw`'s.

## Notes for this device
- On the Hak5 WiFi Pineapple Mark VII (OpenWrt 21.02, BusyBox, MIPS), `iw` is the primary wireless configuration tool; `iwconfig`/`iwlist` may or may not be installed (wireless-tools is often omitted from minimal OpenWrt builds in favor of `iw` + `iwinfo`).
- Monitor-mode capture interfaces on this device are `wlan1mon` and `wlan3mon` (per project convention) — these are the interfaces to target with `iw dev <if> scan`/`station dump` for recon, and with injection tools (scapy, aircrack-ng-style tools) for packet capture/injection, while the separate management/AP interfaces (e.g. `wlan0`, `wlan2`) continue serving PineAP/client-facing duties.
- Creating/deleting monitor interfaces with `iw phy ... interface add/del` should be done carefully to avoid disrupting the radio that PineAP depends on, since a single physical radio may only support one active mode at a time depending on chipset capabilities (check `iw list` "valid interface combinations" first).
- OpenWrt also ships `iwinfo` as its own abstraction layer over multiple wireless drivers (ath9k, mt76, etc.) with a more uniform CLI (`iwinfo <if> info`, `iwinfo <if> scan`) — worth considering as an alternative/supplement if `iw` subcommands behave inconsistently across the Pineapple's actual driver.

## Sources
- https://wireless.docs.kernel.org/en/latest/en/users/documentation/iw.html
