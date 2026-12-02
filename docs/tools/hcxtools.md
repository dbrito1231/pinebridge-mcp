# hcxtools (hcxpcapngtool, hcxhashtool, hcxpsktool)

> Device package version: hcxtools **6.1.6**. These three tools are the post-processing pipeline for captures made with `hcxdumptool` (see `hcxdumptool.md`): convert raw capture → filter/manage hashes → generate weak-password candidates. None of them touch a wireless interface or transmit anything; all operate on files.

## Purpose

`hcxtools` is a conversion/analysis suite that turns raw 802.11 captures (containing PMKID and/or 4-way-handshake EAPOL frames) into formats hashcat and John the Ripper can crack, and helps manage/filter the resulting hash collections:

- **hcxpcapngtool** — converts `.pcapng`/`.pcap`/`.cap` capture files (optionally gzip-compressed) into hash formats, primarily hashcat mode 22000 (WPA-PBKDF2-PMKID+EAPOL), plus EAP-MD5, EAP-LEAP/MSCHAPv2, TACACS+, wordlists, GPS tracks, and CSV AP info.
- **hcxhashtool** — filters, groups, and inspects an existing `.22000`/hash file (by ESSID, MAC/OUI, vendor, authorization status, etc.) and can test candidate PSKs/PMKs against it.
- **hcxpsktool** — generates lists of weak/default PSK candidates (vendor-specific default-password patterns) for use as a hashcat/John wordlist, based on ESSID/MAC or an existing hash file.

Typical pipeline: `hcxdumptool` → `hcxpcapngtool` → `hcxhashtool` (optionally + `hcxpsktool`) → `hashcat` / `john`.

## Synopsis

```
hcxpcapngtool <options> input.pcapng
hcxpcapngtool <options> *.pcapng
hcxhashtool <options>
hcxpsktool <options>
```

## Key options

### hcxpcapngtool

| Flag | Argument | Description |
|---|---|---|
| `-o` | file | Output WPA-PBKDF2-PMKID+EAPOL hash file (hashcat mode 22000) — the recommended, modern output format |
| `-E` | file | Output wordlist of ESSIDs seen (autohex-encoded for non-ASCII), from any frame carrying an ESSID |
| `-R` | file | Output wordlist of ESSIDs seen only in PROBEREQUEST frames (autohex-encoded) |
| `-I` | file | Output unsorted identity list (wordlist candidate) |
| `-U` | file | Output unsorted username list (wordlist candidate) |
| `-h` | — | Show help |
| `-v` | — | Show version |
| `--all` | — | Convert all possible hashes, not just the best one per target (more hashes, more overhead; needs `hashcat --nonce-error-corrections >= 8`; filter the excess with hcxhashtool) |
| `--eapoltimeout` | ms | EAPOL timeout (default per build) |
| `--nonce-error-corrections` | digit | Nonce error correction level; values > 0 can produce uncrackable hashes if misused |
| `--ignore-ie` | — | Ignore CIPHER/AKM info elements — converts everything regardless, can produce uncrackable hashes |
| `--max-essids` | digit | Maximum distinct ESSIDs allowed per target; extras beyond the ranking are disregarded |
| `--eapmd5` | file | Output EAP-MD5 CHALLENGE (hashcat mode 4800) |
| `--eapmd5-john` | file | Output EAP-MD5 CHALLENGE (John `chap` format) |
| `--eapleap` | file | Output EAP-LEAP/MSCHAPv2 CHALLENGE (hashcat mode 5500, John `netntlm`) |
| `--tacacs-plus` | file | Output TACACS+ (hashcat mode 16100, John `tacacs-plus`) |
| `--nmea` | file | Output GPS track in NMEA 0183 format (`$GPGGA`/`$GPRMC`/`$GPWPL`); convert to GPX with GPSBabel |
| `--csv` | file | Output AP information as tab-delimited CSV: `YYYY-MM-DD HH:MM:SS MAC_AP ESSID ENC_TYPE CIPHER AKM COUNTRY_INFO CHANNEL RSSI` |
| `--log` | file | Output a log file |
| `--raw-out` | file | Output frames as HEX ASCII, format `TIMESTAMP*LINKTYPE*FRAME*CHECKSUM` |
| `--raw-in` | file | Input frames as HEX ASCII (same format) |
| `--pmkid` | file | Output deprecated PMKID file (`*`-delimited) |
| `--hccapx` | file | Output deprecated hccapx v4 file |
| `--hccap` | file | Output deprecated/ancient hccap file |
| `--john` | file | Output deprecated PMKID/EAPOL John format (`wpapsk-opencl`/`wpapsk-pmk-opencl`) |
| `--prefix` | file | Convert to all list types at once using this prefix, overriding single `-o`/`-E`/`-I`/`-U`/`--eapmd5`/etc. with auto-named `.22000`/`.essid`/`.identity`/`.username`/`.4800`/`.5500`/`.16100`/`.nmea` files |
| `--help` | — | Extended help |
| `--version` | — | Show version |

### hcxhashtool

