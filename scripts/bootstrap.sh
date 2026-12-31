#!/usr/bin/env bash
# Called by the flake app. Never formats, mounts, or modifies Apple firmware.
set -euo pipefail
die() { echo "ERROR: $*" >&2; exit 1; }
root=/
mode=prepare
candidate=false
wifi=false
country=
fr_regrev=
nvram=
touchid_user=
while (($#)); do
  case "$1" in
    --root) (($# >= 2)) || die "--root requires a path"; root=$2; shift ;;
    --boot) [[ $mode == prepare ]] || die "choose one mode"; mode=boot ;;
    --install) [[ $mode == prepare ]] || die "choose one mode"; mode=install ;;
    --candidate | --full) candidate=true; wifi=true ;;
    --gnome-touchid)
      [[ $# -ge 2 && -z $touchid_user && $2 =~ ^[a-z_][a-z0-9_-]*$ ]] || die "Specify one local GNOME account"
      touchid_user=$2; candidate=true; wifi=true; shift ;;
    --wifi) wifi=true ;;
    --country) (($# >= 2)) || die "--country requires ISO alpha-2"; country=$2; shift ;;
    --fr-regrev)
      [[ $# -ge 2 && -z $fr_regrev && $2 =~ ^(2|5|258|514|770)$ ]] ||
        die "Choose one --fr-regrev 2, 5, 258, 514 or 770"
      fr_regrev=$2; shift ;;
    --nvram) (($# >= 2)) || die "--nvram requires local board file"; nvram=$2; shift ;;
    --help) echo "bootstrap [--root /mnt] [--boot | --install] [--full | --wifi | --gnome-touchid USER] [--country FR] [--nvram FILE] [--fr-regrev 2|5|258|514|770]"; exit 0 ;;
    *) die "unknown argument: $1" ;;
  esac
  shift
done
if [[ -n $fr_regrev ]]; then
  [[ $candidate == true && $country == FR && -n $nvram ]] ||
    die "--fr-regrev requires --full or --gnome-touchid, --country FR and --nvram FILE"
  echo "Experimental French BCM43602 revision $fr_regrev. Use only in France with matching board calibration."
fi
if [[ -n $country || -n $nvram ]]; then
  $wifi || die "--country and --nvram require --wifi"
fi
if [[ -n $country ]]; then [[ $country =~ ^[A-Z]{2}$ ]] || die "use actual ISO alpha-2 country"; fi
if [[ -n $nvram ]]; then
  [[ -f $nvram && -s $nvram ]] || die "NVRAM file not found"
  mac=$(awk -F= '/^macaddr=/{print tolower($2)}' "$nvram")
  [[ $mac =~ ^[0-9a-f][048c](:[0-9a-f]{2}){5}$ && $mac != 00:90:4c:* && $mac != 00:00:00:00:00:00 ]] || die "NVRAM must be locally prepared with actual MAC"
  [[ $(awk -F= '/^vendid=/{print tolower($2)}' "$nvram") == 0x14e4 && $(awk -F= '/^devid=/{print tolower($2)}' "$nvram") == 0x43ba ]] || die "NVRAM identity mismatch"
fi
[[ "$(id -u)" == 0 ]] || die "run from the official installer or installed NixOS as root"
[[ "$(cat /sys/class/dmi/id/product_name 2>/dev/null)" == MacBookPro14,3 ]] || die "unsupported machine"
root=$(realpath -e -- "$root")
[[ $root == / || $root == /mnt ]] || die "root must be / or /mnt"
if [[ $root == /mnt ]]; then
  mountpoint -q /mnt || die "/mnt is not mounted"
fi
[[ $mode != boot || $root == / ]] || die "--boot requires installed NixOS"
[[ $mode != install || $root == /mnt ]] || die "--install requires mounted target /mnt"
cfg="${root%/}/etc/nixos"
[[ -d $cfg && -f $cfg/configuration.nix && -f $cfg/hardware-configuration.nix ]] ||
  die "official configuration missing; use nixos-generate-config if installing"
[[ ! -L $cfg ]] || die "configuration directory is a symlink; integrate manually"
[[ ! -e $cfg/.git ]] || die "existing Git configuration: integrate the module manually"
if $candidate; then
  echo "Full profile enables experimental T1Bridge, GNOME unlock, sudo and Polkit. Keep password access."
  esp="${root%/}/boot/EFI/APPLE/EMBEDDEDOS"
  [[ -s $esp/combined.memboot && -s $esp/FDRData ]] || die "Original combined.memboot and FDRData required on /boot"
fi
: "${MBP_TEMPLATE:?run through the flake bootstrap app}"
: "${MBP_SOURCE:?missing pinned project source}"
[[ -f $MBP_SOURCE/flake.lock ]] || die "missing project lock"
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cp "$MBP_TEMPLATE/flake.nix" "$tmp/flake.nix"
cp "$MBP_TEMPLATE/mbp143.nix" "$tmp/mbp143.nix"
if $wifi; then
  sed -i -e 's/experimentalAcknowledged = false;/experimentalAcknowledged = true;/' \
    -e 's/wifi.firmwareSupplicantWorkaround = false;/wifi.firmwareSupplicantWorkaround = true;/' "$tmp/mbp143.nix"
fi
if [[ -n $country ]]; then
  sed -i "s/wifi.country = null;/wifi.country = \"$country\";/" "$tmp/mbp143.nix"
fi
if [[ -n $fr_regrev ]]; then
  sed -i "/wifi.country = /a\    wifi.frRegrev = $fr_regrev;" "$tmp/mbp143.nix"
  grep -Fq "wifi.frRegrev = $fr_regrev;" "$tmp/mbp143.nix" || die "Missing Wi-Fi template setting"
fi
if [[ -n $nvram ]]; then
  sed -i 's|wifi.nvramFile = null;|wifi.nvramFile = ./mbp143-wifi.nvram;|' "$tmp/mbp143.nix"
  cp -- "$nvram" "$tmp/mbp143-wifi.nvram"
  chmod 600 "$tmp/mbp143-wifi.nvram"
fi
if $candidate; then
  [[ -f $MBP_SOURCE/modules/gnome-touchid.nix ]] || die "Missing full profile"
  sed -i -e 's/audio.enable = false;/audio.enable = true;/' \
    -e 's/power.nvmeD3coldWorkaround = false;/power.nvmeD3coldWorkaround = true;/' "$tmp/mbp143.nix"
  if [[ -n $touchid_user ]]; then
    sed -i "s/touchbar.enable = false;/touchId.enrollmentUser = \"$touchid_user\";/" "$tmp/mbp143.nix"
  fi
  sed -i 's/mbp143.nixosModules.base/mbp143.nixosModules.full/' "$tmp/flake.nix"
  grep -Fq 'mbp143.nixosModules.full' "$tmp/flake.nix"
fi
# Check all conflicts before writing any file; repeat with same profile is safe.
files=(flake.nix mbp143.nix)
if [[ -n $nvram ]]; then files+=(mbp143-wifi.nvram); fi
for file in "${files[@]}"; do
  dest="$cfg/$file"
  [[ ! -L $dest ]] || die "$dest is a symlink"
  if [[ -e $dest ]]; then cmp -s "$tmp/$file" "$dest" || die "$dest already exists and differs"; fi
done
[[ ! -L $cfg/flake.lock ]] || die "flake.lock is a symlink"
src="$cfg/mbp143-source"
[[ ! -L $src ]] || die "project source is a symlink"
if [[ -e $src ]]; then
  diff -qr --no-dereference "$MBP_SOURCE" "$src" >/dev/null || die "project source differs, review upgrade manually"
else
  cp -R "$MBP_SOURCE" "$src"
fi
for file in "${files[@]}"; do
  if [[ ! -e $cfg/$file ]]; then
    (umask 077; set -o noclobber; cat "$tmp/$file" > "$cfg/$file")
  fi
done
export NIX_CONFIG="${NIX_CONFIG:-}"$'\nextra-experimental-features = nix-command flakes'
flake="path:$cfg"
nix flake lock "$flake"
echo "Prepared $cfg; original configuration preserved."
case "$mode" in
  prepare) echo "No system activated. Review $cfg/mbp143.nix and flake.lock." ;;
  boot)
    nixos-rebuild build --flake "$flake#macbookpro143"
    nixos-rebuild boot --flake "$flake#macbookpro143"
    echo "New generation prepared; reboot manually. Previous generation retained."
    ;;
  install)
    nixos-install --flake "$flake#macbookpro143"
    ;;
esac
