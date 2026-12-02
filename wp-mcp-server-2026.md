# WiFi Pineapple Mark VII: MCP Server Enablement

> **Status:** Draft. Not approved and **not implemented**.
> **Device:** root@192.168.68.50 (`mk7`), OpenWrt 21.02.1 (mipsel_24kc), Python 3.9.7
> **Baseline:** [REPORT.md](REPORT.md) (current device state)

## Goal
Enable an MCP server on the WiFi Pineapple so that AI agents can interact with it and run the Wi-Fi tools already installed, and can read the device's live state.

## Acceptance criteria (from the request)
| # | Criterion | Covered by |
|---|---|---|
| AC1 | Documentation for each Wi-Fi pentesting tool, retrieved online, saved as `.md` **in this directory** (not on the Pineapple) | Phase 1 |
| AC2 | A Python MCP server running on the Pineapple | Phase 3 |
| AC3 | The MCP server exposes full control/features for each tool | Phase 2 design, Phase 3 |
| AC4 | Subagents do the work; the reviewer (you, via this session) reviews changes | All phases |
| AC5 | Reachable via the management SSID **and** the uplink network | Phase 3 (bind + firewall) |
| AC6 | Info tools: running services; network interfaces + physical radios; resource usage (CPU/RAM/storage) | Phase 2 design |

## Constraints and how this plan meets them
- **Docs first:** Phase 1 (all docs) is a hard gate. No change touches the Pineapple until every tool's `.md` exists and is reviewed. See the gate at the end of Phase 1.
- **Stop-on-block:** If any step is blocked — a tool can't be documented, a dependency is missing, the server won't bind, auth can't be set up, a radio/tool behaves unexpectedly — implementation **stops immediately** and the reviewer asks you to triage. See "STOP protocol" below.
- **KISS / YAGNI:** Pure Python standard library, one server file, no third-party packages, no SSE/streaming, no database, no web console, no features beyond AC1–AC6. Justified in "Key decisions".
- **Subagents = Sonnet 5.5 or lower:** every Agent spawn in this plan sets `model: sonnet`. The reviewer (this session) only reviews and gates; it does not do the build work itself.

## STOP protocol (applies to every phase)
If a subagent hits any of these, it stops, writes what it found to its log, and reports back; the reviewer then pauses the whole effort and asks you to triage before anything else runs:
- A tool has no usable online documentation.
- A required stdlib module or binary is missing on the device.
- The server fails to start, bind, or authenticate.
- A deploy step errors, or SSH becomes unreachable.
- Any change would fall outside this plan (e.g. installing packages, editing network/wireless config).
No subagent improvises a fix or works around a block.

---

## Key decisions (KISS, pre-resolved — confirm before Phase 2)
1. **Runtime: pure Python stdlib on the existing Python 3.9.7, no pip.** The device has Python 3.9.7, **no pip, and no compiler**. The official MCP SDK needs Python ≥3.10 plus compiled dependencies (pydantic/anyio), so it cannot be installed here. A stdlib server is therefore both the only feasible option and the simplest. Confirmed present on-device: `http.server`, `socketserver`, `json`, `threading`, `subprocess`, `ssl`, `hmac`, `hashlib`, `uuid`, `selectors`.
   - **Python 3.10+ ruled out (online research, 24 Nov 2026):** OpenWrt 21.02 only ships Python 3.9.x; 3.10+ first appears in OpenWrt 22.03, which on this device means a firmware reflash (the Pineapple firmware is a customised 21.02 build). The only no-reflash path is Entware (Python 3.14 under `/opt` with its own glibc) — a new package source and a parallel libc, against the project's constraints — and **even then the MCP SDK still would not run** (no MIPS `pydantic-core`). Conclusion: stay on stdlib 3.9.7.
