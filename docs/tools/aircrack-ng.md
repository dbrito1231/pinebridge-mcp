# aircrack-ng

## Purpose
aircrack-ng is the key-recovery engine of the aircrack-ng suite. It takes a packet capture (containing WEP IVs or a WPA/WPA2 4-way handshake) and attempts to recover the encryption key: statistical/KoreK/PTW attacks for WEP, and dictionary or airolib-ng-database attacks for WPA/WPA2-PSK. It is run offline against capture files produced by `airodump-ng`; it does not itself transmit anything over the air.

## Synopsis
```
aircrack-ng [options] <input file(s)>
```
Input files can be `.cap`/`.pcap`, `.ivs`, or `.hccapx` (Hashcat) files; multiple files may be given to combine capture data.

## Key options
| Flag | Argument | Description |
|---|---|---|
| `-a` | `<1\|wep \| 2\|wpa>` | Force attack mode: WEP or WPA/WPA2-PSK. |
| `-e` | `<essid>` | Select target network by ESSID (required for WPA if SSID is cloaked). |
| `-b`, `--bssid` | `<bssid>` | Select target network by AP MAC address. |
| `-p` | `<nbcpu>` | Number of CPUs to use (SMP builds). Default: all available. |
| `-q` | — | Quiet/suppress status output. |
| `-C`, `--combine` | `<macs>` | Merge several AP BSSIDs (comma-separated) into one virtual AP. |
| `-l` | `<file>` | Write the recovered key to a file (overwrites). |
| **WEP** | | |
| `-c` | — | Restrict search to alphanumeric characters. |
| `-t` | — | Restrict search to binary-coded decimal characters. |
| `-h` | — | Search numeric key space used by Fritz!BOX. |
| `-d`, `--debug` | `<mask>` | Known key mask, e.g. `A1:XX:CF`. |
| `-m` | `<maddr>` | Keep only IVs from frames matching this MAC; `FF:FF:FF:FF:FF:FF` uses all. |
| `-n` | `<nbits>` | Key length: 64/128/152/256/512 bits. Default 128. |
| `-i` | `<index>` | Keep only IVs with this key index (1-4). |
| `-f` | `<fudge>` | Brute-force level/workfactor. Default 2; higher = slower, more thorough. |
| `-k` | `<korek>` | Disable one of the 17 KoreK attacks (1-17). |
| `-x`,`-x0`/`-x1`/`-x2` | — | Disable / enable 1 / enable 2 last-keybyte brute-force. |
| `-X` | — | Disable brute-force multithreading (SMP). |
| `-y` | — | Experimental single brute-force attack for >1M IVs when standard attacks fail. |
| `-z` | — | Use PTW attack (default). `-K` uses legacy KoreK attacks instead. |
| `-P`,`--ptw-debug` | `<num>` | PTW debug mode (1=disable Klein, 2=PTW). |
| `-D`,`--wep-decloak` | — | WEP decloak mode. |
| `-M` | `<num>` | Maximum number of IVs to use. |
| **WEP/WPA dictionary** | | |
| `-w` | `<words>` | Wordlist path(s) (comma-separated), `-` for stdin, `h:` prefix for hex entries. |
| `-N`,`--new-session` | `<file>` | Start a resumable session (autosaved ~every 5 min). |
| `-R`,`--restore-session` | `<file>` | Resume a saved session (used alone). |
| **WPA-PSK** | | |
| `-E` | `<file>` | Write an Elcomsoft EWSA project file. |
| `-j` | `<file>` | Write a Hashcat HCCAPX file. |
| `-J` | `<file>` | Write a Hashcat HCCAP file. |
| `-S` | — | Run a WPA cracking speed test. |
| `-Z` | `<sec>` | Duration of speed test. |
| `-r` | `<database>` | Use an airolib-ng precomputed PMK database (mutually exclusive with `-w`). |
| **Misc** | | |
| `--simd=` | `<opt>` | Force SIMD backend: generic/sse2/avx/avx2/avx512/neon/asimd/altivec/power8. |
| `--simd-list` | — | List available SIMD options. |
| `-H`,`--help` | — | Help screen. |
| `-u`,`--cpu-detect` | — | Show CPU count / SIMD support. |

## Common usage examples
```
aircrack-ng capture-01.cap
```
Auto-detect attack type and crack using everything found in the capture.
```
aircrack-ng -w rockyou.txt -b AA:BB:CC:DD:EE:FF handshake.cap
```
Dictionary attack a specific BSSID's WPA/WPA2 handshake.
```
aircrack-ng -a 1 -b AA:BB:CC:DD:EE:FF -n 128 capture.ivs
```
Force WEP attack mode, 128-bit key, against a specific AP from an IVS file.
```
aircrack-ng -r pmk-db.db -e MyNetwork handshake.cap
```
Crack WPA using a precomputed airolib-ng PMK database.
```
aircrack-ng -j hcout -w - handshake.cap < wordlist.txt
```
Export a Hashcat HCCAPX file while piping a wordlist from stdin.

## Dangerous / disruptive flags
None. aircrack-ng is a purely offline, passive analysis tool — it reads capture files and writes key/output files; it never opens a wireless interface or transmits. Safe to expose broadly in an MCP wrapper; the risk is entirely in how the input capture was obtained (by `airodump-ng`/`aireplay-ng`).

## Output
- Prints live progress to the terminal (keys/sec, tested keys, current keybyte/vote table for WEP, progress bar for WPA dictionary attacks).
- On success, prints the recovered KEY FOUND! line with the key in hex and (for WEP) ASCII.
- Optional files: `-l` (plain text key), `-E` (EWSA project), `-j`/`-J` (Hashcat hccapx/hccap), `-N` (session file for `-R` resume).
- Exit output is unstructured text; for programmatic parsing, grep for `KEY FOUND!` and capture the following hex/ASCII key fields, or use `-j`/`-E` machine-readable exports.

## Notes for this device
- WiFi Pineapple Mark VII runs OpenWrt 21.02 on MIPS with BusyBox userland; aircrack-ng ships as part of the aircrack-ng suite (device version 1.6, matching the Ubuntu Focal / aircrack-ng 1.6-era man pages used for this doc).
- This tool does no I/O with the radios, so it works the same regardless of whether `wlan1mon`/`wlan3mon` or any other interface captured the data — only the input capture file matters.
- MIPS has no SIMD acceleration comparable to x86 AVX/NEON; expect WPA dictionary cracking to be CPU-slow. For heavy cracking, capture on the Pineapple and move the `.cap`/`.hccapx` file off-device to a faster host.
- BusyBox's limited shell/utilities do not affect aircrack-ng itself, which is a static Linux binary.

## Sources
- https://manpages.ubuntu.com/manpages/focal/man1/aircrack-ng.1.html
- https://man.archlinux.org/man/aircrack-ng.1.en
- https://manpages.debian.org/jessie/aircrack-ng/aircrack-ng.1.en.html
