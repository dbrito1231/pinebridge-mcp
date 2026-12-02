# airbase-ng

## Purpose
airbase-ng turns a wireless interface into a software access point (soft-AP), primarily to attack *clients* rather than an existing AP: honeypot/rogue-AP setups, the Caffe-Latte and cfrag WEP attacks, man-in-the-middle staging, and WPA/WPA2 handshake capture by luring/accepting client connections. It transmits beacons and responds to probe/auth/assoc requests, so it directly affects nearby client devices.

## Synopsis
```
airbase-ng [options] <interface name>
```

## Key options
| Flag | Argument | Description |
|---|---|---|
| `-a` | `<bssid>` | Set the AP's BSSID (default: interface's own MAC). |
| `-i` | `<iface>` | Additional interface to also capture/process from. |
| `-c` | `<channel>` | Channel for the fake AP. |
| `-A`, `--ad-hoc` | — | Act as an ad-hoc station instead of an access point. |
| `-X`, `--hidden` | — | Hide the SSID (don't broadcast it in beacons). |
| `-P` | — | Respond to all probe requests, regardless of configured ESSID(s). |
| `-C` | `<seconds>` | Beacon wildcard ESSIDs for this many seconds (requires `-P`). |
| `-I` | `<interval>` | Time between beacons, in ms. |
| `-y` | — | Do not respond to broadcast probe requests. |
| `-F` | `<prefix>` | Write all sent/received packets to pcap files with this prefix. |
| `-q` | — | Suppress statistics/status output. |
| `-v` | — | Extra debugging output. |
| **Encryption** | | |
| `-w` | `<WEP key>` | Set WEP en/decryption key (hex); airbase-ng sets flags automatically. |
| `-W` | `<0\|1\|auto>` | Beacon WEP flag override. |
| `-s` | — | Force shared-key authentication for all clients. |
| `-S` | `<len>` | Shared-key challenge length (16-1480, default 128). |
| `-0` | — | Enable all WPA/WPA2/WEP tags in beacons (mutually exclusive with `-z`/`-Z`). |
| `-z` | `<1-5>` | WPA beacon cipher tag: 1=WEP40, 2=TKIP, 3=WRAP, 4=CCMP, 5=WEP104. |
| `-Z` | `<1-5>` | Same as `-z` but for WPA2. |
| `-V` | `<1\|2\|3>` | EAPOL type: 1=MD5, 2=SHA1, 3=auto. |
| `-n` | `<hex>` | Fixed 64-char hex ANonce instead of random (protocol testing). |
| **Attacks** | | |
| `-L`, `--caffe-latte` | — | Run the Caffe-Latte attack against connecting clients. |
| `-N`, `--cfrag` | — | Run the cfrag attack using PRGA extracted from a client's ARP/IP packet. |
| `-x` | `<pps>` | Packets-per-second for Caffe-Latte / general sending (default 100). |
| `-M` | — | Man-in-the-middle mode (upstream notes: not fully implemented). |
| `-h` | `<MAC>` | Source MAC for MITM mode; requires `-M`. |
| `-Y` | `<in\|out\|both>` | Enable external packet processing via a secondary `atX` interface for the given direction(s). |
| **Filters** | | |
| `-f` | `<disallow>` | Invert the client filter lists (default behavior is "allow"). |
| `-b`, `--bssid` | `<MAC>` | BSSID to filter/use. |
| `-B`, `--bssids` | `<file>` | File of BSSIDs to filter/use. |
| `-d`, `--client` | `<MAC>` | Client MAC to accept. |
| `-D`, `--clients` | `<file>` | File of client MACs to accept. |
| `-e`, `--essid` | `<ESSID>` | Single target ESSID. |
| `-E`, `--essids` | `<file>` | File of ESSIDs to use (sharing one BSSID). |
| `-H`, `--help` | — | Help screen. |

## Common usage examples
```
airbase-ng -e "Free WiFi" -c 6 wlan1mon
```
Open fake AP broadcasting "Free WiFi" on channel 6 (basic honeypot).
```
airbase-ng -a AA:BB:CC:DD:EE:FF -e CorpWiFi -c 11 -F capture wlan1mon
```
Clone a specific BSSID/ESSID and log all traffic to `capture-*.cap`.
```
airbase-ng -c 1 -P -C 60 wlan1mon
```
Respond to every probed SSID for 60 seconds (wildcard AP, aggressively attracts clients).
```
airbase-ng -c 6 -L -F latte wlan1mon
```
Run the Caffe-Latte WEP attack against clients that connect, logging packets.
```
airbase-ng -c 6 -z 4 -e TestNet wlan1mon
```
Beacon a WPA AP advertising CCMP (AES) cipher support.

## Dangerous / disruptive flags
The entire tool is disruptive by nature — it transmits beacons/management frames and accepts client connections. Specifically:
- `-P` / `-C` (respond to all probes / wildcard beaconing) — actively lures any nearby client looking for any network, not just a chosen target; broad impact.
- `-e`/`-E`/`-B` impersonating a real ESSID/BSSID — classic evil-twin/rogue-AP impersonation of an existing legitimate network.
- `-L`/`--caffe-latte`, `-N`/`--cfrag` — active attacks against connecting clients to extract WEP keystream.
- `-0`/`-z`/`-Z` — can be used to make the rogue AP look like it supports whatever security a target client expects, facilitating downgrade/evil-twin attacks.
- `-M`/MITM mode — positions airbase-ng as a man-in-the-middle for client traffic.
- Any use of this tool against networks/clients the operator does not own or have explicit authorization to test is effectively creating a rogue access point, which has real legal exposure; the MCP wrapper should require explicit confirmation of authorized scope before starting it, and should default to short/foreground sessions rather than silent background daemons.

## Output
- Live status lines on stdout: client associations/authentications, probe requests seen, Caffe-Latte/cfrag attack progress.
- `-F <prefix>` writes pcap files (`<prefix>-01.cap`, etc.) of all sent/received traffic — the primary structured artifact for later analysis with Wireshark/aircrack-ng.
- Creates a virtual AP-side interface (commonly `at0`) used to bridge/NAT traffic from associated clients if used for a captive-portal/MITM setup; this is separate from airbase-ng's own output and requires additional OS-level bridging/DHCP configuration to actually route client traffic.

## Notes for this device
- Requires a monitor-mode-capable interface to transmit beacons; on the Mark VII use `wlan1mon`/`wlan3mon` (via `airmon-ng` or the Pineapple's own monitor setup) rather than a managed-mode interface.
- The Pineapple's native PineAP module already implements rogue-AP/evil-twin functionality through its own stack; running airbase-ng concurrently on the same radio PineAP is using will conflict. Prefer a radio/interface not already claimed by PineAP, or stop PineAP's use of that radio first.
- Device ships aircrack-ng 1.6 (airbase-ng options above reflect that version).
- The `at0`-style bridging interface this tool creates for client traffic needs OpenWrt-side `brctl`/`ip`/firewall configuration to actually pass client traffic anywhere useful — airbase-ng alone only handles the 802.11 layer.

## Sources
- https://manpages.ubuntu.com/manpages/focal/man8/airbase-ng.8.html
- https://dyn.manpages.debian.org/trixie/aircrack-ng/airbase-ng.8.en.html
- https://man.archlinux.org/man/airbase-ng.8.en
- https://aircrack-ng.org/documentation
