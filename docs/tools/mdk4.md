# mdk4

## Purpose
mdk4 is a proof-of-concept 802.11 stress-testing / exploitation tool with multiple independent "test modes" (deauth/disassoc flooding, beacon flooding, authentication DoS, EAPOL attacks, SSID bruteforcing, WIDS confusion, mesh attacks, packet fuzzing, and vendor-specific PoC tests). Each mode is invoked as a single letter with its own sub-options. It is explicitly an attack/testing tool — nearly every mode transmits frames that affect nearby devices/networks.

## Synopsis
```
mdk4 <interface> <attack mode> [attack options]
mdk4 <interface in> <interface out> <attack mode> [attack options]
mdk4 --help <attack mode>
mdk4 --fullhelp
```

## Key options
Attack modes (first positional argument after the interface):

| Mode | Description | Sub-options |
|---|---|---|
| `b` | Beacon flooding — broadcasts fake AP beacons to confuse clients/scanners. | `-n` fixed SSID, `-a` use non-printable/long SSIDs, `-f` SSID list file, `-v` MAC+SSID list file, `-t` network type (1=Ad-Hoc, 0=Managed), `-w` WEP/WPA/WPA2 encryption flags (n,w,t,a), `-b` bitrate, `-m` use random valid OUI MACs, `-h` enable channel hopping, `-c` fixed channel, `-i` custom hex information elements, `-s` packets/sec |
| `a` | Authentication DoS — floods all (or one) AP in range with authentication frames, can exhaust client association tables. | `-a` target AP MAC, `-m` use OUI-random client MACs, `-i` run an intelligent test against one AP first, `-s` packets/sec |
| `p` | SSID probing/bruteforce — sends probe requests to discover hidden SSIDs or test AP response behavior. | `-e` SSID to probe, `-f` wordlist for bruteforce, `-t` target BSSID, `-s` packets/sec, `-b` charset selection (n,u,l,s), `-p` resume from a given word, `-r` run probe-request response tests |
| `d` | Deauthentication / disassociation — disconnects clients from AP(s). | `-w` whitelist file (skip these), `-b` blacklist file (only target these), `-s` packets/sec, `-x` IDS-evasion/stealth mode, `-c` channel hopping, `-E` target ESSID, `-B` target BSSID, `-S` target station MAC, `-W` whitelist a MAC |
| `m` | Michael Shutdown Exploitation — triggers TKIP countermeasures (forces AP to shut down TKIP for 60s) by replaying QoS packets. | `-t` target BSSID, `-j` use the QoS exploit variant, `-s` packets/sec, `-w` seconds between bursts, `-n` packets per burst |
| `e` | EAPOL Start/Logoff injection — floods an AP with EAPOL-Start frames (resource exhaustion) or sends EAPOL-Logoff to kick clients. | `-t` target BSSID, `-s` packets/sec, `-l` use Logoff frames instead of Start |
| `s` | 802.11s mesh network attacks — flooding, blackhole creation, path-request/route manipulation. | `-f` fuzzer type (1-5), `-b` impersonate a meshpoint to create a blackhole, `-p` impersonate a meshpoint for path-request flooding, `-l` attempt to create a routing loop, `-s` packets/sec, `-n` mesh ID |
| `w` | WIDS/WIPS confusion — cross-connects clients to multiple rogue/WDS APs to confuse wireless intrusion detection systems. | `-e` target WDS SSID, `-c` channel hopping, `-z` Zero_Chaos-style WIDS exploit variant, `-s` packets/sec |
| `f` | Packet fuzzer — sends malformed/randomized frames from chosen sources with chosen modifiers to test driver/stack robustness. | `-s` source types (a,b,c,p), `-m` modifier types (n,b,m,s,t,c,d), `-c` channel hopping, `-p` packets/sec |
| `x` | Vendor/protocol PoC testing — proof-of-concept tests for specific known 802.11 implementation vulnerabilities. | `-s` packets/sec, `-c` channel hopping, `-v` vendor PoC definition file, `-A` target AP MAC, `-S` target station MAC |

Channel-hopping sub-option (`-c`, where offered) accepts a list `chan,chan,...[:speed]`; `-c h` hops all 14 b/g channels, switching every 3 seconds by default.

Use `mdk4 --help <mode>` for that mode's exact options, or `mdk4 --fullhelp` for everything at once — the installed binary is the authoritative source for any option this doc may be missing.

