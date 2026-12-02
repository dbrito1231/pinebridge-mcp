# hcxdumptool

> **Version-sensitive tool.** This document is written against the **6.0.x** release line (device reports v6.0.1; flags below were confirmed against the v6.0.4 source, the closest available tagged release to document precisely — v6.0.0–6.0.3 are not available as separate tags upstream but share the same CLI generation). hcxdumptool's option syntax changed noticeably in later 6.x/7.x/8.x releases (see **Notes for this device**). Do not copy flag names from a hcxdumptool tutorial or man page newer than the 6.0.x line without checking `hcxdumptool --help` on the device first.

## Purpose

`hcxdumptool` is an active Wi-Fi (802.11) capture tool purpose-built to collect material usable for offline password attacks: PMKIDs (from a single EAPOL frame, no client needed — "AP-less"/"client-less" attack) and full 4-way-handshake EAPOL exchanges. It puts the given interface into monitor mode itself, hops across a configurable channel list, and can actively solicit the data it needs by associating with APs and by deauthenticating/disassociating connected clients to force a handshake re-capture. Output is a `.pcapng` capture that `hcxpcapngtool` (see `hcxtools.md`) converts into hashcat/John the Ripper crackable formats.

## Synopsis

```
hcxdumptool -i <interface> -o <dumpfile.pcapng> [short options] [long options]
hcxdumptool -i <interface> --do_rcascan            # reconnaissance / injection test only
hcxdumptool -m <interface>                         # set monitor mode and quit
hcxdumptool -I                                      # list WLAN interfaces and quit
hcxdumptool -C                                       # list available channels and quit
```

## Key options

### Short options (6.0.x)

| Flag | Argument | Description |
|---|---|---|
| `-i` | interface | Interface to use; hcxdumptool enables monitor mode on it itself. Some Realtek interfaces need monitor mode set via `iw` first. |
| `-o` | file | Output dump file in pcapng format (includes radiotap headers) |
| `-f` | bitmask | Frame types to save: 1=MANAGEMENT (default), 2=EAP/EAPOL (default), 4=IPv4, 8=IPv6, 16=WEP, 32=WPA. Use `-f 0` first to clear defaults before setting a custom combination. |
| `-c` | channel list | Scan list, e.g. `1,2,3`; default is 1-13; max 127 entries |
| `-t` | seconds | Stay time per channel before hopping (default shown by `--help`) |
| `-m` | interface | Set monitor mode via ioctl() on this interface, then quit |
| `-I` | — | Show WLAN interfaces and quit |
| `-C` | — | Show available channels and quit |
| `-h` | — | Show help |
| `-v` | — | Show version |

### Long options (6.0.x)