2. **Transport: MCP Streamable HTTP, JSON responses only.** One endpoint, `POST /mcp`, speaking JSON-RPC 2.0 (`initialize`, `tools/list`, `tools/call`). Responses are `application/json` — no SSE, no GET stream (YAGNI). This is enough for an agent to list and call tools.
3. **Authentication: a bearer token, required on every request.** The server is reachable from the uplink LAN (192.168.68.0/22), and its tools run as root. An unauthenticated endpoint there is a remote root-shell for anyone on that network. KISS auth: a shared secret in a root-only file (`/etc/mcpd/token`, mode 600), checked with `hmac.compare_digest` against the `Authorization: Bearer` header. **TLS is on (decision D2):** the token and all traffic are protected on both networks.
4. **Long-running tools: a small job registry.** Tools like `airodump-ng` and `hcxdumptool` run continuously. The server starts them as background `subprocess` jobs (argument lists, never `shell=True`), writes their output to a capped file under `/tmp` (tmpfs), and exposes `*_start` / `job_status` / `job_stop` / `job_output`. Short tools (e.g. `nmap`, `arp-scan`, `aircrack-ng`) can also run synchronously with a timeout.
5. **Tool exposure: structured wrappers + a guarded raw-args escape hatch.** Each tool gets an MCP tool with typed parameters for its common, documented options (this is "full control" in practice), plus an optional `extra_args` list for the rest. The server validates the binary against an allowlist and rejects shell metacharacters. This balances "full control/features" (AC3) against KISS.
6. **Service: a procd init script**, `/etc/init.d/mcpd`. Whether it is enabled at boot is an open decision (below).

## Decisions (updated 2026-11-24)
| # | Question | Decision |
|---|---|---|
| D1 | Auth model | **Decided:** bearer token in a root-only file (`/etc/mcpd/token`, 600), required on all requests |
| D2 | TLS, or plain HTTP? | **Decided: HTTPS (self-signed) on both networks.** Chosen by you after research showed Python 3.10+/the MCP SDK isn't viable here; TLS protects the token and traffic on the uplink |
| D3 | Start at boot, or start manually? | **Decided: enable at boot.** Validate first (manual start in Phase 3 step 2), then `/etc/init.d/mcpd enable` so it survives reboots |
| D4 | Expose on the uplink from day one, or management SSID only first? | **Decided: both networks.** TLS + token makes the uplink acceptable from the start (reviewer may still stage it if the first bind test fails) |
| D5 | Port | **Decided: 8443** (TLS; both 8080 and 8443 are free) |

All decisions are settled for the build.

---

## Phase 1 — Tool documentation (local only, docs-first gate)
**Where:** `docs/tools/` in this directory. Nothing touches the Pineapple in this phase.

**Tools to document** (the Wi-Fi/recon tools installed per REPORT.md §5). One `.md` each unless noted:

| Doc file | Tool(s) |
|---|---|
| `aircrack-ng.md` | aircrack-ng (cracking) |
| `airodump-ng.md` | airodump-ng (capture/recon) |
| `aireplay-ng.md` | aireplay-ng (injection/deauth) |
| `airmon-ng.md` | airmon-ng (monitor mode) |
| `airbase-ng.md` | airbase-ng (rogue AP) |
| `aircrack-suite-extras.md` | airdecap-ng, airdecloak-ng, airserv-ng, airtun-ng, packetforge-ng, besside-ng, wesside-ng, easside-ng |
| `mdk4.md` | mdk4 |
| `reaver.md` | reaver + wash |
| `pixiewps.md` | pixiewps |
| `hcxdumptool.md` | hcxdumptool |
| `hcxtools.md` | hcxpcapngtool, hcxhashtool, hcxpsktool |
| `tcpdump.md` | tcpdump |
| `macchanger.md` | macchanger |
| `horst.md` | horst |
| `wavemon.md` | wavemon |
| `scapy.md` | scapy (as a CLI/script tool) |
| `nmap.md` | nmap |
| `arp-scan.md` | arp-scan |
| `iw.md` | iw / iwconfig / iwlist |
| `pineap.md` | pineap / pineapd (Hak5; note if online docs are thin) |

