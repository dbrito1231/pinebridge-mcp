# reaver

> Covers two binaries from the same package: `reaver` (WPS PIN brute-force / Pixie Dust launcher) and `wash` (WPS AP scanner). Device version: reaver-wps-fork-t6x 1.6.6.

## Purpose

**reaver** attacks WPS (WiFi Protected Setup) on an access point by brute-forcing the 8-digit WPS PIN (classic online attack, up to ~11,000 attempts) or by running/driving an offline Pixie Dust attack (`-K`/`-Z`, which collects the PKE/PKR/E-Hash1/E-Hash2/E-Nonce/Authkey values and hands them to `pixiewps`). Once the PIN is known, the AP's WPA/WPA2 passphrase can be recovered or its wireless settings reconfigured.

**wash** is a companion WPS-AP scanner/survey tool used to find WPS-enabled targets (and their lock state, version, vendor) before pointing reaver at one — either live from a monitor-mode interface or from a saved pcap capture.

## Synopsis

```
reaver -i <interface> -b <bssid> [options]
wash   -i <interface> [options]
wash   -f <file> [file ...]
```

## Key options

### reaver

| Flag | Argument | Description |
|---|---|---|
| `-i`, `--interface` | iface | Monitor-mode interface to use (required) |
| `-b`, `--bssid` | MAC | Target AP BSSID (required) |
| `-m`, `--mac` | MAC | Host MAC address to use |
| `-e`, `--essid` | SSID | Target ESSID (needed if SSID is cloaked) |
| `-c`, `--channel` | n | Set channel (implies `-f`, disables hopping) |
| `-s`, `--session` | file | Restore a previous session file |
| `-C`, `--exec` | cmd | Execute a command once a PIN is recovered |
| `-f`, `--fixed` | — | Disable channel hopping |
| `-5`, `--5ghz` | — | Use 5 GHz channels |
| `-v`/`-vv`/`-vvv`, `--verbose` | — | Increase verbosity |
| `-q`, `--quiet` | — | Only show critical messages |
| `-h`, `--help` | — | Show help |
| `-p`, `--pin` | pin | Use a specific PIN (4- or 8-digit, or arbitrary string, e.g. `""` for an empty-PIN test) |
| `-d`, `--delay` | sec | Delay between PIN attempts (default 1) |
| `-l`, `--lock-delay` | sec | Wait time when the AP locks WPS (default 60; older docs cite 315) |
| `-g`, `--max-attempts` | n | Stop after N PIN attempts |
| `-x`, `--fail-wait` | sec | Sleep after 10 consecutive unexpected failures (default 0) |
| `-r`, `--recurring-delay` | x:y | Sleep y seconds every x attempts |
| `-t`, `--timeout` | sec | Receive timeout (default ~5-10 depending on build) |
| `-T`, `--m57-timeout` | sec | M5/M7 response timeout (default ~0.1-0.4) |
| `-A`, `--no-associate` | — | Don't perform 802.11 association with the AP |
| `-N`, `--no-nacks` | — | Don't send NACK messages for out-of-order packets |
| `-S`, `--dh-small` | — | Use small Diffie-Hellman keys to speed cracking (do **not** use against Realtek APs) |
| `-L`, `--ignore-locks` | — | Ignore the AP's reported WPS-locked state and keep trying |
| `-E`, `--eap-terminate` | — | End each WPS session with an EAP-FAIL message |
| `-J`, `--timeout-is-nack` | — | Treat receive timeouts as NACKs (needed for some D-Link DIR-300/320) |
| `-F`, `--ignore-fcs` | — | Ignore frame-checksum errors |
| `-w`, `--win7` | — | Mimic a Windows 7 WPS registrar |
| `-K`, `--pixie-dust` | [0/1] | Run the offline Pixie Dust attack via `pixiewps`, auto-passing PKE/PKR/E-Hash1/E-Hash2/E-Nonce/Authkey |
| `-Z` | — | Alternate flag for the Pixie Dust attack (same effect as `-K`; some older forks instead use `-Z` as "no-auto-pass" — verify against the installed build with `reaver --help`) |
| `-H` | — | Log PixieDust hashes to the current directory |
| `-P`, `--pixie-dust-loop` | — | Repeat hash collection until a time limit is reached |
| `-O`, `--output-file` | file | Write packets of interest to a pcap file |
| `-M`, `--mac-changer` | — | Change the last MAC octet on each attempt |
| `--mac` | MAC | Spoofed MAC address (must be set on the interface with `ifconfig` first, then passed here) |
| `--nack` | — | Explicitly force treating M5/M7 timeouts as NACKs |
| `--fail-wait` | sec | See `-x` |

### wash

