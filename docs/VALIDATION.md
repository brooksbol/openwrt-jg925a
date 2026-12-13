# Validation status

The source export is bound by SHA256 and original revision in `SOURCE-PROVENANCE.json`. The release must additionally carry exact image hashes, sizes, package inventory, build/source identity and offline check results.

Source qualification includes 28 post-install policy/provisioning tests and focused independent review. It covers missing/invalid fan inputs, discovery refusal, LED field encoding/status, valid management binding and no-mutation web provisioning refusal. Tests are not a simulated physical switch.

On the deployed private configuration, the operator observed permanent flash-backed boot, preserved VLANs and connectivity, PoE delivery, selected fan speed reduction, physical PoE indicator response, indicator stop-clear/restart-on, key-authenticated modern SSH and current-browser LuCI HTTPS. Service stop/restart and configuration backup checks passed. The public image is a fresh build without that private configuration.

Limitations: only the currently powered PoE outputs were physically corroborated; full 180 W load, every SFP/transceiver, sensor failure and destructive stock restoration were not tested. Hardware forwarding evidence and practical household behavior do not constitute a calibrated line-rate benchmark. Internet Wi-Fi measurements are not ASIC-only tests. Userspace control does not provide a hardware fail-safe against SIGKILL or kernel hangs.

The new public binary pair's offline and repeatability results will be recorded here before release. It has not itself been booted on hardware; do not infer whole-image hardware qualification from the individually deployed fixes.
