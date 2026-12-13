# Building

Use a case-sensitive Linux filesystem, the pinned `linux/amd64` builder and the verified official external GCC toolchain. The recipe produces both initramfs and squashfs/sysupgrade images; ImageBuilder alone does not satisfy this two-image requirement.

1. Inspect `firmware/INF-04/input-lock.json`, `feeds.lock`, `build.config` and the complete recipe. Obtain the external toolchain archive from the pinned official URL and verify its signed-release provenance and SHA256.
2. Build `firmware/INF-04/Dockerfile`. Its base is pinned; APT package resolution is not a promise of an identical future builder. The published build receipt identifies the actual builder digest. Keep production credentials and deployment configuration outside the build.
3. As the unprivileged builder, use a new owned workspace, mount the recipe read-only and run:

   ```sh
   cd /work
   /recipe/build.sh /recipe /toolchain/toolchain-mips_24kc_gcc-14.3.0_musl
   ```

   The workspace initially needs network access to fetch the exact pinned source and feeds. For a populated verified cache use `FEEDS_OFFLINE=1` and disable container networking. `JOBS=1` is suitable for a constrained host. The actual publication build uses a 1536 MiB container limit, equal swap limit, read-only container root, two CPU limit and no capabilities.
4. Artifacts are copied to `/work/artifacts`. Retain the full command/output log, resolved configuration, source hashes, package manifest, builder identity and both image hashes. Inspect the actual images with the included reader/native tools; do not infer image contents from `build.config` alone.
5. Repeat the build with unchanged inputs/cache/signer and compare both images byte-for-byte. A new signing key or dependency resolution can change bytes. Never publish a private signing key to make reproduction easier.

For an old cache constructed before the command-line epoch policy, preserve the previous outputs and regenerate target/package outputs before qualifying timestamps. Do not claim old cached APKs were normalized merely because the build command now has the option.

Optional `make-deployment-overlay.py` accepts operator-owned private inputs; its output is private deployment material and is not a public release artifact. The public release is built without that argument. The repository never supplies a site VLAN, management address or enrollment key.

The software profile intentionally has no firewall package. Isolation must come from correctly provisioned switch VLAN/CPU membership and management bindings; do not connect an unprovisioned image to production. IPv6 configuration needs the same explicit consideration as IPv4. Do not add DHCP, routing or a firewall role as part of this switch recipe.