| Flag | Argument | Description |
|---|---|---|
| `-i`, `--interface` | iface | Monitor-mode interface to survey live (required unless `-f`) |
| `-f`, `--file` | file(s) | Read from one or more saved pcap capture files instead of live |
| `-c`, `--channel` | n | Channel to listen on (default: auto) |
| `-n`, `--probes` | n | Max probe requests per AP in scan mode (default 15) |
| `-s`, `--scan` | — | Active scan mode: sends probe requests to elicit vendor/model/version info |
| `-u`, `--survey` | — | Passive survey mode (default) |
| `-2`, `--2ghz` | — | Use 2.4 GHz channels |
| `-5`, `--5ghz` | — | Use 5 GHz channels |
| `-a`, `--all` | — | Also list APs without WPS enabled |
| `-j`, `--json` | — | Print extended WPS info as JSON |
| `-U`, `--utf8` | — | Show ESSIDs as UTF-8 without sanitizing (can corrupt terminal output) |
| `-p`, `--progress` | — | Show crack-progress percentage |
| `-O`, `--output-file` | file | Write packets of interest to a pcap file |
| `-F`, `--ignore-fcs` | — | Ignore frame-checksum errors |
| `-h`, `--help` | — | Show help |

## Common usage examples

```
wash -i wlan1mon
```
Passively survey nearby WPS-enabled APs on the monitor interface (BSSID, channel, WPS version, locked state, ESSID).

```
wash -i wlan1mon --scan
```
Actively probe APs to also learn vendor/model/version details (more intrusive — sends probe requests).

```
reaver -i wlan1mon -b 00:11:22:33:44:55 -vv
```
Start a verbose online WPS PIN brute-force against a specific BSSID.

```
reaver -i wlan1mon -b 00:11:22:33:44:55 -K
```
Run the offline Pixie Dust attack, collecting the handshake values and invoking `pixiewps` automatically.

```
reaver -i wlan1mon -b 00:11:22:33:44:55 -p 12345670
```
Try a specific, already-known or recovered WPS PIN directly (used after a successful Pixie Dust run to retrieve the WPA passphrase).

```
reaver -i wlan1mon -b 00:11:22:33:44:55 -d 0 -x 360
```
Brute-force with no delay between attempts but a 360-second cooldown after repeated unexpected errors (more aggressive / more likely to trip lockouts or detection).

## Dangerous / disruptive flags

- Both `reaver` and `wash --scan` **transmit** 802.11 frames (association/authentication requests, probe requests, WPS M-messages); they are not passive sniffers like `wash` in default survey mode.
- `reaver` repeatedly associates/authenticates to the target AP and sends WPS protocol messages — this is an active attack against the AP and can lock its WPS function, trigger IDS/IPS alerts, or (on fragile embedded APs) cause instability/reboots.
- `-L`/`--ignore-locks` keeps hammering the AP even after it reports WPS is locked — more likely to cause denial-of-service-like effects on the AP's WPS service.
- `-M`/`--mac-changer` and `--mac` change the transmitted MAC per attempt, which can be used to evade per-MAC lockouts — this is an evasion technique, not just cosmetic.
- `-E`/`--eap-terminate` sends EAP-FAIL frames, forcibly tearing down each WPS session.
- `wash --scan` actively transmits probe requests to every candidate AP rather than only listening.

## Output

- `reaver`/`wash` print human-readable progress lines to stdout (PIN attempts, percentage complete, WPS state, recovered WPS PIN and WPA PSK/SSID on success).
- `reaver` keeps state in a local SQLite database (`reaver.db` by default) so a session can be resumed with `-s`; `wash` also stores survey data (BSSID, channel, WPS version, lock state, vendor) in that database's `survey` table.
- `-O`/`--output-file` (both tools) writes captured packets of interest to a standard pcap file for later analysis (e.g. with `tcpdump`/Wireshark).
- `wash -j`/`--json` emits machine-parseable JSON for the extended per-AP WPS fields — this is the preferred format for programmatic/MCP consumption over the default column output.
- Default `wash` table columns: BSSID, Channel, WPS Version, WPS Locked, (Vendor), ESSID.

## Notes for this device

- Device version: reaver-wps-fork-t6x **1.6.6**.
- On the Mark VII, use one of the Pineapple's monitor-mode interfaces, e.g. `wlan1mon` or `wlan3mon`, not the raw `wlan1`/`wlan3`. The interface must already be in monitor mode (the Pineapple's own tooling typically creates `*mon` interfaces); reaver/wash do not put the interface into monitor mode themselves (unlike hcxdumptool).
- MIPS/OpenWrt 21.02/BusyBox builds are typically compiled without some GUI conveniences; expect plain text output only, no curses UI.
- WPS brute-forcing can take many hours and is loud/detectable; many consumer APs now have WPS disabled by default or rate-limit/lock after a handful of failed PINs, making `-l`/`--lock-delay` and `-x`/`--fail-wait` tuning important in practice.
- The `-K`/`-Z` Pixie Dust flags require a `pixiewps` binary installed on the same device (see `pixiewps.md`); on the Mark VII these are typically opkg-installed companions.

## Sources

- https://github.com/t6x/reaver-wps-fork-t6x
- https://raw.githubusercontent.com/t6x/reaver-wps-fork-t6x/master/README.md
- https://raw.githubusercontent.com/t6x/reaver-wps-fork-t6x/master/docs/README
- https://raw.githubusercontent.com/t6x/reaver-wps-fork-t6x/master/docs/README.REAVER
- https://raw.githubusercontent.com/t6x/reaver-wps-fork-t6x/master/docs/README.WASH
- https://sources.debian.org/src/reaver/1.6.6-2/README.md
- https://www.kali.org/tools/reaver