| Flag | Argument | Description |
|---|---|---|
| `-i` | file | Input PMKID/EAPOL hash file |
| `-o` | file | Output (filtered) PMKID/EAPOL hash file |
| `-E` | file | Output ESSID list (autohex enabled) |
| `-d` | — | Download `http://standards-oui.ieee.org/oui.txt` to `~/.hcxtools/oui.txt` (needs internet access) |
| `-h` | — | Show help |
| `-v` | — | Show version |
| `--essid-group` | — | Convert to ESSID groups in the working directory (new hash formats only) |
| `--oui-group` | — | Convert to OUI groups in the working directory (new hash formats only) |
| `--mac-group-ap` | — | Group by AP MAC in the working directory (new hash formats only) |
| `--mac-group-client` | — | Group by client MAC in the working directory (new hash formats only) |
| `--type` | digit (bitmask) | Filter by hash type: 1=PMKID, 2=EAPOL (default 3 = both) |
| `--hcx-min` | digit | Disregard hashes occurring less than N times per ESSID |
| `--hcx-max` | digit | Disregard hashes occurring more than N times per ESSID |
| `--essid-len` | — | Filter by default ESSID length range |
| `--essid-min` | digit | Filter by minimum ESSID length |
| `--essid-max` | digit | Filter by maximum ESSID length |
| `--essid` | ESSID | Filter by exact ESSID |
| `--essid-part` | string | Filter by substring of ESSID |
| `--essid-list` | file | Filter by a file of ESSIDs |
| `--mac-ap` | MAC | Filter by AP MAC (`001122334455`, `00:11:22:33:44:55`, or `00-11-22-33-44-55`) |
| `--mac-client` | MAC | Filter by client MAC (same formats) |
| `--mac-list` | file | Filter by a file of MACs |
| `--oui-ap` | OUI | Filter AP by OUI (`001122`/`00:11:22`/`00-11-22`) |
| `--oui-client` | OUI | Filter client by OUI (same formats) |
| `--vendor` | string | Filter by (part of) vendor name |
| `--authorized` | — | Filter EAPOL pairs by "authorized" status |
| `--notauthorized` | — | Filter EAPOL pairs by "CHALLENGE / not authorized" status |
| `--rc` | — | Filter EAPOL pairs where replay-counter status was checked |
| `--apless` | — | Filter EAPOL pairs captured via the AP-less (M1M2ROGUE) attack |
| `--info` | file \| stdout | Output detailed info about the hash file's contents, to file or stdout |
| `--vendorlist` | — | Print a vendor list sorted by OUI to stdout |
| `--psk` | PSK | Test a specific pre-shared key against the loaded hashes (slow — full PBKDF2 calculation per test; no nonce-error correction applied) |
| `--pmk` | PMK | Test a specific plain master key against the loaded hashes (no nonce-error correction) |
| `--hccapx` | file | Output to deprecated hccapx file |
| `--hccap` | file | Output to ancient hccap file |
| `--hccap-single` | — | Output ancient hccap as per-MAC single files |
| `--john` | file | Output to deprecated John file |
| `--help` | — | Extended help |
| `--version` | — | Show version |

### hcxpsktool

| Flag | Argument | Description |
|---|---|---|
| `-c` | file | Input PMKID/EAPOL hash file (hashcat mode 22000) |
| `-i` | file | Input EAPOL hash file (hashcat legacy format) |
| `-j` | file | Input EAPOL hash file (John format) |
| `-z` | file | Input PMKID hash file (hashcat and John) |
| `-e` | string | Input ESSID directly (no hash file) |
| `-b` | MAC | Input AP MAC directly, format `112233445566` |
| `-o` | file | Output PSK candidate file (default: stdout; output must be sorted/unique before feeding a cracker) |
| `-h` | — | Show help |
| `-v` | — | Show version |
| `--netgear` | — | Include weak NETGEAR/ORBI/NTGR_VMB default-PSK candidates |
| `--askeyarris` | — | Include weak MySpectrumWiFi/SpectrumSetup/MyCharterWiFi candidates (list can exceed 3 GB) |
| `--digit10` | — | Include weak 10-digit candidates (INFINITUM, ALHN, INEA, VodafoneNet, VIVACOM; list can exceed 1 GB) |
| `--phome` | — | Include weak PEGATRON HOME candidates |
| `--tenda` | — | Include weak TENDA candidates |
| `--ee` | — | Include weak EE BrightBox candidates (list can exceed 3 GB) |
| `--weakpass` | — | Include generic weak-password candidates |
| `--eudate` | — | Include complete European-format dates as candidates |
| `--usdate` | — | Include complete US-format dates as candidates |
| `--wpskeys` | — | Include complete WPS-key-derived candidates |
| `--egn` | — | Include Bulgarian EGN-derived candidates |
| `--help` | — | Extended help |
| `--version` | — | Show version |

## Common usage examples

```
hcxpcapngtool -o output.22000 -E essids.txt capture.pcapng
```
Convert a capture into the modern hashcat mode-22000 hash file plus an ESSID wordlist.

```
hcxpcapngtool --all -o output.22000 *.pcapng
```
Convert every pcapng in the directory, keeping all possible hashes per target (not just the best one) for maximum crackability at the cost of more entries.

