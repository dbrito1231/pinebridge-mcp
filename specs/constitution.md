# Project Constitution — WiFi Pineapple AI-Enablement

> The non-negotiable principles that govern every spec, plan, and change in this
> project. A spec, plan, or implementation that conflicts with the constitution
> is wrong by definition and must be revised. Amendments require an explicit,
> dated entry in the amendment log at the bottom of this file.

**Project:** Make a Hak5 WiFi Pineapple Mark VII (`root@192.168.68.50`) safely
operable by AI agents — able to inventory the device, run the installed Wi-Fi
tools, and read live device state — without destabilising it.

**Ratified:** 2026-11-24

---

## Article I — Safety of the device comes first
1. **Discovery is read-only.** Any investigation, inventory, or verification step
   must not modify the device. Reads are streamed over SSH; scripts are never
   written to the device for discovery; pentest tools are never *executed* during
   discovery; `pip`/package installs are never run during discovery.
2. **No change without explicit approval.** A plan is written and approved before
   anything on the device changes. "Create the plan" never implies "implement it."
3. **Least-destructive option.** Prefer archive/disable/reversible changes over
   deletion. Record how to revert every device change.
4. **Stop-on-block.** If any step is blocked, errors, is ambiguous, or would fall
   outside the approved plan, STOP, record what happened, and ask a human to
   triage. Never improvise a workaround or retry blindly.

## Article II — Spec-driven development
1. **Specs precede code.** Each feature is described by a `spec.md` (the *what* and
   *why*) before a `plan.md` (the *how*), before `tasks.md` (the *steps*). Code
   follows tasks.
2. **Separation of concerns.** `spec.md` contains no implementation detail;
   `plan.md` contains no unstated requirements. New requirements discovered during
   planning go back into the spec.
3. **Testable acceptance criteria.** Every requirement has acceptance criteria
   written in EARS notation (see `README.md`) that can be checked objectively.
4. **Specs are living and authoritative.** When reality and the spec diverge, one
   of them is fixed in the same change — never left inconsistent. Each spec carries
   a status and a change log.
5. **Docs-first gate.** For any feature that wraps or automates external tools, the
   per-tool reference documentation is produced and reviewed *before* the wrapping
   code is built.

## Article III — KISS / YAGNI
1. Build the simplest thing that satisfies the spec. No capability is added "in
   case" — only what an acceptance criterion requires.
2. Prefer the platform's existing facilities (stdlib, `opkg` feeds already
   configured, `procd`, `uci`) over new dependencies, new package sources, or
   compiled code.
3. One source of truth per fact. Generate derived artifacts (schemas, allowlists)
   from it rather than hand-maintaining copies.

## Article IV — Division of labour (builder / reviewer)
1. **Subagents do the work; the lead session reviews and gates.** Implementation
   (building, deploying) is delegated to subagents. The lead session never builds;
   it designs, gates between phases, and independently verifies.
2. **Model ceiling.** Subagents run on **Sonnet 5.5 or lower**. The reviewer may
   run higher.
3. **Verify, don't trust.** A subagent's report is a claim, not proof. The reviewer
   re-checks against the device, logs, and before/after snapshots before declaring
   any result SUCCESS.

## Article V — Security & privacy
1. **Secrets stay private.** Auth tokens, private keys, Wi-Fi keys, and config
   backups (which contain SSH host private keys) are never printed into shared
   logs, committed casually, or sent to any external service. The user's email and
   personal details are never sent off-box without explicit approval.
2. **Authenticated, encrypted control plane.** Any network service that can run
   device commands requires both transport encryption (TLS) and an auth secret,
   checked in constant time, enforced before any command dispatch — on every
   network it is reachable from.
3. **No shell.** Tool wrappers build argument lists and never invoke a shell;
   binaries are allow-listed and arguments are validated (shell-metacharacter / NUL
   rejection) before execution.
4. **Capability honesty.** Dangerous/transmitting capabilities (deauth, rogue AP,
   injection, WPS brute-force, arbitrary-script execution) are clearly labelled as
   such wherever they are exposed. Authorized testing only.

## Article VI — Repository, not device, is the home of artifacts
1. Documentation, specs, server source, and plans live **in this repository**, not
   on the Pineapple. The device holds only what must run there.
2. A firmware reflash wipes `/overlay`; every on-device artifact must be
   re-deployable from this repository by a scripted step.

---

## Amendment log
| Date | Amendment |
|---|---|
| 2026-11-24 | Constitution ratified. Captures the principles already in force across the scan, upgrades, and MCP-server work. |