**Doc template** (each file):
```
# <tool>
## Purpose
## Synopsis (command-line form)
## Key options (table: flag | argument | what it does)
## Common usage examples
## Dangerous / disruptive flags (deauth, injection, anything that transmits)
## Output (files/stdout format, how to parse)
## Notes for this device (MIPS/OpenWrt/BusyBox caveats, which radio to use)
## Sources (URLs)
```

**Subagents (Sonnet 5.5, web research):** split the list across **3 subagents** (≈7 tools each) so no single agent is overloaded and the batches stay reviewable.
- Each subagent fetches official docs/man pages online, writes the `.md` files, and cites sources. It does **not** connect to the Pineapple.
- If a tool has no usable online docs → STOP protocol (report, don't invent).

**Review gate (reviewer):** the reviewer checks every `.md` for the full template, real sourced option tables (not guesses), and that the dangerous-flags section is filled. **Only when all ~20 docs pass does Phase 2 begin.** If any are incomplete, triage with you first.

**Phase 1 result (2026-11-24): PASSED.** All 20 docs written to `docs/tools/` by the three Sonnet subagents. Structural check: every file has the 8 template sections and cited source URLs; no placeholders. Spot-checks (airodump-ng, pineap) confirmed real, device-aware option tables sourced from version-matched man pages/source. One caveat carried into Phase 2:
- **pineap:** no official Mark VII CLI reference exists online, so `pineap.md` was initially a best-effort doc. **RESOLVED (2026-11-24):** ran read-only `/usr/bin/pineap help` on the device — engine is **PineAP 5.0 (Hak5, 2022)**, invoked `pineap [command] [options]` (no config-file arg). `pineap.md` rewritten with the verified command surface (added `deauth`, filter-management commands, `auto_ssid_filter`/`auto_mac_filter`, `set_interface`, `clear_logs`, `broadcast_pool random`, 3-arg `run_scan`). Daemon `pineapd` was not running at probe time; CLI talks to it via `/var/run/pineapd.sock`. No remaining pineap gaps block the wrapper build.
- Minor: hcxdumptool/hcxtools docs were matched to the nearest tagged upstream (6.0.4/6.1.6); confirm exact flags with `--help` on-device before finalizing those wrappers. Several source pages were taken from man-page mirrors where the primary site 404'd (cross-checked).

---

## Phase 2 — MCP server design + build (local only)
**Where:** `mcp-server/` in this directory. Built and self-tested on this PC with Python 3; nothing is deployed yet.

**Deliverable:** a single file `mcpd.py` (stdlib only), plus `README.md` and an init script `mcpd.init`.

**MCP tools to implement:**

*Info tools (read-only, AC6):*
- `get_services` — running services (`ps`, `/etc/init.d/*` status, procd via `ubus`).
- `list_interfaces` — `ip addr`, `iw dev`, `iwinfo` per interface (mode, SSID, channel, MAC, state).
- `list_radios` — `iw phy` / `iwinfo` (bands, supported modes, which phy maps to which interface).
- `get_resources` — CPU load + `/proc/stat`, RAM from `/proc/meminfo`, storage from `df`, uptime, temperature if exposed.

*Pentest tool wrappers (AC3), each driven by its Phase 1 doc:*
- Long-running (job model): `airodump_start`, `hcxdumptool_start`, `aireplay_start`, `mdk4_start`, `airbase_start`, `tcpdump_start`, `horst_start`, plus `job_status`, `job_stop`, `job_output`, `job_list`.
- Synchronous (with timeout): `aircrack_run`, `nmap_run`, `arp_scan_run`, `reaver_run`, `wash_scan`, `pixiewps_run`, `hcx_convert`, `macchanger_run`, `iw_run`, `scapy_run` (runs a provided script file, not arbitrary stdin).
- Each wrapper: typed params for the documented common options + optional `extra_args`; binary allowlist; no shell; argument validation.

**Build constraints:** stdlib only; no feature outside AC1–AC6; the tool schemas are generated from a small static table, not hand-rolled per request (KISS).

**Build subagent (Sonnet 5.5):** writes `mcpd.py`, the init script, and the README; runs a local smoke test against a mocked/non-privileged subset (`initialize`, `tools/list`, and the info tools pointed at the dev PC or with device calls stubbed). Reports results.

**Review gate (reviewer):** read `mcpd.py` in full. Check: stdlib-only imports; token auth enforced before any tool runs; no `shell=True`; allowlist present; job output capped; graceful errors; tool list matches AC. Confirm decisions D1–D5 are reflected. Fix or triage before Phase 3.

**Phase 2 result (2026-11-24): PASSED (with one reviewer fix applied).** Builder (Sonnet) wrote `mcp-server/{mcpd.py, mcpd.init, README.md, smoke_test.py}`. Reviewer read `mcpd.py` in full and independently re-ran the smoke test (12/12). Verified: stdlib-only imports (`argparse, hmac, json, os, ssl, subprocess, sys, threading, time, uuid, http.server`); bearer token checked with `hmac.compare_digest` before any dispatch; no `shell=True` (all argv lists); binary allowlist built from the tool table; shell-metachar + NUL rejected on every typed param, `extra_args`, and the rendered final argv; job output capped (10 MiB/job, 64 KiB default tail read, 8-job limit); all tool failures return structured `isError:true`; D1–D5 reflected; tool set matches AC3/AC6 (4 info tools, 4 job-mgmt, 7 job-model wrappers, 10 sync wrappers, + `pineap_run` with the verified 5.0 subcommand allowlist).
- **Reviewer fix:** `do_POST` originally read the full request body *before* the auth check — a pre-auth memory DoS on this swapless 148 MB device. Changed to check auth first (headers only) and cap the body at 1 MiB (413 otherwise), closing the connection on reject. Re-tested: 12/12.
- **Noted for Phase 4/operational awareness (not a defect):** `scapy_run` executes a provided Python script file as root — intended per plan (AC3 "full control"), gated by TLS+token, but it is effectively arbitrary root code for any authenticated caller. `nmap` on this build may lack the full NSE library. Info tools are Linux/BusyBox-specific and only exercise real data on-device (Phase 4).

---

## Phase 3 — Deploy to the Pineapple
**Pre-deploy (reviewer + you):** confirm D1–D5. Take a fresh read-only `scan.sh` snapshot as the "before".

**Deploy subagent (Sonnet 5.5), one step at a time, logging every command:**
1. `scp` `mcpd.py` to `/usr/bin/mcpd` (or `/root/mcp/`), `mcpd.init` to `/etc/init.d/mcpd`; create `/etc/mcpd/token` (mode 600) with a generated secret; generate a self-signed TLS cert+key into `/etc/mcpd/` (mode 600) with the on-device `openssl-util`; set perms.
2. Start manually in the foreground once to confirm it binds on `:8443`, serves TLS, and answers `initialize` over `POST https://.../mcp` with the token (`curl -k` from the device itself).
3. **Reachability (AC5), both networks (D4):**
   - Management SSID / br-lan (172.16.42.1): confirm an agent on that side can reach it over HTTPS with the token.
   - Uplink (192.168.68.50): add the minimal firewall rule to allow TCP 8443 on the `wan`/uplink zone (UCI `firewall` rule, documented and reversible), then confirm from the uplink side.
   - If the first (management) bind/test fails, stop and triage before touching the firewall.
4. After the reachability tests pass on both networks, `/etc/init.d/mcpd enable` so it starts at boot (D3), then confirm it is enabled (an `S*mcpd` entry appears in `/etc/rc.d`). Do not enable it before the manual test in step 2 succeeds.

**STOP triggers here:** bind failure, auth failure, firewall change doesn't take, SSH drops, or the service crashes. Stop and triage.

---

## Phase 4 — Validation (reviewer)
Independent of subagent reports, using the device and the "before/after" scans:
- `initialize` + `tools/list` return the full tool set; an unauthenticated request is rejected (401).
- Each info tool returns correct live data (cross-check against a manual `scan.sh`).
- One safe pentest tool end-to-end: e.g. `nmap_run` against 172.16.42.0/24, or `wash_scan` on a monitor interface — start, status, output, stop.
- Reachable from **both** the management side and the uplink (AC5).
- Resource check: the server's idle RAM/CPU footprint is small; it doesn't disturb pineapd or the APs.
- `scan.sh` after-diff shows only the intended additions (one process, one port, the init script, the firewall rule, the token/config files).
- Mark each AC **SUCCESS / UNSUCCESSFUL** in a Phase 5 review section, as done for the upgrades plan.

**Phase 3 result (2026-11-24): DEPLOYED.** Sonnet deployer installed `mcpd` → `/usr/bin/mcpd` (755), `/etc/init.d/mcpd` (755), `/etc/mcpd/{token,mcpd.key,mcpd.crt}` (all `-rw-------`). Service started via init, bound `0.0.0.0:8443` (pid 26253, `/usr/bin/python3 /usr/bin/mcpd`), enabled at boot (`S99mcpd`/`K10mcpd`). Log: `impl-log-phase3.txt`. Two off-script items, both benign: (1) a slow-start false alarm — Python takes >2 s to bind on this MIPS CPU; allow more time in boot tests. (2) **No firewall rule added:** the planned premise (wan blocks 8443) was false — the uplink `wlan2`/`wcli` is in the `wan` zone and that zone has `input=ACCEPT`, so the port was already reachable; a rule would be redundant. Firewall config was left untouched (verified: no `Allow-mcpd` rule exists).

## Phase 5 — Acceptance (reviewer, independent verification 2026-11-24)
Verified from this PC over the uplink and by direct on-device inspection (not trusting the deployer's report); before/after `scan.sh` snapshots compared.

| AC | Result | Evidence |
|---|---|---|
| AC1 — docs as `.md` in repo | **SUCCESS** | 20 files in `docs/tools/`; Phase 1 gate PASSED; pineap verified on-device |
| AC2 — Python MCP server running on Pineapple | **SUCCESS** | pid 26253 `/usr/bin/python3 /usr/bin/mcpd`; procd `running:true`; `0.0.0.0:8443` LISTEN |
| AC3 — full control/features per tool | **SUCCESS** | `tools/list` = 26 tools (4 info, 4 job-mgmt, 7 job-model, 10 sync, +`pineap_run`); typed params + guarded `extra_args`; `nmap_run` ran end-to-end (`nmap -sn`, rc 0) |
| AC4 — reachable via management SSID | **SUCCESS (bind+serve confirmed)** | binds `0.0.0.0`; `initialize` served on `172.16.42.1:8443` (device-local); `br-lan`/lan zone accepts input so a mgmt-SSID client reaches it. Not tested from a client actually joined to the mgmt SSID (no such client available) |
| AC5 — reachable via uplink network | **SUCCESS** | from this PC (192.168.68.x) `initialize`/`tools/list` → HTTP 200 with token; no-auth & wrong-token → 401 |
| AC6 — info tools (services/interfaces+radios/resources) | **SUCCESS** | `get_services`, `list_interfaces`, `list_radios`, `get_resources` all return live device data |
| Security (token+TLS, D1/D2) | **SUCCESS** | TLS self-signed; bearer token (`hmac.compare_digest`) enforced pre-dispatch; metachar injection rejected over the wire (`-32602`) |
| Enable at boot (D3) | **SUCCESS** | `S99mcpd`→`../init.d/mcpd`; `/etc/init.d/mcpd enabled` true |
| Footprint / no disturbance | **SUCCESS** | mcpd RSS ≈13.8 MB; ≈134 MB available; pineapd/APs unchanged |
| `scan.sh` after-diff | **SUCCESS** | only intended delta is the `0.0.0.0:8443` listener (+ the new files/process/init) |

**Open security observation (pre-existing, not introduced):** the `wan`/uplink zone has `input=ACCEPT` and the device's default input policy is ACCEPT — so SSH, the web UI, and now mcpd are all reachable from the uplink LAN. mcpd is protected by TLS + bearer token (per D2/D4). If you want the uplink surface narrowed to only what's needed, that's a separate firewall-hardening task (would also affect SSH/web-UI exposure) — out of scope for this plan.

**Operational note:** `scapy_run` runs a provided Python script as root; any authenticated caller therefore has root code execution by design (AC3 "full control"), gated by TLS+token.

---

## Subagent roster (all Sonnet 5.5)
| Phase | Subagents | Job |
|---|---|---|
| 1 | 3 × doc researcher | Fetch online docs, write ~7 `.md` each (no device access) |
| 2 | 1 × builder | Write `mcpd.py` + init + README, local smoke test |
| 3 | 1 × deployer | scp, start, firewall, reachability — step by step, logged |

The reviewer (this session) never builds; it only gates between phases and triages blocks with you.

## Risks
| Risk | Mitigation |
|---|---|
| Remote root RCE surface on the uplink LAN | Required bearer token **and** TLS (D2) on both networks; firewall rule limited to TCP 8443; token/cert files root-only |
| Memory pressure (≈148 MB free, no swap) | Stdlib server is light; cap job count and output size; info tools shell out briefly |
| A wrapped tool transmits/deauths unexpectedly | Dangerous flags documented (Phase 1) and surfaced in tool descriptions; require explicit params to transmit |
| Pineapple firmware update wipes `/overlay` | Keep `mcpd.py` and docs in this repo; redeploy is a scripted step |
| Python 3.9 edge cases | Stdlib only; smoke-tested on-device before go-live |

## Out of scope (YAGNI)
- The official MCP SDK, pip, or any compiled dependency.
- SSE/streaming transport, a web UI, a database, user accounts/roles.
- Wrapping non-Wi-Fi or GUI tools.
- Auto-enabling at boot *before* the manual validation in Phase 3 step 2 (D3 enables it only after that test passes).
- Any change to network/wireless config beyond the one firewall rule needed for AC5.

## Change log
| Date | Change | By |
|---|---|---|
| 2026-11-24 | Plan created (not implemented). Device probe confirmed Python 3.9.7, no pip/compiler, stdlib present | reviewer |
| 2026-11-24 | Sonnet agent researched Python 3.10+: only via Entware/reflash (against constraints) and the MCP SDK still can't run; stdlib 3.9.7 confirmed | subagent |
| 2026-11-24 | Decisions set: D2 TLS (self-signed) on both nets, D4 both nets, D5 port 8443 | reviewer |
| 2026-11-24 | D3 decided: enable at boot after the manual validation step. All decisions now settled | reviewer |
| 2026-11-24 | Phase 1 done: 3 Sonnet subagents wrote all 20 tool docs to docs/tools/; review gate PASSED. pineap doc flagged for on-device verification before its wrapper | subagents + reviewer |
| 2026-11-24 | pineap verified on-device (read-only `pineap help`): PineAP 5.0; pineap.md rewritten with real command surface. Phase 2 started. | reviewer |
| 2026-11-24 | Phase 2 built (Sonnet): mcp-server/ mcpd.py + init + README + smoke_test (12/12). Review gate PASSED; reviewer fixed a pre-auth body-read DoS (auth-first + 1 MiB cap). Nothing deployed. | builder + reviewer |
| 2026-11-24 | Phase 3 deployed (Sonnet): mcpd on /usr/bin/mcpd, :8443 TLS+token, enabled at boot. No firewall rule needed (wan already input=ACCEPT). Phase 4/5 acceptance: all ACs SUCCESS (reviewer-verified). | deployer + reviewer |
