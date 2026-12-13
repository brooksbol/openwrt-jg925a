# Installation and Comware recovery

This is a manual, exact-model procedure. Keep instructions, firmware and checksums available offline. Stable power and an attended serial console are required for writes. The RJ45 console uses a compatible RS-232 adapter, not an Ethernet adapter or an assumed TTL pinout. Confirm the actual BootWare menu text and current baud rate rather than sending blind digits.

## Before any permanent write

- Verify exact JG925A / 180 W identity, firmware image hash, hardware profile and metadata compatibility. Never use forced compatibility (`sysupgrade -F`).
- Save native configuration, current firmware and BootWare settings privately. From a proven OpenWrt RAM boot, preserve a complete byte-for-byte snapshot of the **parent `firmware` MTD partition**, plus all named MTD partition backups. On the tested layout the parent is 0x01cf0000 = 30,343,168 bytes starting at 0x00300000. Discover the current `/proc/mtd`; never assume an MTD number.
- Retain two independently verified copies of the snapshot, a proven RAM recovery image, original R1121/R1108 firmware and native configuration files. Stock images alone are not a proven repair for a foreign firmware filesystem.
- Rehearse read-only recovery prerequisites: RAM boot, pinned SSH or serial access, `mtd` availability, sufficient RAM to stage the full snapshot, exact size/hash and verification against the still-stock parent partition. Protect credentials and backups outside this public repository.
- Capture verbatim BootWare serial parameters and the File Control listing. Some RAM-boot methods save persistent boot parameters. Record every change and its restoration.

## RAM trial

Prefer a nonpersistent initramfs trial first. The exact BootWare Serial **RAM load** item differs from its flash-download item: match menu text. `Input the File Name:` is a wrong-item tripwire; send nothing, because Enter can select a flash filename. A RAM transfer must not silently become a flash write.

On the tested board Linux uses 38400 baud. If a transfer is performed at 115200, the BootWare setting can persist; restore and verify the original rate before returning to stock. A transfer timeout is not permission to send arbitrary recovery bytes. Keep a fresh captured menu before selecting an action.

During trial, provision the operator's existing VLANs/PVIDs, spanning tree and management bindings over serial before reconnecting isolated links. Validate forwarding separately from management readiness; verify PoE mapping, thermal/fan behavior, SSH and HTTPS. A power-cycle returns from a RAM-only trial only while the stock filesystem/boot assignment remain intact.

## Permanent installation

After a successful trial and verified recovery prerequisites, use only the matching sysupgrade image. Native `sysupgrade -T` must pass for the exact operation. When installing from an initramfs root, do not assume normal configuration backup works: the tested release required a verified explicit configuration archive (`-f`) to carry configuration through the pivot. Check archive relative paths, owners, modes and exact configuration bytes privately; test the exact `-T -f` invocation before writing. Do not copy a different deployment's archive.

Capture serial output across the complete write/reboot; allow at least ten minutes for capture. If output is missing or the capture deadline expires, send nothing and **do not power-cycle while a flash write may still be active**. Re-establish passive serial capture and inspect actual completion evidence.

Inspect the BootWare File Control listing. If necessary, set the actual new `openwrt-kernel.bin` entry Main through native flag-only control, confirming the entry's size against the frozen image's VFS entry. Never select delete/format or assume an old file index. Verify persistent squashfs/JFFS2 boot and restored configuration before declaring success.

## Return to Comware after permanent installation

The saved R1108 name is no longer a live fallback: sysupgrade replaces the complete stock firmware filesystem. The preferred restoration path is:

1. Boot the **previously proven** initramfs through the serial RAM-load path.
2. Reconfirm the current parent `firmware` MTD name and exact 30,343,168-byte layout. Stage the original full stock snapshot in RAM and check its SHA256 against the protected receipt.
3. Write only that parent firmware partition using native `mtd write` with the explicitly discovered partition name. **Never write `bootware_*` or `factory`.** Do not invent offsets or flash a sysupgrade image as a stock snapshot.
4. Read back the complete parent and require a byte-exact hash match before rebooting.
5. Through a fresh BootWare File Control listing, restore R1121 Main and R1108 Backup flags if needed; the former Main flag may point at the OpenWrt filename. Restore the captured serial/boot parameters and boot stock.
6. Verify native version, boot assignments and configuration-file hashes, then VLANs, PoE and household connectivity.

The snapshot/layout/staging/verification prerequisites were exercised read-only. An end-to-end destructive Comware restoration was **not** performed. A format-and-serial-download reconstruction is a last resort with weaker proof and potential configuration loss, not the preferred rollback. Budget roughly 40–60 minutes for attended serial recovery, rather than assuming a quick reboot.
