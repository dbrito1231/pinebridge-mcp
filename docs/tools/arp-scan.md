# arp-scan

## Purpose
`arp-scan` performs layer-2 (ARP) discovery of hosts on the local network segment: it sends ARP request packets to specified targets and displays responses, making it a fast way to enumerate live hosts on a LAN without relying on IP routing. Version documented: 1.9.7.

## Synopsis
```
arp-scan [options] [hosts...]
```
Targets can also be supplied via `--file`/`-f` (one per line, or `-` for stdin) instead of on the command line.

## Key options

| Flag | Argument | Description |
|---|---|---|
| `--interface` / `-I` | `<name>` | Network interface to use. Defaults to the lowest-numbered configured, up, non-loopback interface. |
| `--localnet` / `-l` | — | Scans all addresses in the interface's network (including network/broadcast addresses). |
| `--file` / `-f` | `<file>` or `-` | Read target hosts from a file (or stdin), one per line. |
| `--numeric` / `-N` (nodns form noted) | — | Disables DNS resolution of target hostnames (treat as numeric IP). |
| `--plain` | — | Omit header/footer; print one line per responding host only. |
| `--format` / `-F` | `<format string>` | Custom per-host output format using `${field}` / `${field;width}` tokens (see Output). |
| `--ouifile` / `-O` | `<file>` | IEEE vendor-mapping file; defaults to `ieee-oui.txt` in cwd, then `/usr/share/arp-scan/ieee-oui.txt`. |
| `--macfile` / `-m` | `<file>` | Secondary custom vendor-mapping file; defaults to `mac-vendor.txt` in cwd, then `/etc/arp-scan/mac-vendor.txt`. |
| `--retry` / `-r` | `<count>` | Total attempts per host. Default 2. |
| `--backoff` / `-b` | `<factor>` | Timeout multiplier applied on each retry pass. Default 1.50. |
| `--timeout` / `-t` | `<ms>` | Initial per-host wait time. Default 500ms. |
| `--interval` / `-i` | `<ms[u]>` | Minimum gap between outgoing packets; `u` suffix for microseconds. Mutually exclusive with `--bandwidth`. |
| `--bandwidth` / `-B` | `<bps>` | Outbound bandwidth cap. Default 256000 bps; accepts K/M suffixes. |
| `--arpsha` / `-u` | `<mac>` | ARP sender hardware address field (`ar$sha`). |
| `--arptha` / `-w` | `<mac>` | ARP target hardware address field (`ar$tha`). Default all zeros. |
| `--arphrd` / `-H` | `<int>` | ARP hardware type. Default 1 (Ethernet). |
| `--arppro` / `-p` | `<int>` | ARP protocol type. Default 0x0800. |
| `--arphln` / `-a` | `<int>` | Hardware address length field. Default 6. |
| `--arppln` / `-P` | `<int>` | Protocol address length field. Default 4. |
| `--arpop` / `-o` | `<int>` | ARP operation code. Default 1 (request). |
| `--arpspa` / `-s` | `<ip>` or `dest` | ARP sender protocol (IP) address; `dest` reuses the target's own address. |
| `--srcaddr` / `-S` | `<mac>` | Ethernet header source MAC (does not change the ARP packet fields). |
| `--destaddr` / `-T` | `<mac>` | Ethernet header destination MAC. Default broadcast. |
| `--prototype` / `-y` | `<int>` | Ethernet protocol type field. Default 0x0806. |
| `--vlan` / `-Q` | `<0-4095>` | Adds an 802.1Q VLAN tag with the given ID. |
| `--llc` / `-L` | — | Sends requests using 802.2 LLC/SNAP framing instead of Ethernet II. |
| `--padding` / `-A` | `<hex>` | Appends custom hex padding after the ARP packet. |
| `--limit` / `-M` | `<n>` | Exit after this many hosts respond (exit status 1 if fewer respond). |
| `--pcapsavefile` / `-W` | `<file>` | Write received ARP replies to a pcap file. |
| `--snap` / `-n` | `<bytes>` | pcap capture snaplen. Default 64. |
| `--retry-send` / `-Y` | `<n>` | Number of send attempts. Default 20. |
| `--retry-send-interval` / `-E` | `<ms[u]>` | Interval between send attempts. Default 5ms. |
| `--randomseed` | `<int>` | Seeds the RNG for reproducible randomized target order. |
| `--verbose` / `-v` | (repeatable) | `-v` general messages, `-vv` send/receive detail, `-vvv` host list detail. |

