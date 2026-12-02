# wavemon

## Purpose
`wavemon` is an ncurses-based wireless device monitoring application for Linux. It displays real-time signal/noise levels, link quality, packet statistics, and a periodically updated list of nearby access points and clients (a scan screen), using the kernel's wireless extensions / nl80211 interface. Version documented: 0.9.2.

## Synopsis
```
wavemon [-h] [-i ifname] [-g] [-v]
```

## Key options

| Flag | Argument | Description |
|---|---|---|
| `-i` | `interface` | Overrides interface autodetection and monitors the specified interface. |
| `-g` | none | Checks screen geometry — verifies the terminal is large enough for proper display; use if the window doesn't render correctly. |
| `-h` | none | Prints help and exits. |
| `-v` | none | Prints version information and exits. |

wavemon has no further CLI flags; all remaining configuration (sort order, band filter, thresholds, colors, etc.) is done interactively via on-screen preferences, or by editing the config file directly.

### Screens / keys (interactive, relevant for scripted/automated use via config)

| Screen | Key | Notes |
|---|---|---|
| Info | F1 / `i` | Interface details, signal/noise bar graphs, packet stats, mode, MAC/IP/MTU. |
| Level history | F2 / `l` | Full-screen signal level plot over time (dBm). |
| Scan window | F3 / `s` | Periodically updated list of nearby APs and clients. Sort keys: `a`/`d` asc/desc, `e` ESSID, `s` signal, `c`/`C` channel, `m` MAC, `o`/`O` open access. Band filter: `2`, `5`, `b`. `h` hides hidden ESSIDs. |
| Preferences | F7 / `p` | Change program options; left/right changes value; can save to config file. |
| Help | F8 / `h` | Online help. |
| About | F9 / `a` | Version/contact info. |
| Quit | F10 / `q` | Exit. |

## Common usage examples
- `wavemon` — auto-detect a wireless interface and start on the Info screen.
- `wavemon -i wlan0` — monitor a specific interface.
- `wavemon -g` — verify terminal geometry before running, useful over SSH with a resized terminal.
- `LC_ALL=C screen -c wavemon.screenrc wavemon` — run inside `screen` with `LC_ALL=C` to avoid garbled output in some locales.
- Press `s` after launch to switch to the scan window, then `e` to sort found networks by ESSID.

## Dangerous / disruptive flags
wavemon is a passive, read-only monitor — it does not transmit, inject, or alter the wireless configuration itself. However:
- Enabling scanning/encryption-info display requires `CAP_NET_ADMIN`, which on many systems means running as root or installing wavemon setuid-root — this is a privilege consideration, not a wavemon-specific transmit capability.
- The scan feature actively triggers the kernel/driver to issue wireless scans (e.g. via nl80211 `NL80211_CMD_TRIGGER_SCAN`), which does cause probe-request traffic to be sent by the radio even though wavemon itself does not craft packets — this can disrupt a card that is simultaneously in monitor mode for another capture.

## Output
wavemon is interactive only; it does not write log files or structured output on its own. All information is rendered to the terminal via ncurses. Preferences changed in the Preferences screen can be persisted to the per-user config file:
- `$XDG_CONFIG_HOME/wavemon/wavemonrc` (format documented in `wavemonrc(5)`).
There is no machine-parsable stdout/log output mode; for programmatic monitoring, use `iw` instead and treat wavemon as a human-facing diagnostic screen.

## Notes for this device
- On the Hak5 WiFi Pineapple Mark VII (OpenWrt 21.02, BusyBox, MIPS), wavemon would need to target one of the Pineapple's wireless interfaces (e.g. `wlan0`/`wlan1` management interfaces, not necessarily the `wlan1mon`/`wlan3mon` monitor interfaces used for packet capture tools).
- Because wavemon is interactive/ncurses-based and the MCP wrapper is expected to run non-interactively and parse output, wavemon is a poor fit for direct MCP wrapping — it has no machine-readable output mode. Consider using `iw dev <if> link` / `iw dev <if> station dump` / `iw dev <if> scan` instead for scriptable equivalents of what wavemon displays.
- If wavemon is wrapped anyway, it would need to be run inside a pty/terminal emulation layer and screen-scraped, since it will exit immediately with "no supported wireless interfaces found" if invoked without a proper controlling terminal in some environments, or render only ncurses control codes.

## Sources
- https://github.com/uoaerg/wavemon (raw `wavemon.1` man page, fetched via raw.githubusercontent.com)
