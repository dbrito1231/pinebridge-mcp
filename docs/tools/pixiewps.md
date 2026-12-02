# pixiewps

## Purpose

`pixiewps` performs the offline "Pixie Dust" attack against WPS: given the cryptographic values exchanged during a WPS handshake (enrollee/registrar public keys, E-Hash1/E-Hash2, authentication key, nonces), it attempts to recover the WPS PIN by exploiting weak/predictable random-number generation in many AP WPS implementations. It does not transmit anything itself — it is a pure offline calculator that is normally fed data captured by `reaver` (via `-K`/`-Z`) or by manually capturing a WPS handshake. Device version: 1.4.2.

## Synopsis

```
pixiewps --pke <key> --pkr <key> --e-hash1 <value> --e-hash2 <value> --authkey <value> --e-nonce <value> [options]
```

## Key options

### Required arguments

| Flag | Argument | Description |
|---|---|---|
| `-e`, `--pke` | key | Enrollee public key |
| `-r`, `--pkr` | key | Registrar public key |
| `-s`, `--e-hash1` | value | Enrollee hash 1 |
| `-z`, `--e-hash2` | value | Enrollee hash 2 |
| `-a`, `--authkey` | value | Authentication session key |
| `-n`, `--e-nonce` | value | Enrollee nonce |

### Optional arguments

| Flag | Argument | Description |
|---|---|---|
| `-m`, `--r-nonce` | value | Registrar nonce |
| `-b`, `--e-bssid` | value | Enrollee (AP) BSSID |
| `-v`, `--verbosity` | 1-3 | Verbosity level; 1 is quietest (default 3) |
| `-o`, `--output` | file | Write output to a file instead of/as well as stdout |
| `-j`, `--jobs` | n | Number of parallel threads (default: auto) |
| `-h` | — | Show usage |
| `--help` | — | Verbose help with more usage examples |
| `-V`, `--version` | — | Show version |
| `--mode` | N[,...N] | Comma-separated attack-mode selection (default: auto; tries all known modes) |
| `--start` | [mm/]yyyy | Starting date for mode 3 (default: +1 day from now) |
| `--end` | [mm/]yyyy | Ending date for mode 3 (default: -1 day, i.e. backward from now) |
| `-f`, `--force` | — | Brute-force the full date range in mode 3 (slower, more exhaustive) |

### Mode-3-only miscellaneous arguments

| Flag | Description |
|---|---|
| `-7`, `--m7-enc` | Recover encrypted settings from the M7 message |
| `-5`, `--m5-enc` | Recover the secret nonce from the M5 message |

### Deprecated / avoid

| Flag | Description |
|---|---|
| `-S`, `--dh-small` | Marked deprecated by upstream; the project says it should never be used |

## Common usage examples

```
pixiewps --pke <PKE> --pkr <PKR> --e-hash1 <E-Hash1> --e-hash2 <E-Hash2> --authkey <AuthKey> --e-nonce <E-Nonce>
```
Standard invocation with the six required values captured from a WPS M1-M3 exchange (e.g. by `reaver -K` or hand-captured).

```
pixiewps -e <PKE> -r <PKR> -s <E-Hash1> -z <E-Hash2> -a <AuthKey> -n <E-Nonce>
```
Same as above using the short-flag form.

```
reaver -i wlan1mon -b <BSSID> -K
```
Not pixiewps itself, but the usual trigger: reaver captures the handshake and auto-invokes pixiewps with the values above.

```
pixiewps --pke ... --pkr ... --e-hash1 ... --e-hash2 ... --authkey ... --e-nonce ... --mode 3 --force
```
Force the slower, more exhaustive mode-3 (date/time-seed-based) search across the entire default date range.

```
pixiewps -o result.txt --pke ... --pkr ... --e-hash1 ... --e-hash2 ... --authkey ... --e-nonce ...
```
Write the recovered WPS PIN / PSK (if found) to a file in addition to stdout.

## Dangerous / disruptive flags

None. `pixiewps` is purely a local, offline computation tool — it opens no network interface, transmits no frames, and makes no connections. All "danger" in the Pixie-Dust workflow comes from the capture step (`reaver`, `hcxdumptool`, or manual WPS exchange initiation against the live AP), not from pixiewps itself.

## Output

- Prints progress and results to stdout (or to the file given by `-o`/`--output`).
- On success, prints the recovered **WPS PIN** (and, depending on mode, the derived PSK) along with timing/mode information.
- On failure, reports that no PIN could be found with the given inputs/modes.
- `--jobs` output does not change the format, only parallelism/speed.
- Verbosity (`-v 1..3`) controls how much intermediate diagnostic text (seeds tried, mode progress) is printed; level 3 (default) is the most verbose.

## Notes for this device

- Device version: pixiewps **1.4.2**. This matches reaver-wps-fork-t6x 1.6.6's expected companion version on most OpenWrt/opkg builds.
- pixiewps itself does not use a wireless interface, so monitor-mode interface naming (`wlan1mon`/`wlan3mon`) is irrelevant to it directly — it only matters for the upstream capture tool (`reaver` or `hcxdumptool`) that supplies its input values.
- On MIPS/BusyBox, ensure the binary is built/installed for the correct architecture; pixiewps has minimal dependencies (no libpcap needed) so it's a lightweight opkg add compared to reaver.
- Building with `make OPENSSL=1` links against OpenSSL for a faster SHA-256 implementation if available on the device; otherwise it falls back to its bundled implementation.

## Sources

- https://github.com/wiire-a/pixiewps
- https://raw.githubusercontent.com/wiire-a/pixiewps/master/README.md
- https://man.archlinux.org/man/pixiewps.1.en
- https://www.kali.org/tools/pixiewps
- https://manpages.ubuntu.com/manpages/focal/man1/pixiewps.1.html
