# Secrets & Sensitive-Data Review — 2026-12-01

Scope: static review of the `pineapple` repository for exposed secrets and
sensitive information, assessed against SSDLC practice (OWASP ASVS V6/V14,
NIST SSDF PW.4/PW.9, CWE-312/-321/-540/-798). No device changes were made;
no secret values are reproduced in this report.

## Summary

| # | Finding | Severity | File(s) |
|---|---------|----------|---------|
| 1 | Cleartext SSH host private keys + root password hash + Wi-Fi PSKs in an in-repo backup archive | **Critical** | `backups/backup-2026-11-24.tar.gz` |
| 2 | No `.gitignore`; repo not yet under git but staged to be ("GitServ") — nothing stops #1 from being committed/pushed | **High** | repo root |
| 3 | Network reconnaissance detail (operator uplink SSID, BSSIDs/MACs, internal topology) in cleartext | **Medium** | `REPORT.md`, `scan-*.txt` |
| 4 | Compiled bytecode committed as build artifact | **Low** | `mcp-server/__pycache__/` |
| 5 | Placeholder/fixture tokens in docs & tests | **Info (no action)** | `README.md`, `smoke_test.py` |

**Good news first:** the MCP server code and the generated logs/scans handle
secrets correctly (see "What's already done right"). The real exposure is the
backup archive and the absence of a git-ignore barrier.

---

## 1. Critical — live secret material inside `backups/backup-2026-11-24.tar.gz`

The 8.7 KB archive is an unencrypted OpenWrt config backup. Confirmed contents
(verified by presence, values not printed):

- `etc/ssh/ssh_host_rsa_key` — **cleartext RSA host private key**
- `etc/ssh/ssh_host_ed25519_key` — **cleartext ed25519 host private key**
- `etc/shadow` — **root password hash** (offline-crackable)
- `etc/config/wireless` — **4 cleartext Wi-Fi PSK entries** (`option key …`)
- `etc/config/autossh`, `etc/crontabs/root` — autossh/tunnel configuration

Impact: anyone who obtains this file can impersonate the device's SSH host
identity (defeating host-key verification / enabling MITM on `root@…` sessions),
attempt to crack the root password offline, and recover the Wi-Fi pre-shared
keys for every SSID the device hosts or joins — including the operator's uplink.
CWE-312 (Cleartext Storage), CWE-321 (Hard-coded/again-usable key), CWE-522.

The repo's own `AGENTS.md` and `constitution.md` already classify this file as
SENSITIVE and forbid committing it to a shared location — so this is a known
risk that currently has no technical enforcement.

**Remediation (recommended order):**
1. Move the archive **out of the repo tree** to an encrypted store (e.g. age/gpg,
   or a password-manager/secret vault). If it must stay local, encrypt at rest.
2. Treat the exposed keys as **compromised** and rotate them on the device:
   regenerate SSH host keys (`rm /etc/ssh/ssh_host_* && /etc/init.d/sshd restart`
   or `dropbearkey` per the build), change the root password, and **rotate the
   Wi-Fi PSKs** if this file ever left the operator PC.
3. If you need a config backup in the workflow, store only a **redacted** copy
   (strip `etc/ssh/*_key`, `etc/shadow`, and `option key` lines) — mirror the
   masking already in `scan.sh`.

## 2. High — no `.gitignore` barrier before git tracking

The directory (`GitServ/pineapple`) is not yet a git repo but is clearly staged
to be served via git. With no `.gitignore`, the first `git add -A` would commit
the backup archive, both impl-logs, all scan snapshots, and `__pycache__` — and
once pushed, secrets in history are effectively permanent (CWE-540).

**Remediation:** add a `.gitignore` *before* `git init`/first commit. Suggested:

```gitignore
# Sensitive / local-only — never commit
backups/
*.tar.gz
*_key
*.key
*.pem
/etc/mcpd/*
scratchpad/

# Build artifacts
__pycache__/
*.pyc
```

Keep `scan-*.txt`/`REPORT.md` only if you accept finding #3; otherwise ignore
them too. Consider a pre-commit secret scanner (gitleaks/trufflehog) as a
PW.9-style gate.

## 3. Medium — network reconnaissance detail in cleartext

`REPORT.md` and the `scan-*.txt` snapshots disclose the operator's uplink SSID
(`<redacted-SSID>`), management/AP SSIDs, device and gateway BSSIDs/MACs, the admin-host
MAC/IP, and internal topology. These are **not credentials** and the PSKs are
correctly masked — but the set is useful for targeting/geolocation (an SSID +
BSSID is enough to geolocate via wardriving databases) and identifies the
operator's own network. CWE-200.

**Remediation:** decide whether these artifacts belong in a shared repo. If yes,
consider redacting the uplink SSID and gateway/admin MACs, or keep scans local
(ignore them per #2). Lower priority than #1–#2.

## 4. Low — committed build artifacts

`mcp-server/__pycache__/*.pyc` are compiled bytecode (Python 3.12, i.e. the dev
PC — the device runs 3.9). No secrets, but they're noise and shouldn't be
tracked. Covered by the `.gitignore` in #2.

## 5. Info — placeholder/fixture tokens (no action)

`mcp-server/README.md` (`supersecrettoken`) and `smoke_test.py`
(`smoketest-token-0123456789`) are illustrative/test-only values, not real
credentials. Acceptable. (Optional nicety: have the smoke test generate a random
token via `secrets.token_urlsafe` so no literal lives in source at all.)

---

## What's already done right (keep it)

- **Server auth:** bearer token compared with `hmac.compare_digest` (constant-time,
  no timing oracle); token loaded from a root-only mode-600 file, never hard-coded.
- **No token leakage:** `mcpd.py` logging (`log_message`) emits only the request
  line, never headers/body/token; FATAL messages print the token *path*, not value.
- **No shell injection surface:** all exec paths use `subprocess` with **argument
  lists**, no `shell=True`, no `eval`/`exec`/`os.system`; binary allowlist +
  typed args.
- **Masking works:** `scan.sh` masks `key/password/psk/wpa_passphrase/secret/
  priv_key/identity`; verified that no PSK, token, or private-key value leaked
  into any committed `scan-*.txt` or `impl-log-*.txt`.
- **Secrets kept off-repo by design:** device secrets (`/etc/mcpd/token`, TLS
  key) live only on the device at mode 600, re-deployable from source.

## Suggested SSDLC follow-ups

1. Add the `.gitignore` **before** first commit (#2) — highest leverage.
2. Encrypt/relocate the backup and rotate the exposed keys (#1).
3. Add a secret-scanning pre-commit hook (gitleaks) as a repeatable gate.
4. Document a "redacted backup only" rule in `AGENTS.md`/constitution so the
   human-approval gate is backed by a technical control.
