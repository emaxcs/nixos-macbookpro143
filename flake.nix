{
  description = "MacBookPro14,3 Linux drivers and NixOS profile for Wi-Fi, T1, audio and Thunderbolt";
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
      baseline = testSystem {};
      t1Lab = testSystem {
        imports = [ ./modules/touchid.nix ];
        hardware.macbookpro143 = {
          experimentalAcknowledged = true;
          touchId = { enable = true; bootLab = true; biometrics = true; };
        };
      };
      sudoLab = (t1Lab.extendModules { modules = [ {
        users.users.t1fixture.isNormalUser = true;
        security.sudo.enable = true;
        hardware.macbookpro143.touchId = {
          enrollmentUser = "t1fixture";
          pam.sudo = true;
        };
      } ]; }).config;
      polkitLab = (t1Lab.extendModules { modules = [ {
        users.users.t1fixture.isNormalUser = true;
        hardware.macbookpro143.touchId = {
          enrollmentUser = "t1fixture";
          pam.polkit = true;
        };
      } ]; }).config;
      sudoFixture = pkgs.writeText "t1-sudo-test.pam" sudoLab.security.pam.services.sudo.text;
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
      lidCandidate = candidate.extendModules {
        modules = [ { hardware.macbookpro143.power.suppressOpenLidWake = true; } ];
      };
      lidService = lidCandidate.config.systemd.services.systemd-suspend.serviceConfig;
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
      wifi258 = wifiCandidate.extendModules {
        modules = [ { hardware.macbookpro143.wifi.frRegrev = 258; } ];
      };
      wrongCountry = wifi258.extendModules {
        modules = [ { hardware.macbookpro143.wifi.country = nixpkgs.lib.mkForce "DE"; } ];
      };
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
        assert wifiCandidate.config.hardware.macbookpro143.wifi.frRegrev == null;
        assert builtins.any (a: !a.assertion && nixpkgs.lib.hasPrefix "wifi.frRegrev requires" a.message)
          wrongCountry.config.assertions;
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
        assert !candidate.config.hardware.macbookpro143.power.suppressOpenLidWake;
        assert builtins.length lidService.ExecStartPre == 2 && builtins.length lidService.ExecStopPost == 2;
        assert nixpkgs.lib.hasSuffix "/mbp143-lid-wake pre suspend" (builtins.head lidService.ExecStartPre);
        assert nixpkgs.lib.hasSuffix "/mbp143-lid-wake post suspend" (builtins.head lidService.ExecStopPost);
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
      nixosModules.base = profile;
      nixosModules.default = self.nixosModules.full;
      nixosModules.touchid = ./modules/touchid.nix;
      nixosModules.full = { imports = [ profile ./modules/gnome-touchid.nix ]; };
      nixosModules.gnomeTouchId = self.nixosModules.full;
      nixosModules.macbookpro143 = profile;
      packages.${system} = (import ./touchid { inherit pkgs; }) // drivers // nixpkgs.lib.optionalAttrs (kp.kernel.modDirVersion == "6.18.70") {
        touchid-reader-test = let
          conf = pkgs.writeTextDir "t1-reader" ''
            auth required ${self.packages.${system}.touchid-pam}/lib/security/pam_fprintd.so max-tries=1 timeout=10
          '';
        in pkgs.runCommandCC "touchid-reader-test" {
          buildInputs = [ pkgs.pam ];
          meta.mainProgram = "touchid-reader-test";
        } ''
          mkdir -p "$out/bin"
          cc -Wall -Wextra -Werror -DCONF='"${conf}"' ${./touchid/pam-reader.c} -lpam -o "$out/bin/touchid-reader-test"
        '';
        touchid-password-test = pkgs.runCommandCC "touchid-password-test" {
          buildInputs = [ pkgs.pam ];
        } ''
          mkdir -p "$out/bin"
          cc -Wall -Wextra -Werror ${./touchid/pam-password.c} -lpam -o "$out/check"
          cc -Wall -Wextra -Werror -fPIC -shared ${./touchid/pam-maxtries.c} -o "$out/maxtries.so"
          sed -E "s|^auth sufficient [^ ]+/pam_fprintd.so .*|auth sufficient $out/maxtries.so|" ${sudoFixture} > "$out/rejected"
          cat >"$out/bin/touchid-password-test" <<EOF2
          #!${pkgs.runtimeShell}
          export PATH=${pkgs.lib.makeBinPath [ pkgs.bubblewrap pkgs.coreutils pkgs.gnugrep ]}
          exec ${pkgs.runtimeShell} ${./touchid/pam-password.sh} "$out/check" ${sudoFixture} ${pkgs.pam} ${pkgs.openssl.bin}
          EOF2
          chmod 0555 "$out/bin/touchid-password-test"
        '';
        early-wake-lab = kp.callPackage ./qualification/early-wake {};
      } // {
        vht80-report = pkgs.callPackage ./qualification/vht80.nix {};
        vht80-fr3-lab = pkgs.callPackage ./qualification/fr3-lab.nix {};
        vht80-live = pkgs.callPackage ./qualification/vht80-live.nix {};
        brcmfmac-vht80-diag = kp.callPackage ./packages/brcmfmac-btm.nix { fem = true; diagnostic = true; };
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
                !(builtins.elem name [ ".git" ".codex" ".agents" ".aws" "private" "FDRData" "machine-data" "keybag.state" "catacombs" "xart" "__pycache__" "result" "build" ]) &&
                !(nixpkgs.lib.hasPrefix ".env" name) &&
                !(builtins.any (suffix: nixpkgs.lib.hasSuffix suffix name)
                  [ ".nvram" ".log" ".trace" ".bundle" ".pem" ".key" ".memboot" ".raw" ".p12" ".pfx" ".pcap" ".pcapng"
                    ".zip" ".tar.gz" ".tar.xz" ".aml" ".dsl" ".bak" ".rej" ]) &&
                !(nixpkgs.lib.hasPrefix "brcmfmac43602-pcie" name) &&
                name != "wifi-nvram.txt" && type != "symlink";
            }}
            export MBP_TEMPLATE=${./templates/official-install}
            ${builtins.readFile ./scripts/bootstrap.sh}
          '';
        };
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
        touchid-pam-failure = pkgs.runCommandCC "touchid-pam-failure" {
          buildInputs = [ pkgs.pam ];
        } ''
          cc -Wall -Wextra -Werror ${./touchid/pam-failure.c} -lpam -o check
          module=${self.packages.${system}.touchid-pam}/lib/security/pam_fprintd.so
          test -s "$module"
          mkdir conf
          cat >fallback <<EOF2
          #!${pkgs.runtimeShell}
          : >"$PWD/reached"
          exit 1
          EOF2
          chmod 700 fallback
          cat >conf/t1-failure <<EOF2
          auth sufficient $module max-tries=1 timeout=10
          auth optional ${pkgs.pam}/lib/security/pam_exec.so $PWD/fallback
          auth required ${pkgs.pam}/lib/security/pam_deny.so
          EOF2
          unset DBUS_SESSION_BUS_ADDRESS
          timeout 15 ./check "$PWD/conf"
          test -e reached
          mv reached no-bus
          timeout 15 ${pkgs.dbus}/bin/dbus-run-session --config-file=${pkgs.dbus}/share/dbus-1/session.conf --dbus-daemon=${pkgs.dbus}/bin/dbus-daemon -- ./check "$PWD/conf"
          test -e reached
          export PYTHONPATH=${pkgs.python3Packages.pygobject3}/${pkgs.python3.sitePackages}
          export GI_TYPELIB_PATH=${pkgs.glib.out}/lib/girepository-1.0
          timeout 20 ${pkgs.dbus}/bin/dbus-run-session --config-file=${pkgs.dbus}/share/dbus-1/session.conf --dbus-daemon=${pkgs.dbus}/bin/dbus-daemon -- ${pkgs.python3}/bin/python3 ${./touchid/pam-errors.py}
          test -e reached
          touch "$out"
        '';
        touchid-guards = let
          c = t1Lab.config;
          first = (t1Lab.extendModules { modules = [ {
            users.users.fixture.isNormalUser = true;
            hardware.macbookpro143.touchId.enrollmentUser = "fixture";
          } ]; }).config;
          auto = (t1Lab.extendModules { modules = [ { hardware.macbookpro143.touchId.autoApproveExisting = true; } ]; }).config;
          u = c.system.build.touchIdUnits;
          importer = c.systemd.services.mbp143-t1-calibration;
        in assert !c.services.fprintd.enable && !c.services.fprintd.enablePam;
           assert !(nixpkgs.lib.hasInfix "pam_fprintd.so" c.security.pam.services.sudo.text);
           assert !(builtins.any (name: name != "sudo" &&
             nixpkgs.lib.hasInfix "pam_fprintd.so" sudoLab.security.pam.services.${name}.text)
             (builtins.attrNames sudoLab.security.pam.services));
           assert !(builtins.any (name: name != "polkit-1" &&
             nixpkgs.lib.hasInfix "pam_fprintd.so" polkitLab.security.pam.services.${name}.text)
             (builtins.attrNames polkitLab.security.pam.services));
           assert (nixpkgs.lib.hasInfix "pam_fprintd.so max-tries=1 timeout=10" polkitLab.security.pam.services.polkit-1.text);
           assert !(c.systemd.services ? mbp143-t1-approve);
           assert first.systemd.services.mbp143-t1-approve.unitConfig.ConditionFileNotEmpty == [ "/var/lib/t1bridge/machine-data/calibration.fscl" ];
           assert first.systemd.timers.mbp143-t1-approve.timerConfig.OnBootSec == "25s";
           assert nixpkgs.lib.hasInfix "polkit.Result.AUTH_ADMIN" first.security.polkit.extraConfig;
           assert !(builtins.any (s: s.fprintAuth) (builtins.attrValues first.security.pam.services));
           assert auto.systemd.services.mbp143-t1-approve.serviceConfig.RemainAfterExit;
           assert builtins.length auto.systemd.services.mbp143-t1-approve.unitConfig.ConditionFileNotEmpty == 2;
           assert !(builtins.any (s: s.fprintAuth) (builtins.attrValues auto.security.pam.services));
           assert importer.serviceConfig.IPAddressDeny == "any";
           assert importer.serviceConfig.IPAddressAllow == "fe80::/10";
           assert importer.serviceConfig.ReadOnlyPaths == [ "/boot" ];
           assert importer.unitConfig.ConditionPathExists == "!/var/lib/t1bridge/machine-data/calibration.fscl";
           assert !(baseline.config.systemd.services ? mbp143-t1-calibration);
           assert !(builtins.any (s: s.fprintAuth) (builtins.attrValues c.security.pam.services));
           assert builtins.elem "t1_cfgsel" c.boot.initrd.kernelModules;
           pkgs.runCommand "t1-lab-guards" {} ''
             grep -q "ConditionFileNotEmpty=/var/lib/t1bridge/touch-id/keybag.state" ${auto.systemd.units."mbp143-t1-approve.service".unit}/mbp143-t1-approve.service
             grep -q 'pam_succeed_if.so quiet user = t1fixture' ${sudoFixture}
             grep -q 'pam_fprintd.so max-tries=1 timeout=10' ${sudoFixture}
             grep -q '^auth sufficient .*pam_unix.so' ${sudoFixture}
             cd ${u}/lib/systemd/system
             test ! -e t1bridge-import.service
             for socket in t1-touchid-auth.socket t1bridge-fingerprint.socket; do
               grep -qx SocketMode=0600 "$socket"
               grep -qx SocketGroup=root "$socket"
               grep -qx ConditionPathExists=/run/t1-lab-approved "$socket"
             done
             grep -qx 'Requires=nftables.service' t1-ncm-ready@.service
             grep -qx 'IPAddressDeny=any' t1-xart-storage@.service
             touch "$out"
           '';
        brcmfmac-vht80-diag = self.packages.${system}.brcmfmac-vht80-diag;
        d11ac = pkgs.runCommandCC "mbp143-d11ac" {
          nativeBuildInputs = [ pkgs.gnutar pkgs.xz ];
        } ''
          tar -xf "${kp.kernel.src}" --strip-components=6 --wildcards '*/drivers/net/wireless/broadcom/brcm80211/*'
          bash ${./tests/d11ac.sh} .
          bash ${./tests/country43602.sh} .
          touch "$out"
        '';
        brcmfmac-fem-lab = self.packages.${system}.brcmfmac-fem-lab;
        brcmfmac-btm-lab = self.packages.${system}.brcmfmac-btm-lab;
        lid-wake-hook = pkgs.runCommand "mbp143-lid-wake-check" {} ''
          test -x ${builtins.head (nixpkgs.lib.splitString " " (builtins.head lidService.ExecStartPre))}
          touch "$out"
        '';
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
        touchid-install = let
          fresh = testSystem {
            imports = [ ./modules/gnome-touchid.nix ];
            users.users.fixture.isNormalUser = true;
          };
          c = fresh.config;
          cold = (fresh.extendModules { modules = [ {
            hardware.macbookpro143.touchId.warmup = false;
          } ]; }).config;
          prep = c.systemd.services.mbp143-t1-warmup;
          multi = fresh.extendModules { modules = [ { users.users.second.isNormalUser = true; } ]; };
          chosen = multi.extendModules { modules = [ { hardware.macbookpro143.touchId.enrollmentUser = "second"; } ]; };
          empty = testSystem { imports = [ ./modules/gnome-touchid.nix ]; };
          hasReader = name: nixpkgs.lib.hasInfix "pam_fprintd.so max-tries=1 timeout=10" c.security.pam.services.${name}.text;
        in assert !(cold.systemd.services ? mbp143-t1-warmup);
           assert !(c.systemd.services ? mbp143-boot-next);
           assert !c.hardware.macbookpro143.wifi.vht80Diagnostics;
           assert !(c.systemd.timers ? mbp143-vht80);
           assert !(c.systemd.services ? mbp143-vht80);
           assert c.hardware.macbookpro143.audio.enable && c.hardware.macbookpro143.power.alpineRidgeSxfp;
           assert c.hardware.macbookpro143.touchId.experimentalSocw && c.hardware.macbookpro143.touchId.wakeDisplay;
           assert c.boot.loader.systemd-boot.configurationLimit == 3;
           assert builtins.any (m: nixpkgs.lib.hasPrefix "mbp143-brcmfmac-fem-" m.name) c.boot.extraModulePackages;
           assert prep.wantedBy == [ "mbp143-t1-approve.service" ];
           assert builtins.elem "mbp143-t1-approve.service" prep.after;
           assert prep.unitConfig.ConditionFileNotEmpty == "/var/lib/t1bridge/touch-id/keybag.state";
           assert prep.unitConfig.ConditionPathExists == "/run/t1-lab-approved";
           assert nixpkgs.lib.hasSuffix " --no-block --job-mode=fail start t1-xart-storage@t1ncm0.service" prep.serviceConfig.ExecStart;
           assert empty.config.hardware.macbookpro143.touchId.enrollmentUser == null;
           assert multi.config.hardware.macbookpro143.touchId.enrollmentUser == null;
           assert chosen.config.hardware.macbookpro143.touchId.rendererUsers == [ "second" ];
           assert builtins.all hasReader [ "gdm-fingerprint" "sudo" "polkit-1" ];
           assert !(builtins.any hasReader [ "gdm-password" "login" ]);
           assert !c.hardware.macbookpro143.touchbar.enable && c.hardware.macbookpro143.touchId.autoImport;
           assert builtins.any (p: (p.pname or "") == "mbp143-touchid-manager") c.environment.systemPackages;
           assert c.hardware.macbookpro143.touchId.rendererUsers == [ "fixture" ];
           assert builtins.elem "gdm-greeter" c.users.groups.t1bridge.members;
           assert c.systemd.user.services.t1-touchbar.unitConfig.ConditionGroup == "t1bridge";
           assert c.systemd.user.services.t1-touchbar.environment ? T1BRIDGE_DESKTOP_PROVIDER;
           assert !(builtins.elem "gdm" c.users.groups.t1bridge.members);
           assert builtins.all (a: a.assertion) c.assertions;
           pkgs.runCommand "touchid-install-check" {} "touch $out";
        wifi-firmware-layout = pkgs.runCommand "mbp143-wifi-firmware-layout" {
          nativeBuildInputs = [ pkgs.zstd pkgs.xz ];
        } ''
          check_tree() {
          local tree=$1 expected=$2
          for name in brcmfmac43602-pcie.txt "brcmfmac43602-pcie.Apple Inc.-MacBookPro14,3.txt"; do
            if [ -f "$tree/$name.zst" ]; then
              zstd -dc < "$tree/$name.zst" > actual
            elif [ -f "$tree/$name.xz" ]; then
              xz -dc < "$tree/$name.xz" > actual
            else
              cp "$tree/$name" actual
            fi
            cmp actual "$expected"
          done
          test -f "$tree/brcmfmac43602-pcie.bin" || test -f "$tree/brcmfmac43602-pcie.bin.zst" || test -f "$tree/brcmfmac43602-pcie.bin.xz"
          }
          check_tree ${wifiCandidate.config.hardware.firmware}/lib/firmware/brcm ${./tests/fixtures/synthetic-nvram.txt}
          sed -e 's/^ccode=00$/ccode=FR/' -e 's/^regrev=245$/regrev=258/' ${./tests/fixtures/synthetic-nvram.txt} > expected258
          check_tree ${wifi258.config.hardware.firmware}/lib/firmware/brcm expected258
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
          nativeBuildInputs = [ pkgs.bash pkgs.shellcheck pkgs.python3 pkgs.perl pkgs.util-linux pkgs.patch ];
        } ''
          cp -r ${./.} source
          chmod -R u+w source
          cd source
          shellcheck touchid/gnome/provider touchid/*.sh touchid/guard-t1-ncm scripts/*.sh portable/*.sh qualification/*.sh offline/*.sh release/*.sh
          shellcheck tests/country43602.sh tests/d11ac.sh
          perl tests/vht80-macos.pl
          python3 -m unittest discover -s tests -v
          touch "$out"
        '';
      };
    };
}
