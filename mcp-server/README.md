# mcpd -- WiFi Pineapple MCP server

A pure-Python-3.9-stdlib MCP (Model Context Protocol) server, built to run
unmodified on the Hak5 WiFi Pineapple Mark VII (OpenWrt 21.02.1, mipsel_24kc,
Python 3.9.7, no pip, no compiler). See `../wp-mcp-server-2026.md` for the
full design rationale (decisions D1-D5) and `../docs/tools/*.md` for the
per-tool references each wrapper is based on.

**Status:** Phase 2 (build) only. Nothing in this directory has been
deployed to the Pineapple. Deployment is Phase 3 (outlined below, not done).

## What it is

- One file, `mcpd.py`. Stdlib only: `argparse`, `hashlib`, `hmac`, `json`,
  `os`, `ssl`, `subprocess`, `sys`, `threading`, `time`, `uuid`,
  `http.server` (`BaseHTTPRequestHandler`, `ThreadingHTTPServer`).
- Transport: MCP **Streamable HTTP**. One endpoint, `POST /mcp`, JSON-RPC
  2.0. Methods: `initialize`, `notifications/initialized`, `tools/list`,
  `tools/call`. Responses are `application/json` only -- no SSE, no GET
  stream.
- A single static table (`TOOLS` in `mcpd.py`) is the one source of truth
  for both the `tools/list` JSON schema and the argv each tool builds --
  there is no hand-rolled per-tool request parsing.

## Config (env vars / flags)

| Env var | Flag | Default | Meaning |
|---|---|---|---|
| `MCPD_TOKEN_FILE` | `--token-file` | `/etc/mcpd/token` | Root-only (mode 600) file holding the bearer token. |
| `MCPD_CERT` | `--cert` | `/etc/mcpd/mcpd.crt` | TLS cert (ignored with `--no-tls`). |
| `MCPD_KEY` | `--key` | `/etc/mcpd/mcpd.key` | TLS key (ignored with `--no-tls`). |
| `MCPD_BIND` | `--bind` | `0.0.0.0` | Listen address. |
| `MCPD_PORT` | `--port` | `8443` | Listen port (D5). |
| `MCPD_JOB_DIR` | `--job-dir` | `/tmp/mcpd` | Background job output directory (created if missing). |
| -- | `--no-tls` | off | Plain HTTP instead of HTTPS. **Only** for local smoke testing -- the device always runs TLS (D2). |

## Running locally (dev PC)

```
echo supersecrettoken > token.txt
python3 mcpd.py --no-tls --bind 127.0.0.1 --port 8443 \
    --token-file token.txt --job-dir ./jobs
```