## Common usage examples
- `arp-scan --localnet` — discover all hosts on the directly connected network of the default interface.
- `arp-scan --localnet -I eth1` — same, but on a specific interface.
- `arp-scan 192.168.1.0/24` — scan an explicit CIDR range.
- `echo 192.168.1.0/24 | arp-scan -f -` — read targets from stdin.
- `arp-scan -l --plain` — machine-friendly output: one line per responding host, no header/footer.
- `arp-scan --format='${ip}\t${mac}\t${vendor}' --localnet` — custom tab-separated output for easy parsing.
- `arp-scan -I eth0 --pcapsavefile=arp-pcap.pcap 192.168.1.0/24` — save raw replies to a pcap file.

## Dangerous / disruptive flags
- arp-scan sends ARP request broadcasts; on a sensitive or heavily monitored LAN this can trigger ARP-storm or intrusion-detection alerts, especially at high `--bandwidth`/low `--interval`.
- `--destaddr` set to a non-broadcast MAC (e.g. a specific host, or a multicast address like OSPF's `01:00:5e:00:00:05`) can be used to probe whether a specific host/interface is in promiscuous mode or listening to a multicast group — a reconnaissance technique against a specific target.
- `--arpop`, `--arphrd`, `--arppro`, custom `--padding` — let you forge non-standard/malformed ARP packets, which could be used to fingerprint or destabilize fragile embedded-network stacks.
- `--retry-send`/high `--retry` combined with low `--interval`/`--timeout` — increases packet rate, approaching a flood against the local segment.
- `--vlan` / `--llc` — crafts frames with nonstandard framing (VLAN tagging, 802.2 LLC/SNAP) which may bypass simple filtering expectations on switches.

## Output
- **Default**: tab-separated `<IP Address>\t<Hardware Address>\t<Vendor Details>` per responding host, with a header/footer (packet counts, timing) printed around the host list.
- **`--plain`**: just the per-host lines, no header/footer — easiest to parse line-by-line.
- **`--format`**: fully custom per-line format built from fields: `IP`, `Name` (needs `--resolve`), `MAC`, `HdrMAC`, `Vendor`, `Padding`, `Framing`, `VLAN`, `Proto`, `DUP`, `RTT` (needs `--rtt`). With `--quiet`, only `${ip}`/`${mac}` are available.
- **Duplicate replies**: marked `(DUP: n)` in default output.
- **`--pcapsavefile`**: standard libpcap file of received ARP replies, parsable by any pcap tool.
- Exit status 1 if `--limit` host count is not reached.

## Notes for this device
- **Vendor-OUI database is NOT installed** on this build (per task constraints) — the `Vendor Details` field (and the `${vendor}` format token) will not resolve to a manufacturer name; expect it to show blank/"unknown" rather than a real vendor string. A wrapper parsing output should not assume vendor names are present.
- On the Mark VII (OpenWrt 21.02, MIPS), run against the client-facing wireless interface the Pineapple bridges/routes for connected clients, not the management interface.
- Requires raw-socket privilege (root) to send/receive ARP frames.

## Sources
- https://github.com/royhills/arp-scan (man page fetched via raw.githubusercontent.com/royhills/arp-scan)
- https://man.archlinux.org/man/arp-scan.1.en
