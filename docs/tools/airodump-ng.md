# airodump-ng

## Purpose
airodump-ng is the packet-capture and reconnaissance tool of the aircrack-ng suite. It puts a monitor-mode wireless interface into channel-hopping (or fixed-channel) capture, lists nearby access points and associated clients in a live table, and writes raw 802.11 frames plus metadata to disk for later use by `aircrack-ng`, `aireplay-ng`, or other analysis tools. It is purely a receiver (passive) by default — it does not transmit unless `-x`/active-scan probing is enabled.

## Synopsis
```
airodump-ng [options] <interface name>
```

## Key options
| Flag | Argument | Description |
|---|---|---|
| `-w`, `--write` | `<prefix>` | Dump file prefix; without it, output is screen-only (a CSV with the same prefix is still created). |
| `-i`, `--ivs` | — | Save only IVs (smaller, WEP-cracking only); requires `--write`. |
| `--output-format` | `<formats>` | Comma-separated list: `pcap,ivs,csv,gps,kismet,netxml`. Default: pcap, csv, kismet, netxml. `ivs` and `pcap` are mutually exclusive. |
| `-I`, `--write-interval` | `<seconds>` | How often CSV/Kismet files are flushed (min 1s, default 5s). |
| `-e`, `--beacons` | — | Record every beacon frame (default: one per network). |
| `-c`, `--channel` | `<ch>[,ch...]` | Listen only on given channel(s) instead of hopping. |
| `-C` | `<freq>[,...]` | Listen only on given frequencies. |
| `-b`, `--band` | `<abg>` | Bands to hop: `a` (5GHz), `b`/`g` (2.4GHz). Mutually exclusive with `--channel`. |
| `-2`,`-3`,`-5` / `--ht20`/`--ht40+`/`--ht40-` | — | Force 802.11n channel width/offset. |
| `-s`, `--cswitch` | `<0\|1\|2>` | Channel-switching method with multiple cards: FIFO (default)/round-robin/hop-on-last. |
| `-d`, `--bssid` | `<bssid>` | Filter: only show this BSSID. |
| `-t`, `--encrypt` | `<OPN\|WEP\|WPA\|WPA1\|WPA2>` | Filter by encryption type (repeatable). |
| `-N`, `--essid` | `<essid>` | Filter by ESSID (repeatable). |
| `-R`, `--essid-regex` | `<regex>` | Filter APs by ESSID regex. |
| `-a` | — | Show only associated clients. |
| `-n`, `--min-packets` | `<n>` | Only show an AP once it has at least n packets. |
| `-m`, `--netmask` | `<mask>` | Combine with `-d` to match a BSSID range. |
| `-g`, `--gpsd` | — | Pull GPS coordinates from gpsd. |
| `-r` | `<file>` | Read from an existing capture file instead of a live interface. |
| `-T`, `--real-time` | — | With `-r`, replay at original capture timing. |
| `-x` | `<msecs>` | Active-scan mode: send probe requests and parse responses (transmits). |
| `-M`, `--manufacturer` | — | Resolve/show OUI manufacturer column. |
| `-U`, `--uptime` | — | Show AP uptime derived from beacon timestamp. |
| `-W`, `--wps` | — | Show WPS version/config-methods/lock-status column. |
| `-u`, `--update` | `<secs>` | Screen refresh interval (default 1s). |
| `--berlin` | `<secs>` | How long an AP/client stays listed after last seen (default 120s). |
| `--showack` | — | Show ACK/CTS/RTS counters (injection-tuning diagnostics). |
| `-h` | — | With `--showack`, hide known stations. |
| `-K`, `--background` | `<0\|1>` | Force foreground(0)/background(1) mode detection. |
| `--ignore-negative-one` | — | Suppress the "fixed channel: -1" warning on some drivers. |
| `-H`, `--help` | — | Help screen. |

## Common usage examples
```
airodump-ng wlan1mon
```
Channel-hop and show all visible APs/clients on the default band.
```
airodump-ng -c 6 --bssid AA:BB:CC:DD:EE:FF -w capture wlan1mon
```
Lock to channel 6, filter to one AP, and write `capture-01.cap`/`.csv`.
```
airodump-ng -c 1,6,11 -w scan --output-format pcap,csv wlan1mon
```
Hop only 1/6/11 and write both pcap and CSV.
```
airodump-ng --wps -w wps_scan wlan1mon
```
Capture while displaying WPS info for nearby APs.

## Dangerous / disruptive flags
- `-x <msecs>` (active scan / probe-request injection) transmits probe requests — the only option in this tool that puts frames on the air; otherwise airodump-ng is receive-only.
- Not disruptive to others' traffic, but note that collected data (BSSIDs, client MACs, ESSIDs, probed SSIDs) is sensitive reconnaissance data about third-party devices/networks — handle/store capture output carefully.

## Output
- **Live screen table**: channel header; AP table (BSSID, PWR, Beacons, #Data, CH, ENC, CIPHER, AUTH, ESSID); station table (BSSID, STATION, PWR, Rate, Lost, Frames, Probes).
- **Files** (with `-w <prefix>`), auto-numbered `<prefix>-01...`:
  - `.cap`/`.pcap` — raw 802.11 frames (standard pcap, readable by Wireshark/aircrack-ng/tshark).
  - `.ivs` — IV-only format for WEP cracking (if `-i`/`--ivs` or `output-format ivs`).
  - `.csv` — airodump-ng's own CSV: AP list then blank line then station list; easy to parse programmatically.
  - `.kismet.csv` / `.kismet.netxml` — Kismet-compatible exports.
  - `.log.csv` (gps) if `-g`/`--gpsd` used.

## Notes for this device
- On the Mark VII (OpenWrt 21.02, MIPS, BusyBox), use a monitor-mode-capable radio/interface — typically `wlan1mon` or `wlan3mon` once monitor mode is enabled (via `airmon-ng start` or the Pineapple's own radio management UI/API). Do not point airodump-ng at a managed-mode interface.
- The Pineapple's own PineAP/recon modules may already have a radio in a special mode; check for conflicts (same as `airmon-ng check`) before starting a capture to avoid fighting over the same radio.
- Device package is aircrack-ng 1.6 (matches the behavior/flags documented above, sourced from the aircrack-ng 1.6-era man pages).
- Writing capture files to flash storage can wear it over time; prefer writing to a USB stick or ramdisk/tmpfs path if doing long or repeated captures.

## Sources
- https://manpages.ubuntu.com/manpages/focal/man8/airodump-ng.8.html
- https://dyn.manpages.debian.org/trixie/aircrack-ng/airodump-ng.8.en.html
- https://man.archlinux.org/man/airodump-ng.8.en
