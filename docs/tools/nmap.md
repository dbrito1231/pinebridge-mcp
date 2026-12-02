# nmap

## Purpose
Nmap ("Network Mapper") is a network discovery and security auditing tool: it determines which hosts are available, what services (ports/protocols) they offer, what OS/software they run, and other characteristics, using raw-packet host discovery and port-scanning techniques. Version documented: 7.80.

## Synopsis
```
nmap [Scan Type...] [Options] {target specification}
```

## Key options

| Flag | Argument | Description |
|---|---|---|
| `-sL` | — | List scan: list targets only, send no packets. |
| `-sn` | — | Ping scan: host discovery only, no port scan. |
| `-Pn` | — | Skip host discovery; treat all hosts as online. |
| `-PS` | `[portlist]` | TCP SYN discovery probe. |
| `-PA` | `[portlist]` | TCP ACK discovery probe. |
| `-PU` | `[portlist]` | UDP discovery probe. |
| `-PY` | `[portlist]` | SCTP INIT discovery probe. |
| `-PE`/`-PP`/`-PM` | — | ICMP echo / timestamp / netmask discovery probes. |
| `-PO` | `[protocollist]` | IP protocol ping. |
| `-PR` | — | ARP/ND discovery (default on local Ethernet). |
| `-n` / `-R` | — | Never do / always do reverse DNS resolution. |
| `--dns-servers` | `<s1,s2,...>` | Use specified DNS servers. |
| `--system-dns` | — | Use the OS's DNS resolver. |
| `--traceroute` | — | Trace the network path to each host. |
| `-sS` | — | TCP SYN ("half-open") scan — default when run as root/with raw-socket privilege. |
| `-sT` | — | TCP connect() scan — used when raw packets are unavailable (e.g. unprivileged). |
| `-sA` | — | TCP ACK scan (firewall rule mapping). |
| `-sW` | — | TCP Window scan. |
| `-sM` | — | TCP Maimon scan. |
| `-sU` | — | UDP scan. |
| `-sN` / `-sF` / `-sX` | — | TCP NULL / FIN / Xmas scans (stealth, flag-based). |
| `--scanflags` | `<flags>` | Custom TCP flags for a scan. |
| `-sI` | `<zombie[:port]>` | Idle (zombie) scan. |
| `-sY` / `-sZ` | — | SCTP INIT / COOKIE-ECHO scans. |
| `-sO` | — | IP protocol scan. |
| `-b` | `<ftp relay host>` | FTP bounce scan. |
| `-p` | `<ranges>` | Port specification; supports `T:`, `U:`, `S:` protocol qualifiers and service names (e.g. `-p22-25,80,T:21`). |
| `-F` | — | Fast mode: scan fewer ports (top 100). |
| `-r` | — | Scan ports sequentially instead of randomized order. |
| `--top-ports` | `<n>` | Scan the `n` most common ports. |
| `--port-ratio` | `<ratio 0.0-1.0>` | Scan ports above a given frequency ratio. |
| `-T<0-5>` | — | Timing template: 0 paranoid, 1 sneaky, 2 polite, 3 normal, 4 aggressive, 5 insane. |
| `--min-hostgroup`/`--max-hostgroup` | `<n>` | Parallel host group size bounds. |
| `--min-parallelism`/`--max-parallelism` | `<n>` | Outstanding probe count bounds. |
| `--min-rtt-timeout`/`--max-rtt-timeout`/`--initial-rtt-timeout` | `<time>` | Probe RTT timeout bounds. |
| `--max-retries` | `<n>` | Max port probe retransmissions. |
| `--host-timeout` | `<time>` | Give up on a slow host after this long. |
| `--scan-delay`/`--max-scan-delay` | `<time>` | Delay between probes. |
| `--min-rate`/`--max-rate` | `<n>` | Minimum/maximum packets-per-second. |
| `--defeat-rst-ratelimit` | — | Ignore target RST rate limiting. |
| `-oN`/`-oX`/`-oS`/`-oG` | `<file>` | Normal / XML / script-kiddie / grepable output file. |
| `-oA` | `<basename>` | Write normal, XML, and grepable output together. |
| `-v` / `-d` | (repeatable) | Increase verbosity / debug level. |
| `--reason` | — | Show why a port/host is in its reported state. |
| `--open` | — | Show only open (or possibly-open) ports. |
| `--packet-trace` | — | Show every packet sent/received. |
| `--iflist` | — | Print host interfaces and routes, then exit. |
| `--resume` | `<file>` | Resume an aborted scan from its output file. |
| `--stylesheet`/`--webxml`/`--no-stylesheet` | — | XML output XSL stylesheet handling. |
| `-sC` | — | Run default NSE scripts. |
| `--script` | `<names\|categories\|dirs\|all>` | Select NSE scripts to run. |
| `--script-args` | `<n=v,...>` | Pass arguments to NSE scripts. |
| `--script-trace` | — | Show NSE script network traffic. |
| `--script-updatedb` | — | Rebuild the NSE script database. |
| `-A` | — | Enable OS detection (`-O`), version detection (`-sV`), NSE default scripts, and traceroute. |
| `-O` | — | OS detection. |
| `-sV` | — | Service/version detection. |
| `-6` | — | Enable IPv6 scanning. |
| `-f` | — | Fragment packets (repeat for smaller fragments); `--mtu` sets a custom fragment offset. |
| `-D` | `<decoy1,decoy2,...,ME,...>` | Decoy scan — hides the real source among decoy hosts. |
| `-S` | `<IP>` | Spoof source address (typically needs `-e` and `-Pn`). |
| `-e` | `<iface>` | Use a specific interface. |
| `-g`/`--source-port` | `<port>` | Spoof source port. |
| `--data-length` | `<n>` | Append random data to probes. |
| `--ip-options` | `<hex/shortcuts>` | Send IP options (record route, timestamp, source routing). |
| `--ttl` | `<n>` | Set IPv4 TTL. |
| `--randomize-hosts` | — | Shuffle target scan order. |
| `--spoof-mac` | `<MAC/prefix/vendor>` | Spoof source MAC address (implies `--send-eth`). |
| `--badsum` | — | Send packets with invalid checksums. |
| `--send-eth`/`--send-ip` | — | Send raw Ethernet frames vs. raw IP packets. |
| `--privileged`/`--unprivileged` | — | Assume raw-socket privilege is available/unavailable. |
| `-iL` | `<inputfile>` | Read target list from a file. |
| `--exclude` | `<host1,host2,...>` | Exclude hosts/networks from the scan. |
| `-V` | — | Print version. |
| `-h` | — | Print help summary. |

