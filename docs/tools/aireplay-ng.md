# aireplay-ng

## Purpose
aireplay-ng injects and replays 802.11 frames to generate traffic needed for cracking (ARP replay, fragmentation/chopchop PRGA capture), to force connection events (deauthentication, fake authentication), or to test injection capability. It is the main *active*/transmitting tool of the aircrack-ng suite and directly affects other devices and networks in range.

## Synopsis
```
aireplay-ng [options] <replay interface>
```
(Some attack modes use a capture source via `-i`/`-r` in addition to the replay interface.)

## Key options
| Flag | Argument | Description |
|---|---|---|
| **Attack mode (choose one)** | | |
| `-0`, `--deauth` | `<count>` | Send deauth frames to client(s)/AP. `0` = send continuously. |
| `-1`, `--fakeauth` | `<delay>` | Fake (shared/open) authentication + association with an AP. |
| `-2`, `--interactive` | — | Interactively select one captured/file packet to replay. |
| `-3`, `--arpreplay` | — | Classic ARP-request replay to generate new IVs. |
| `-4`, `--chopchop` | — | WEP chopchop: decrypt a data packet without the key. |
| `-5`, `--fragment` | — | Fragmentation attack: obtain up to 1500 bytes of PRGA. |
| `-6`, `--caffe-latte` | — | Caffe-Latte attack: crack WEP via a client alone (no AP needed). |
| `-7`, `--cfrag` | — | Turn a client's IP/ARP packet into an ARP request against that client. |
| `-8`, `--migmode` | — | Exploit Cisco Aironet WPA Migration Mode. |
| `-9`, `--test` | — | Test injection and link quality. |
| **Filter options** | | |
| `-b` | `<bssid>` | Access point MAC to filter on. |
| `-d` | `<dmac>` | Destination MAC filter. |
| `-s` | `<smac>` | Source MAC filter. |
| `-m`/`-n` | `<len>` | Minimum / maximum packet length filter. |
| `-u`/`-v` | `<type>`/`<subt>` | Frame-control type/subtype filter. |
| `-t`/`-f` | `0\|1` | Frame-control ToDS / FromDS bit filter. |
| `-w` | `0\|1` | Frame-control WEP bit filter. |
| `-D` | — | Disable AP detection (bypass "no such BSSID" checks). |
| **Replay / attack parameters** | | |
| `-x` | `<nbpps>` | Packets-per-second injection rate. |
| `-p` | `<fctrl>` | Set frame-control word (hex) on forged packets. |
| `-a` | `<bssid>` | AP MAC to use in the attack (e.g. deauth target AP). |
| `-c` | `<dmac>` | Destination/client MAC to use (e.g. deauth target client). |
| `-h` | `<smac>` | Source MAC to use for injected frames (spoof the attacker's address). |
| `-g` | `<nb_packets>` | Ring buffer size (default 8). |
| `-F` | — | Pick the first matching packet (non-interactive). |
| `-e` | `<essid>` | Target SSID (fake auth / caffe-latte / etc). |
| `-o` | `<npackets>` | Fake-auth: packets per auth/assoc attempt (default 1, 0 = auto). |
| `-q` | `<seconds>` | Fake-auth: interval between keep-alive frames. |
| `-Q` | — | Fake-auth: send reassociation instead of full auth+assoc. |
| `-y` | `<prga>` | Fake-auth: keystream file for shared-key auth. |
| `-T` | `<n>` | Fake-auth: give up after n consecutive failures. |
| `-j` | — | ARP replay: inject FromDS packets. |
| `-k`/`-l` | `<IP>` | Fragmentation: destination / source IP to use in forged packet. |
| `-Z`, `--deauth-rc` | `<rc 0-255>` | Deauth reason code (default 7). |
| **Source options** | | |
| `-i` | `<iface>` | Capture packets from this interface (separate from the injecting one). |
| `-r` | `<file>` | Read candidate packets from a pcap file instead of live capture. |
| **Misc** | | |
| `-R` | — | Disable `/dev/rtc` usage. |
| `--ignore-negative-one` | — | Work around channel-detection issues on unpatched cfg80211 drivers. |
| `-H`, `--help` | — | Help screen. |

## Common usage examples
```
aireplay-ng -9 wlan1mon
```
Test injection capability and signal quality on the monitor interface.
```
aireplay-ng -0 5 -a AA:BB:CC:DD:EE:FF -c 11:22:33:44:55:66 wlan1mon
```
Send 5 deauth frames from the AP to one specific client (to force a handshake capture).
```
aireplay-ng -0 0 -a AA:BB:CC:DD:EE:FF wlan1mon
```
Continuous deauth of every client on an AP (`0` = infinite) — maximum disruption, use sparingly.
```
aireplay-ng -1 0 -e MyNetwork -a AA:BB:CC:DD:EE:FF wlan1mon
```
Fake-authenticate/associate to an open/WEP AP.
```
aireplay-ng -3 -b AA:BB:CC:DD:EE:FF -h 00:11:22:33:44:55 wlan1mon
```
ARP-request replay against a WEP AP to generate new IVs (requires prior fake-auth or legitimate association).

## Dangerous / disruptive flags
This entire tool is disruptive — every attack mode transmits 802.11 frames. Specifically flag for extra caution in an AI-exposed wrapper:
- `-0`/`--deauth` — directly kicks real clients off a real AP (denial of service); `count=0` is unlimited/continuous.
- `--deauth-rc`/`-Z` — tunes deauth behavior but doesn't reduce impact.
- `-1`/`--fakeauth`, `-6`/`--caffe-latte`, `-8`/`--migmode` — impersonate/attack a client or AP's auth state.
- `-3`/`--arpreplay`, `-7`/`--cfrag` — inject forged traffic that can affect target network/client behavior.
- `-h` (spoof source MAC) — can be combined with any attack to impersonate another device.
- `-x <nbpps>` — high injection rates can itself act as a flood/DoS against the channel.
- All modes require/assume monitor mode and a card capable of injection; should never be exposed without explicit, scoped target confirmation (BSSID/SSID) since they affect third-party devices.

## Output
- Prints live status to stdout: packets sent/received counts, ACK ratios, association/auth success or failure messages, and (for `-9`) a per-channel injection quality report.
- `-6`/`-5`/`-4` write a `replay_dec-<timestamp>.cap`/`-arp.cap` and/or an `.xor` PRGA file used later by `packetforge-ng`.
- `-2`/interactive and `-3` write a `replay_src-<timestamp>.cap` of the captured candidate packet and the replayed ARP capture.
- No structured machine-readable output; parsing should rely on matching known status strings (e.g. "Sending 64 directed DeAuth", "Got a deauth/disassoc packet", "Association successful").

## Notes for this device
- Requires a monitor-mode interface capable of packet injection — on the Mark VII, `wlan1mon`/`wlan3mon` after `airmon-ng start` (or the Pineapple's native monitor-mode setup); verify the underlying chipset/driver on this device actually supports injection, since not all onboard radios do equally well.
- Device ships aircrack-ng 1.6; flags above reflect that version's man page.
- Given BusyBox/OpenWrt constraints, background/long-running continuous deauth (`-0 0`) should be wrapped with a hard timeout in the MCP layer, since it will run indefinitely otherwise and continuously disrupts the target network.
- Because this tool's entire purpose is to affect other devices, the MCP wrapper should treat every invocation as requiring explicit scope (target BSSID/client) and should log start/stop and duration.

## Sources
- https://manpages.ubuntu.com/manpages/focal/man8/aireplay-ng.8.html
- https://dyn.manpages.debian.org/trixie/aircrack-ng/aireplay-ng.8.en.html
- https://man.archlinux.org/man/aireplay-ng.8.en
