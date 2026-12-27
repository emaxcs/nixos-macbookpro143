#!/usr/bin/env bash
# Run in a patched, disposable davidjo source tree.
set -euo pipefail
series=$1 kbuild=$2 linux=$3 adapters=$4
shift 4
grep -qx 'CONFIG_SND_HDA_CODEC_CS8409=m' "$kbuild/.config"
mkdir -p build
case "$series" in
  6.12) subtree=sound/pci/hda; strip=3 ;;
  6.18|7.3|7.4) subtree=sound/hda; strip=2 ;;
  *) echo "No audited patch layout for $series"; exit 1 ;;
esac
if [[ -d "$linux" ]]; then
  cp -r "$linux/$subtree" build/hda
else
  tar --extract --file="$linux" --wildcards --strip-components="$strip" \
    --directory=build "*/$subtree/*"
fi
chmod -R u+w build/hda
if [[ "$series" == 6.12 ]]; then
  cp patch_cirrus/Makefile patch_cirrus/patch_cirrus_* build/hda/
  (
    cd build/hda
    for p in patch_patch_cs8409.c.diff patch_patch_cs8409.h.diff patch_patch_cirrus_apple.h.diff; do
      patch --batch --forward --fuzz=0 -p2 < "../../$p"
    done
  )
  jackHeader=build/hda/patch_cirrus_apple.h
  module=build/hda/snd-hda-codec-cs8409.ko
else
  cp makefiles/Makefile build/hda/Makefile
  cp makefiles/Makefile_common build/hda/common/Makefile
  cp makefiles/Makefile_codecs build/hda/codecs/Makefile
  cp makefiles/Makefile_cirrus build/hda/codecs/cirrus/Makefile
  cp patch_cirrus/{cirrus_apple.h,patch_cirrus_boot84.h,patch_cirrus_new84.h,patch_cirrus_real84.h,patch_cirrus_hda_generic_copy.h,patch_cirrus_real84_i2c.h} build/hda/codecs/cirrus/
  if [[ "$series" == 7.3 || "$series" == 7.4 ]]; then
    python3 "$adapters/adapt-cs8409-patch.py" "$series" patch_cs8409.h.diff "$PWD/build/header.diff"
  else
    cp patch_cs8409.h.diff build/header.diff
  fi
  (
    cd build/hda
    git apply --check ../../patch_cs8409.c.diff ../header.diff
    git apply ../../patch_cs8409.c.diff ../header.diff
  )
  jackHeader=build/hda/codecs/cirrus/cirrus_apple.h
  module=build/hda/codecs/cirrus/snd-hda-codec-cs8409.ko
fi
# Fail closed if upstream helper context changes.
python3 "$adapters/adapt-cs8409-jack.py" "$jackHeader"
if [[ ${MBP143_PREPARE_ONLY:-0} == 1 ]]; then exit 0; fi
make -C "$kbuild" M="$PWD/build/hda" \
  "$@" \
  CFLAGS_MODULE="-DAPPLE_PINSENSE_FIXUP -DAPPLE_CODECS -DCONFIG_SND_HDA_RECONFIG=1 -Wno-unused-variable -Wno-unused-function" modules
test -s "$module"
