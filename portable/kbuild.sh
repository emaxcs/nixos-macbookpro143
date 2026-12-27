#!/usr/bin/env bash
# No network outside 'fetch'. No live installation or depmod.
set -euo pipefail
die() { echo "$*" >&2; exit 1; }
root=$(pwd -P)
[[ $KVERSION =~ ^(6\.12|6\.18|7\.3|7\.4)\.[0-9]+([-+._a-zA-Z0-9]*)$ ]] || die "Unsupported KVERSION: $KVERSION"
series=${BASH_REMATCH[1]}
version=${KVERSION%%[-+]*}
[[ $version != 7.4.0 ]] || version=7.4
linux=${LINUX_SRC:-$CACHE/linux-$version.tar.xz}
audio=${AUDIO_SRC:-$CACHE/audio-src}
touchbar=${T1_SRC:-$CACHE/touchbar-src}
read -ra selected <<< "$DRIVERS"
modules=()
need_linux=false
for driver in "${selected[@]}"; do
  case $driver in
    t1) modules+=(apple-ibridge apple-touchbar) ;;
    audio) modules+=(snd-hda-codec-cs8409); need_linux=true ;;
    wifi) modules+=(brcmfmac); need_linux=true ;;
    sxfp) modules+=(thunderbolt); need_linux=true ;;
    *) die "Unknown driver $driver" ;;
  esac
done
(( ${#modules[@]} )) || die "Choose at least one driver"
if [[ $1 == install || $1 == uninstall ]]; then
  [[ -n $DESTDIR && $(realpath -e "$DESTDIR") != / ]] || die "Supply an existing staging DESTDIR, never /"
  dest=$(realpath -e "$DESTDIR")
  target=$dest/lib/modules/$KVERSION/updates/mbp143
  [[ $(realpath -m "$target") == "$target" ]] || die "Symlink in staging path"
  for m in "${modules[@]}"; do
    f=$target/$m.ko
    [[ -s $OUT/$m.ko && ! -L $f ]] || die "Missing output or unsafe destination"
    if [[ $1 == install ]]; then
      [[ ! -e $f ]] || die "Refusing to overwrite $f"
    else
      cmp -s "$OUT/$m.ko" "$f" || die "Refusing to remove changed file $f"
    fi
  done
  for m in "${modules[@]}"; do
    if [[ $1 == install ]]; then
      install -Dm644 "$OUT/$m.ko" "$target/$m.ko"
    else
      rm -- "$target/$m.ko"
    fi
  done
  exit 0
fi
if $need_linux; then python3 portable/sources.py "$1" "$version" "$linux"; fi
for driver in "${selected[@]}"; do
  case $driver in
    t1) python3 portable/sources.py "$1" touchbar-src "$touchbar" ;;
    audio) python3 portable/sources.py "$1" audio-src "$audio" ;;
  esac
done
[[ $1 == modules || $1 == prepare ]] || exit 0
if [[ $1 == prepare ]]; then
  [[ -n ${WORKTREE:-} ]] || die "Set WORKTREE to a new directory"
  export MBP143_PREPARE_ONLY=1
else
  unset MBP143_PREPARE_ONLY
fi
KDIR=$(realpath -e "$KDIR") || die "Missing KDIR"
[[ -s $KDIR/Module.symvers && -s $KDIR/.config && $(< "$KDIR/include/config/kernel.release") == "$KVERSION" ]] ||
  die "Require matching prepared kernel headers, .config and Module.symvers"
grep -qx CONFIG_X86_64=y "$KDIR/.config" || die "x86_64 required"
for m in "${modules[@]}"; do
  if [[ -f $KDIR/modules.builtin ]] && sed -e 's|.*/||' -e 's/_/-/g' "$KDIR/modules.builtin" | grep -Fx "$m.ko" >/dev/null; then
    die "Built-in module collision: $m"
  fi
done
if [[ -n ${WORKTREE:-} ]]; then
  mkdir -m700 -- "$WORKTREE" || die "WORKTREE must be a new directory"
  tmp=$(realpath -e "$WORKTREE")
  export GIT_CEILING_DIRECTORIES="$tmp"
else
  tmp=$(mktemp -d)
  trap 'rm -rf -- "$tmp"' EXIT
fi
linux=$(realpath -m "$linux")
audio=$(realpath -m "$audio")
touchbar=$(realpath -m "$touchbar")
for driver in "${selected[@]}"; do
  (
    cd "$tmp"
    case $driver in
      t1)
        cp -R "$touchbar/apple-ib-drv" t1
        chmod -R u+w t1
        cd t1
        patch --batch --forward --fuzz=0 -p1 < "$root/packages/t1-resume.patch"
        if [[ $1 == modules ]]; then make -C "$KDIR" M="$PWD" modules; fi ;;
      audio)
        cp -R "$audio" audio
        chmod -R u+w audio
        cd audio
        patch --batch --forward --fuzz=0 -p1 < "$root/packages/cs8409-resume.patch"
        bash "$root/scripts/build-cs8409.sh" "$series" "$KDIR" "$linux" "$root/scripts" ;;
      wifi)
        bash "$root/portable/wifi.sh" "$KDIR" "$linux" "$root/packages" fem ;;
      sxfp)
        bash "$root/scripts/build-sxfp.sh" "$KDIR" "$linux" "$root/packages/thunderbolt-sxfp.patch" "$root/packages/mbp143-sxfp.h" ;;
    esac
  )
done
[[ $1 == modules ]] || exit 0
for m in "${modules[@]}"; do
  file=$(find "$tmp" -type f -name "$m.ko")
  [[ -s $file && $(modinfo -F vermagic "$file") == "$KVERSION "* ]] || die "Bad output or vermagic: $m"
  install -Dm644 "$file" "$OUT/$m.ko"
done
