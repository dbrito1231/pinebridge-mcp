# 002 — MCP Server for Agent Tool Access

- **Status:** Implemented & verified (2026-11-24)
- **Owner:** operator (reviewer) + Sonnet subagents (doc / build / deploy)
- **Depends on:** [001 — Device Readiness](../001-device-readiness/) (the tools must exist)
- **Governing principles:** [`../constitution.md`](../constitution.md)
- **Evidence:** [`../../wp-mcp-server-2026.md`](../../wp-mcp-server-2026.md), [`../../mcp-server/`](../../mcp-server/), [`../../docs/tools/`](../../docs/tools/)

## 1. Summary
Expose the Pineapple's installed Wi-Fi tools and live state to AI agents through a
Model Context Protocol (MCP) server running on the device. Agents connect over the
network, list tools, and call them — turning the Pineapple into something an agent
can operate, within an authenticated, encrypted, auditable boundary.

## 2. Goals
- An MCP server runs **on the device** and lets an agent enumerate and invoke the
  installed Wi-Fi pentest tools.
- The server also exposes **read-only device-state tools**: running services;
  network interfaces + physical radios; resource usage (CPU/RAM/storage).
- The server is reachable from **both** the management SSID and the uplink network.
- Access is gated by an auth secret over TLS; tool execution is safe-by-
  construction (no shell, allow-listed binaries, validated arguments).
- All source and documentation live in the repo; the device holds only the running
  server and its secrets.

## 3. Non-goals (YAGNI)
- The official MCP SDK, `pip`, or any compiled dependency (infeasible here — see
  plan). Pure Python standard library only.
- SSE/streaming transport, a web UI, a database, user accounts/roles.
- Wrapping non-Wi-Fi or GUI tools.
- Changing network/wireless/firewall config beyond what reachability strictly
  requires.

## 4. Users & stories
- **As an AI agent**, I want to list the available tools and their typed parameters
  so that I can choose and call the right one.
- **As an AI agent**, I want to start a long-running capture, poll its status, read
  its output, and stop it so that I can run recon without blocking.
- **As an AI agent**, I want to read the device's services, interfaces/radios, and
  resource usage so that I can make informed decisions and avoid clobbering a radio
  in use.
- **As the operator**, I want every call authenticated and encrypted, and dangerous
  capabilities clearly labelled, so that exposing the device to the LAN is
  acceptable risk for authorized testing.

## 5. Requirements & acceptance criteria (EARS)

### R1 — Tool documentation first (docs-first gate)
- **AC-002.1** — The system shall provide, for each wrapped Wi-Fi tool, reference
  documentation retrieved from authoritative sources, saved as a `.md` file **in
  the repo** (`docs/tools/`), not on the device.
- **AC-002.2** — Where a tool's authoritative command surface cannot be confirmed
  from public sources, the system shall verify it by read-only inspection on the
  device and correct the doc before that tool's wrapper is built.
- **AC-002.3** — If any tool's documentation is incomplete, then building the
  wrappers shall not begin until it is resolved or triaged.

### R2 — MCP server on the device
- **AC-002.4** — The system shall run a Python MCP server on the Pineapple using
  only the Python standard library already present (3.9.7); it shall require no
  `pip` install and no compiled dependency.
- **AC-002.5** — When an MCP client sends `initialize`, `tools/list`, or
  `tools/call` over the server's single HTTP endpoint, the server shall respond per
  JSON-RPC 2.0.
- **AC-002.6** — While running, the server shall not disturb the PineAP engine or
  the device's access points, and shall keep a small memory footprint.

### R3 — Run the pentest tools
- **AC-002.7** — The server shall expose each installed Wi-Fi tool as an MCP tool
  with typed parameters for its documented common options plus a guarded raw-
  argument escape hatch (full practical control).
- **AC-002.8** — When a long-running tool is started, the server shall run it as a
  background job and expose start / status / output / stop / list operations.
