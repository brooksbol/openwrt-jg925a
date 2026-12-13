# Source, licensing and upstream work

The recipe is assembled from pinned upstream OpenWrt, package and LuCI commits in `firmware/INF-04/input-lock.json`. Original project additions are licensed GPL-2.0-only. Upstream files, packages, kernel, libraries and tools retain their respective copyright and license terms; the repository's license does not relicense them.

Release source material must include the recipe, exact core/feed sources, local packaging patch and applicable downloaded source archives. Do not archive an entire build workspace: it can contain the private package-signing key. Public verification keys and signed package indexes may be distributed; private keys may not.

No Comware image, stock firmware snapshot, proprietary executable/disassembly, personal configuration, private key, enrollment line or raw household photo is part of this publication. Comware restoration requires the operator's own lawful stock backups.

The LED implementation uses the already present OpenWrt debugfs interface and public Realtek register-field definitions. The project publishes its own implementation and hardware observation, not proprietary firmware code.

Potential upstream submissions should be focused: PoE mapping validation, model-specific cooling/indicator support, and the reproducible image-packaging correction. The package selection and provisioning policy can remain here without requiring an upstream fork. There is no custom kernel, PoE MCU protocol or spanning-tree implementation.

Upstream contribution is separate from publishing this repository. OpenWrt packages requires human review/approval of each submission, AI disclosure, and a human-added Developer Certificate of Origin sign-off. No tool-generated sign-off or autonomous upstream pull request will be submitted. Concrete drafts can be reviewed and signed by a human before submission.

References: https://github.com/openwrt/packages/blob/master/CONTRIBUTING.md and https://github.com/openwrt/packages/blob/master/AI_POLICY.md (read December 12, 2026).
