# Read-only inventory scan — root@192.168.68.50

## Goal
Collect, without changing anything on the device:
1. Installed tools and packages
2. Running processes
3. Network interfaces, IP addresses, routes, listening sockets
4. Installed Wi-Fi pentesting tools

## Ground rules (read-only)
- **Nothing is written to the device.** The scan script is streamed over SSH on stdin (`ssh ... 'sh -s' < scan.sh`) and is never saved remotely. All output is redirected to a file on this Windows machine.
- **Only query/listing commands** — `cat`, `ls`, `ps`, `ip`, `ifconfig` (no args), `iw dev`, `iw ... info`, `opkg list-installed`, `dpkg-query -W`, `command -v`, etc.
- **Explicitly excluded:** package-index updates (`opkg update`, `apt update`), installing helper tools, starting/stopping services, bringing interfaces up/down, monitor-mode changes, and active Wi-Fi scans (`iw dev X scan`, `airodump-ng`) — these change radio or system state.
- Every command is guarded (`command -v X >/dev/null &&`) so missing tools are skipped silently instead of failing.
- **Unavoidable side effect:** the SSH login itself is recorded by the device (auth log, `lastlog`/`wtmp` if present). No other trace is left.

## Step 1 — Pre-flight (local only)
- Local OpenSSH client found at `C:\WINDOWS\System32\OpenSSH\ssh.exe`; keys present in `~\.ssh` (`id_ed25519`, `shuffle-lab`).
- Confirm which auth works with a no-op login: `ssh -o BatchMode=yes -o ConnectTimeout=5 root@192.168.68.50 true`.
  If key auth fails, you will log in interactively with the password yourself (I won't type passwords).
- Confirm/accept the host key fingerprint (it may already be in `known_hosts`).

## Step 2 — Identify the platform
`uname -a`, `/etc/os-release`, `/etc/openwrt_release`, `/proc/cpuinfo`, `/proc/meminfo`, `df -h`, `uptime`, BusyBox version.
This decides which package manager to query (the folder name suggests a Hak5 WiFi Pineapple, which is OpenWrt + `opkg`, but the script handles Debian/RPM/Alpine too).

## Step 3 — Installed tools & packages
- `opkg list-installed` / `dpkg-query -W` / `rpm -qa` / `apk info -v` (whichever exists)
- Python packages: `pip list` / `pip3 list` (read-only listing)
- Binaries on `$PATH`: `ls` of every `$PATH` directory
- Extra tool locations: `/opt`, `/usr/local`, `/root`, `/pineapple`, `/sd`, `/mnt` (listing only, depth-limited)
- Init/services: `ls /etc/init.d`, enabled services (`ls /etc/rc.d`), `systemctl list-units` if systemd

## Step 4 — Running processes
- `ps w` (BusyBox) or `ps auxww`
- One-shot `top -b -n 1` for CPU/mem snapshot
- Crontabs: `ls /etc/crontabs`, `cat /etc/crontabs/*`, `/etc/crontab`

## Step 5 — Network devices & addressing
- `ip -d link`, `ip addr`, `ip route`, `ip -6 route`, `ip neigh` (fallback: `ifconfig -a`, `route -n`, `arp -a`)
- Wireless hardware: `iw dev`, `iw phy` (capabilities, incl. monitor/AP support), `iwconfig`, `cat /proc/net/wireless`
- Per-interface driver/chipset: `ls -l /sys/class/net/*/device/driver`, `lsusb`, `lspci` if present, `dmesg | grep -iE 'wlan|80211|usb'`
- Config (read only): `/etc/config/network`, `/etc/config/wireless`, `/etc/config/dhcp` (OpenWrt), `/etc/resolv.conf`
- Listening sockets: `netstat -tulpn` or `ss -tulpn`
- Firewall view: `iptables -S` / `nft list ruleset` (list only)

## Step 6 — Wi-Fi pentesting tools
- `command -v` check for a known list: aircrack-ng suite (`aircrack-ng airodump-ng aireplay-ng airmon-ng airbase-ng airdecap-ng packetforge-ng`), `mdk3 mdk4`, `reaver bully wash`, `pixiewps`, `hcxdumptool hcxpcapngtool hcxtools`, `hashcat`, `wifite`, `kismet`, `bettercap`, `hostapd hostapd-mana hostapd-wpe`, `dnsmasq`, `karma`, `pineap`, `tcpdump tshark`, `nmap`, `ettercap`, `responder`, `macchanger`, `cowpatty`, `asleap`, `eaphammer`, `wifiphisher`, `fluxion`, `airgeddon`
- Version strings where the tool prints one without side effects (`--version` / `-V`)
- Package-manager grep of the Step 3 list for the same names
- Pineapple-specific: `ls /pineapple/modules`, `/sd/modules`, `/root/.pineapple` (if present)

## Step 7 — Collect & report (on this PC)
- Raw output saved to `C:\Users\dbadmin\Desktop\GitServ\pineapple\scan-<timestamp>.txt`, one clearly labelled section per command.
- I then summarise it into `REPORT.md`: platform, package count + notable packages, process list highlights, interface/IP table, Wi-Fi radios + capabilities, and a table of pentest tools found (name, path, version).

## Execution
Windows PowerShell 5.1 has no `<` input redirect and its `>` writes UTF-16, so the run goes through `cmd`:
```powershell
$ts = Get-Date -Format yyyyMMdd-HHmmss; cmd /c "ssh root@192.168.68.50 sh -s < scan.sh > scan-$ts.txt 2>&1"
```
`scan.sh` lives only on this PC (LF line endings, POSIX/BusyBox `sh`, syntax-checked with `sh -n`).

### Script decisions beyond the steps above
- Pentest tools are **never executed** (some, e.g. wifite, start scanning when run). Presence comes from `command -v`; versions come from the package database.
- `pip` is not run, because it can write a cache or self-check file. The script lists the site-packages folders instead.
- `iptables` runs only if its tables are already loaded, so no kernel modules get auto-loaded.
- Keys and passwords in `/etc/config/wireless`, hostapd and wpa_supplicant configs are masked as `<masked>` in the output.
