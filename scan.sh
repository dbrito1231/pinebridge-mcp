#!/bin/sh
# Read-only inventory scan. Streamed over SSH, never stored on the target:
#   ssh root@192.168.68.50 "sh -s" < scan.sh > scan-<timestamp>.txt
#
# Rules this script follows:
#   - Only reads/lists. No file is created or changed on the target
#     (the only redirect target is /dev/null).
#   - No package-index updates, installs, service changes, interface
#     changes, or active Wi-Fi scans.
#   - Pentest tools are never executed; versions come from the package DB.
#   - pip is not run (it can write a cache/self-check file); site-packages
#     directories are listed instead.
#   - Secrets in config files (keys/passwords) are masked in the output.
#   - POSIX sh / BusyBox compatible. Missing tools are skipped.

export LC_ALL=C
has() { command -v "$1" >/dev/null 2>&1; }
sec() { printf '\n\n===== %s =====\n' "$1"; }
show() { [ -r "$1" ] && { printf -- '--- %s ---\n' "$1"; cat "$1"; }; }
mask() { sed -E 's/((option|list)[[:space:]]+(key|password|psk|wpa_passphrase|secret|auth_secret|priv_key|identity)[^[:space:]]*[[:space:]]+).*/\1<masked>/I; s/^([[:space:]]*(wpa_passphrase|psk|password|key|secret)[[:space:]]*=).*/\1<masked>/I'; }

printf 'Scan of %s at %s\n' "$(hostname 2>/dev/null || cat /proc/sys/kernel/hostname)" "$(date 2>/dev/null)"

########## 1. Platform ##########
sec "1.1 Kernel / OS"
uname -a
show /etc/os-release
show /etc/openwrt_release
show /etc/openwrt_version
show /etc/pineapple/pineapple_version
show /etc/debian_version
show /etc/alpine-release
has busybox && busybox 2>&1 | head -n 1

sec "1.2 Hardware"
show /proc/cpuinfo
show /tmp/sysinfo/model
show /tmp/sysinfo/board_name
grep -E 'MemTotal|MemFree|MemAvailable|SwapTotal' /proc/meminfo

sec "1.3 Storage / mounts"
df -h 2>/dev/null || df
cat /proc/mounts

sec "1.4 Uptime / users"
uptime
id
has who && who

########## 2. Packages & tools ##########
sec "2.1 Package manager list"
if has opkg; then
  echo "[opkg]"; opkg list-installed
elif has dpkg-query; then
  echo "[dpkg]"; dpkg-query -W -f='${Package}\t${Version}\t${Status}\n'
elif has rpm; then
  echo "[rpm]"; rpm -qa
elif has apk; then
  echo "[apk]"; apk info -v
else
  echo "No known package manager found"
fi

sec "2.2 Python site-packages (listing only)"
for d in /usr/lib/python*/site-packages /usr/lib/python*/dist-packages \
         /usr/local/lib/python*/site-packages /usr/local/lib/python*/dist-packages; do
  [ -d "$d" ] && { echo "--- $d ---"; ls "$d"; }
done

sec "2.3 Executables on PATH"
echo "PATH=$PATH"
IFS_OLD=$IFS; IFS=:
for d in $PATH; do
  [ -d "$d" ] && { echo "--- $d ---"; ls "$d"; }
done
IFS=$IFS_OLD

sec "2.4 Extra tool locations (depth 2)"
for d in /opt /usr/local /root /pineapple /sd /mnt /etc/pineapple /usr/share/pineapple; do
  [ -d "$d" ] && { echo "--- $d ---"; find "$d" -maxdepth 2 2>/dev/null | head -n 500; }
done

sec "2.5 Services"
[ -d /etc/init.d ] && { echo "--- /etc/init.d ---"; ls /etc/init.d; }
[ -d /etc/rc.d ]   && { echo "--- /etc/rc.d (enabled) ---"; ls /etc/rc.d; }
has systemctl && systemctl list-units --type=service --all --no-pager

########## 3. Processes ##########
sec "3.1 Process list"
ps auxww 2>/dev/null || ps w

sec "3.2 Top snapshot"
has top && top -b -n 1 2>/dev/null | head -n 60

