# horst

## Purpose

`horst` (Highly Optimized Radio Scanning Tool) is a lightweight, ncurses-based 802.11 analyser. It runs on a monitor-mode interface and shows live per-node statistics (signal, retry rate, channel, rate, encryption, ESSID), a scrolling packet history, a per-channel spectrum/usage view, and aggregate statistics — useful for quick situational awareness of nearby Wi-Fi activity without the overhead of Wireshark. It is purely passive (receive-only) and does not transmit, inject, or deauthenticate. Device version: 5.1.

## Synopsis

```
horst [-v] [-h] [-q] [-D] [-a] [-c file] [-C channel] [-i interface] [-t sec]
      [-V view] [-d ms] [-b bytes] [-M file] [-s] [-u] [-N] [-n IP] [-p port]
      [-o file] [-X name] [-x command] [-e mac] [-f pkt_name] [-m mode] [-B BSSID]
```

## Key options

| Flag | Argument | Description |
|---|---|---|
| `-i` | interface | Interface to use (default `wlan0`) |
| `-c` | file | Config file to use instead of the default `/etc/horst.conf` |
| `-C` | channel | Set the initial channel (channel number, not frequency) |
| `-a` | — | Always create a separate virtual monitor interface rather than switching the given interface into monitor mode in place |
| `-t` | seconds | Remove inactive nodes after this many seconds of silence (default 60) |
| `-V` | view | Start in a specific view: `history`/`hist`, `essid`, `statistics`/`stats`, `spectrum`/`spec` |
| `-d` | ms | Display refresh interval (default 100 ms); higher values reduce CPU load |
| `-b` | bytes | Receive buffer size (tradeoff between memory use and packet loss under load) |
| `-M` | file | MAC-to-hostname mapping file (accepts a `dhcp.leases` file or simple `MAC name` lines; default `/tmp/dhcp.leases`) |
| `-s` | — | Start directly in basic spectrum-analyzer mode (equivalent to pressing `s`, `c`, `a` once running) |
| `-u` | channel | Upper channel limit for automatic channel changes |
| `-q` | — | Run with no user interface (only useful combined with `-N` server mode or `-o` file output) |
| `-N` | — | Run in server mode, accepting client connections (only one client supported) |
| `-n` | IP | Run as a client, connecting to a horst server instance at this IP |
| `-p` | port | Port for client/server connections (default 4444) |
| `-o` | file | Write per-packet info to a file (use `/dev/stdout` to print to standard output) |
| `-X` | [name] | Open a named control pipe to accept commands (default `/tmp/horst`) |
| `-x` | command | Send one or more `;`-separated control commands to a running horst's pipe, then exit (e.g. `pause`, `resume`, `reset`, `channel=6`, `channel_scan=1`, `channel_dwell=X`, `channel_upper=X`, `outfile=X`) |
| `-e` | MAC | Show only packets from this MAC (repeatable) |
| `-f` | pkt_type | Exclude this packet type (repeatable; see horst's NAMES AND ABBREVIATIONS in its man page) |
| `-m` | mode | Show only nodes/packets of one mode: `AP`, `STA`, `ADH`, `PRB`, `WDS`, `UNKNOWN` (repeatable) |
| `-B` | BSSID | Show only packets belonging to this BSSID |
| `-D` | — | Verbose debugging, including full packet dumps (requires a build with `DEBUG=1`) |
| `-v` | — | Show version |
| `-h` | — | Show help summary |

## Common usage examples

```
sudo horst -i wlan1mon
```
Start the full ncurses UI on a monitor-mode interface with default settings.

```
sudo horst -i wlan1mon -V spectrum
```
Start directly in the per-channel spectrum/usage view instead of the default node list.

```
sudo horst -i wlan1mon -B 00:11:22:33:44:55
```
Restrict the display to traffic belonging to one specific BSSID — useful when surveying a single target network.

```
horst -i wlan1mon -N -q
```
Run headless as a server (no UI, accepting remote client connections) — suited to a constrained device like the Pineapple, with a separate client viewing the data remotely.

```
horst -n 192.168.1.1
```
Connect as a client to view a horst server instance running elsewhere (e.g. on the Pineapple) at that IP.

```
horst -i wlan1mon -o /dev/stdout -q
```
Headless run that streams per-packet info to stdout for logging/piping rather than showing the interactive UI.

## Dangerous / disruptive flags

None. `horst` is strictly a **passive receiver/analyser** — it never transmits, injects, deauthenticates, or otherwise modifies target network state. The only state changes it makes are local: putting its own interface into monitor mode (automatically, since v5.0, or via `-a` to use a separate virtual monitor interface instead of converting the main one), and automatic channel hopping on that interface if enabled (which affects what the local interface itself sees, not the target network).

## Output

- **Interactive (ncurses) UI, default mode:** 
  - Upper panel: a live node list — columns for activity spinner, packet %, retry %, channel, signal (RSSI), rate, transmitter MAC, mode (AP/STA/ADH/PRB/WDS/UNKNOWN), encryption, ESSID, and extra info.
  - Lower panel: a scrolling packet list (channel, signal, rate, transmitter, BSSID, frame type, extra info).
  - Lower-right: bar graphs for last-packet signal, bits/sec, and channel usage.
  - Status bar: running/paused state, active filters, current channel, monitor interface name, time.
  - Alternate screens reachable by key (see below), not separate CLI output formats.
- **`-o file`:** a plain-text, per-packet log file (one line per received packet); `/dev/stdout` streams it instead of writing to disk, suitable for piping into another process.
- **`-q` (headless):** produces no terminal UI; only the `-o` file output (and/or server-mode socket data via `-N`) carries information out of the process.
- **Keybindings** (interactive mode): `p`/Space = pause/resume, `r` = reset stats, `h` = history view, `e` = ESSID view, `a` = statistics view, `s` = spectrum view, `f` = filter config, `c` = channel settings, `o` = sort node list (main screen only).

## Notes for this device

- Device version: horst **5.1**.
- Use `wlan1mon` or `wlan3mon` directly as `-i`, or point `-i` at the base `wlan1`/`wlan3` interface and let horst (v5.0+) manage monitor mode itself — pass `-a` if you want horst to create a separate virtual monitor interface and leave the original interface's mode untouched (so another tool can keep using it concurrently).
- On MIPS/BusyBox/OpenWrt 21.02, prefer headless mode (`-q -N`, optionally with `-o /dev/stdout` or a file) and connect from a more capable client (`-n <pineapple-ip>`) for the interactive view, since the ncurses UI and continuous redraw (`-d`) cost CPU/battery on the embedded device; raise `-d` (refresh interval) to reduce load if running the UI directly on-device.
- horst only listens; while the main interface is actively associated/used (client, ad-hoc, AP mode), the driver may refuse channel changes — put the interface fully into monitor mode (or use `-a`/a separate mon interface) if channel hopping/control is needed.

## Sources

- https://github.com/br101/horst
- https://raw.githubusercontent.com/br101/horst/master/README.md
- https://raw.githubusercontent.com/br101/horst/master/horst.8