Then, e.g.:
```
curl -s http://127.0.0.1:8443/mcp -H "Authorization: Bearer supersecrettoken" \
     -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

## Self-test

```
python3 smoke_test.py
```

Starts the server as a subprocess (`--no-tls`, a temp token file, a temp
job dir) and checks: 401 with no/wrong token, a correct `initialize`,
`notifications/initialized` returning 202/no body, `tools/list` covering
every tool with a valid schema, an unknown-tool call failing cleanly, a
shell-metacharacter argument being rejected before any exec, a missing
required argument being rejected, a missing-binary tool call returning a
clean structured error (not a crash), and an info tool degrading gracefully
on a non-Linux host. See the build report for the latest run's output.

## Deploy outline (Phase 3 -- not done, listed here for context only)

1. `scp mcpd.py` to `/usr/bin/mcpd`, `mcpd.init` to `/etc/init.d/mcpd`;
   create `/etc/mcpd/token` (mode 600, random secret) and a self-signed
   TLS cert+key in `/etc/mcpd/` (mode 600) via the on-device `openssl-util`.
2. Start manually in the foreground once; confirm it binds `:8443`, serves
   TLS, and answers `initialize` with the token (`curl -k` from the device).
3. Confirm reachability on both the management SSID/br-lan and the uplink
   (adding the one minimal firewall rule for TCP 8443 on the uplink zone).
4. Only after both reachability tests pass: `/etc/init.d/mcpd enable` (D3).
   `mcpd.init` deliberately does **not** enable itself -- that is a manual,
   explicit step.

## MCP tool list

### Info tools (read-only, AC6)
| Tool | Params | Notes |
|---|---|---|
| `get_services` | none | `ps www`, `/etc/init.d` listing, `ubus call system board`. |
| `list_interfaces` | none | `ip addr show`, `iw dev`. |
| `list_radios` | none | `iw phy`, `iw list`. |
| `get_resources` | none | `/proc/stat`, `/proc/meminfo`, `df -h`, `uptime`. |

All four degrade gracefully (return a structured per-section error string)
if a command is missing on the build/host -- they never raise.

### Job management
| Tool | Params |
|---|---|
| `job_list` | none |
| `job_status` | `job_id` |
| `job_output` | `job_id`, `max_bytes` (default 64 KiB, capped at 10 MiB) |
| `job_stop` | `job_id` (SIGTERM, then SIGKILL after 5s) |

### Job-model pentest wrappers (background, `subprocess.Popen`, argv lists)
| Tool | Binary | Key typed params |
|---|---|---|
| `airodump_start` | airodump-ng | interface, write_prefix, channel, band, bssid, essid, output_format, beacons, wps, update_interval |
| `hcxdumptool_start` | hcxdumptool | interface, outfile, channels, stay_time, disable_deauthentication, disable_client_attacks, disable_ap_attacks, silent, filterlist_ap, filtermode, do_rcascan -- **DANGEROUS by default** (transmits/deauths unless disabled) |
| `aireplay_start` | aireplay-ng | interface, mode (deauth/fakeauth/.../test), count, bssid, client, essid, source_mac, deauth_reason_code, packets_per_sec -- **DANGEROUS**, every mode transmits |
| `mdk4_start` | mdk4 | interface, mode (b/a/p/d/m/e/s/w/f/x), target, channel, packets_per_sec -- **DANGEROUS**, essentially every mode disrupts |
| `airbase_start` | airbase-ng | bssid, channel, essid, hidden, respond_all_probes, wildcard_seconds, caffe_latte, cfrag, write_prefix, wpa_cipher, wpa2_cipher, interface -- **DANGEROUS** (rogue AP) |
| `tcpdump_start` | tcpdump | interface, write_file, snaplen, count, no_resolve, filter_expr -- passive |
| `horst_start` | horst | interface, channel, headless, output_file, bssid_filter -- passive |

### Synchronous wrappers (timeout-bounded)
| Tool | Binary | Key typed params |
|---|---|---|
| `aircrack_run` | aircrack-ng | mode (wep/wpa), essid, bssid, wordlist, key_length, input_files -- offline, not disruptive |
| `nmap_run` | nmap | scan_type, ports, top_ports, timing, os_detection, service_detection, aggressive, no_dns, host_timeout, min_rate, max_rate, script, targets |
| `arp_scan_run` | arp-scan | interface, localnet, plain, retry, timeout_ms, bandwidth, targets |
| `reaver_run` | reaver | interface, bssid, essid, channel, pin, max_attempts, delay, lock_delay, fail_wait, pixie_dust, ignore_locks, eap_terminate -- **DANGEROUS/noisy** |
| `wash_scan` | wash | interface, input_file, scan, channel, use_json |
| `pixiewps_run` | pixiewps | pke, pkr, e_hash1, e_hash2, authkey, e_nonce (required), r_nonce, e_bssid, force -- offline, not disruptive |
| `hcx_convert` | hcxpcapngtool | output_22000, essid_wordlist, csv, convert_all, input_files -- offline file processing |
| `macchanger_run` | macchanger | device, action (show/ending/another/any/random/bia/permanent/mac), mac |
| `iw_run` | iw | args (full token list after `iw`, e.g. `["dev","wlan1mon","scan"]`) |
| `scapy_run` | python3 | script_path (runs a provided script file, never arbitrary stdin), script_args -- **danger depends on script contents** |

All sync tools also accept an optional `timeout_sec` (capped at 600s) and,
except `iw_run`/`scapy_run`/`pineap_run` (whose `args`/`command`+`args`/
`script_path` already are the escape hatch), an optional `extra_args` array
for anything not covered by the typed params. Every argument -- typed or in
`extra_args` -- is checked against a shell-metacharacter/NUL blocklist
(`; | & $ \` > < \n` and NUL) before the binary (itself checked against a
fixed allowlist derived from the tool table) is ever executed, and
`shell=True` is never used anywhere in this file.

