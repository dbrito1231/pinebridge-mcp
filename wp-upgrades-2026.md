# WiFi Pineapple Mark VII: Upgrades 2026

> **Status:** **Implemented 2026-11-24. Review result: SUCCESS** (see §9). One manual check is still open: the nmap module in the web UI.
> **Device:** root@192.168.68.50 (`mk7`), OpenWrt 21.02.1 (mipsel_24kc), Pineapple firmware (Hak5 feed `mk7/stable/2.1.0`)
> **Baseline:** [REPORT.md](REPORT.md) and [scan-20261124-141640.txt](scan-20261124-141640.txt) (read-only scan, 24 Nov 2026)

## 1. Goals
1. Add the Wi-Fi assessment tools that are missing but can be installed from the package sources already configured on the device.
2. Remove the unused Docker packages and clear the zombie process.

## 2. Scope
### In scope
- Change A: install the tools in §3A using `opkg`, **only** from the sources already in `/etc/opkg/distfeeds.conf` and `customfeeds.conf`.
- Change B: remove `docker`, `containerd` and `runc` (plus any dependencies left unused), and clear zombie PID 8006.

### Out of scope (for now)
- Entware or any new package sources
- Firmware upgrades, kernel or kernel-module changes
- `opkg upgrade` of packages that are already installed
- Firewall or exposure changes (SSH and the web UI on the uplink), and the boot settings for autossh and cc-client
- Tools that aren't packaged for this CPU: hashcat, wifite, bettercap, eaphammer, etc. (REPORT.md §7)
- kismet (any version): excluded because of the RAM risk on a 247 MB device
- python3-pip: not needed, scapy is enough
- nmap-full: plain `nmap` is enough

## 3. Proposed changes
| # | Change | Reason | Risk | Reversible? | Status |
|---|---|---|---|---|---|
| A | Install missing compatible tools (27 new packages, about 6 MB) | Fill gaps found in the scan; the nmap UI module currently has no `nmap` binary to run | Low–medium (see §3A risks) | Yes: `opkg remove` | Done |
| B1 | Remove docker, containerd, runc | Docker can't run as installed (no `dockerd` package and no init script), so these only take up overlay space | Low | Yes: reinstall from the Hak5/OpenWrt sources | Done |
| B2 | Clear zombie PID 8006 | Leftover process held by the Pineapple backend | Low (the web UI restarts briefly) | N/A | Done |

### 3A. Tools to install
Dependencies were worked out offline against the device's sources on 24 Nov 2026. Nothing is missing.

| Package | Source | Version | New pkgs (incl. deps) | Approx. size | Purpose |
|---|---|---|---|---|---|
| mdk4 | mk7_community (Hak5) | 4.1-2 | 1 | 0.1 MB | Deauth/beacon/auth flood testing |
| reaver | 2102_packages | 1.6.6-1 | 1 | 0.3 MB | WPS PIN attack (wash is expected to be in the same package) |
| pixiewps | 2102_packages | 1.4.2-2 | 1 | <0.1 MB | Offline Pixie Dust WPS attack |
| nmap | 2102_packages | 7.80-3 | 1 | 2.2 MB | Network scanning (used by the Pineapple nmap module) |
| scapy | 2102_packages | 2.4.4-1 | 20 | 3.2 MB | Packet crafting (pulls in full `python3`) |
| horst | 2102_packages | 5.1-3 | 1 | <0.1 MB | Lightweight 802.11 analyser |
| wavemon | 2102_packages | 0.9.2-1 | 1 | <0.1 MB | Wireless link monitor |
| arp-scan | 2102_packages | 1.9.7-1 | 1 | <0.1 MB | LAN host discovery |

New dependencies that come with them (19): libdb47, libgdbm, python3 (meta) and 16 python3-* modules. All of these come from scapy; the other tools need nothing new.

**Risks**
- The rebuilt 21.02 packages (e.g. hostapd -41 against the installed -35) must not replace the firmware's versions. Install only the named packages and never run `opkg upgrade`.
- Installing the full `python3` metapackage adds stdlib modules next to the existing `python3-light`. This is expected to be harmless for the Pineapple modules, but they get tested in §6.

### 3B. Docker removal and zombie
- Installed: `docker` 20.10.17-1 (CLI), `containerd` 1.6.6-1 and `runc` 1.1.2-1. No `dockerd` package, no init script, and nothing running.
- Possible orphan after removal: `libseccomp` (a runc dependency). Remove it only if `opkg whatdepends` shows nothing else uses it.
- If these packages turn out to live in `/rom` (the read-only firmware image), removing them **frees no space**; OpenWrt only hides them. In that case B1 is skipped.
- Zombie PID 8006 (`[sh] <defunct>`) belongs to the Pineapple backend (PID 3551, under procd). A zombie can't be killed directly. It goes away when its parent collects it or exits, so the fix is to restart the `pineapple` service.

## 4. Pre-change checklist
- [ ] Run `scan.sh` again and keep the output as the "before" snapshot
- [ ] Back up the config: `sysupgrade -b /tmp/backup-$(date +%F).tar.gz`, copy it off the device with `scp`, then delete the copy on the device
- [ ] Confirm overlay free space (1.5 GB at baseline; about 6 MB needed) and RAM headroom
- [ ] Read-only pre-checks for B:
  - `ls -l /rom/usr/bin/docker* /rom/usr/bin/containerd* /rom/usr/sbin/runc 2>/dev/null`: should list nothing (the files are on the overlay, not in /rom)
  - `opkg whatdepends docker containerd runc libseccomp`: should show no dependents besides each other
  - `ps -o pid,ppid,stat,args | grep -E 'Z|3551'`: confirm PID 8006's parent is still 3551
  - `du -sh /usr/bin/docker* /usr/bin/containerd* /usr/sbin/runc` (or wherever they are): space expected back