```
hcxhashtool -i output.22000 -o filtered.22000 --essid-part=Linksys
```
Keep only hashes whose ESSID contains "Linksys".

```
hcxhashtool -i output.22000 --info=stdout
```
Print a human-readable summary of everything contained in a hash file (useful before deciding how to filter/crack it).

```
hcxpsktool -z output.22000 --netgear --wpskeys | sort -u > candidates.txt
hashcat -m 22000 output.22000 candidates.txt
```
Generate vendor-default/WPS-derived PSK candidates for the targets in the hash file, then feed them to hashcat.

```
hcxhashtool -i output.22000 --psk="SomeGuess123"
```
Directly test one candidate PSK against every loaded hash (slow, PBKDF2-based — fine for a handful of guesses, not for wordlists).

## Dangerous / disruptive flags

None of these three tools touch a network interface or transmit traffic — they are offline file-processing utilities. The only notably impactful option is `hcxhashtool -d`, which makes an **outbound internet connection** to download `standards-oui.ieee.org/oui.txt` into `~/.hcxtools/oui.txt` — relevant on an air-gapped or covert deployment where any outbound traffic is undesirable, but not "dangerous" to a target in the same sense as the capture tools.

## Output

- **hcxpcapngtool `-o` / hashcat mode 22000:** text file with one hash per line in the `WPA*02*...` format (`WPA*TYPE*PMKID/MIC*MACAP*MACCLIENT*ESSID*ANONCE*EAPOL*MESSAGEPAIR` fields, `*`-delimited, hex-encoded). This is the primary interchange format with hashcat (`-m 22000`) and is what `hcxhashtool`/`hcxpsktool` expect as input (`-i`/`-c`/`-z`).
- **Message-pair byte** (last field of each 22000 line) encodes which handshake messages were used and quality flags:
  - bits 0-2: `000`=M1+M2 (challenge), `001`=M1+M4, `010`=M2+M3, `011`=M2+M3(alt), `100`=M3+M4, `101`=M3+M4(alt)
  - bit 3: reserved
  - bit 4: AP-less attack (no nonce-error-correction needed)
  - bit 5: little-endian router detected
  - bit 6: big-endian router detected
  - bit 7: replay counter not checked (nonce-error-correction likely needed)
- **`-E`/`-R`/`-I`/`-U`:** plain-text wordlists, one entry per line, non-ASCII auto-hex-encoded (`$HEX[...]`-style) for direct use as hashcat/John wordlists.
- **`--csv`:** tab-delimited AP info, one row per AP: timestamp, AP MAC, ESSID, encryption type, cipher, AKM, country info, channel, RSSI.
- **`--nmea`:** standard NMEA 0183 GPS track lines.
- **hcxhashtool `--info`:** free-text summary (counts by type, ESSID, vendor, etc.) to stdout or file — not machine-structured, parse with care.
- **hcxhashtool `--vendorlist`:** OUI → vendor name table to stdout.
- **hcxpsktool output:** plain-text password candidate list, one per line, written to stdout by default (must be piped through `sort -u` before use, per the tool's own guidance) or to `-o file`.
- **Output files are generally appended to**, not overwritten, across repeated runs — the exceptions are pcapng/pcap/cap files. Gzip-compressed single-file input (`.gz`) is accepted directly by hcxpcapngtool.

## Notes for this device

- Device package version: hcxtools **6.1.6**. The CLI flags documented above were confirmed directly against the 6.1.6 tagged source for `hcxhashtool` and `hcxpsktool`, and against the closely-matching option set in `hcxpcapngtool.c`.
- These tools are pure file processors — they have no interface argument at all, so monitor-mode interface naming (`wlan1mon`/`wlan3mon`) is not applicable here; that only matters upstream, for `hcxdumptool`.
- On MIPS/BusyBox/OpenWrt 21.02, large candidate lists from `hcxpsktool` (e.g. `--askeyarris`, `--ee`, multi-GB) are almost certainly impractical to generate or store on the Pineapple's limited flash/RAM — prefer running `hcxpsktool`/heavy `hashcat` cracking on a more capable host and only doing capture + conversion (`hcxdumptool` + `hcxpcapngtool`) on the device itself.
- Keep `hcxdumptool` and `hcxtools` versions aligned where possible; this device pairs hcxdumptool 6.0.1 with hcxtools 6.1.6 — both are within the 6.x line, so `.pcapng` output should convert cleanly, but if `hcxpcapngtool` reports parsing anomalies on a capture, check for a version mismatch first.

## Sources

- https://github.com/ZerBea/hcxtools
- https://raw.githubusercontent.com/ZerBea/hcxtools/6.1.6/hcxhashtool.c (usage() source)
- https://raw.githubusercontent.com/ZerBea/hcxtools/6.1.6/hcxpsktool.c (usage() source)
- https://raw.githubusercontent.com/ZerBea/hcxtools/6.1.6/hcxpcapngtool.c (usage() source)
- https://raw.githubusercontent.com/ZerBea/hcxtools/master/man/hcxtools.1