sec "3.3 Scheduled jobs"
show /etc/crontab
if [ -d /etc/crontabs ]; then for f in /etc/crontabs/*; do show "$f"; done; fi
if [ -d /var/spool/cron/crontabs ]; then for f in /var/spool/cron/crontabs/*; do show "$f"; done; fi
[ -d /etc/cron.d ] && ls -l /etc/cron.d

########## 4. Network ##########
sec "4.1 Interfaces & addresses"
if has ip; then
  ip -d link show
  ip addr show
else
  ifconfig -a
fi

sec "4.2 Routes / neighbours"
if has ip; then
  ip route show; ip -6 route show; ip neigh show
else
  route -n 2>/dev/null; arp -a 2>/dev/null
fi
show /etc/resolv.conf
show /tmp/resolv.conf.auto

sec "4.3 DHCP leases"
show /tmp/dhcp.leases
show /var/lib/misc/dnsmasq.leases

sec "4.4 Wireless devices"
has iw && { echo "--- iw dev ---"; iw dev; echo "--- iw phy ---"; iw phy; }
has iwconfig && iwconfig 2>&1
show /proc/net/wireless
for i in /sys/class/net/*; do
  n=${i##*/}
  drv=$(readlink "$i/device/driver" 2>/dev/null); drv=${drv##*/}
  mac=$(cat "$i/address" 2>/dev/null)
  st=$(cat "$i/operstate" 2>/dev/null)
  w=""; [ -d "$i/wireless" ] || [ -d "$i/phy80211" ] && w="wireless"
  printf '%-16s mac=%-18s state=%-8s driver=%-16s %s\n' "$n" "$mac" "$st" "${drv:--}" "$w"
done

sec "4.5 Buses / chipsets"
has lsusb && lsusb
has lspci && lspci
[ -r /sys/kernel/debug/usb/devices ] && cat /sys/kernel/debug/usb/devices
dmesg 2>/dev/null | grep -iE 'wlan|80211|phy[0-9]|usb .*(wireless|wifi|wlan)|ath|rt2800|mt76|rtl8' | tail -n 80

sec "4.6 Network config (secrets masked)"
for f in /etc/config/network /etc/config/wireless /etc/config/dhcp /etc/config/firewall \
         /etc/network/interfaces /etc/hostapd/hostapd.conf /etc/wpa_supplicant/wpa_supplicant.conf; do
  [ -r "$f" ] && { echo "--- $f ---"; mask < "$f"; }
done
for f in /var/run/hostapd*.conf /tmp/run/hostapd*.conf /var/run/wpa_supplicant*.conf; do
  [ -r "$f" ] && { echo "--- $f ---"; mask < "$f"; }
done

sec "4.7 Listening sockets"
if has netstat; then netstat -tulpn 2>/dev/null || netstat -tuln
elif has ss; then ss -tulpn
else cat /proc/net/tcp /proc/net/udp
fi

sec "4.8 Firewall (list only)"
has nft && nft list ruleset 2>/dev/null
# iptables only if the tables are already loaded (avoids module autoload)
if has iptables && [ -r /proc/net/ip_tables_names ] && [ -s /proc/net/ip_tables_names ]; then
  for t in $(cat /proc/net/ip_tables_names); do echo "--- table $t ---"; iptables -t "$t" -S; done
fi

########## 5. Wi-Fi pentest tools ##########
sec "5.1 Known Wi-Fi / pentest tools (presence only, not executed)"
TOOLS="aircrack-ng airodump-ng aireplay-ng airmon-ng airbase-ng airdecap-ng airdecloak-ng airserv-ng airtun-ng packetforge-ng besside-ng wesside-ng easside-ng
mdk3 mdk4 reaver wash bully pixiewps
hcxdumptool hcxpcapngtool hcxpcaptool hcxhashtool hcxpsktool hashcat john cowpatty asleap genpmk
wifite wifite2 airgeddon fluxion wifiphisher eaphammer wifipumpkin3 berate_ap create_ap
kismet kismet_server kismet_cap_linux_wifi bettercap
hostapd hostapd-mana hostapd-wpe hostapd_cli wpa_supplicant wpa_cli dnsmasq
pineap pineapd karma pineapple
tcpdump tshark dumpcap ettercap responder nmap masscan arpspoof dsniff sslstrip mitmproxy
macchanger iw iwconfig iwlist ethtool"
for t in $TOOLS; do
  p=$(command -v "$t" 2>/dev/null) && printf 'FOUND   %-24s %s\n' "$t" "$(ls -l "$p" 2>/dev/null | awk '{print $5" bytes "$NF}')"
done

sec "5.2 Matching packages (versions from package DB)"
PAT='aircrack|mdk|reaver|bully|pixiewps|hcx|hashcat|john|cowpatty|asleap|wifite|airgeddon|fluxion|wifiphisher|eaphammer|pumpkin|kismet|bettercap|hostapd|wpad|wpa-supplicant|wpa_supplicant|dnsmasq|pineap|karma|tcpdump|tshark|wireshark|ettercap|responder|nmap|masscan|dsniff|sslstrip|mitmproxy|macchanger|iw|wireless-tools|libpcap'
if has opkg; then opkg list-installed | grep -iE "$PAT"
elif has dpkg-query; then dpkg-query -W -f='${Package}\t${Version}\n' | grep -iE "$PAT"
elif has rpm; then rpm -qa | grep -iE "$PAT"
elif has apk; then apk info -v | grep -iE "$PAT"
fi

sec "5.3 Pineapple modules / payloads"
for d in /pineapple/modules /sd/modules /root/.pineapple /usr/share/pineapple /pineapple/api \
         /root/payloads /sd/payloads /etc/pineapple; do
  [ -d "$d" ] && { echo "--- $d ---"; ls -la "$d"; }
done

sec "5.4 Wireless kernel modules loaded"
if [ -r /proc/modules ]; then
  grep -iE '80211|ath|rt2|rt28|rt73|mt7|rtl|brcm|iwl|carl9170|rtw|8812|8814|88x|r8187' /proc/modules
fi

printf '\n\n===== END =====\n'
