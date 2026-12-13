#!/bin/bash
# Synthetic fixture only; tool argument must be the verified release 7zr.
set -euo pipefail
tool=$(realpath "${1:?verified 7zr path}")
folder=${2:?new fixture folder}
[ ! -e "$folder" ]
mkdir "$folder"
cd "$folder"
printf fixture > payload
export SOURCE_DATE_EPOCH=1600000000
touch -d @1700000000 payload
"$tool" a first.7z -t7z -m0=lzma payload >/dev/null
touch -d @1800000000 payload
"$tool" a second.7z -t7z -m0=lzma payload >/dev/null
if cmp -s first.7z second.7z; then
    echo 'The observed timestamp variance was not reproduced; re-evaluate the adjustment.' >&2
    exit 1
fi
touch -hcd "@$SOURCE_DATE_EPOCH" payload
"$tool" a normalized-first.7z -t7z -m0=lzma payload >/dev/null
touch -d @1800000000 payload
touch -hcd "@$SOURCE_DATE_EPOCH" payload
"$tool" a normalized-second.7z -t7z -m0=lzma payload >/dev/null
cmp normalized-first.7z normalized-second.7z
sha256sum first.7z second.7z normalized-first.7z normalized-second.7z
