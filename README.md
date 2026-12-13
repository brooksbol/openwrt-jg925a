# OpenWrt for the HP JG925A

A purpose-built OpenWrt switching-appliance recipe for the **HPE OfficeConnect 1920 24G PoE+ 180W / HP JG925A**, using the official `hpe_1920-24g-poe-180w` hardware profile and pinned OpenWrt 25.12.6 sources. This is a community build, not an HPE or OpenWrt release.

It keeps upstream Realtek DSA switching, Dropbear, LuCI HTTPS, `ustpd` RSTP, PoE management and Linux diagnostics. It omits DHCP-server, NAT/firewall and wireless/router application packages. The hardware drivers and spanning-tree implementation are upstream; the only core patch normalizes an image-packaging timestamp.

The reusable corrections are:

- Correct PoE channel labels by reversing each bank of eight channels.
- Conservative automatic fan regulation using the existing gpio-fan hwmon interface.
- Physical PoE indicators mirrored through the existing RTL838x LED debugfs interface.
- Management-address-only HTTP-to-HTTPS navigation, then the native LuCI root page.
- Fixed build inputs, guarded source/feed identity, normalized package timestamps and repeatable image packaging.

See [fix details and limitations](docs/FIXES.md), [building](docs/BUILDING.md), [installation and recovery](docs/INSTALLATION-RECOVERY.md), and [validation](docs/VALIDATION.md).

## Image behavior

**The public images are serial-provisioning images.** They contain loopback-only network configuration, no authorized SSH keys, no password, no certificate, and no network management listener. PoE, time synchronization and the LED mirror remain disabled until the operator provisions them. Fan control starts conservatively; unavailable PoE status selects high cooling.

Use a serial console and prepare your own management/VLAN/RSTP configuration before attaching production links. There is no factory default network login. These images do not contain any deployment's configuration and are not a drop-in replacement for Comware. A clean install can reset port isolation; disconnect dedicated transit or separate-VLAN links until their membership and upstream boundaries are verified.

Permanent installation replaces the Comware firmware filesystem, including its backup image and configuration files. A retained Comware boot-image name is not a rollback mechanism after flashing. Preserve and verify your own complete stock firmware-partition snapshot and recovery artifacts first.

## Project status

The device-specific corrections have been exercised on an actual JG925A, including permanent OpenWrt boot, PoE delivery, physical indicator observation, fan stop/restart behavior, modern key SSH and browser administration. This does not certify every PoE output, full-load thermal behavior, or every SFP module. The whole public image requires separate offline checks; see the release's validation record for its exact qualification. No throughput number from a Wi-Fi internet test is presented as an ASIC forwarding benchmark.

Source and documentation were developed with AI assistance and independent agent review; physical observations were made by the operator. There is no warranty or claimed vendor certification. Contributions should remain small and upstream-oriented. This repository does not imply acceptance by upstream OpenWrt.

Original project code is GPL-2.0-only; bundled software retains its own licenses. See [LICENSE](LICENSE) and [source availability](docs/SOURCES.md).
