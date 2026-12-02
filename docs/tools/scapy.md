# scapy

## Purpose
Scapy is a Python-based interactive packet manipulation library/tool: it can forge, decode, send, capture, and sniff network packets at any layer, including raw 802.11 (WiFi) frames via RadioTap/Dot11 layers. Version documented: 2.4.4. For this project it is used two ways: (1) ad-hoc from the CLI (`scapy` interactive shell or `python3 -c`), and (2) by running a prepared Python script file with `python3 script.py` — the MCP wrapper is expected to execute a provided script file, not accept arbitrary interactive stdin.

## Synopsis
```
# Interactive Scapy shell
scapy

# Run a script non-interactively
python3 /path/to/script.py
```
Within a script, `from scapy.all import *` imports the core API (`sniff`, `send`, `sendp`, `sr`, `srp`, `rdpcap`, `wrpcap`, layer classes like `Ether`, `IP`, `TCP`, `UDP`, `RadioTap`, `Dot11*`, etc.).

## Key options
Scapy is a library, not a flag-driven CLI; "options" here are the key functions/arguments the MCP wrapper would need to expose for full control.

| Function | Key arguments | Description |
|---|---|---|
| `sniff()` | `iface`, `filter` (BPF string), `count`, `timeout`, `prn` (callback per packet), `store` (0/1), `offline` (read from pcap file instead of live), `session` | Captures packets live or from a file; `prn` is invoked per packet (e.g. `lambda x: x.summary()`); `store=0` avoids buffering for long-running captures. |
| `send()` | `x` (packet(s)), `iface`, `count`, `inter`, `loop`, `return_packets` | Layer-3 send: Scapy handles routing/layer-2 resolution automatically. |
| `sendp()` | `x`, `iface`, `count`, `inter`, `loop` | Layer-2 send: caller supplies the full Ethernet/802.11 frame and chooses the interface explicitly — this is the normal path for 802.11 frame injection via a monitor-mode interface. |
| `sr()` / `sr1()` | `x`, `timeout`, `retry`, `multi` | Layer-3 send-and-receive; `sr1` returns only the first answer. |
| `srp()` / `srp1()` | `x`, `timeout`, `iface`, `multi` | Layer-2 equivalent of `sr()`/`sr1()` (e.g. ARP requests built with `Ether()/ARP()`). |
| `rdpcap(filename)` | — | Reads a pcap file into a packet list. |
| `wrpcap(filename, pkts)` | `append` | Writes packets to a pcap file. |
| `conf.iface` | — | Sets/gets the default interface used when `iface` is not passed explicitly. |
| `RadioTap()` | — | Pseudo pcap-radiotap header layer prepended to 802.11 frames for injection on a monitor interface; some drivers need a different/no pseudo-header. |
| `Dot11()` | `type`, `subtype`, `addr1`, `addr2`, `addr3`, `addr4`, `FCfield`, `SC` | Core 802.11 MAC header layer. |
| `Dot11Beacon()` | `cap`, `timestamp`, `beacon_interval` | 802.11 beacon management frame body. |
| `Dot11ProbeReq()` / `Dot11ProbeResp()` | — | Probe request/response frame bodies. |
| `Dot11Elt()` | `ID` (e.g. `"SSID"`, `"Rates"`, `"DSset"`, `"TIM"`), `info` | Generic 802.11 information element. |
| `Dot11EltRates()` | `rates` | Supported-rates information element. |