## Common usage examples
- `nmap -sn 192.168.1.0/24` — host discovery only (ping scan) across a subnet, no ports touched.
- `nmap -sS -p 1-1000 -T4 192.168.1.1` — SYN scan of the first 1000 ports with aggressive timing.
- `nmap -sU --top-ports 20 192.168.1.1` — UDP scan of the 20 most common UDP ports.
- `nmap -A -oX scan.xml 192.168.1.1` — OS/version/script/traceroute scan with XML output for parsing.
- `nmap -Pn -p 80,443 --open 10.0.0.0/24` — skip discovery, show only hosts with open 80/443.
- `nmap --script=default -p 22,80 192.168.1.1` — run NSE default-category scripts against two ports.

## Dangerous / disruptive flags
- `-sS`, `-sY`, `-sZ`, and other raw-packet scans — send unsolicited packets that can trigger IDS/IPS alerts or firewall logging on the target network.
- `-O` (OS detection) and `-A` — send a battery of unusual probes (including to closed ports) that are highly fingerprintable and may be treated as intrusive by monitoring systems.
- `-D` (decoy scan) and `--spoof-mac`/`-S` (source spoofing) — impersonation of other hosts' traffic; can implicate innocent decoy hosts and may be illegal/policy-violating outside an authorized test.
- `-sI` (idle/zombie scan) — uses a third-party "zombie" host to relay the scan, which can affect that host's IP ID sequence and falsely implicate it.
- `-b` (FTP bounce scan) — abuses a third-party FTP server to proxy the scan.
- `--script` with intrusive/exploit/dos NSE categories (e.g. `--script dos` or `vuln`) can crash or destabilize target services. Note: per the task notes, this build may lack the full NSE script set, so `--script` may have limited or no effect — verify availability on-device before relying on it.
- High-rate options (`--min-rate`, `-T4`/`-T5`, `--max-parallelism`) — can flood a target or saturate a constrained link, effectively a mild DoS against fragile devices.
- `-f`/`--mtu` and `--data-length` — evasion techniques that can also trip IDS fragmentation-reassembly bugs.

## Output
- **Normal (`-oN`)**: human-readable text — host status, port table (`PORT STATE SERVICE`), and summary timing lines.
- **XML (`-oX`)**: structured, fully parsable XML with `<host>`, `<ports>`, `<port>`, `<state>`, `<service>` elements — the recommended format for programmatic/MCP consumption.
- **Grepable (`-oG`)**: deprecated but easy to line-parse with `grep`/`awk`; one line per host.
- **Script kiddie (`-oS`)**: novelty text transform, not useful for parsing.
- **stdout** (no `-o` flag): same as normal format, printed directly to the terminal.
- NSE script output is interleaved into normal/XML output under each host/port as additional text/structured elements.

## Notes for this device
- On the Hak5 WiFi Pineapple Mark VII (OpenWrt 21.02, BusyBox, MIPS), nmap is typically installed via `opkg` and may be a reduced/embedded build; per task notes, this build may lack the full Nmap Scripting Engine script library, so `-sC`/`--script` should be treated as possibly non-functional or limited — the wrapper should check script availability (e.g. `nmap --script-updatedb` output or `ls /usr/share/nmap/scripts` equivalent) before exposing NSE features as "full control."
- Raw-packet scan types (`-sS`, `-O`, etc.) require root, which is the normal operating context on the Pineapple.
- Target should normally be the LAN/WLAN segment reachable from the Pineapple's client-side interface, not the management interface.

## Sources
- https://linux.die.net/man/1/nmap
- https://nmap.org/book/man-briefly-meet-the-options.html (index page; detailed option fetch 404'd, cross-checked against linux.die.net mirror of the same man page)