| Flag | Argument | Description |
|---|---|---|
| `--do_rcascan` | — | Radio Channel Assignment scan: a reconnaissance/injection self-test mode. Reports a "HIT" if packet injection to the target is working. Recommended to run for at least 2 minutes before an attack, and to build filter-list data. |
| `--reason_code` | digit | Deauthentication reason code to send (1 UNSPECIFIED, 2 PREV_AUTH_NOT_VALID, 4 DISASSOC_DUE_TO_INACTIVITY, 5 DISASSOC_AP_BUSY, 6 CLASS2_FRAME_FROM_NONAUTH_STA, 7 CLASS3_FRAME_FROM_NONASSOC_STA [default], 9 STA_REQ_ASSOC_WITHOUT_AUTH) |
| `--disable_client_attacks` | — | Do not attack clients (disables the AP-less/M2 attack) |
| `--disable_ap_attacks` | — | Do not attack access points (disables connected-client and PMKID/client-less attacks) |
| `--stop_ap_attacks` | digit | Stop attacking an AP after N beacons received |
| `--resume_ap_attacks` | digit | Resume attacking an AP after N beacons received |
| `--disable_deauthentication` | — | Do **not** send deauthentication/disassociation frames against connected clients |
| `--silent` | — | Do not transmit at all — acts as a passive dumper only (may lose some packets it would otherwise force) |
| `--eapoltimeout` | digit (µs) | EAPOL message timeout |
| `--bpfc` | file | Input a Berkeley Packet Filter (BPF) program, e.g. generated with `tcpdump ... -ddd > filter.bpf`, to protect or restrict targeting by MAC |
| `--filterlist_ap` | file | AP MAC filter list file (format: `112233445566 + comment`); build it from `--do_rcascan` output |
| `--filterlist_client` | file | Client MAC filter list file (less reliable due to client MAC randomization) |
| `--filtermode` | digit | 0=ignore filter list (default), 1=use list as a protection list (don't touch listed MACs), 2=use list as a target list (only touch listed MACs) |
| `--weakcandidate` | password | Seed an 8-63 character PSK as a "weak candidate" hint saved into the pcapng for hcxpcapngtool |
| `--mac_ap` | MAC | Use this MAC as the tool's own fake AP MAC instead of a randomized one |
| `--mac_client` | MAC | Use this MAC as the tool's own fake client MAC instead of a randomized one |
| `--essidlist` | file | ESSID list to transmit as fake beacons |
| `--active_beacon` | — | Transmit a beacon periodically (AP-less attack) |
| `--flood_beacon` | — | Transmit a beacon on every received beacon (AP-less attack) |
| `--infinity` | — | Prevent clients from completing a connection to an assigned AP |
| `--use_gps_device` | device | Use a serial GPS device (e.g. `/dev/ttyACM0`), NMEA 0183 |
| `--use_gpsd` | — | Use a running gpsd instance |
| `--nmea` | file | Save GPS track to file (NMEA 0183) |
| `--gpio_button` | digit | Raspberry Pi GPIO pin number for a physical stop button (2-27) |
| `--gpio_statusled` | digit | Raspberry Pi GPIO pin number for a status LED (2-27) |
| `--tot` | digit | Timeout-timer in minutes (min 2); exits with code 2 when reached |
| `--error_max` | digit | Terminate after this many errors |
| `--reboot` | — | Reboot the system once hcxdumptool terminates |
| `--poweroff` | — | Power off the system once hcxdumptool terminates |
| `--enable_status` | bitmask | Enable real-time waterfall display of incoming traffic: 1=EAP/EAPOL, 2=ASSOC/REASSOC, 4=AUTH, 8=BEACON/PROBERESPONSE, 16=ROGUE AP, 32=GPS, 64=internal status, 128=run as server, 256=run as client |
| `--server_port` | digit | Port for server status output (1-65535) |
| `--client_port` | digit | Port for client status read (1-65535) |
| `--check_driver` | — | Run tests that the driver supports all required ioctl() calls |
| `--check_injection` | — | Run a packet-injection capability test |
| `--help` | — | Extended help |
| `--version` | — | Show version |

## Common usage examples

```
hcxdumptool -i wlan1mon -o output.pcapng -t 5 --enable_status=15
```
Standard capture run: hop channels (5s dwell), save everything to pcapng, show EAP/EAPOL, assoc, auth, and beacon activity live.

```
hcxdumptool -i wlan1mon --do_rcascan -o rcascan.pcapng
```
Reconnaissance-only run to confirm packet injection works against the target and build filter-list data before a real attack; still transmits probe/test traffic.

```
hcxdumptool -i wlan1mon -o output.pcapng --filterlist_ap=targets.txt --filtermode=2
```
Restrict all activity to only the AP MAC addresses listed in `targets.txt` (target-list mode).

```
hcxdumptool -i wlan1mon -o output.pcapng --disable_deauthentication
```
Capture passively with respect to clients — never sends deauth/disassoc frames, relying only on naturally occurring handshakes and PMKIDs.

```
hcxdumptool -i wlan1mon -o output.pcapng --silent
```
Fully passive dump — no transmission at all (association, beacons, or deauth), lowest footprint but likely slower to capture anything.

```
hcxdumptool -m wlan1
```
Just enable monitor mode on an interface and exit, without capturing.

## Dangerous / disruptive flags

- **This tool transmits by default.** Unlike a pure sniffer, hcxdumptool actively associates with APs, sends EAPOL/EAP traffic, and — unless disabled — **sends deauthentication/disassociation frames** to connected clients to force handshake recapture. This is the single most disruptive behavior and affects real client connectivity on the target network.
- `--reason_code` controls the deauth reason code sent to clients.
- `--disable_deauthentication` is the flag to turn this off (passive w.r.t. clients, but still actively attacks APs/PMKID unless `--disable_ap_attacks` is also set).
- `--silent` is the fullest "do not transmit" mode.
- `--active_beacon` / `--flood_beacon` make the tool itself broadcast fake beacons (rogue-AP-like behavior) as part of the AP-less attack.
- `--infinity` actively prevents clients from completing connections to their real AP — a denial-of-service-like effect.
- `--do_rcascan` and `--check_injection` both transmit test/probe frames against the real target to verify injection works.
- `-m <interface>` changes the interface's wireless mode (to monitor), which takes it out of any managed-mode use.
- `--reboot` / `--poweroff` change the *device's own* power state when the tool exits — disruptive to the Pineapple itself, not the target network.

## Output

- Primary output: a single `.pcapng` file (`-o`) containing captured 802.11 frames with radiotap headers (LINKTYPE_IEEE802_11_RADIOTAP). This is the standard Wireshark/tshark-readable capture format, and the required input to `hcxpcapngtool`.
- **Do not edit, merge, or "clean" the pcapng file with third-party tools** (other than Wireshark/tshark) — hcxdumptool stores custom comment/option fields in the pcapng that downstream tools rely on for bit-error correction; merging/cleaning destroys them. Compress with `gzip` instead if space is a concern (hcxpcapngtool reads `.pcapng.gz` directly).
- `--enable_status` prints a live, human-readable "waterfall" status line to stdout/terminal (or over a TCP socket in server/client mode via `--server_port`/`--client_port`) — this is for human monitoring, not a parseable log.
- `--nmea` writes a GPS track file in NMEA 0183 format (convertible to GPX with GPSBabel).
- `-I` / `-C` print interface/channel lists to stdout and exit — useful for enumerating valid `-i`/`-c` values programmatically.

## Notes for this device

- Device version: **6.0.1** (flags verified here against the near-identical 6.0.4 source tree; option set is stable across the whole 6.0.x line).
- **Use `wlan1mon` or `wlan3mon`** as the `-i` target if the Pineapple's tooling has already created a monitor interface; otherwise hcxdumptool can set monitor mode itself on the underlying `wlan1`/`wlan3` radio via `-m <interface>` or automatically when invoked with `-i`. The tool's own help explicitly warns: **do not run hcxdumptool on logical/NETLINK mon interfaces** (i.e. interfaces named like `monX`/`wlanXmon` created via `iw ... type monitor`) on some drivers — behavior there can be unreliable. On the Mark VII's MIPS/mt76-class or Atheros radios, test both approaches (`-i wlan1` letting hcxdumptool manage mode vs. a pre-made `wlan1mon`) and prefer whichever `--check_driver`/`--check_injection`/`--do_rcascan` reports as working.
- **6.0.x vs. newer syntax (important):** later 8.x (and some 7.x) releases renamed/replaced several long options seen in 6.0.x. Observed differences when comparing 6.0.x to current upstream `master`:
  - `--enable_status=<bitmask>` (6.0.x) → replaced by `--rds=<digit>` (real-time display) in newer releases, with a different bitmask/semantics.
  - `--check_driver` / `--check_injection` (6.0.x) → removed/restructured in newer releases; injection/driver testing is now reached via `--rcascan=<mode>` and related flags.
  - `--reason_code` (6.0.x) → not present under that name in newer releases.
  - `--bpfc=<file>` changed from "input a pre-made BPF program" (6.0.x) to "compile a BPF expression and exit" in newer releases, alongside new `--bpfd`/`--bpfo`/`--bpf` flags for the compile/optimize/apply steps.
  - New long options not present in 6.0.x appear in newer releases: `--ftc`, `--rdt`, `--m2max`, `--associationmax`, `--disable_disassociation`, `--proberesponsetx`, `--errormax`, `--watchdogmax`, `--exitoneapol`, `--onsigterm`, `--ongpiobutton`, `--ontot`, `--onwatchdog`, `--onerror`, `--daemonize`.
  - **Always confirm the exact flag set with `hcxdumptool --help` on the device itself** before wiring up an MCP wrapper; do not assume flags from a tutorial dated after the 6.0.x line.
- hcxdumptool and `hcxpcapngtool` (hcxtools) must be version-matched per upstream's own guidance; since this device's hcxtools is 6.1.6 (a slightly newer minor line), confirm pcapng compatibility — in practice 6.0.x dumps are readable by 6.1.x hcxpcapngtool, but keep both at the same major line where possible.

## Sources

- https://github.com/ZerBea/hcxdumptool
- https://raw.githubusercontent.com/ZerBea/hcxdumptool/6.0.4/hcxdumptool.c (usage() source, closest available tag to 6.0.1)
- https://raw.githubusercontent.com/ZerBea/hcxdumptool/master/hcxdumptool.c (used only to diff long-option names across versions)
- https://raw.githubusercontent.com/ZerBea/hcxdumptool/master/man/hcxdumptool.1
