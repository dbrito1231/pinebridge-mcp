# 001 — Tasks: Device Readiness

- **Spec:** [`spec.md`](spec.md) · **Plan:** [`plan.md`](plan.md)
- **Status:** all tasks complete & verified (2026-11-24)
- Each task lists the acceptance criteria it satisfies and the evidence.

## Phase A — Read-only scan (R1)
- [x] **T-001.1** Write `SCAN_PLAN.md` and the read-only `scan.sh` (5 sections,
  secrets masked, `sh -n` clean). → AC-001.2, AC-001.3
- [x] **T-001.2** Stream `scan.sh` over SSH stdin; save `scan-20261124-141640.txt`
  (baseline) in the repo. Device unmodified. → AC-001.1, AC-001.4
- [x] **T-001.3** Produce `REPORT.md` from the scan (platform, packages, processes,
  network, radios, Wi-Fi tools). → AC-001.2

## Phase B — Plan the change set (R2/R3)
- [x] **T-001.4** Write `wp-upgrades-2026.md` (placeholder → populated): Change A
  install list, Change B removals; open questions resolved (scapy enough; nmap;
  kismet dropped). Not implemented until approved. → Constitution Art. I.2
- [x] **T-001.5** Pre-compute dependency closure & footprint offline
  (`scratchpad/resolve.py`). → AC-001.5 (planning)

## Phase C — Implement (delegated to Sonnet subagent)
- [x] **T-001.6** Take config backup → `backups/backup-2026-11-24.tar.gz`
  (sensitive). Capture `scan-before-impl.txt`. → AC-001.10
- [x] **T-001.7** Change A: `opkg update` + install mdk4, reaver(+wash), pixiewps,
  nmap, scapy, horst, wavemon, arp-scan from existing feeds. → AC-001.5, AC-001.7
- [x] **T-001.8** Change B: remove docker, containerd, runc, libseccomp; clear the
  zombie via `pineapple` service restart. → AC-001.8
- [x] **T-001.9** Log every command → `impl-log-20261124.txt`; stop-on-block.
  → AC-001.10, AC-001.11

## Phase D — Independent verification (reviewer)
- [x] **T-001.10** Capture `scan-after-impl.txt`; diff before/after; confirm the 8
  tools present, docker stack gone (overlay 178 → 49.5 MB), 0 zombies, nothing
  else changed. → AC-001.9, AC-001.12
- [x] **T-001.11** Record SUCCESS/UNSUCCESSFUL per change in `wp-upgrades-2026.md`
  §9; update `REPORT.md` to post-change state. → AC-001.12

## Traceability
| AC | Task(s) | Evidence |
|---|---|---|
| 001.1–001.4 | T-001.1–T-001.3 | `scan.sh`, `scan-20261124-141640.txt`, `REPORT.md` |
| 001.5–001.7 | T-001.4, T-001.7 | `wp-upgrades-2026.md` §Change A, `impl-log-20261124.txt` |
| 001.8–001.9 | T-001.8, T-001.10 | `wp-upgrades-2026.md` §Change B, before/after scans |
| 001.10–001.12 | T-001.6, T-001.9–T-001.11 | backup archive, impl log, `wp-upgrades-2026.md` §9 |