## Common usage examples
```
mdk4 wlan1mon d -B AA:BB:CC:DD:EE:FF
```
Deauth/disassoc flood against one specific AP (BSSID blacklist of one, i.e. target just that AP).
```
mdk4 wlan1mon b -f ssids.txt -c 6
```
Beacon-flood fake APs using SSIDs from a file, fixed to channel 6.
```
mdk4 wlan1mon a -a AA:BB:CC:DD:EE:FF -s 50
```
Authentication DoS flood against one AP at 50 packets/sec.
```
mdk4 wlan1mon p -t AA:BB:CC:DD:EE:FF -f wordlist.txt
```
Attempt to bruteforce/reveal a hidden SSID for one target AP.
```
mdk4 wlan1mon m -t AA:BB:CC:DD:EE:FF
```
Trigger TKIP Michael-shutdown countermeasures against a target AP.

## Dangerous / disruptive flags
mdk4 is fundamentally a transmit/attack tool; essentially every mode is disruptive to real devices in range. Highlighted risks:
- Mode `d` (deauth/disassoc) — directly disconnects clients, same category of impact as `aireplay-ng -0`, and can target by ESSID/BSSID/station or broadcast to everything in range.
- Mode `a` (auth DoS) and mode `e` (EAPOL flood) — can exhaust AP resources/association tables, effectively a denial-of-service against the AP itself.
- Mode `b` (beacon flood) — creates large numbers of fake APs, disrupting network scanning/selection for every nearby client, not just one target.
- Mode `m` (Michael shutdown) — forces a real WPA-TKIP AP to disable TKIP traffic for 60 seconds, a protocol-level DoS against legitimate encrypted traffic.
- Mode `w` (WIDS confusion) — explicitly designed to defeat/confuse intrusion-detection systems, which has obvious abuse potential.
- Mode `s` (mesh attacks) and mode `x` (vendor PoC) — can crash or destabilize mesh nodes or vulnerable client/AP implementations; `x`'s PoC tests specifically target known crash/vulnerability conditions.
- Mode `f` (fuzzer) — sends malformed frames that can crash vulnerable drivers/stacks on devices in range, including possibly the Pineapple's own radio driver if used carelessly.
- No mode in mdk4 is "safe" to expose without scoping (target BSSID/ESSID) and a hard time limit; by default several modes run until Ctrl-C/killed.

## Output
- All status is printed to stdout/stderr as plain text: packets-sent counters, targets discovered, and mode-specific messages (e.g. deauth counts, SSIDs found/cracked in probing mode).
- No capture files are written by mdk4 itself; pair with `airodump-ng` (run separately) to capture the resulting traffic/handshakes if needed.
- Runs until manually stopped (Ctrl-C) unless a mode has its own completion condition (e.g. bruteforce exhausting a wordlist); an MCP wrapper should enforce an external timeout and clean process termination.

## Dangerous / disruptive flags note on versions
The device runs mdk4 version 4.1. Option sets have been fairly stable across 4.x releases, but always cross-check with `mdk4 --fullhelp` on-device before wiring up a wrapper, since some sub-options were added/renamed between 4.0/4.1/4.2/4.3.

## Notes for this device
- Requires a monitor-mode-capable interface — `wlan1mon`/`wlan3mon` on the Mark VII, same as the aircrack-ng suite tools.
- mdk4 is a separate project from aircrack-ng (originally mdk/mdk3, now maintained as mdk4), but is commonly bundled alongside aircrack-ng on pentest-oriented firmware/images including Pineapple modules.
- Given OpenWrt/BusyBox's limited process-management tooling, any backgrounded mdk4 process must be tracked carefully (PID) by the MCP wrapper so it can be reliably killed — several modes (b, d, a, e, w, f) are designed to run indefinitely until interrupted.
- MIPS CPU limits on the Pineapple mainly affect fuzzing/bruteforce throughput (mode `f`, `p`); the actual over-the-air impact of flooding modes depends on radio/driver injection speed, not CPU, so don't assume device limitations will naturally throttle disruptive modes to a "safe" level.

## Sources
- https://man.archlinux.org/man/mdk4.8.en
- https://manpages.ubuntu.com/manpages/focal/man1/mdk4.1.html
- https://github.com/kimocoder/mdk4
- https://sources.debian.org/src/mdk4/4.2-5/README.md
