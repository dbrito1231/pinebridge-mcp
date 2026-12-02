# 002 — Plan: MCP Server

- **Spec:** [`spec.md`](spec.md) · **Status:** Implemented & verified (2026-11-24)
- **Source:** [`../../mcp-server/`](../../mcp-server/) · **Design doc:** [`../../wp-mcp-server-2026.md`](../../wp-mcp-server-2026.md)

## Runtime decision (why pure stdlib)
The device has Python **3.9.7, no pip, no compiler**. The official MCP SDK needs
Python ≥3.10 plus compiled deps (pydantic-core/anyio) — not installable here, and
not available for MIPS. Python 3.10+ would require Entware (a new source + parallel
libc) or a firmware reflash, both barred by the Constitution. **Conclusion:** a
pure-standard-library server on 3.9.7 is both the only feasible and the simplest
option (KISS). Confirmed present: `http.server`, `socketserver`, `json`,
`threading`, `subprocess`, `ssl`, `hmac`, `hashlib`, `uuid`, `selectors`.

## Architecture
```
agent ──HTTPS──> POST /mcp (JSON-RPC 2.0)         [ThreadingHTTPServer + ssl]
                     │
            ┌────────┴─────────┐
            │ auth gate (D1)   │  bearer token, hmac.compare_digest, BEFORE body dispatch
            └────────┬─────────┘
                     │ initialize | tools/list | tools/call
            ┌────────┴──────────────────────────────┐
            │ TOOLS table  (single source of truth)  │ → schema (tools/list) AND argv build
            └───┬───────────────┬───────────────┬────┘
    info tools      sync wrappers       job wrappers → Job registry
  (ps/ip/iw/proc)  (timeout, argv)     (Popen, capped output file in /tmp)
```

### Transport (D2/D5)
MCP *Streamable HTTP*, JSON only: one endpoint `POST /mcp`, methods `initialize`,
`notifications/initialized`, `tools/list`, `tools/call`. No SSE, no GET stream.
TLS via `ssl.SSLContext` wrapping the listening socket; port 8443, bind `0.0.0.0`.

### Auth (D1) — AC-002.14..16/19
Bearer token read from `/etc/mcpd/token` (mode 600), compared with
`hmac.compare_digest`. Checked **before** reading the request body (so an
unauthenticated caller cannot make the server buffer an arbitrary body — important
on a swapless 148 MB device); body capped at 1 MiB. 401 + connection close on
reject.

### Tool model (D-"one table") — AC-002.7
A single static `TOOLS` list is the source of truth. Each entry yields both the
JSON-Schema in `tools/list` and the argv construction. Modes:
- **info** — read-only device state (handlers shell out, degrade gracefully).
- **jobmgmt** — `job_list/status/output/stop`.
- **job** — long-running: `subprocess.Popen` (argv list, never `shell=True`),
  output to a capped file under `/tmp/mcpd`; watched by a thread that terminates
  the process if output exceeds 10 MiB; max 8 concurrent jobs.
- **sync** — short tools: `subprocess.run` with a bounded timeout (≤600 s),
  returns stdout/stderr/returncode.
Each wrapper exposes typed params for its documented common options plus an
optional, still-validated `extra_args`. Grammars needing mode dispatch (aireplay,
mdk4, nmap, macchanger, iw, scapy, pineap) have a small custom `build()`.

### Safety (AC-002.17/18)
`ALLOWED_BINARIES` is derived from the `TOOLS` table at import; `resolve_binary`
rejects anything else. `assert_safe_str`/`check_all_strings` reject
`; | & $ \` > < \n \r` and NUL on every typed param, every `extra_args` element,
and the fully-rendered argv (defense in depth). `call_tool` never raises to the
transport — failures become `isError:true` text content.

### Tools exposed (26) — AC-002.7/8/9/10
- **Info (4):** `get_services`, `list_interfaces`, `list_radios`, `get_resources`.
- **Job-mgmt (4):** `job_list`, `job_status`, `job_output`, `job_stop`.
- **Long-running (7):** `airodump_start`, `hcxdumptool_start`, `aireplay_start`,
  `mdk4_start`, `airbase_start`, `tcpdump_start`, `horst_start`.
- **Sync (10):** `aircrack_run`, `nmap_run`, `arp_scan_run`, `reaver_run`,
  `wash_scan`, `pixiewps_run`, `hcx_convert`, `macchanger_run`, `iw_run`,
  `scapy_run`.
- **PineAP (1):** `pineap_run` — allow-listed subcommands from the on-device-
  verified PineAP 5.0 surface; dangerous subcommands (deauth/karma/broadcast_pool/
  inject/handshake_capture_start) labelled.

## Deployment (Phase 3) — AC-002.4/12/13/20
- Files: `mcpd.py` → `/usr/bin/mcpd` (755); `mcpd.init` → `/etc/init.d/mcpd` (procd,
  runs `/usr/bin/python3 /usr/bin/mcpd`, does **not** self-enable).
- Secrets: `/etc/mcpd/token` (random, 600); self-signed cert+key `/etc/mcpd/
  mcpd.{crt,key}` (600) via on-device `openssl`.
- Order: start manually → verify bind + TLS + token + 401 locally and on the
  management IP → check uplink reachability (add a minimal `uci` firewall rule for
  TCP 8443 on the `wan` zone **only if** blocked; it was already open, so none was
  added) → only then `/etc/init.d/mcpd enable` for boot.
- Stop-on-block: bind/auth/firewall/SSH/crash → stop & triage.

## Process (Constitution Art. IV)
Reviewer (lead session) designs & gates; Sonnet subagents do the work: 3 doc
researchers (Phase 1), 1 builder (Phase 2, local + smoke test), 1 deployer
(Phase 3). Reviewer independently verifies each gate.

## Deliverables
`mcp-server/mcpd.py`, `mcp-server/mcpd.init`, `mcp-server/README.md`,
`mcp-server/smoke_test.py`, `docs/tools/*.md` (20), and the device install.

## Risks & mitigations
| Risk | Mitigation |
|---|---|
| Remote root RCE surface on the uplink | TLS + bearer token on both nets; root-only secret/key files; argv-only, allow-listed, validated |
| Memory pressure (≈148 MB, no swap) | stdlib-only; capped jobs & output; pre-auth body cap |
| A wrapped tool transmits/deauths unexpectedly | dangerous flags documented (Phase 1) and surfaced in tool descriptions; transmit requires explicit params |
| Firmware update wipes `/overlay` | source kept in repo; redeploy is scripted |
| Python 3.9 edge cases | stdlib only; smoke-tested locally + on-device before go-live |
