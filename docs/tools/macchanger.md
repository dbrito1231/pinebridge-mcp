# macchanger

## Purpose

`macchanger` views and spoofs a network interface's MAC (hardware) address — show the current/permanent address, set a fully random one, set a random address from the same or a different vendor, set a specific address, or restore the original burned-in address. Used on the Pineapple to change the apparent hardware identity of a wireless interface (e.g. to evade MAC-based lockouts/filters or avoid leaking the device's real OUI). Device version: 1.7.0.

## Synopsis

```
macchanger [options] <device>
```

## Key options

| Flag | Argument | Description |
|---|---|---|
| `-h`, `--help` | — | Show help summary |
| `-V`, `--version` | — | Show program version |
| `-s`, `--show` | — | Display the current MAC address (default action when no other option is given) |
| `-e`, `--ending` | — | Randomize only the device-specific bytes, keeping the vendor (OUI) bytes unchanged |
| `-a`, `--another` | — | Set a random MAC address from the **same** vendor as the current one |
| `-A` | — | Set a random MAC address from **any** vendor |
| `-r`, `--random` | — | Set a fully random MAC address |
| `-p`, `--permanent` | — | Restore the original, permanent (burned-in) hardware MAC address |
| `-l`, `--list[=keyword]` | keyword (optional) | List known vendor OUIs, optionally filtered to those matching `keyword` |
| `-b`, `--bia` | — | When setting a fully random MAC, make it look like a genuine burned-in address (otherwise the locally-administered bit is set, marking it as software-assigned) |
| `-m`, `--mac` | XX:XX:XX:XX:XX:XX | Set a specific, user-chosen MAC address |

## Common usage examples

```
macchanger -s wlan1
```
Show the current MAC address of `wlan1` (and typically its permanent/vendor info).

```
macchanger -r wlan1
```
Set a fully random MAC address on `wlan1`.

```
macchanger -A wlan1
```
Set a random MAC address from a randomly chosen (any) vendor on `wlan1` — the example given in the upstream man page.

```
macchanger -a wlan1
```
Set a random MAC address but keep the same vendor (OUI) as the current address — useful to blend in with the device's real hardware class.

```
macchanger -m 00:11:22:33:44:55 wlan1
```
Set a specific, chosen MAC address on `wlan1`.

```
macchanger -p wlan1
```
Restore `wlan1` to its original, permanent factory MAC address.

## Dangerous / disruptive flags

- **Every "set" flag (`-e`, `-a`, `-A`, `-r`, `-m`, `-p`) changes device/network identity state.** Changing an interface's MAC while it is up can drop existing associations/connections on that interface and will typically require bringing the interface down and back up (`ip link set <dev> down/up`) around the change on most drivers.
- Changing the MAC of an interface that is actively in monitor mode and in use by `hcxdumptool`/`reaver`/`wash` will disrupt that tool's capture/attack session.
- `-p`/`--permanent` reverts any spoofing, which itself is a state change if other tooling or the operator expects the spoofed address to persist.

There is no flag that transmits traffic, deauthenticates, or injects packets — macchanger's only effect is on the local interface's configured MAC address.

## Output

- `-s`/default: prints the interface's current MAC address (and typically the permanent/hardware MAC and detected vendor, in the classic `macchanger` output style: "Current MAC", "Permanent MAC", "New MAC" lines).
- Any "set" operation (`-e`/`-a`/`-A`/`-r`/`-m`/`-p`) prints the old and new MAC addresses, and the vendor name resolved for each (when known from the local vendor database), to stdout.
- `-l`/`--list`: prints a plain-text list of `OUI    Vendor Name` lines to stdout, one per known vendor, optionally filtered by keyword.
- Exit status is non-zero on failure (e.g. invalid device, insufficient privileges, interface busy).

## Notes for this device

- Device version: macchanger **1.7.0**.
- Apply MAC changes to the **underlying radio interface** (e.g. `wlan1`/`wlan3`) before or after switching it into monitor mode, not to the derived `wlan1mon`/`wlan3mon` pseudo-interface name itself — behavior of changing a monitor-mode virtual interface's MAC varies by driver on MIPS/mt76/Atheros chipsets, so test on the device.
- The interface generally needs to be brought down (`ip link set <iface> down`) before macchanger can change its MAC, and back up afterward; some OpenWrt network managers (netifd) may reassert or reset interface state, so changes may need to be re-applied after certain network restarts.
- Spoofing the Pineapple's own wireless MAC is primarily useful for operational/anti-fingerprinting purposes (e.g. to avoid a known Hak5 OUI appearing in `wash`/`hcxdumptool` victim-side logs) rather than as an attack primitive itself.

## Sources

- https://www.gnu.org/software/macchanger/ (redirects to project page)
- https://raw.githubusercontent.com/alobbs/macchanger/master/macchanger.1
- https://github.com/alobbs/macchanger