## Common usage examples
```python
# Passive 802.11 sniff on a monitor-mode interface, print beacon SSID/channel/capabilities
from scapy.all import *
sniff(iface="wlan1mon",
      prn=lambda x: x.sprintf("{Dot11Beacon:%Dot11.addr3%\t%Dot11Beacon.info%\t%Dot11Beacon.cap%}"))
```
```python
# Capture N packets matching a BPF filter and save to a pcap file for later parsing
from scapy.all import *
pkts = sniff(iface="wlan1mon", count=200, timeout=30)
wrpcap("/tmp/capture.pcap", pkts)
```
```python
# Send a crafted beacon frame (FakeAP-style) in a loop on a monitor interface
from scapy.all import *
sendp(RadioTap()/
      Dot11(addr1="ff:ff:ff:ff:ff:ff", addr2="00:01:02:03:04:05", addr3="00:01:02:03:04:05")/
      Dot11Beacon(cap="ESS", timestamp=1)/
      Dot11Elt(ID="SSID", info="TestNet")/
      Dot11EltRates(rates=[130, 132, 11, 22])/
      Dot11Elt(ID="DSset", info="\x06"),
      iface="wlan1mon", loop=1, inter=0.1)
```
```python
# Layer-2 ARP sweep of a subnet
from scapy.all import *
ans, unans = srp(Ether(dst="ff:ff:ff:ff:ff:ff")/ARP(pdst="192.168.1.0/24"), timeout=2, iface="eth0")
for sent, recv in ans:
    print(recv.sprintf("%ARP.psrc% %Ether.src%"))
```
```bash
# Run a prepared script non-interactively (the pattern the MCP wrapper should use)
python3 /opt/scripts/beacon_scan.py
```

## Dangerous / disruptive flags
Nearly everything that transmits is "dangerous" in the sense of airtime use, spoofing, or disruption:
- `sendp()` / `send()` with crafted `Dot11Beacon`/`Dot11ProbeResp`/`Dot11Deauth`/`Dot11Disas` frames — transmits forged management frames (fake AP beacons, deauth/disassociation, probe responses impersonating SSIDs). This is the most disruptive capability scapy exposes on this device.
- `loop=1` (or any large `count`) on `sendp`/`send` — continuous transmission/flooding, consumes airtime and can be used for deauth-flood or beacon-flood style disruption.
- `srp()`/`sr()` ARP requests sent in bulk — minor network noise but can trigger IDS/IPS alerts on a monitored LAN.
- Setting `addr1`/`addr2`/`addr3` to spoof a victim's/AP's MAC address — impersonation.
- Any script requiring a monitor-mode interface (e.g. `wlan1mon`) implicitly depends on that interface already being in monitor mode and on the correct channel — misconfiguration can disrupt the Pineapple's own PineAP/AP operation if it shares a radio.

## Output
- Interactive/callback output: `prn` callbacks typically print line-per-packet summaries (`packet.summary()`) or custom `sprintf()`-formatted strings — plain text to stdout, one line per packet, suitable for streaming/line-based parsing if the script is written that way.
- `sniff()` return value: a `PacketList` object (in-memory); not emitted anywhere unless the script explicitly prints or writes it.
- `wrpcap()`: writes a standard libpcap `.pcap` file, parsable by any pcap tool (tcpdump, Wireshark, `rdpcap` itself, `arp-scan -W` etc.).
- No built-in structured (JSON/CSV) output — a wrapper script must explicitly format and print/write what it extracts from each packet.

## Notes for this device
- On the Mark VII (OpenWrt 21.02, MIPS), scapy must be installed via `opkg`/pip for the system Python3; raw-socket 802.11 operations require a monitor-mode interface, typically `wlan1mon` or `wlan3mon` (the capture-oriented monitor interfaces alongside the AP-mode management interfaces used by PineAP).
- Root privileges (or `CAP_NET_RAW`/`CAP_NET_ADMIN`) are required for raw socket sniffing/sending.
- Because the MCP wrapper will execute a provided script file rather than accept interactive stdin, scripts should avoid scapy's interactive-shell-only conveniences (e.g. `ls()`, `conf.verb` prompts) and should set `conf.verb = 0` to suppress scapy's own progress banners, which could otherwise pollute stdout the wrapper tries to parse.
- Driver/firmware limitations on the Pineapple's wireless chipset may require a different or no pseudo-header instead of `RadioTap()` for injection — this must be verified empirically on-device, not assumed from docs.

## Sources
- https://scapy.readthedocs.io/en/latest/usage.html
