# tcpdump

## Purpose

`tcpdump` captures and/or displays network packets from an interface (or reads them from a previously saved capture file), printing a human-readable protocol decode or writing raw packets to a pcap file for later analysis (e.g. by Wireshark or the hcxtools pipeline). On the Pineapple it is used for general packet inspection and troubleshooting, and as the tool `hcxdumptool`'s own docs recommend for generating BPF filter programs (`tcpdump ... -ddd > filter.bpf`). Device version: 4.9.3.

## Synopsis

```
tcpdump [options] [expression]
```

## Key options

| Flag | Argument | Description |
|---|---|---|
| `-i` | interface | Capture on the named interface; `any` captures on all regular interfaces (not promiscuous); a number from `-D` also works |
| `-D` | — | List available capture interfaces (numbered) and exit |
| `-w` | file | Write raw captured packets to a file (`-` = stdout) instead of printing a decode |
| `-r` | file | Read packets from a saved capture file (`-` = stdin) instead of a live interface |
| `-n` | — | Don't resolve host addresses to names |
| `-nn` | — | Don't resolve host addresses *or* port/protocol numbers to names |
| `-v`, `-vv`, `-vvv` | — | Increasing verbosity: `-v` adds IP header fields (TTL, ID, length, options) and checksum validation; `-vv` adds more NFS/SMB detail; `-vvv` prints full telnet options |
| `-c` | count | Exit after capturing/printing `count` packets |
| `-s` | snaplen | Bytes of each packet to capture (default 262144); `0` resets to the default; too small a value truncates higher-layer protocol data |
| `-A` | — | Print each packet's payload (minus link-layer header) in ASCII |
| `-x` | — | Print packet data in hex only |
| `-X` | — | Print packet data in hex **and** ASCII, excluding the link-layer header |
| `-XX` | — | Same as `-X` but includes the link-layer header too |
| `-e` | — | Print the link-layer header (e.g. source/destination MAC on Ethernet/802.11) |
| `-t` / `-tt` / `-ttt` / `-tttt` / `-ttttt` | — | Timestamp format: none / epoch seconds / delta from previous line / date + time-since-midnight / delta from first line |
| `-Z` | user | After opening the capture device as root, drop privileges to `user` (and that user's primary group) |
| `-ddd` | — | Dump the compiled BPF program for the given filter expression, as decimal numbers (used to build `.bpf` files for other tools, e.g. `hcxdumptool --bpfc`) |
| `-#` | — | Print a packet number before each printed line |
| filter | *expression* | A BPF boolean filter expression (see `pcap-filter(7)`); place last, quote it, optionally after `--` |

## Common usage examples

```
tcpdump -i wlan1mon -ni any
```
Live-capture on an interface, printing decoded packets with numeric (unresolved) addresses.

```
tcpdump -i wlan1mon -w capture.pcap
```
Capture all traffic on the interface and save it raw to a pcap file for later analysis.

```
tcpdump -i wlan1mon 'port 8080'
```
Only show/capture traffic on TCP/UDP port 8080.

```
tcpdump -r capture.pcap -n -X 'host 192.0.2.1'
```
Re-read a saved capture file, filtering to one host, printing hex+ASCII payload for each matching packet.

```
tcpdump -i wlan1mon not wlan addr1 11:22:33:44:55:66 and not wlan addr2 11:22:33:44:55:66 -ddd > protect.bpf
```
Compile a BPF program that excludes a specific MAC from both source and destination roles — the pattern `hcxdumptool` documents for building a "protect this device" filter (`--bpfc`).

```
tcpdump -i wlan1mon -vv -c 100 icmp
```
Capture the first 100 ICMP packets with high verbosity.

## Dangerous / disruptive flags

`tcpdump` is a **passive** capture/analysis tool — it does not transmit, inject, or deauthenticate by itself. The closest things to "state-changing" behavior are:

- `-i <interface>` on some drivers may need the interface to already be in (or get switched to) promiscuous/monitor mode to see all 802.11 traffic — this is a capture-mode change, not traffic injection.
- `-Z user` changes the privilege level the running process drops to after opening the capture device — a security-relevant setting, not a network-disruptive one.
- Writing with `-w` to a device's limited flash (see Notes) can fill storage if left running unattended, which is an operational risk rather than a network one.

## Output

- **Default (no `-w`):** one line per packet to stdout, with protocol decode (e.g. `timestamp IP src > dst: flags, seq, ack, win, length` for TCP; ARP `who-has`/`is-at`; DNS query/response details). Truncated packets (due to `-s`) are marked `[|proto]`.
- **`-w file`:** writes a standard libpcap `.pcap` file containing raw frames plus per-packet timestamps and the capture link-layer type — directly readable by Wireshark, tshark, and (after any needed format conversion) by the hcxtools pipeline.
- **`-D`:** prints a numbered list of interface names/descriptions to stdout, one per line.
- **`-ddd`:** prints the compiled BPF program as a list of decimal numbers (one instruction per line after a count header) — this exact text format is what `hcxdumptool --bpfc=<file>` expects as input.

## Notes for this device

- Device version: tcpdump **4.9.3**.
- Use the monitor-mode interface (`wlan1mon` or `wlan3mon`) as `-i` when the goal is to see raw 802.11 management/control frames (deauth, beacons, probe requests, EAPOL) rather than just IP traffic; plain `wlan1`/`wlan3` in managed mode will not show link-layer 802.11 detail the same way.
- On MIPS/OpenWrt/BusyBox, flash storage is limited — avoid long unattended `-w` captures without `-c` or external storage, and prefer piping/filtering (`-s <small-value>`, a tight BPF expression) over capturing everything.
- tcpdump's `-ddd` output is the documented way to hand a filter to `hcxdumptool`'s `--bpfc` option on this device's hcxdumptool version (6.0.1) — useful for protecting the operator's own devices during a capture, or restricting hcxdumptool's scope to a specific target MAC.

## Sources

- https://www.tcpdump.org/manpages/tcpdump.1.html
- https://www.tcpdump.org/
