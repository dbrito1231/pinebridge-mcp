# AGENTS.md — WiFi Pineapple AI-Enablement

Instructions for any AI agent working in this repository. Read this first, then
the project constitution in [`specs/constitution.md`](specs/constitution.md),
which governs everything here and wins on any conflict.

This repo makes a **Hak5 WiFi Pineapple Mark VII** operable by AI agents: a
read-only inventory, a round of device upgrades, and a Python MCP server running on
the device that exposes its Wi-Fi tools and live state. The work is complete and
verified; keep it that way.

> **Authorized security testing only.** Everything here is dual-use offensive
> Wi-Fi tooling (deauth, rogue AP, handshake capture, WPS brute-force). Operate the
> device only against networks you are authorized to test.

---

## The device
- **Hardware/OS:** WiFi Pineapple Mark VII, OpenWrt 21.02.1, MIPS `mipsel_24kc`
  (little-endian, soft-float), BusyBox 1.33.1, kernel 5.4.154.
- **Runtime:** Python **3.9.7**, **no pip, no compiler**, ~130–150 MB RAM free,
  **no swap**. Stdlib only — do not assume you can install anything.
- **Addresses:** uplink `root@192.168.68.50` (interface `wlan2`, client of SSID
  `<redacted-SSID>`, in the `wan` zone which currently `input=ACCEPT`); management
  `172.16.42.1` (`br-lan`, hosts the APs).
- **Radios:** `phy0` 2.4 GHz (host APs `wlan0`/`wlan0-1`), `phy1`
  (`wlan1`/`wlan1mon`), `phy2` (`wlan2` uplink client), `phy3` 5 GHz
  (`wlan3`/`wlan3mon`).
- **PineAP:** engine **5.0** (`/usr/bin/pineap`, daemon `pineapd` via
  `/var/run/pineapd.sock`). CLI is `pineap <command> [args]` — **no config-file
  argument** on this build.

## Golden rules (condensed from the constitution)
1. **Discovery is read-only.** Never modify the device to inspect it. Stream
   scripts over SSH stdin; never write scripts to the device for discovery; never
   execute pentest tools or `pip` just to look around.
2. **No device change without explicit human approval.** "Write the plan" ≠
   "run it." Each phase is gated.
3. **Stop-on-block.** Blocked, ambiguous, erroring, or out-of-plan → stop, record,
   ask a human. No improvised workarounds, no blind retries.
4. **KISS / YAGNI.** Simplest thing that meets the spec. No new package sources, no
   Entware, no compiled deps, no features "in case."