- **AC-002.9** — When a short tool is called, the server shall run it synchronously
  with a bounded timeout and return stdout/stderr/return-code.

### R4 — Live device-state tools
- **AC-002.10** — The server shall expose read-only tools returning: (a) running
  services, (b) network interfaces and physical radios, (c) resource usage
  (CPU/RAM/storage/uptime).
- **AC-002.11** — If an underlying system command is unavailable, then the info
  tool shall return a structured error rather than crash the server.

### R5 — Reachability on both networks
- **AC-002.12** — The server shall be reachable over the management network
  (`172.16.42.1`) and the uplink network (`192.168.68.50`) on its service port.
- **AC-002.13** — Where a firewall change is required to reach the uplink, the
  system shall make the **minimal, reversible** change and document how to revert
  it; where no change is required, it shall make none.

### R6 — Security
- **AC-002.14** — The server shall require a bearer token on every request,
  compared in constant time, and shall enforce this **before** the request body is
  dispatched (and before buffering an unbounded body).
- **AC-002.15** — The server shall serve over TLS on every network it is reachable
  from.
- **AC-002.16** — If a request lacks a valid token, then the server shall reject it
  with HTTP 401 and run no tool.
- **AC-002.17** — The server shall never invoke a shell; it shall execute only
  allow-listed binaries with argument lists, and shall reject shell-metacharacter /
  NUL input before execution.
- **AC-002.18** — The server shall cap per-job output and the number of concurrent
  jobs, and shall never crash on a tool failure (failures become structured
  errors).
- **AC-002.19** — The secret token and TLS private key shall be stored root-only
  on the device and shall not appear in shared logs.

### R7 — Lifecycle
- **AC-002.20** — When the device boots, the server shall start automatically —
  but boot-enablement shall be turned on only after a successful manual
  start + auth + reachability validation.

## 6. Decisions (locked)
| # | Decision |
|---|---|
| D1 | Auth: bearer token in a root-only file (`/etc/mcpd/token`, 600), required on all requests |
| D2 | TLS: self-signed HTTPS on both networks |
| D3 | Enable at boot — *after* validation |
| D4 | Expose on both networks from day one (TLS + token make the uplink acceptable) |
| D5 | Port 8443 |

## 7. Acceptance result (2026-11-24)
All criteria **SUCCESS** (reviewer-verified, not trusting subagent reports).
Server `mcpd` runs on `/usr/bin/mcpd`, `0.0.0.0:8443`, TLS + token, enabled at
boot; 26 MCP tools (4 info, 4 job-mgmt, 7 long-running, 10 sync, + `pineap_run`);
`initialize`/`tools/list`/`tools/call` verified from the uplink; 401 on bad auth;
metachar injection rejected over the wire; info tools return live data; `nmap_run`
ran end-to-end; ~13.8 MB RSS; no firewall change needed (`wan` already accepts
input); pineapd/APs untouched. Full matrix in
[`../../wp-mcp-server-2026.md`](../../wp-mcp-server-2026.md) "Phase 5 — Acceptance".

## 8. Open items / notes
- **AC-002.12 caveat:** management-side reachability was confirmed by the server
  binding and serving on `172.16.42.1`; not tested from a client actually joined to
  the management SSID (none available).
- **Pre-existing exposure (out of scope):** the `wan` zone accepts all inbound
  traffic, so SSH/web-UI are also reachable on the uplink. `mcpd` is TLS+token
  protected; narrowing the uplink surface is a separate feature if desired.
- **`scapy_run`** executes a provided Python script as root → any authenticated
  caller has root code execution by design (AC-002.7 "full control"); labelled
  dangerous.

## 9. Change log
| Date | Change |
|---|---|
| 2026-11-24 | Spec written (pre-implementation), decisions D1–D5 locked, implemented across Phases 1–3, verified in Phases 4–5. Status: Implemented & verified. |
