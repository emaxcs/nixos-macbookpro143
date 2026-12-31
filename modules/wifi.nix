{ config, lib, pkgs, ... }:
let
  cfg = config.hardware.macbookpro143;
  wifi = cfg.wifi;
  fr = wifi.frRegrev;
in {
  options.hardware.macbookpro143.wifi = {
    firmwareSupplicantWorkaround = lib.mkEnableOption "BCM43602 host-side WPA authentication (FWSUP bit 13 disabled)";
    country = lib.mkOption {
      type = lib.types.nullOr (lib.types.strMatching "[A-Z]{2}");
      default = null;
      description = "Actual country of operation (ISO alpha-2, e.g. FR). Never inferred from timezone.";
    };
    frRegrev = lib.mkOption {
      type = lib.types.nullOr (lib.types.enum [ 2 5 258 514 770 ]);
      default = null;
      description = "Experimental BCM43602 firmware revision for operation in France only. Requires country FR and private board NVRAM. Null preserves the supplied file.";
    };
    nvramFile = lib.mkOption {
      type = lib.types.nullOr lib.types.path;
      default = null;
      description = "Locally prepared BCM43602 board NVRAM. Enters the world-readable Nix store: never commit or embed personal data in public builds.";
    };
  };
  config = lib.mkIf cfg.enable (lib.mkMerge [
    (lib.mkIf (fr != null) {
      assertions = [{
        assertion = wifi.country == "FR" && wifi.nvramFile != null && cfg.experimentalAcknowledged;
        message = "wifi.frRegrev requires country FR, private nvramFile and experimentalAcknowledged.";
      }];
    })
    (lib.mkIf wifi.firmwareSupplicantWorkaround {
      boot.kernelParams = [ "brcmfmac.feature_disable=0x2000" ];
      boot.extraModprobeConfig = "options brcmfmac feature_disable=0x2000";
    })
    (lib.mkIf (wifi.country != null) {
      hardware.wirelessRegulatoryDatabase = true;
      environment.systemPackages = [ pkgs.iw ];
      boot.kernelParams = [ "cfg80211.ieee80211_regdom=${wifi.country}" ];
      boot.extraModprobeConfig = "options cfg80211 ieee80211_regdom=${wifi.country}";
    })
    (lib.mkIf (wifi.nvramFile != null) {
      # First entry wins in the NixOS compressed firmware buildEnv.
      hardware.firmware = lib.mkBefore [ (pkgs.runCommand "mbp143-local-bcm43602-nvram" {} ''
        input=${lib.escapeShellArg "${wifi.nvramFile}"}
        test "$(awk -F= '/^vendid=/{print tolower($2)}' "$input")" = 0x14e4
        test "$(awk -F= '/^devid=/{print tolower($2)}' "$input")" = 0x43ba
        test "$(grep -c '^macaddr=' "$input")" = 1
        mac=$(awk -F= '/^macaddr=/{print tolower($2)}' "$input")
        printf '%s\n' "$mac" | grep -Eq '^[0-9a-f][048c](:[0-9a-f]{2}){5}$'
        case "$mac" in 00:90:4c:*|00:00:00:00:00:00) exit 1;; esac
        ${lib.optionalString (fr != null) ''
          # Keep the local calibration intact. Refuse ambiguous or foreign tables.
          awk '/^ccode=/{c++} /^regrev=/{r++}
               /^ccode=(FR|00)$/{country++} /^regrev=[0-9]+$/{rev++}
               END {exit !(c==1 && r==1 && country==1 && rev==1)}' "$input" ||
            { echo "Expected one ccode=00 or FR and one numeric regrev" >&2; exit 1; }
          sed -e 's/^ccode=00$/ccode=FR/' -e 's/^regrev=[0-9]*$/regrev=${toString fr}/' "$input" > selected.txt
          input=selected.txt
        ''}
        install -Dm644 "$input" "$out/lib/firmware/brcm/brcmfmac43602-pcie.txt"
        install -Dm644 "$input" "$out/lib/firmware/brcm/brcmfmac43602-pcie.Apple Inc.-MacBookPro14,3.txt"
      '') ];
    })
  ]);
}