### PineAP wrapper (reviewer addition, see "Deviations" below)
| Tool | Binary | Params |
|---|---|---|
| `pineap_run` | pineap | `command` (allowlisted PineAP 5.0 subcommand, from the on-device-verified `pineap help`), `args` (positional args for that subcommand) |

`command` is restricted to the verified PineAP 5.0 surface (`help`,
`version`, `get_status`, `karma`, `add_ssid`, `del_ssid`, `list_ssids`,
`list_probes`, `run_scan`, `deauth`, `broadcast_pool`, `beacon_responses`,
`capture_ssids`, `handshake_capture_start`/`stop`, `set_interface`,
`ap_channel`, filter/MAC management, etc. -- see `PINEAP_COMMANDS` in
`mcpd.py`). `deauth`, `karma`, `broadcast_pool`, `inject`, and
`handshake_capture_start` are called out as dangerous in the tool
description. There is no config-file argument on this build -- `pineap` is
invoked directly as `pineap <command> [args]`.

## Deviations from the plan / notes

- **`pineap_run` is a reviewer addition, not in the original Phase 2 tool
  list** in `wp-mcp-server-2026.md` -- it's added because PineAP is the
  Pineapple's own core recon/rogue-AP engine and AC3 asks for full control
  of installed tools. It's built the same way as every other wrapper
  (allowlisted binary, typed `command`, validated `args`), so it doesn't add
  any new category of risk.
- `aircrack_run`'s `-a` flag takes a `mode` choice of `wep`/`wpa` (mapped to
  the underlying `1`/`2`) rather than exposing the raw aircrack-ng flag
  value, for schema clarity.
- `mdk4_start`'s typed `target` parameter only covers the sub-flag for modes
  `a`/`d`/`m`/`e`/`x` (the ones with a single obvious target flag); the
  other modes' more varied sub-options (e.g. mode `b`'s SSID-list file, mode
  `p`'s wordlist) are reached via `extra_args` rather than being individually
  typed, to keep the table KISS. This matches the per-tool doc's own
  guidance to treat the installed binary's own `--help`/`--fullhelp` as
  authoritative for anything beyond the common options.
- `iw_run` exposes `iw`'s full subcommand grammar as a validated array of
  tokens (`args`) rather than enumerating every nl80211 subcommand as its
  own typed tool, since `iw`'s command tree is large and version-dependent
  (the `iw.md` doc itself says to confirm the exact subcommand set with
  `iw help` on-device).
- `reaver_run` is listed as synchronous per the plan, even though WPS
  brute-forcing can genuinely take hours; the server enforces a wall-clock
  subprocess timeout (default 180s, overridable via `timeout_sec` up to
  600s) rather than letting it run unbounded, and the `max_attempts`/
  `lock_delay`/`fail_wait` params let a caller bound it further at the tool
  level too.
- No feature outside the given AC1-AC6 / tool list was added: no web UI, no
  database, no SSE, no user accounts, no auto-enable-at-boot (`mcpd.init`
  does not call `enable`).

## Nothing was deployed

This build only wrote files under `mcp-server/` and ran `smoke_test.py`
locally on this PC. No SSH, no scp, no package installs, no network calls
to the Pineapple or anywhere else were made while producing this directory.
