#!/usr/bin/env python3
"""Read-only guard against an unintended profile, toolchain or package expansion."""
import pathlib, sys
def require(condition, message):
    if not condition:
        raise SystemExit(message)

cfg = {}
for line in pathlib.Path(sys.argv[1]).read_text().splitlines():
    if line.startswith('CONFIG_') and '=' in line:
        key, value = line.split('=', 1)
        cfg[key] = value
expected = 'CONFIG_TARGET_realtek_rtl838x_DEVICE_hpe_1920-24g-poe-180w'
selected = [k for k, v in cfg.items() if v == 'y' and k.startswith('CONFIG_TARGET_') and '_DEVICE_' in k and not k.startswith('CONFIG_TARGET_DEVICE_')]
require(selected == [expected], 'Wrong or multiple hardware profiles')
for flag in ['TARGET_ROOTFS_INITRAMFS', 'TARGET_ROOTFS_SQUASHFS', 'EXTERNAL_TOOLCHAIN', 'SIGNED_PACKAGES', 'SIGNATURE_CHECK', 'IMAGEOPT', 'VERSIONOPT']:
    require(cfg.get('CONFIG_' + flag) == 'y', 'Missing required build mode: ' + flag)
for key, value in {'VERSION_DIST':'OpenWrt', 'VERSION_NUMBER':'25.12.6', 'VERSION_CODE':'r33311-981c978eff'}.items():
    require(cfg.get('CONFIG_' + key) == '"' + value + '"', 'Wrong release metadata: ' + key)
require(cfg.get('CONFIG_NEED_TOOLCHAIN') != 'y', 'Full toolchain construction unexpectedly selected')
require(cfg.get('CONFIG_USE_LLVM_BUILD') != 'y', 'Unexpected LLVM construction')
for package in ['ustp', 'realtek-poe', 'kmod-hwmon-gpiofan', 'dropbear', 'uhttpd', 'uhttpd-mod-ubus', 'uhttpd-mod-ucode', 'px5g-mbedtls', 'luci-base', 'luci-mod-admin-full', 'luci-theme-bootstrap', 'ip-full', 'ip-bridge', 'tcpdump-mini', 'logd', 'mtd', 'openssh-sftp-server']:
    require(cfg.get('CONFIG_PACKAGE_' + package) == 'y', 'Required package absent: ' + package)
for package in ['firewall4', 'luci-app-firewall', 'dnsmasq', 'odhcpd', 'odhcpd-ipv6only', 'ppp', 'owut', 'luci-app-attendedsysupgrade']:
    require(cfg.get('CONFIG_PACKAGE_' + package) != 'y', 'Unexpected appliance package: ' + package)
for flag in ['LEGACY_COMPAT', 'SVR_AGENTFWD', 'SVR_REMOTETCPFWD', 'SVR_LOCALTCPFWD', 'SVR_LOCALSTREAMFWD', 'X11FWD']:
    require(cfg.get('CONFIG_DROPBEAR_' + flag) != 'y', 'Unexpected SSH feature: ' + flag)
print('Exact profile, external toolchain, required packages and exclusion guards: PASS')