5. **Builder vs reviewer.** Delegate build/deploy work to **subagents on Sonnet 5.5
   or lower**; the lead session reviews, gates, and **independently verifies** (a
   subagent's report is a claim, not proof).
6. **Secrets stay private.** Never print the MCP token, TLS private key, Wi-Fi
   keys, or the config backup (it contains SSH host private keys) into shared logs,
   and never send the operator's details to any external service.
7. **The repo is the home of artifacts.** Source, docs, specs, and plans live here,
   not on the device. A firmware reflash wipes `/overlay`; everything on-device must
   be re-deployable from here by a scripted step.

## Repository map
| Path | What it is |
|---|---|
| `specs/` | Spec-driven-development artifacts. Start at `specs/README.md`; principles in `specs/constitution.md`. |
| `specs/001-device-readiness/` | Spec/plan/tasks for the inventory + upgrades. |
| `specs/002-mcp-server/` | Spec/plan/tasks for the MCP server (the main feature). |
| `mcp-server/` | The server source: `mcpd.py` (stdlib), `mcpd.init` (procd), `README.md`, `smoke_test.py`. Deployed as `/usr/bin/mcpd`. |
| `docs/tools/*.md` | Per-tool reference docs (20). Authoritative for wrapper design. Built **before** wrappers (docs-first gate). |
| `REPORT.md` | Current device inventory (post-deploy). |
| `wp-upgrades-2026.md` | Feature-001 change plan + results. |
| `wp-mcp-server-2026.md` | Feature-002 design, decisions D1–D5, Phase 1–5 results. |
| `SCAN_PLAN.md`, `scan.sh` | Read-only inventory plan + script. |
| `scan-*.txt` | Timestamped read-only snapshots (baseline / before / after). Secrets masked. |
| `backups/backup-2026-11-24.tar.gz` | **SENSITIVE** config backup (SSH host private keys + Wi-Fi keys). Keep private. |
| `impl-log-*.txt` | Command logs from implementation/deploy. |
| `scratchpad/` | Throwaway probes/resolvers. Not deliverables. |

## Environment & tooling (operator PC is Windows)
- **Use Git Bash (the Bash tool) for all `ssh`/`scp`, not PowerShell.** PowerShell
  5.1 mangles quoting, lacks `<` stdin redirection, and writes UTF-16. Run remote
  scripts as: `ssh -o ConnectTimeout=10 root@192.168.68.50 'sh -s' < local.sh`.
- SSH is key-based and non-interactive already (keys `id_ed25519` / `shuffle-lab`).
- **Gotcha:** in Git Bash the `python` on PATH is **Windows `python.exe`** — it
  cannot open MSYS-style paths like `/c/Users/...`. Pass it `C:\...` or `C:/...`, or
  pipe via stdin, when parsing files written by shell redirection.
- Keep temp files in the session scratchpad, not `/tmp`, not the device.

## The MCP server (deployed & running)
- **On device:** `/usr/bin/mcpd` (Python stdlib), procd service `/etc/init.d/mcpd`,
  enabled at boot (`S99mcpd`). Secrets in `/etc/mcpd/` (`token`, `mcpd.crt`,
  `mcpd.key`, all mode 600). Listens `0.0.0.0:8443`.
- **Endpoint:** `POST https://<host>:8443/mcp`, JSON-RPC 2.0 (`initialize`,
  `tools/list`, `tools/call`). TLS is **self-signed** (use `curl -k` / accept the
  cert). Reachable on both `192.168.68.50` (uplink) and `172.16.42.1` (management).
- **Auth:** every request needs `Authorization: Bearer <token>`. Get the token with
  `ssh root@192.168.68.50 cat /etc/mcpd/token` — **do not echo it into shared
  output.** No/invalid token → 401.
- **26 tools:** 4 info (`get_services`, `list_interfaces`, `list_radios`,
  `get_resources`), 4 job-mgmt (`job_list/status/output/stop`), 7 long-running
  (`*_start`), 10 sync (`*_run`/`wash_scan`/`hcx_convert`), and `pineap_run`.
- **Danger labels are real:** `aireplay_start`, `mdk4_start`, `airbase_start`,
  `hcxdumptool_start`, `reaver_run`, and `pineap_run` (deauth/karma/broadcast/
  inject) **transmit** and affect real devices. `scapy_run` runs a provided script
  **as root** — any authenticated caller has root code execution by design.
- **Manage it:** `/etc/init.d/mcpd {status|restart|stop|start}`. After an edit to
  `mcp-server/mcpd.py`, redeploy with `scp mcp-server/mcpd.py
  root@192.168.68.50:/usr/bin/mcpd && ssh root@192.168.68.50 /etc/init.d/mcpd
  restart`, then re-run the smoke test. Allow >2 s after start before the first
  request (slow MIPS Python start).

## Changing things safely
- **Code change to the server:** edit `mcp-server/mcpd.py` in the repo →
  `python -m py_compile mcpd.py` → run `mcp-server/smoke_test.py` (expects 12/12)
  → redeploy + restart → re-verify from a client. Keep it stdlib-only and
  3.9-compatible; the `TOOLS` table is the single source of truth for both schemas
  and argv.
- **Adding a wrapped tool:** write/confirm its `docs/tools/<tool>.md` **first**,
  then add a `TOOLS` entry (typed params + guarded `extra_args`, binary on the
  allowlist, no `shell=True`), then smoke-test, then redeploy.
- **Verify, don't trust:** for any device change, capture `scan.sh` before/after
  and diff; confirm the result against the device, not a report.

## Commands cheat sheet
```bash
# Read-only inventory snapshot (into the repo)
ssh -o ConnectTimeout=10 root@192.168.68.50 'sh -s' < scan.sh > scan-$(date +%Y%m%d-%H%M%S).txt 2>&1

# MCP: list tools (token kept in a var, not echoed)
T=$(ssh root@192.168.68.50 cat /etc/mcpd/token)
curl -sk -X POST https://192.168.68.50:8443/mcp -H "Authorization: Bearer $T" \
  -H 'Content-Type: application/json' -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'

# Local server self-test
python mcp-server/smoke_test.py

# PineAP command surface (read-only)
ssh root@192.168.68.50 /usr/bin/pineap help
```

## Conventions
- Dates are absolute ISO (`YYYY-MM-DD`); today's work is dated in the files.
- "The device" = the Pineapple; "the repo" = this directory on the operator's PC.
- New feature work follows SDD: add `specs/003-…/{spec,plan,tasks}.md` (spec before
  plan before tasks) and obey the constitution.

## Do NOT
- Modify the device during discovery, or make any approved-plan-exceeding change.
- Print the MCP token, private keys, or Wi-Fi keys; commit the backup archive to a
  shared location; or send the operator's email/details to an external service.
- Add package sources, Entware, pip packages, or compiled deps.
- Use a shell in tool execution, or bypass the binary allowlist / argument
  validation in `mcpd.py`.
- Enable a service at boot before it passes a manual start + auth + reachability
  test.
- Run offensive tools against networks you are not authorized to test.
