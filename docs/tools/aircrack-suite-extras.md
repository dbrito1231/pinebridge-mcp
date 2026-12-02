# aircrack-ng suite extras

## Purpose
This file covers the remaining aircrack-ng suite binaries that are small/single-purpose utilities rather than the core capture/crack/attack tools: decryption/analysis helpers (`airdecap-ng`, `airdecloak-ng`), supporting infrastructure (`airserv-ng`, `airtun-ng`), packet construction (`packetforge-ng`), and automated/all-in-one WEP/WPA attack scripts (`besside-ng`, `wesside-ng`, `easside-ng`). Each gets a short, self-contained section below.

## Synopsis
See each tool's subsection.

## Key options
Covered per-tool below (tables are shorter than the main tools' since each binary has a narrow purpose).

### airdecap-ng
**Purpose:** Offline decryption of a WEP/WPA/WPA2-encrypted pcap capture into a plaintext pcap, given the key/passphrase. Strips 802.11 headers unless told not to.

**Synopsis:** `airdecap-ng [options] <pcap file>`

| Flag | Argument | Description |
|---|---|---|
| `-H`, `--help` | — | Help screen. |
| `-l` | — | Do not remove the 802.11 header from decrypted frames. |
| `-b` | `<bssid>` | Filter by access point MAC. |
| `-k` | `<pmk>` | WPA Pairwise Master Key (hex). |
| `-e` | `<essid>` | Target network SSID (needed to derive WPA PSK/PMK). |
| `-p` | `<pass>` | Target network WPA passphrase. |
| `-w` | `<key>` | Target network WEP key (hex). |

**Example:** `airdecap-ng -e MyNetwork -p "passphrase" handshake.cap` — decrypt a WPA capture given SSID+passphrase, producing `handshake-dec.cap`.

**Dangerous flags:** None — fully offline, no transmission.

**Output:** Writes `<input>-dec.cap` (decrypted frames) and prints a summary of packets decrypted/corrupted to stdout.

### airdecloak-ng
**Purpose:** Removes WEP "cloaking"/chaff from a capture (artificially injected noise packets meant to defeat statistical WEP attacks), improving later `aircrack-ng` success. Upstream note: the binary/man page name is `airuncloak-ng` even though it is commonly invoked as `airdecloak-ng`.

**Synopsis:** `airdecloak-ng <options>` (invoked as `airdecloak-ng`/`airuncloak-ng` depending on packaging)

| Flag | Argument | Description |
|---|---|---|
| `-h`, `--help` | — | Help screen. |
| `-i` | `<file>` | Input capture file. |
| `--ssid` | `<ESSID>` | Filter by ESSID (noted upstream as not yet implemented). |
| `--bssid` | `<BSSID>` | Filter by BSSID. |
| `--null-packets` | — | Treat null packets as possibly cloaked (not yet implemented). |
| `--disable-base-filter` | — | Skip the base filter. |
| `--drop-frag` | — | Drop fragmented packets. |
| `--filters` | `<list>` | Comma-separated filter pipeline, applied in order (see below). |

Available filters for `--filters`: `signal`, `duplicate_sn`, `duplicate_sn_ap`, `duplicate_sn_client`, `consecutive_sn`, `duplicate_iv`, `signal_dup_consec_sn`.

**Example:** `airdecloak-ng -i capture.cap --bssid AA:BB:CC:DD:EE:FF --filters duplicate_iv,signal` — strip duplicate-IV chaff for one AP.

**Dangerous flags:** None — offline file processing only.

**Output:** Writes a cleaned `<input>-decloak.cap` and reports counts of packets removed per filter.

### airserv-ng
**Purpose:** A small TCP server that exposes a wireless card over the network so remote clients (e.g. remote `airodump-ng`/`aireplay-ng` instances) can share/use the card over TCP rather than needing local access to it.

**Synopsis:** `airserv-ng <options>`

| Flag | Argument | Description |
|---|---|---|
| `-h` | — | Help screen. |
| `-p` | `<port>` | TCP port to listen on (default 666). |
| `-d` | `<iface>` | Wi-Fi interface to serve. |
| `-c` | `<chan>` | Lock the interface to a channel. |
| `-v` | `<1\|2\|3>` | Debug verbosity: 1=connections, 2=+channel changes/invalid commands, 3=+per-packet logging. |

**Example:** `airserv-ng -p 666 -d wlan1mon -c 6` — serve `wlan1mon` on TCP port 666, locked to channel 6.

**Dangerous flags:** Exposing a wireless card over an unauthenticated TCP port lets any network client with access drive that radio (capture and, via a paired client, inject). Treat `airserv-ng` itself as a network-exposed control surface — bind it carefully and firewall the port.

**Output:** No files; status/debug messages to stdout per `-v` level.

### airtun-ng
**Purpose:** Creates a virtual tunnel interface (`at0`) that encapsulates/decapsulates 802.11 traffic, enabling WEP/WPA packet injection via a normal IP interface, traffic replay, and WDS/bridge-mode tunneling.

**Synopsis:** `airtun-ng [options] <interface name>`

| Flag | Argument | Description |
|---|---|---|
| `-H`, `--help` | — | Help screen. |
| `-x` | `<pps>` | Max packets per second. |
| `-a` | `<BSSID>` | BSSID for 802.11 header (WDS: sets receiver). |
| `-h` | `<SMAC>` | Source MAC for 802.11 header. |
| `-i` | `<iface>` | Capture interface. |
| `-r` | `<file>` | Read 802.11 frames from a file. |
| `-y` | `<PRGA file>` | WEP keystream file (TX-only mode). |
| `-w` | `<WEP key>` | WEP key to en/decrypt tunnel traffic. |
| `-e` | `<ESSID>` | Target SSID (used with `-p`). |
| `-p` | `<passphrase>` | WPA passphrase to decrypt packets (used with `-a`/`-e`). |
| `-t` | `<0\|1\|2>` | ToDS/FromDS bit handling; `2` tunnels through a WDS/bridge. |
| `-m`, `--netmask` | `<mask>` | BSSID+netmask filter (replay mode, requires `-d`). |
| `-d`, `--bssid` | `<BSSID>` | BSSID filter (replay mode). |
| `-f`, `--repeat` | — | Enable replay mode (replay matching frames from file). |
| `-s` | `<transmitter>` | Transmitter MAC for WDS mode. |
| `-b` | — | Bidirectional mode (both stations' networks visible). |

**Example:** `airtun-ng -a AA:BB:CC:DD:EE:FF -w 1A2B3C4D5E wlan1mon` — bring up `at0` as a decrypted WEP tunnel to a given AP, letting standard IP tools inject traffic.

**Dangerous flags:** The whole tool enables packet injection and traffic tunneling into a target network via `at0` — any traffic sent over that virtual interface is injected over the air. `-f`/`--repeat` actively replays captured frames.

**Output:** No capture files by default; creates the `at0` tunnel interface, and prints connection/packet statistics to stdout.

### packetforge-ng
**Purpose:** Hand-crafts (forges) a single ARP/UDP/ICMP/null/custom 802.11 data packet, encrypted using a previously captured PRGA keystream, for use with `aireplay-ng -2`/`-3` (interactive/ARP replay) to generate traffic/IVs without needing a legitimately captured ARP packet.

**Synopsis:** `packetforge-ng <mode> <options>`

| Flag | Argument | Description |
|---|---|---|
| `-0`, `--arp` | — | Forge an ARP packet. |
| `-1`, `--udp` | — | Forge a UDP packet. |
| `-2`, `--icmp` | — | Forge an ICMP packet. |
| `-3`, `--null` | — | Forge an LLC null packet. |
| `-9`, `--custom` | — | Build a custom packet; requires `-r` to supply an unencrypted frame template. |
| `-p` | `<fctrl>` | Frame control word (hex). |
| `-a` | `<bssid>` | Access point MAC. |
| `-c` | `<dmac>` | Destination MAC. |
| `-h` | `<smac>` | Source MAC. |
| `-j` | — | Set the FromDS bit. |
| `-o` | — | Clear the ToDS bit. |
| `-e` | — | Disable WEP encryption on the forged packet. |
| `-k` | `<ip[:port]>` | Destination IP (and optional port). |
| `-l` | `<ip[:port]>` | Source IP (and optional port). |
| `-t` | `<ttl>` | IP header TTL. |
| `-s` | `<size>` | Size of generated null packet. |
| `-y` | `<file>` | PRGA (keystream) file, typically from `aireplay-ng -4`/`-5`. |
| `-r` | `<file>` | Read a packet template from a pcap file (used with `-9`). |
| `-w` | `<file>` | Write the forged packet to a pcap file. |
| `-H`, `--help` | — | Help screen. |

**Example:** `packetforge-ng -0 -a AA:BB:CC:DD:EE:FF -h 00:11:22:33:44:55 -k 255.255.255.255 -l 192.168.1.2 -y frag.xor -w arp-request.cap` — forge an ARP packet using a fragmentation-attack keystream, for use with `aireplay-ng -2`.

**Dangerous flags:** The tool itself only writes a file (no transmission), but its sole purpose is to produce forged packets later injected by `aireplay-ng`; treat its output as equally sensitive as a live injection command.

**Output:** A single forged packet written to the `-w` pcap file; stdout reports success/parameter summary.

### besside-ng
**Purpose:** Automated/unattended version of the WEP and WPA attack chain — scans, targets an AP, performs the needed deauth/handshake-capture or WEP IV-generation steps, and (if a server is configured) can upload the capture for cracking.

**Synopsis:** `besside-ng [options] <interface>`

| Flag | Argument | Description |
|---|---|---|
| `-b` | `<target mac>` | Target a specific BSSID instead of auto-scanning. |
| `-c` | `<chan>` | Lock to a channel. |
| `-p` | `<pps>` | Packets-per-second send/flood rate. |
| `-W` | — | Restrict to WPA networks only. |
| `-s` | `<WPA server>` | Upload captured WPA files to this server for cracking. |
| `-v`, `-vv` | — | Increase verbosity. |
| `-h` | — | Help screen. |

**Example:** `besside-ng -b AA:BB:CC:DD:EE:FF -W wlan1mon` — fully automated attack (deauth + handshake capture) against one target AP, WPA-only.

**Dangerous flags:** This is a fully automated attack tool — it will deauth clients and perform injection against whatever AP(s) it targets (or every AP in range, if `-b` is omitted) with no per-step confirmation. The `-s` server-upload option exfiltrates captured handshake material to a third party. Among the highest-risk tools in the suite to expose to an autonomous agent.

**Output:** Writes `.cap` capture files per targeted network (named after the ESSID/BSSID) to the working directory; prints progress/status to stdout.

### wesside-ng
**Purpose:** Fully automated WEP-only attack: determines network parameters, captures/derives PRGA, and cracks the WEP key end-to-end with minimal operator input.

**Synopsis:** `wesside-ng <options>`

| Flag | Argument | Description |
|---|---|---|
| `-i` | `<iface>` | Wireless interface (mandatory). |
| `-v` | `<victim MAC>` | Target AP MAC (optional; otherwise auto-selects). |
| `-a` | `<source mac>` | Source MAC to use (optional). |
| `-n` | `<network ip>` | Network IP (optional; defaults from captured ARP). |
| `-m` | `<my ip>` | Local IP to use (optional). |
| `-p` | `<min PRGA>` | Minimum PRGA bytes to gather (default 128). |
| `-t` | `<threshold>` | Restart PTW cracking engine every N IVs. |
| `-f` | `<channel>` | Highest channel to scan (default 11). |
| `-c` | — | Capture-only mode: don't crack, just capture until Ctrl-C. |
| `-h` | — | Help screen. |

**Example:** `wesside-ng -i wlan1mon -v AA:BB:CC:DD:EE:FF` — fully automated WEP crack against one AP.

**Dangerous flags:** Like `besside-ng`, this tool autonomously injects/attacks a live AP with no target confirmation beyond `-v`; if `-v` is omitted it will pick a target itself. High risk for autonomous/agent use.

**Output:** Prints progress and, on success, the recovered WEP key to stdout; may write intermediate capture files in the working directory.

### easside-ng
**Purpose:** Communicates with a legitimate WEP-protected AP without knowing the key, using a companion `buddy-ng` server to relay/crack traffic, enabling a form of unauthenticated internet access/relay through the target AP.

**Synopsis:** `easside-ng <options>` (paired with a separate `buddy-ng` process, typically run elsewhere)

| Flag | Argument | Description |
|---|---|---|
| `-f` | `<iface>` | Wireless interface to use (mandatory). |
| `-s` | `<buddy ip>` | IP address of the `buddy-ng` server (mandatory). |
| `-v` | `<victim mac>` | Victim/target BSSID (optional). |
| `-m` | `<src mac>` | Source MAC to use (optional). |
| `-i` | `<ip>` | Source IP on the WLAN (optional; defaults to decoded network + `.123`). |
| `-r` | `<router ip>` | AP/router IP, WAN or LAN depending on topology (optional; defaults to decoded network + `.1`). |
| `-c` | `<channel>` | Lock interface to this channel (optional). |
| `-n` | — | Determine the internet-facing IP only (no further action). |
| `-h` | — | Help screen. |

**Example:** `easside-ng -f wlan1mon -s 10.0.0.5 -v AA:BB:CC:DD:EE:FF` — relay traffic through a target WEP AP via a buddy-ng server at `10.0.0.5`.

**Dangerous flags:** This tool's entire function is unauthorized use of a target AP's network connectivity; every invocation is inherently disruptive/intrusive to the target network. Requires a cooperating `buddy-ng` instance, which is itself a separate network-exposed relay.

**Output:** Prints connection/relay status to stdout; no capture files of its own (relies on the paired `buddy-ng` process for any cracking/relay logic).

## Common usage examples
See per-tool examples above.

## Dangerous / disruptive flags
See per-tool "Dangerous flags" notes above. Summary: `airdecap-ng`, `airdecloak-ng`, and `packetforge-ng` (packet-file-writing only) are safe/offline. `airserv-ng` exposes radio control over the network. `airtun-ng`, `besside-ng`, `wesside-ng`, and `easside-ng` all transmit/inject and should be treated with the same caution as `aireplay-ng`/`airbase-ng` — besside-ng and wesside-ng in particular run fully autonomous attack chains with minimal built-in operator control, making them the highest risk to expose directly to an AI agent without an explicit target-confirmation and time-limit wrapper.

## Output
See per-tool sections above for file formats/stdout behavior.

## Notes for this device
- All of these ship as part of the aircrack-ng 1.6 suite on the Mark VII (OpenWrt 21.02 / MIPS / BusyBox); flags above reflect that version's documentation.
- Transmitting tools (`airtun-ng`, `besside-ng`, `wesside-ng`, `easside-ng`) need a monitor-mode-capable interface — `wlan1mon`/`wlan3mon` as elsewhere in this suite.
- `airserv-ng` listening on a TCP port on the Pineapple is effectively a remote-control surface for a radio; if used, bind it to a trusted interface only and firewall it, since OpenWrt's default iptables/firewall rules may not restrict it by default.
- `besside-ng`/`wesside-ng`/`easside-ng` are fire-and-forget automated attacks; given the Pineapple's constrained CPU (MIPS), expect WEP/WPA cracking steps embedded in them to be slow — but the injection/deauth portions still execute at full radio speed and have immediate real-world effect regardless of CPU speed.

## Sources
- https://manpages.ubuntu.com/manpages/focal/man8/airserv-ng.8.html
- https://manpages.ubuntu.com/manpages/focal/man8/airtun-ng.8.html
- https://manpages.ubuntu.com/manpages/focal/man8/wesside-ng.8.html
- https://manpages.ubuntu.com/manpages/focal/man8/easside-ng.8.html
- https://manpages.ubuntu.com/manpages/focal/man8/besside-ng.8.html
- https://manpages.debian.org/trixie/aircrack-ng/airdecap-ng.1.en.html
- https://manpages.debian.org/trixie/aircrack-ng/airdecloak-ng.1.en.html
- https://manpages.debian.org/trixie/aircrack-ng/packetforge-ng.1.en.html
