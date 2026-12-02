# pinebridge-mcp

An MCP (Model Context Protocol) server that makes a **Hak5 WiFi Pineapple Mark VII**
operable by AI agents. It runs on the device and gives agents an authenticated,
encrypted interface to the device's installed Wi-Fi assessment tools and its live state.

> ⚠️ **Authorized security testing only.** This project wraps dual-use wireless
> assessment tooling. Use it only on networks and devices you own or have
> explicit written permission to test. Unauthorized use may be illegal.

---

## What's in this repo

| Path | Contents |
|---|---|
| [`mcp-server/`](mcp-server/) | The server: `mcpd.py` (Python stdlib only), `mcpd.init` (OpenWrt procd service), `smoke_test.py`, and a detailed [README](mcp-server/README.md) |
| [`docs/tools/`](docs/tools/) | Reference docs for each wrapped tool. They were written **before** the wrappers (docs-first gate) and are the authority for wrapper design. |
| [`specs/`](specs/) | Spec-driven-development artifacts: [constitution](specs/constitution.md), plus spec/plan/tasks for each feature |
| [`scan.sh`](scan.sh) | Read-only device inventory script, with secrets masked in its output |
| [`AGENTS.md`](AGENTS.md) | Operating instructions for AI agents working in this repo |

## Features

Development follows a spec-driven flow (see [`specs/README.md`](specs/README.md)):

| # | Feature | Status |
|---|---|---|
| [001](specs/001-device-readiness/) | Device readiness: read-only inventory, tool and footprint upgrades | ✅ Implemented & verified |
| [002](specs/002-mcp-server/) | MCP server for agent tool access | ✅ Implemented & verified |

New work gets the next number (`003-…`) and the same `spec.md` → `plan.md` → `tasks.md` flow.

## The MCP server at a glance

- **Runtime:** Python 3.9 standard library only. No `pip`, no compiled
  dependencies, no SDK. This fits the device (OpenWrt 21.02, MIPS, ~130 MB free RAM).
- **Transport:** JSON-RPC 2.0 over a single HTTPS endpoint, `POST /mcp` on port
  `8443`, supporting `initialize`, `tools/list` and `tools/call`.
- **Tools (26):**
  - **Device state** (read-only): services, interfaces, radios, resources
  - **Job management:** list, status, output and stop for background jobs
  - **Long-running tools:** run as background jobs with capped output
  - **Short tools:** run synchronously with a bounded timeout
- **Lifecycle:** procd service, enabled at boot only after it passes a manual
  start, auth and reachability check.

For configuration, deployment and the full tool table, see
[`mcp-server/README.md`](mcp-server/README.md).

## Security model

| Control | Implementation |
|---|---|
| Authentication | Bearer token from a root-only file (`/etc/mcpd/token`, mode 600), checked in constant time (`hmac.compare_digest`) **before** any request body is dispatched. Missing or invalid token → HTTP 401. |
| Encryption | TLS on every interface (self-signed certificate) |
| Execution safety | No shell. Only allow-listed binaries run, with argument lists. Parameters are typed, and shell metacharacters and NUL bytes are rejected. |
| Resource limits | Caps on per-job output and on concurrent jobs. Tool failures return structured errors and do not crash the server. |
| Secret hygiene | Tokens and keys live only on the device and are never logged. No secrets, device backups or inventory snapshots are stored in this repository. |
| Risk labelling | Tools that transmit or change radio state are clearly marked as dangerous in their descriptions |

> **Note:** any authenticated caller is effectively root on the device, by design.
> Treat the token like a root credential and expose the service only on
> networks you trust.

## Quick start (local, no device)

The smoke test starts the server locally in plain-HTTP test mode with a temporary
token and checks auth, `initialize`, `tools/list` and error handling:

```bash
python mcp-server/smoke_test.py
```

Expected result: all checks pass.

## Setting up on a WiFi Pineapple Mark VII

These steps deploy the server to any **Mark VII on the same platform**: OpenWrt
21.02.1, MIPS `mipsel_24kc`, Python 3.9.7, with `openssl-util` present (it ships
on this firmware). Everything the server needs is in the stock image — no `pip`,
no package feeds, no compiler.

Throughout, replace the placeholders with your own device's addresses:

- `<device-ip>` — the device's uplink address (its client IP on the network it
  joins, e.g. the Pineapple's `wlan` client interface)
- `<mgmt-ip>` — the device's management address (its `br-lan` gateway, the
  default on a stock Mark VII is `172.16.42.1`)

> Run the `ssh`/`scp` commands from a POSIX shell (macOS/Linux terminal, WSL, or
> Git Bash on Windows). SSH to the Pineapple must already be set up.

### 1. Get the files onto your machine

```bash
git clone https://github.com/dbrito1231/pinebridge-mcp.git
cd pinebridge-mcp
```

### 2. (Optional) Smoke-test locally first

Confirm the server is healthy before touching the device:

```bash
python3 mcp-server/smoke_test.py
```

All checks should pass.

