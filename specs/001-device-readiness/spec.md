# 001 — Device Readiness: Inventory & Tool/Footprint Upgrades

- **Status:** Implemented & verified (2026-11-24)
- **Owner:** operator (reviewer) + Sonnet subagent (implementer)
- **Governing principles:** [`../constitution.md`](../constitution.md)
- **Evidence:** [`../../wp-upgrades-2026.md`](../../wp-upgrades-2026.md), [`../../REPORT.md`](../../REPORT.md), `scan-*.txt`

## 1. Summary
Before the Pineapple can be driven by AI agents, the operator must (a) have a
trustworthy, read-only inventory of what is on the device, and (b) ensure the
pentest tools agents will need are actually installed, while removing dead weight
that wastes the device's small storage/RAM. This feature covers the safe
discovery scan and the first round of package changes.

## 2. Goals
- Produce a complete, current inventory of installed packages/tools, running
  processes, network interfaces/addresses, radios, and installed Wi-Fi tooling —
  **without modifying the device**.
- Install the missing, compatible Wi-Fi tools from the package sources already
  configured on the device.
- Reclaim resources by removing packages that are unused on this device.
- Leave the device stable, with every change reversible and documented.

## 3. Non-goals
- No new package sources, no Entware, no firmware reflash, no compiler. (See
  Constitution Art. III.)
- No network/wireless/firewall reconfiguration.
- No MCP server (that is feature [002](../002-mcp-server/)).
- No execution of offensive tooling as part of discovery.

## 4. Users & stories
- **As the operator**, I want a read-only inventory so that I can reason about the
  device's state and plan changes without risk.
- **As the operator**, I want the standard Wi-Fi recon/attack/analysis tools
  present so that agents (feature 002) have real capabilities to call.
- **As the operator**, I want unused bulk removed so that the device's limited
  flash and ~148 MB RAM are available for the tools and the MCP server.

## 5. Requirements & acceptance criteria (EARS)

### R1 — Read-only discovery
- **AC-001.1** — The inventory process shall make no modification to the device
  (no files written to the device, no package operations, no execution of pentest
  tools, no `pip`).
- **AC-001.2** — When the inventory runs, the system shall collect platform,
  package, process, network-interface/address, radio, and Wi-Fi-tool information
  in a single read-only pass.
- **AC-001.3** — Where a collected config contains secrets (keys/passwords), the
  system shall mask those values in the saved output.
- **AC-001.4** — The inventory output shall be saved in the repo, not on the
  device.

### R2 — Install missing compatible tools
- **AC-001.5** — The system shall install the agreed Wi-Fi tools (mdk4, reaver +
  wash, pixiewps, nmap, scapy, horst, wavemon, arp-scan) using only package
  sources already configured on the device.
- **AC-001.6** — If a requested tool is unavailable from the existing sources,
  then the system shall stop and report rather than add a new source.
- **AC-001.7** — When installation completes, each newly installed tool shall be
  present and invocable on the device.

### R3 — Remove unused bulk
- **AC-001.8** — The system shall remove the unused container stack (docker,
  containerd, runc, libseccomp) and shall clear the lingering zombie process.
- **AC-001.9** — When removal completes, the device's overlay storage usage shall
  be measurably reduced and no depended-upon package shall be broken.

### R4 — Stability & reversibility
- **AC-001.10** — While changes are applied, the system shall take a configuration
  backup first and record every command and its result.
- **AC-001.11** — If any step errors, then the system shall stop and report for
  triage (no blind retry).
- **AC-001.12** — When all changes complete, an independent before/after review
  shall confirm only the intended deltas, and the result shall be recorded as
  SUCCESS/UNSUCCESSFUL per change.

## 6. Constraints
- Device package manager is `opkg`; feeds already configured (OpenWrt 21.02 base/
  packages/routing + Hak5 `mk7_community`/`mk7_kmods`). No alternative manager.
- MIPS `mipsel_24kc`, soft-float; packages must match this ABI.
- Access is SSH key-based from a Windows PC; remote scripts are streamed over
  stdin (never stored on the device).

## 7. Acceptance result (2026-11-24)
All criteria **SUCCESS**. 8 tools (27 packages incl. deps, ≈6 MB) installed;
docker stack removed (overlay 178 MB → 49.5 MB, ≈129 MB freed); zombie cleared;
config backed up; before/after diff clean. Full evidence in
[`../../wp-upgrades-2026.md`](../../wp-upgrades-2026.md) §9 and
[`../../REPORT.md`](../../REPORT.md).

## 8. Change log
| Date | Change |
|---|---|
| 2026-11-24 | Spec captured retrospectively from the executed, verified upgrades work. Status: Implemented & verified. |
