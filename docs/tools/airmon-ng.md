# airmon-ng

## Purpose
airmon-ng is a shell script that enables or disables 802.11 monitor mode on a wireless interface, optionally pinning it to a channel, and can report (and optionally kill) processes that commonly interfere with monitor mode (NetworkManager, wpa_supplicant, dhclient, etc). It is the usual first step before `airodump-ng`/`aireplay-ng` on a generic Linux box; on the Pineapple it may be redundant with the device's own radio-mode management.

## Synopsis
```
airmon-ng
airmon-ng check [kill]
airmon-ng start <interface> [channel]
airmon-ng stop <interface>
```

## Key options
| Flag / Subcommand | Argument | Description |
|---|---|---|
| *(none)* | — | Running with no arguments shows current status of all wireless interfaces. |
| `start` | `<interface> [channel]` | Enables monitor mode on the interface, optionally locking to a channel. Creates a new `*mon` interface on modern drivers (e.g. `wlan1` → `wlan1mon`). |
| `stop` | `<interface>` | Disables monitor mode, returning the interface to managed mode (removes the `*mon` interface). |
| `check` | — | Lists running processes that are known to interfere with monitor mode / injection. |
| `check kill` | — | Same as `check`, but also attempts to kill those interfering processes. |
| `--verbose` | — | Increases output verbosity; must precede `start`/`stop`/`check`. |
| `--debug` | — | Maximum verbosity for bug-report purposes; must precede `start`/`stop`/`check`. |
| `--elite` | — | **Do not use** — prevents airmon-ng from removing/cleaning up interfaces; documented as broken by upstream. |

Driver quirk: for legacy madwifi-ng, `start` is used on `wifiN` interfaces and `stop` on the corresponding `athN` VAP.

## Common usage examples
```
airmon-ng
```
Show status of all wireless interfaces (mode, chipset, driver).
```
airmon-ng check
```
List processes that could interfere with monitor mode/injection (informational, no side effects).
```
airmon-ng check kill
```
Kill those interfering processes (NetworkManager, wpa_supplicant, etc.) — disruptive to the host's normal networking.
```
airmon-ng start wlan1 6
```
Put `wlan1` into monitor mode, locked to channel 6 (creates `wlan1mon`).
```
airmon-ng stop wlan1mon
```
Return the interface to managed mode.

## Dangerous / disruptive flags
- `check kill` — terminates system network-management daemons (NetworkManager, wpa_supplicant, dhcpcd/dhclient). On a general Linux host this can drop the host's own network connectivity; on the Pineapple it could interfere with the device's own management/AP services if those happen to be matched by the kill list. Use with caution and only when necessary.
- `start`/`stop` themselves don't transmit or affect other devices' networks, but they do change interface state that other tools (hostapd, the Pineapple's own PineAP/web UI radio control) may depend on — switching a radio to monitor mode takes it away from any AP/client role it was previously serving.
- `--elite` is flagged upstream as broken; avoid exposing it at all.

## Output
- Plain-text tables: interface name, chipset, driver, and (for `start`) the name of the newly created monitor interface (e.g. "monitor mode enabled on wlan1mon").
- `check` prints a PID/process-name table of potentially interfering processes.
- No file output; all output is to stdout, suitable for simple regex/line parsing (e.g. match `mon\d*\)?\s*$` or the explicit "monitor mode enabled on <iface>" line to capture the created interface name for later use by airodump-ng/aireplay-ng).

## Notes for this device
- Device version is aircrack-ng 1.6, matching the `airmon-ng` behavior described above.
- WiFi Pineapple Mark VII normally manages its radios (and monitor-mode-capable interfaces `wlan1mon`/`wlan3mon`) through its own PineAP/radio management stack rather than requiring manual `airmon-ng start`; check whether those monitor interfaces already exist before invoking `airmon-ng start` again, to avoid creating duplicate/conflicting monitor VIFs.
- If `wlan1mon`/`wlan3mon` are already present and in monitor mode via the Pineapple's own setup, prefer using them directly over re-running `airmon-ng start`, and avoid `airmon-ng stop` on them unless intentionally handing the radio back to PineAP, since that will tear down the interface PineAP expects to exist.
- `check kill` should likely be disabled or heavily gated in the MCP wrapper, since OpenWrt's network stack (netifd, hostapd for the Pineapple's own AP, etc.) could be among the processes targeted, potentially breaking the device's management connection.
- BusyBox provides `ps`/`awk`/etc. used internally by the script; behavior should match standard aircrack-ng 1.6 releases, but test `airmon-ng check` output parsing against the actual BusyBox utilities on-device since process listing format can differ slightly from full coreutils.

## Sources
- https://manpages.ubuntu.com/manpages/focal/man8/airmon-ng.8.html
- https://dyn.manpages.debian.org/trixie/aircrack-ng/airmon-ng.8.en.html
- https://man.archlinux.org/man/airmon-ng.8.en