### 3. Copy the server and service file to the device

```bash
scp mcp-server/mcpd.py   root@<mgmt-ip>:/usr/bin/mcpd
scp mcp-server/mcpd.init root@<mgmt-ip>:/etc/init.d/mcpd
ssh root@<mgmt-ip> 'chmod 755 /usr/bin/mcpd /etc/init.d/mcpd'
```

### 4. Generate the secrets **on the device**

The token and TLS key are created on the Pineapple and never leave it (and never
enter this repo). Generate a random token and a self-signed certificate:

```bash
ssh root@<mgmt-ip> 'sh -s' <<'EOF'
set -e
mkdir -p /etc/mcpd
# Random bearer token
head -c 32 /dev/urandom | od -An -tx1 | tr -d " \n" > /etc/mcpd/token
# Self-signed TLS cert + key (valid 10 years)
openssl req -x509 -newkey rsa:2048 -nodes \
    -keyout /etc/mcpd/mcpd.key -out /etc/mcpd/mcpd.crt \
    -days 3650 -subj "/CN=pineapple-mcpd"
chmod 600 /etc/mcpd/token /etc/mcpd/mcpd.key /etc/mcpd/mcpd.crt
ls -l /etc/mcpd
EOF
```

The three files in `/etc/mcpd/` must all be mode `600` (root-only).

### 5. Start it manually and verify

Start the service and give the slow on-device Python a couple of seconds, then
check it answers over TLS using the token:

```bash
ssh root@<mgmt-ip> '/etc/init.d/mcpd start; sleep 3; /etc/init.d/mcpd status'

# From the device itself (-k accepts the self-signed cert; token kept in a var)
ssh root@<mgmt-ip> 'T=$(cat /etc/mcpd/token); \
  curl -sk -X POST https://127.0.0.1:8443/mcp \
    -H "Authorization: Bearer $T" -H "Content-Type: application/json" \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\"}" | head -c 300'
```

You should get a JSON-RPC result listing the tools. A request with **no** token
or a wrong token must return **HTTP 401**.

### 6. Make it reachable on the uplink (only if you need that)

The server binds `0.0.0.0`, so it already listens on both the management and
uplink interfaces. On a stock firewall the uplink zone may drop inbound 8443. If
you need to reach it from the uplink network, add one minimal, reversible rule:

```bash
ssh root@<mgmt-ip> 'uci add firewall rule; \
  uci set firewall.@rule[-1].name="Allow-mcpd-8443"; \
  uci set firewall.@rule[-1].src="wan"; \
  uci set firewall.@rule[-1].proto="tcp"; \
  uci set firewall.@rule[-1].dest_port="8443"; \
  uci set firewall.@rule[-1].target="ACCEPT"; \
  uci commit firewall; /etc/init.d/firewall restart'
```

To revert later: `uci delete firewall.@rule[-1]; uci commit firewall; /etc/init.d/firewall restart`
(remove the rule you added). Only open the uplink on networks you trust — any
authenticated caller is effectively root on the device.

### 7. Enable at boot — only after it passes

Turn on boot-start **after** the manual start, auth and reachability checks
succeed (the init script deliberately does not enable itself):

```bash
ssh root@<mgmt-ip> '/etc/init.d/mcpd enable'
```

### 8. Connect an MCP client

Point your client at `https://<device-ip>:8443/mcp` (or `<mgmt-ip>`), send the
`Authorization: Bearer <token>` header, and accept the self-signed certificate.
Retrieve the token with:

```bash
ssh root@<mgmt-ip> cat /etc/mcpd/token   # do not paste it into shared logs
```

### Managing and updating the service

```bash
ssh root@<mgmt-ip> '/etc/init.d/mcpd {status|restart|stop|start}'
```

To update the server after changing `mcp-server/mcpd.py`, re-copy and restart:

```bash
scp mcp-server/mcpd.py root@<mgmt-ip>:/usr/bin/mcpd
ssh root@<mgmt-ip> '/etc/init.d/mcpd restart'
```

Config paths and ports are overridable via env vars / flags — see the table in
[`mcp-server/README.md`](mcp-server/README.md).

> A firmware reflash wipes the overlay, including `/usr/bin/mcpd`, the init
> script and `/etc/mcpd/`. Everything on the device is re-deployable from this
> repo by repeating these steps; nothing here lives only on the device.

### Ground rules (from the [constitution](specs/constitution.md))

1. Make no device change without explicit approval.
2. Verify against the device itself, not against a report.
3. If anything is blocked or unclear, stop and ask a human.

## Contributing

- Follow the [constitution](specs/constitution.md): spec before plan before code,
  docs-first for any new wrapped tool, KISS/YAGNI, and stdlib-only.
- To add a tool: write `docs/tools/<tool>.md` first, add a `TOOLS` entry in
  `mcpd.py` (typed params, allow-listed binary, no shell), run the smoke test,
  then redeploy.
- Never commit secrets, config backups, scan snapshots or real network
  identifiers. `.gitignore` enforces most of this.
