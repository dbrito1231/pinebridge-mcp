# 002 — Tasks: MCP Server

- **Spec:** [`spec.md`](spec.md) · **Plan:** [`plan.md`](plan.md)
- **Status:** all tasks complete & verified (2026-11-24)
- Phases are hard gates: each must pass reviewer verification before the next.

## Phase 1 — Tool documentation (docs-first gate, R1)
- [x] **T-002.1** 3 Sonnet subagents fetch authoritative docs and write 20
  `docs/tools/*.md` (8-section template, cited sources, no device access).
  → AC-002.1
- [x] **T-002.2** Reviewer gate: every doc has the full template + real sourced
  option tables + dangerous-flags section. Result: PASSED. → AC-002.3
- [x] **T-002.3** Resolve the `pineap` gap: read-only `pineap help` on the device
  confirms **PineAP 5.0**; rewrite `docs/tools/pineap.md` to the verified command
  surface (`pineap <command>`, no config-file arg; added deauth, filter mgmt,
  auto_*filter, set_interface, clear_logs, 3-arg run_scan). → AC-002.2

## Phase 2 — Build locally (R2/R3/R4/R6)
- [x] **T-002.4** Sonnet builder writes `mcp-server/mcpd.py` (stdlib only),
  `mcpd.init`, `README.md`, `smoke_test.py`. → AC-002.4, AC-002.5, AC-002.7–002.11
- [x] **T-002.5** Local smoke test (12 checks): 401 on bad/no token; `initialize`;
  `notifications/initialized` → 202; `tools/list` complete; valid schemas; unknown
  tool error; metachar rejection; missing-arg rejection; missing-binary clean
  error; info tool no-crash; server survives. → AC-002.14/16/17/18
- [x] **T-002.6** Reviewer reads `mcpd.py` in full + re-runs smoke test (12/12).
  Verified stdlib-only, auth-before-dispatch, no `shell=True`, allowlist, capped
  jobs, D1–D5. **Fix applied:** auth now checked before body read + 1 MiB body cap
  (pre-auth DoS). → AC-002.14, AC-002.18

## Phase 3 — Deploy (R5/R6/R7)
- [x] **T-002.7** Reviewer captures read-only `scan-before-phase3-*.txt`.
- [x] **T-002.8** Sonnet deployer (staged, logged → `impl-log-phase3.txt`):
  prechecks → copy files → generate token + self-signed cert (600) → start via
  init → local/management TLS+token tests + 401 → uplink reachability → enable at
  boot. Stop-on-block. → AC-002.4/12/13/15/19/20
- [x] **T-002.9** Firewall: confirmed `wan` zone already `input=ACCEPT`; **no rule
  added** (minimal/none, per AC-002.13); firewall left untouched. → AC-002.13

## Phase 4/5 — Independent verification & acceptance (R2–R7)
- [x] **T-002.10** Reviewer verifies from the uplink + on-device (not trusting the
  deployer): `tools/list`=26; `initialize`/`tools/call` 200 with token; 401
  without; metachar rejected over the wire; info tools return live data;
  `nmap_run` end-to-end. → AC-002.5/7/9/10/16/17
- [x] **T-002.11** Resolve the deployer's `ps`-vs-`status` flag: process confirmed
  (pid 26253 via `pidof`/`netstat`/procd `ubus`); empty `ps|grep` is a BusyBox
  quirk. Boot symlinks `S99mcpd`/`K10mcpd` present. → AC-002.6, AC-002.20
- [x] **T-002.12** After-snapshot diff: only new delta is `0.0.0.0:8443`; RSS
  ≈13.8 MB; pineapd/APs unchanged. Mark every AC SUCCESS in `wp-mcp-server-2026.md`
  "Phase 5 — Acceptance"; update `REPORT.md`. → AC-002.6, AC-002.12

## Traceability (AC → task → evidence)
| AC group | Tasks | Evidence |
|---|---|---|
| 002.1–002.3 (docs) | T-002.1–T-002.3 | `docs/tools/*.md`, `wp-mcp-server-2026.md` Phase 1 |
| 002.4–002.6 (server) | T-002.4, T-002.6, T-002.11 | `mcp-server/mcpd.py`, procd `ubus`, after-scan |
| 002.7–002.9 (run tools) | T-002.4, T-002.10 | `tools/list`, `nmap_run` result |
| 002.10–002.11 (info) | T-002.4, T-002.10 | `get_services/list_interfaces/list_radios/get_resources` output |
| 002.12–002.13 (reach) | T-002.8, T-002.9 | from-PC 200, firewall unchanged |
| 002.14–002.19 (security) | T-002.5, T-002.6, T-002.8 | smoke test, code review, 401s, 600-perm files |
| 002.20 (boot) | T-002.8, T-002.11 | `S99mcpd` symlink, `enabled` true |

## Backlog (not in scope for this feature)
- [ ] Narrow the uplink `wan` firewall so only required ports are exposed (affects
  SSH/web-UI too) — would be feature 003 if pursued. *Operator chose to leave as-is
  on 2026-11-24.*
- [ ] Management-SSID reachability test from a client actually joined to that SSID.
- [ ] Token rotation procedure / client-config helper.