- [ ] Agree on a maintenance window. The web UI restarts in B2, and `opkg update` needs the uplink.

## 5. Implementation steps
_Run in order over SSH, one step at a time, and check after each one (§6). Don't run these until the plan is approved._

**Step 0: refresh the package lists**
```sh
opkg update
```

**Step 1 (A): install the tools**, in small groups so a failure is easy to isolate
```sh
opkg install mdk4 reaver pixiewps horst wavemon arp-scan
opkg install nmap
opkg install scapy
```
- Check that no `Upgrading ...` lines appear for packages that were already installed. Stop if they do.

**Step 2 (B1): remove Docker** (only if the §4 pre-checks pass)
```sh
opkg remove docker containerd runc
opkg remove libseccomp   # only if whatdepends showed no other users
```

**Step 3 (B2): clear the zombie**
```sh
/etc/init.d/pineapple restart
```

## 6. Verification
| After | Check | Expected |
|---|---|---|
| Step 1 | `command -v mdk4 reaver wash pixiewps nmap horst wavemon arp-scan` | All found |
| Step 1 | `python3 -c "import scapy.all"` | No errors |
| Step 1 | Open the nmap module in the Pineapple UI and run a scan against 172.16.42.0/24 | The scan runs |
| Step 1 | `free`, `df -h /overlay` | Memory unchanged at idle; about 6 MB more used on the overlay |
| Step 2 | `opkg list-installed \| grep -E 'docker\|containerd\|runc'` | No output |
| Step 2 | `df -h /overlay` | Space freed |
| Step 3 | `ps \| grep defunct` | No zombies |
| Step 3 | Web UI on :1471, PineAP, the APs (`Free Wifi`, `WPDB`) and the wlan2 uplink | All working |
| End | Rerun `scan.sh` and compare with the baseline | Only the intended differences |

## 7. Rollback
| Change | Rollback |
|---|---|
| A | `opkg remove <package>` per tool, then `opkg remove --autoremove` for the dependencies it pulled in |
| B1 | `opkg install docker containerd runc` (sources permitting) |
| B2 | Nothing to undo. If the UI doesn't come back: `/etc/init.d/pineapple start`, then reboot if needed |
| Everything | Restore the config backup with `sysupgrade -r <backup>`. Last resort: factory reset and reflash the Pineapple firmware |

## 8. Decisions
| Question | Decision |
|---|---|
| pip on the device, or scapy only? | Scapy only; pip is dropped |
| `nmap` or `nmap-full`? | Plain `nmap` 7.80 (2.2 MB) |
| kismet? | Excluded (RAM risk) |

No open questions remain.

## 9. Post-implementation review (2026-11-24)
This review is independent of the subagent's report. It is based on [impl-log-20261124.txt](impl-log-20261124.txt), [scan-before-impl.txt](scan-before-impl.txt), [scan-after-impl.txt](scan-after-impl.txt) and one read-only SSH check.

| Change | Verdict | Evidence |
|---|---|---|
| Pre-checks + backup | **SUCCESS** | `backups/backup-2026-11-24.tar.gz` (8.7 KB) lists cleanly and the device copy was deleted. Docker files weren't in /rom; nothing else depended on them; zombie parent confirmed as 3551 |
| Step 0 `opkg update` | **SUCCESS** | All 5 feeds updated |
| A: tool installs | **SUCCESS** | Package diff: exactly the 27 planned packages added (8 tools + 19 scapy deps); **no pre-existing package changed version**; no `Upgrading` lines in any dry run or install. All 8 binaries (incl. `wash`) are on PATH; `import scapy.all` → 2.4.4 |
| B1: Docker removal | **SUCCESS** | docker, containerd, runc and libseccomp are gone; overlay usage dropped from 178.2 MB to 49.5 MB (about 129 MB freed) |
| B2: zombie | **SUCCESS** | 0 defunct processes; `pineapple` restarted (PID 18898) and listening on :1471 |
| No collateral changes | **SUCCESS** | Network/wireless/dhcp/firewall configs and cron are identical. IPs unchanged (192.168.68.50/22, 172.16.42.1/24); `Free Wifi` and `WPDB` APs up; wlan2 on `<redacted-SSID>`; monitor interfaces intact. pineapd, hostapd, wpa_supplicant, dnsmasq, sshd and both UI modules are running. MemAvailable went from 143 MB to 148 MB |

Notes:
- The `horst` package added an `S94horst` boot entry. It is **inert**: `/etc/config/horst` has `option disabled 1`, so the service exits at boot, and horst isn't running.
- The four `exit code: 1` lines in the log are expected. Each is a check that correctly found nothing.
- The udhcpc restart on wlan2 (PID 401 → 14115) happened at 14:44, **before** implementation started (15:36), so this work didn't cause it.
- opkg noted that the optional `arp-scan-database` package isn't installed, so arp-scan won't show vendor names. It wasn't installed because it isn't in the plan.
- **Not verified:** the nmap module test in the web UI (manual, §6).
- The backup archive contains the SSH host private keys and Wi-Fi keys. Keep `backups/` private.

## Change log
| Date | Change | By |
|---|---|---|
| 2026-11-24 | Placeholder created | |
| 2026-11-24 | Added change A (tool installs) and change B (Docker removal, zombie); not implemented | |
| 2026-11-24 | Removed kismet from change A (now 31 packages, about 8.5 MB) | |
| 2026-11-24 | Decisions: scapy without pip, plain nmap. Change A is now 27 packages, about 6 MB | |
| 2026-11-24 | Implemented by subagent; see impl-log-20261124.txt | subagent |
| 2026-11-24 | Independent review: all changes SUCCESS (§9) | reviewer |
