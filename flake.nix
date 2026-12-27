{
  description = "Experimental NixOS hardware profile for Apple MacBookPro14,3 (T1)";
  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/a70507a5bf7d2cf17e49402ec3da4471a4d2867d";
    touchbar-src = {
      url = "github:AJ-dev-i60/t1-touchbar/20d65c7b0fe6d05ea9734f869b27384a62de5109";
      flake = false;
    };
    audio-src = {
      url = "github:davidjo/snd_hda_macbookpro/1931615d723899f64b352e9e7ed2368c21c49728";
      flake = false;
    };
  };
  outputs = inputs@{ self, nixpkgs, ... }:
    let
      system = "x86_64-linux";
      pkgs = import nixpkgs { inherit system; };
      kp = pkgs.linuxPackages;
      makePackages = kernelPackages: {
        thunderbolt-sxfp = kernelPackages.callPackage ./packages/thunderbolt-sxfp.nix {};
        touchbar = kernelPackages.callPackage ./packages/touchbar.nix {
          src = inputs.touchbar-src;
        };
        cs8409 = kernelPackages.callPackage ./packages/cs8409.nix {
          src = inputs.audio-src;
        };
      };
      portable = kernelPackages: import ./portable/check.nix { inherit pkgs kernelPackages inputs; };
      drivers = makePackages kp;
      legacy = makePackages pkgs.linuxPackages_6_12;
      stable73 = makePackages pkgs.linuxPackages_7_3;
      latest = makePackages pkgs.linuxPackages_latest;
      profile = import ./modules/default.nix { inherit makePackages; };
      testSystem = options: nixpkgs.lib.nixosSystem {
        inherit system;
        modules = [
          profile
          ({ ... }: {
            system.stateVersion = "26.11";
            boot.loader.grub.enable = false;
            fileSystems."/" = { device = "/dev/vda"; fsType = "ext4"; };
            hardware.macbookpro143.enable = true;
          })
          options
        ];
      };
      mkIso = candidate: nixpkgs.lib.nixosSystem {
        inherit system;
        modules = [ profile (import ./iso { inherit candidate; }) ];
      };
      baseline = testSystem {};
      candidate = testSystem {
        hardware.macbookpro143 = {
          experimentalAcknowledged = true;
          touchbar.enable = true;
          touchbar.socwResume = true;
          audio.enable = true;
          power.nvmeD3coldWorkaround = true;
          wifi.firmwareSupplicantWorkaround = true;
          wifi.country = "FR";
          wifi.nvramFile = ./tests/fixtures/synthetic-nvram.txt;
        };
      };
      alpineCandidate = candidate.extendModules {
        modules = [ { hardware.macbookpro143.power.alpineRidgeSxfp = true; } ];
      };
      wifiCandidate = testSystem {
        hardware.macbookpro143 = {
          experimentalAcknowledged = true;
          wifi.firmwareSupplicantWorkaround = true;
          wifi.country = "FR";
          wifi.nvramFile = ./tests/fixtures/synthetic-nvram.txt;
        };
      };
      wifiDenied = testSystem { hardware.macbookpro143.wifi.firmwareSupplicantWorkaround = true; };
      denied = testSystem { hardware.macbookpro143.touchbar.enable = true; };
      guard = assert builtins.any (a: !a.assertion &&
          a.message == "Explicitly acknowledge experimental MacBookPro14,3 features first.")
          denied.config.assertions;
        assert builtins.any (a: !a.assertion &&
          a.message == "Explicitly acknowledge experimental MacBookPro14,3 features first.")
          wifiDenied.config.assertions;
        assert builtins.elem "brcmfmac.feature_disable=0x2000" wifiCandidate.config.boot.kernelParams;
        assert builtins.elem "cfg80211.ieee80211_regdom=FR" wifiCandidate.config.boot.kernelParams;
        assert wifiCandidate.config.hardware.wirelessRegulatoryDatabase;
        assert wifiCandidate.config.environment.etc."modprobe.d/firmware.conf".text ==
          "options firmware_class path=${wifiCandidate.config.hardware.firmware}/lib/firmware";
        assert !(builtins.elem "brcmfmac.feature_disable=0x2000" baseline.config.boot.kernelParams);
        assert builtins.elem "applespi" baseline.config.boot.initrd.kernelModules;
        assert baseline.config.hardware.graphics.enable;
        assert baseline.config.hardware.bluetooth.enable;
        assert builtins.elem "brcmfmac.feature_disable=0x2000" candidate.config.boot.kernelParams;
        assert builtins.elem "apple_ibridge.skip_acpi_power=1" candidate.config.boot.kernelParams;
        assert builtins.elem "acpi_call" candidate.config.boot.kernelModules;
        assert builtins.any (p: p.pname == "acpi-call") candidate.config.boot.extraModulePackages;
        assert !(nixpkgs.lib.hasInfix "skip_acpi_power" candidate.config.boot.extraModprobeConfig);
        assert !(baseline.config.systemd.services ? systemd-suspend);
        assert builtins.any (nixpkgs.lib.hasSuffix " pre suspend")
          candidate.config.systemd.services.systemd-suspend.serviceConfig.ExecStartPre;
        assert builtins.any (nixpkgs.lib.hasSuffix " post suspend")
          candidate.config.systemd.services.systemd-suspend.serviceConfig.ExecStopPost;
        assert candidate.config.hardware.macbookpro143.power.nvmeD3coldWorkaround;
        assert !candidate.config.hardware.macbookpro143.power.s2idle;
        assert !candidate.config.hardware.macbookpro143.power.alpineRidgeSxfp;
        assert !(builtins.elem drivers.thunderbolt-sxfp candidate.config.boot.extraModulePackages);
        assert builtins.elem drivers.thunderbolt-sxfp alpineCandidate.config.boot.extraModulePackages;
        assert !(builtins.any (p: nixpkgs.lib.hasPrefix "mbp143-" p.name)
          baseline.config.boot.extraModulePackages);
        assert builtins.any (p: nixpkgs.lib.hasPrefix "mbp143-t1-touchbar" p.name)
          candidate.config.boot.extraModulePackages;
        assert candidate.config.hardware.macbookpro143.audio.package.drvPath ==
          (drivers.cs8409.override { resumeRecovery = true; }).drvPath;
        assert builtins.any (p: nixpkgs.lib.hasPrefix "mbp143-cs8409" p.name)
          candidate.config.boot.extraModulePackages;
        pkgs.runCommand "mbp143-profile-check" {} "touch $out";
    in {
      templates.official-install = {
        path = ./templates/official-install;
        description = "Integrate the hardware profile into an official NixOS installation";
      };
      templates.default = self.templates.official-install;
      nixosModules.default = profile;
      nixosModules.macbookpro143 = profile;
      packages.${system} = drivers // {
        brcmfmac-fem-lab = kp.callPackage ./packages/brcmfmac-btm.nix { fem = true; };
        brcmfmac-btm-lab = kp.callPackage ./packages/brcmfmac-btm.nix {};
        portable = portable kp;
        portable-lts612 = portable pkgs.linuxPackages_6_12;
        portable-stable73 = portable pkgs.linuxPackages_7_3;
        portable-latest = portable pkgs.linuxPackages_latest;
        thunderbolt-sxfp-lts612 = legacy.thunderbolt-sxfp;
        thunderbolt-sxfp-stable73 = stable73.thunderbolt-sxfp;
        thunderbolt-sxfp-latest = latest.thunderbolt-sxfp;
        qualify = pkgs.writeShellScriptBin "mbp143-qualify" ''
          export PYTHONPATH=${./scripts}
          export PATH=${pkgs.iw}/bin:$PATH
          exec ${pkgs.python3}/bin/python3 ${./qualification/cycle.py} "$@"
        '';
        resume-summary = pkgs.writeShellScriptBin "resume-summary" ''
          exec ${pkgs.python3}/bin/python3 ${./scripts/resume_summary.py}
        '';
        default = drivers.touchbar;
        offline-wifi = import ./packages/offline-wifi.nix { inherit pkgs; };
        bootstrap = pkgs.writeShellApplication {
          name = "mbp143-bootstrap";
          runtimeInputs = [ pkgs.coreutils pkgs.diffutils pkgs.gnused pkgs.gawk pkgs.util-linux ];
          text = ''
            export MBP_SOURCE=${builtins.path {
              name = "mbp143-source";
              path = ./.;
              filter = path: type:
                let name = baseNameOf path; in
                !(builtins.elem name [ ".git" ".codex" ".agents" ".aws" "private" "__pycache__" "result" "build" ]) &&
                !(nixpkgs.lib.hasPrefix ".env" name) &&
                !(builtins.any (suffix: nixpkgs.lib.hasSuffix suffix name)
                  [ ".nvram" ".log" ".trace" ".bundle" ".pem" ".key" ".memboot" ".raw"
                    ".zip" ".tar.gz" ".tar.xz" ".aml" ".dsl" ".bak" ".rej" ]) &&
                !(nixpkgs.lib.hasPrefix "brcmfmac43602-pcie" name) &&
                name != "wifi-nvram.txt" && type != "symlink";
            }}
            export MBP_TEMPLATE=${./templates/official-install}
            ${builtins.readFile ./scripts/bootstrap.sh}
          '';
        };
        iso-baseline = (mkIso false).config.system.build.isoImage;
        iso-candidate = (mkIso true).config.system.build.isoImage;
        touchbar-lts612 = legacy.touchbar;
        cs8409-lts612 = legacy.cs8409;
        touchbar-stable73 = stable73.touchbar;
        cs8409-stable73 = stable73.cs8409;
        touchbar-latest = latest.touchbar;
        cs8409-latest = latest.cs8409;
        cs8409-resume = drivers.cs8409.override { resumeRecovery = true; };
        cs8409-resume-lts612 = legacy.cs8409.override { resumeRecovery = true; };
        cs8409-resume-stable73 = stable73.cs8409.override { resumeRecovery = true; };
        cs8409-resume-latest = latest.cs8409.override { resumeRecovery = true; };
      };
      apps.${system}.bootstrap = {
        type = "app";
        program = "${self.packages.${system}.bootstrap}/bin/mbp143-bootstrap";
      };
      checks.${system} = {
        brcmfmac-fem-lab = self.packages.${system}.brcmfmac-fem-lab;
        brcmfmac-btm-lab = self.packages.${system}.brcmfmac-btm-lab;
        t1-socw-hook = pkgs.runCommand "mbp143-t1-socw-hook" { nativeBuildInputs = [ pkgs.shellcheck ]; } ''
          shellcheck ${./scripts/t1-socw-sleep-hook.sh}
          touch "$out"
        '';
        sxfp-guards = pkgs.runCommandCC "mbp143-sxfp-guards" {} ''
          sed "/^#include/d" ${./packages/mbp143-sxfp.h} > sxfp.h
          cc -Wall -Werror -I. ${./tests/sxfp.c} -o test
          ./test
          touch "$out"
        '';
        sxfp-resolution = pkgs.runCommand "mbp143-sxfp-resolution" {
          nativeBuildInputs = [ pkgs.kmod ];
        } ''
          tree=${alpineCandidate.config.system.modulesTree}
          version=${kp.kernel.modDirVersion}
          file=$(modinfo -b "$tree" -k "$version" -n thunderbolt)
          case "$(readlink -f "$file")" in
            ${drivers.thunderbolt-sxfp}/*/updates/thunderbolt.ko*) ;;
            *) echo "Unexpected Thunderbolt module: $file"; exit 1 ;;
          esac
          touch "$out"
        '';
        cs8409-resume = self.packages.${system}.cs8409-resume;
        cs8409-gpio = pkgs.runCommandCC "mbp143-cs8409-gpio" {
          nativeBuildInputs = [ pkgs.patch ];
        } ''
          cp -r ${inputs.audio-src}/. .
          chmod -R u+w .
          patch -p1 --fuzz=0 < ${./packages/cs8409-resume.patch}
          for header in patch_cirrus/{cirrus_apple,patch_cirrus_apple}.h; do
            sed -n -e '/^static void cs_8409_apple_save_gpio_state(/,/^}/p' \
              -e '/^static int cs_8409_apple_lost_state(/,/^}/p' "$header" > gpio.h
            cc -Wall -Werror -I. ${./tests/cs8409-resume.c} -o test-gpio
            ./test-gpio
          done
          touch "$out"
        '';
        t1-lifecycle = pkgs.runCommandCC "mbp143-t1-lifecycle" {
          nativeBuildInputs = [ pkgs.patch ];
        } ''
          patch --fuzz=0 -s -o driver.c ${inputs.touchbar-src}/apple-ib-drv/apple-touchbar.c < ${./packages/t1-resume.patch}
          sed -n -e '/^static struct appletb_iface_info \*$/,/^}/p' \
            -e '/^static bool appletb_test_and_mark_/,/^}/p' \
            -e "/^static void appletb_clear_iface_info(/,/^}/p" \
            -e "/^static int appletb_probe(/,/^}/p" \
            -e "/^static void appletb_remove(/,/^}/p" \
            -e '/^static int appletb_\(suspend\|reset_resume\|resume\)(/,/^}/p' driver.c > transitions.h
          echo "static int mode_result(int rc) {" >> transitions.h
          sed -n "/The worker commits the mode/,+2p" driver.c >> transitions.h
          echo "return rc; }" >> transitions.h
          cc -Wall -Werror -I. -I${./tests} ${./tests/t1-lifecycle.c} -o test
          ./test
          touch "$out"
        '';
        inherit (drivers) touchbar cs8409;
        profile = guard;
        wifi-firmware-layout = pkgs.runCommand "mbp143-wifi-firmware-layout" {
          nativeBuildInputs = [ pkgs.zstd pkgs.xz ];
        } ''
          tree=${wifiCandidate.config.hardware.firmware}/lib/firmware/brcm
          for name in brcmfmac43602-pcie.txt "brcmfmac43602-pcie.Apple Inc.-MacBookPro14,3.txt"; do
            if [ -f "$tree/$name.zst" ]; then
              zstd -dc < "$tree/$name.zst" > actual
            elif [ -f "$tree/$name.xz" ]; then
              xz -dc < "$tree/$name.xz" > actual
            else
              cp "$tree/$name" actual
            fi
            cmp actual ${./tests/fixtures/synthetic-nvram.txt}
          done
          test -f "$tree/brcmfmac43602-pcie.bin" || test -f "$tree/brcmfmac43602-pcie.bin.zst" || test -f "$tree/brcmfmac43602-pcie.bin.xz"
          touch "$out"
        '';
        bootstrap = self.packages.${system}.bootstrap;
        # Actual aggregate tree resolution, not just package compilation.
        module-resolution = pkgs.runCommand "mbp143-module-resolution" {
          nativeBuildInputs = [ pkgs.kmod ];
        } ''
          tree=${candidate.config.system.modulesTree}
          version=${candidate.config.boot.kernelPackages.kernel.modDirVersion}
          for module in apple_ibridge apple_touchbar snd_hda_codec_cs8409; do
            path=$(modinfo -b "$tree" -k "$version" -n "$module")
            echo "$module: $path"
            case "$path" in */updates/*) ;; *) echo "Unexpected module priority"; exit 1 ;; esac
          done
          touch "$out"
        '';
        scripts = pkgs.runCommand "mbp143-script-tests" {
          nativeBuildInputs = [ pkgs.bash pkgs.shellcheck pkgs.python3 pkgs.util-linux ];
        } ''
          cp -r ${./.} source
          chmod -R u+w source
          cd source
          shellcheck scripts/*.sh portable/*.sh qualification/*.sh
          python3 -m unittest discover -s tests -v
          touch "$out"
        '';
      };
    };
}
