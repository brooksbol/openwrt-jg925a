#!/bin/bash
# Build-host operation ONLY. Never connects to or installs firmware on a device.
set -euo pipefail
[ "$(uname -s)" = Linux ] || { echo "Use a Linux build host." >&2; exit 1; }
[ "$(id -u)" -ne 0 ] || { echo 'Run as the unprivileged builder user.' >&2; exit 1; }
recipe=${1:?usage: build.sh RECIPE_DIRECTORY TOOLCHAIN_DIRECTORY [PRIVATE_OVERLAY_DIRECTORY]}
toolchain=${2:?toolchain directory required}
recipe=$(realpath "$recipe")
toolchain=$(realpath "$toolchain")
private_overlay=${3:-}
variant=generic-staging
label=inf04-switch-v2-staging
if [ -n "$private_overlay" ]; then
    private_overlay=$(realpath "$private_overlay")
    variant=private-deployment
    label=inf04-switch-v2-deployment
fi
previous_variant=
if [ -f inf04-variant ]; then
    previous_variant=$(cat inf04-variant)
fi
if [ "$previous_variant" = private-deployment ] && [ "$variant" = generic-staging ]; then
    echo "Use a clean public workspace; never reuse private state for a generic image." >&2
    exit 1
fi
printf "%s\n" "$variant" > inf04-variant
core=981c978eff636fc7d81f0ed17b00e2a6317c949a
if [ -e source ] && [ ! -f inf04-work-owned ]; then
    echo "Existing source workspace is not marked as owned; stop." >&2
    exit 1
fi
if [ ! -d source/.git ]; then
    git init source
    git -C source remote add origin https://github.com/openwrt/openwrt.git
    git -C source fetch --depth 1 origin "$core"
    git -C source checkout --detach FETCH_HEAD
    touch inf04-work-owned
fi
cd source
[ "$(git rev-parse HEAD)" = "$core" ] || exit 1
python3 "$recipe/check-source.py" --apply
SOURCE_DATE_EPOCH=$(git show -s --format=%ct "$core")
export SOURCE_DATE_EPOCH
cp "$recipe/feeds.lock" feeds.conf
for feed in packages luci; do
    if [ -d "feeds/$feed/.git" ]; then
        feed_state=$(git -C "feeds/$feed" -c core.filemode=true --no-optional-locks status --porcelain --untracked-files=no)
        [ -z "$feed_state" ] || { echo "Feed index/worktree drift; stop." >&2; exit 1; }
    fi
done
check_feed_pins() {
    while read -r kind feed location; do
        [ "$kind" = src-git ] || { echo "Unexpected feed type." >&2; exit 1; }
        case "$feed" in packages|luci) ;; *) echo "Unexpected feed." >&2; exit 1;; esac
        expected=${location##*^}
        actual=$(git -C "feeds/$feed" rev-parse HEAD)
        [ "$actual" = "$expected" ] || { echo "Feed revision mismatch; stop." >&2; exit 1; }
        feed_state=$(git -C "feeds/$feed" -c core.filemode=true --no-optional-locks status --porcelain --untracked-files=no)
        [ -z "$feed_state" ] || { echo "Feed index/worktree drift; stop." >&2; exit 1; }
    done < "$recipe/feeds.lock"
}
if [ "${FEEDS_OFFLINE:-0}" = 1 ]; then
    check_feed_pins
    ./scripts/feeds update -i -a
else
    ./scripts/feeds update -a
fi
check_feed_pins
./scripts/feeds install luci-base luci-mod-admin-full luci-theme-bootstrap luci-proto-ipv6 luci-app-package-manager realtek-poe openssh-sftp-server
cp "$recipe/build.config" .config
./scripts/ext-toolchain.sh --toolchain "$toolchain" --overwrite-config --config realtek/rtl838x
# ext-toolchain selects the target, while this seed selects only our hardware.
cat "$recipe/build.config" >> .config
if [ -n "$private_overlay" ]; then
    cat "$private_overlay/preinit.config" >> .config
fi
make defconfig
python3 "$recipe/check-build-config.py" .config
./scripts/diffconfig.sh > ../resolved.config
if [ -d files ]; then
    [ -f ../inf04-files-owned ] || { echo "Existing overlay is not marked as owned; stop." >&2; exit 1; }
    rm -rf -- files
fi
mkdir -p files
touch ../inf04-files-owned
cp -a "$recipe/files/." files/
# These device-generic fixes contain no site configuration or credentials.
install -d -m 755 files/usr/sbin files/etc/init.d
install -m 755 "$recipe/post-install/fan-control.sh" files/usr/sbin/inf04-fan-control
install -m 755 "$recipe/post-install/inf04-fan.init" files/etc/init.d/inf04-fan
install -m 755 "$recipe/post-install/poe-led-control.sh" files/usr/sbin/inf04-poe-led-control
install -m 755 "$recipe/post-install/inf04-poe-led.init" files/etc/init.d/inf04-poe-led
install -m 755 "$recipe/post-install/root-url.sh" files/usr/sbin/inf04-root-url
if [ -n "$private_overlay" ]; then
    cp -a "$private_overlay/." files/
    rm -- files/preinit.config
    chmod 755 files
    printf "%s\n" "$variant" > files/etc/inf04-profile
fi
python3 "$recipe/check-candidates.py" bin/targets/realtek/rtl838x "$label" --prune
make -j"${JOBS:-2}" V=s SOURCE_DATE_EPOCH="$SOURCE_DATE_EPOCH" EXTRA_IMAGE_NAME="$label"
python3 "$recipe/check-candidates.py" bin/targets/realtek/rtl838x "$label"
check_feed_pins
python3 "$recipe/check-source.py"
mkdir -p ../artifacts
cp -a bin/targets/realtek/rtl838x/. ../artifacts/
printf '%s\n' "$core" > ../artifacts/source-commit.txt
cp ../resolved.config ../artifacts/build-resolved.config
cp feeds.conf ../artifacts/feeds.lock
cp "$recipe/reproducible-7z.patch" ../artifacts/image-packaging.patch
cp -a bin/packages ../artifacts/package-repositories
find dl -maxdepth 1 -type f -print0 | sort -z | xargs -0 sha256sum > ../artifacts/source-downloads.sha256
