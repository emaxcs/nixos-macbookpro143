# SPDX-License-Identifier: MIT
{ config, lib, pkgs, utils, ... }:
let
  hw = config.hardware.macbookpro143;
  cfg = hw.touchId;
  managed = cfg.enrollmentUser != null;
  fingerprintRules = service: {
    # Keep the distribution's unix and deny rules intact. Skip exactly the
    # next module if the account check fails, including on module errors.
    security.pam.services.${service}.rules.auth = let
      order = config.security.pam.services.${service}.rules.auth.unix.order;
    in {
      t1Owner = {
        order = order - 2;
        control = "[success=ignore default=1]";
        modulePath = "${pkgs.pam}/lib/security/pam_succeed_if.so";
        args = [ "quiet" "user" "=" (if managed then cfg.enrollmentUser else "invalid") ];
      };
      t1Fingerprint = {
        order = order - 1;
        control = "sufficient";
        modulePath = "${lab.touchid-pam}/lib/security/pam_fprintd.so";
        args = [ "max-tries=1" "timeout=${toString cfg.pam.timeoutSeconds}" ];
      };
    };
  };
  kp = config.boot.kernelPackages;
  release = kp.kernel.modDirVersion;
  lab = import ../touchid { inherit pkgs; kernelPackages = kp; };
  drivers = map (pkg: pkg.override { packaged = true; }) [ lab.touchid-usb (lab.touchid-display.override { inherit (cfg) wakeDisplay; }) ];
  sleepHook = pkgs.writeShellApplication {
    name = "mbp143-t1bridge-socw";
    runtimeInputs = [ pkgs.coreutils pkgs.util-linux ];
    text = builtins.replaceStrings [ "guard-t1-ncm t1ncm0" ] [ "${tools}/guard-t1-ncm t1ncm0" ]
      (builtins.readFile ../scripts/t1-socw-sleep-hook.sh);
  };
  desktop = import ../touchid/gnome { inherit pkgs; };
  stage = if cfg.biometrics then "biometrics" else "display";
  tools = pkgs.runCommand "mbp143-t1-tools" {} ''
    mkdir "$out"
    ln -s ${lab.touchid-tools}/libexec/t1bridge/* "$out/"
    cp ${../touchid/guard-t1-ncm} "$out/guard-t1-ncm"
    substituteInPlace "$out/guard-t1-ncm" \
      --replace-fail '#!/bin/sh' '#!${pkgs.runtimeShell}' \
      --replace-fail 'readlink ' '${pkgs.coreutils}/bin/readlink ' \
      --replace-fail 'cat ' '${pkgs.coreutils}/bin/cat '
    chmod 0555 "$out/guard-t1-ncm"
  '';
  units = pkgs.runCommand "mbp143-t1-${stage}-units" {} ''
    bash ${../touchid/stage-units.sh} ${lab.touchid-source}/systemd "$out" \
      ${tools} ${pkgs.systemd}/bin/systemctl ${stage}
  '';
in {
  options.hardware.macbookpro143.touchId = {
    enable = lib.mkEnableOption "read-only iBridge diagnostic command";
    warmup = lib.mkEnableOption "prepare existing T1 storage and keybag in the background after approval, without requesting a scan";
    pam.screenLock = lib.mkEnableOption "experimental GNOME unlock in parallel with password for enrollmentUser";
    pam.polkit = lib.mkEnableOption "experimental fingerprint-first polkit-1, including administrative prompts, with Unix password fallback";
    pam.timeoutSeconds = lib.mkOption {
      type = lib.types.ints.between 1 30;
      default = 10;
      description = "Seconds allowed per fingerprint scan before Unix password fallback.";
    };
    pam.sudo = lib.mkEnableOption "experimental fingerprint-first sudo for enrollmentUser with Unix password fallback";
    experimentalSocw = lib.mkEnableOption "paired Apple SOCW for T1Bridge on S3 only (risk of firmware lockup)";
    wakeDisplay = lib.mkEnableOption "experimental T1 display wake at probe and resume (T1Bridge PR 47)";
    bootLab = lib.mkEnableOption "cold-boot T1 display and private USB stack in place of HID";
    greeter = lib.mkOption {
      type = lib.types.bool;
      default = cfg.bootLab && cfg.gnomeControls && config.services.displayManager.gdm.enable;
      defaultText = lib.literalExpression "bootLab && gnomeControls && GDM";
      description = "Run the normal Touch Bar renderer on the primary local GDM login screen.";
    };
    gnomeControls = lib.mkEnableOption "WirePlumber controls and optional GNOME Shell level display";
    rendererUsers = lib.mkOption {
      type = lib.types.listOf lib.types.str;
      default = [];
      description = "Explicit local accounts allowed to render the Touch Bar, without broker socket access.";
    };
    autoImport = lib.mkOption {
      type = lib.types.bool;
      default = cfg.biometrics;
      defaultText = lib.literalExpression "config.hardware.macbookpro143.touchId.biometrics";
      description = "Import matching factory calibration from the mounted Apple EFI once, only in the biometric lab.";
    };
    enrollmentUser = lib.mkOption {
      type = lib.types.nullOr (lib.types.strMatching "[a-z_][a-z0-9_-]*");
      default = null;
      description = "Allow one active local account to use fprintd even before first enrollment. Management requires administrator authentication. No implicit PAM.";
    };
    autoApproveExisting = lib.mkEnableOption "allow on-demand local fprintd after boot with existing calibration and keybag, without implicit PAM";
    biometrics = lib.mkEnableOption "experimental local fprintd and xART services without implicit PAM";
  };
  config = lib.mkMerge [
    {
      assertions = [
        { assertion = !cfg.pam.screenLock || (managed && cfg.biometrics && config.services.displayManager.gdm.enable
            && config.programs.dconf.enable && config.security.pam.services.login.unixAuth);
          message = "Touch ID unlock requires GDM, dconf, password login and managed biometrics."; }
        { assertion = !cfg.pam.polkit || (managed && cfg.biometrics && config.security.polkit.enable
            && config.security.pam.services.polkit-1.unixAuth && config.security.pam.services.polkit-1.rules.auth.unix.enable);
          message = "Touch ID Polkit requires enrollmentUser, the biometric lab, Polkit and Unix passwords."; }
        { assertion = !cfg.pam.sudo || (managed && cfg.biometrics && config.security.sudo.enable
            && config.security.pam.services.sudo.unixAuth && config.security.pam.services.sudo.rules.auth.unix.enable);
          message = "Touch ID sudo requires enrollmentUser, the biometric lab, sudo and Unix passwords."; }
        { assertion = !cfg.experimentalSocw || (cfg.bootLab && cfg.wakeDisplay);
          message = "Experimental T1Bridge SOCW requires the wakeDisplay lab."; }
        { assertion = !managed || (cfg.biometrics && !cfg.autoApproveExisting
            && (config.users.users.${cfg.enrollmentUser}.isNormalUser or false));
          message = "Touch ID enrollmentUser needs a declared normal account, biometrics and autoApproveExisting disabled."; }
        { assertion = !cfg.autoApproveExisting || cfg.biometrics; message = "Automatic approval requires the biometric lab."; }
        { assertion = !cfg.biometrics || cfg.bootLab;
          message = "Touch ID biometrics requires bootLab."; }
        { assertion = !cfg.bootLab || (cfg.enable && hw.enable && hw.experimentalAcknowledged
            && !hw.touchbar.enable && !hw.touchbar.socwResume && !hw.power.s2idle
            && release == "6.18.70");
          message = "T1 bootLab requires acknowledged MacBookPro14,3, probe, deep, Linux 6.18.70 and no legacy HID/SOCW."; }
        { assertion = !cfg.bootLab || (!config.services.fprintd.enablePam &&
            !config.services.fprintd.enable &&
            !(lib.any (s: s.fprintAuth) (lib.attrValues config.security.pam.services)));
          message = "Use only the dedicated T1 PAM options, without global fprintd activation."; }
      ];
    }
    (lib.mkIf cfg.pam.sudo (fingerprintRules "sudo"))
    (lib.mkIf cfg.pam.polkit (fingerprintRules "polkit-1"))
    (lib.mkIf cfg.pam.polkit {
      environment.systemPackages = [
        (lib.hiPrio (import ../touchid/polkit-fr.nix { inherit pkgs; polkit = config.security.polkit.package; }))
      ];
    })
    (lib.mkIf cfg.experimentalSocw {
      boot.extraModulePackages = [ kp.acpi_call ];
      boot.kernelModules = [ "acpi_call" ];
      systemd.services.systemd-suspend = {
        overrideStrategy = "asDropin";
        serviceConfig = {
          ExecStartPre = [ "${lib.getExe sleepHook} pre suspend t1bridge" ];
          ExecStopPost = [ "${lib.getExe sleepHook} post suspend t1bridge" ];
        };
      };
    })
    (lib.mkIf cfg.enable { environment.systemPackages = [ lab.touchid-probe ]; })
    (lib.mkIf cfg.bootLab {
      boot.extraModulePackages = drivers;
      boot.initrd.kernelModules = lib.mkBefore [ "t1_cfgsel" ];
      boot.extraModprobeConfig = "softdep xhci_pci pre: t1_cfgsel";
      boot.blacklistedKernelModules = [ "apple_ibridge" "apple_touchbar" "apple_ib_tb" "apple_ib_als" ];
      boot.kernelModules = [ "apple_t1_ncm" "appletbdrm" ];
      users.groups.t1bridge.members = cfg.rendererUsers;
      systemd.user.services.t1-touchbar = {
        overrideStrategy = "asDropin";
        wantedBy = [ "graphical-session.target" ];
        unitConfig.ConditionGroup = "t1bridge";
      };
      services.udev.packages = [ units ];
      systemd.packages = [ units ];
      systemd.network.links."50-t1bridge-ncm" = {
        matchConfig = { Driver = "apple_t1_ncm"; Type = "ether"; };
        linkConfig = { Name = "t1ncm0"; Property = "ID_NET_MANAGED_BY=org.t1bridge NM_UNMANAGED=1"; };
      };
      networking.networkmanager.unmanaged = [ "interface-name:t1ncm0" ];
      systemd.tmpfiles.rules = [ "d /run/t1bridge 0750 root t1bridge -" ];
      system.build.touchIdUnits = units;
    })
    (lib.mkIf cfg.greeter {
      assertions = [{
        assertion = cfg.bootLab && config.services.displayManager.gdm.enable
          && (config.users.users.gdm-greeter.isSystemUser or false);
        message = "Touch Bar login controls require T1Bridge and the GDM greeter account.";
      }];
      # The active-seat check still applies. Both biometric sockets stay root-only.
      users.groups.t1bridge.members = [ "gdm-greeter" ];
    })
    (lib.mkIf (cfg.bootLab && cfg.gnomeControls) {
      environment.systemPackages = [ desktop ];
      systemd.user.services.t1-touchbar.environment.T1BRIDGE_DESKTOP_PROVIDER =
        "${desktop}/bin/t1bridge-gnome-provider";
    })
    (lib.mkIf (cfg.biometrics && cfg.autoImport) {
      systemd.timers.mbp143-t1-calibration = {
        wantedBy = [ "timers.target" ];
        timerConfig = { OnBootSec = "20s"; AccuracySec = "1s"; };
      };
      systemd.services.mbp143-t1-calibration = {
        description = "Import matching Apple T1 calibration from local EFI";
        requires = [ "t1-ncm-ready@t1ncm0.service" ];
        after = [ "t1-ncm-ready@t1ncm0.service" "systemd-tmpfiles-setup.service" "systemd-udev-trigger.service" "local-fs.target" ];
        before = [ "fprintd.service" "t1-touchid-auth.service" ];
        unitConfig = {
          ConditionPathIsMountPoint = "/boot";
          ConditionFileNotEmpty = "/boot/EFI/APPLE/EMBEDDEDOS/FDRData";
          ConditionPathExists = "!/var/lib/t1bridge/machine-data/calibration.fscl";
        };
        serviceConfig = {
          Type = "oneshot";
          TimeoutStartSec = 45;
          UMask = "0077";
          NoNewPrivileges = true;
          CapabilityBoundingSet = "";
          ProtectSystem = "strict";
          ProtectHome = true;
          ProtectKernelModules = true;
          ProtectKernelTunables = true;
          ProtectControlGroups = true;
          IPAddressDeny = "any";
          IPAddressAllow = "fe80::/10";
          PrivateTmp = true;
          RestrictAddressFamilies = [ "AF_UNIX" "AF_NETLINK" "AF_INET6" ];
          DevicePolicy = "closed";
          DeviceAllow = [ "char-usb_device rw" ];
          ReadOnlyPaths = [ "/boot" ];
          ReadWritePaths = [ "/var/lib/t1bridge/machine-data" "/run/lock/t1-touchid-sep.lock" ];
        };
        script = ''
          set -eu
          test "$(cat /sys/class/dmi/id/product_name)" = MacBookPro14,3
          test "$(${pkgs.util-linux}/bin/findmnt -no FSTYPE --mountpoint /boot)" = vfat
          test ! -L /var/lib/t1bridge/machine-data/calibration.fscl
          for n in {1..15}; do
            if ${tools}/guard-t1-ncm t1ncm0 2>/dev/null; then
              ${lab.touchid-import}/libexec/t1-import-backup /boot
              test -s /var/lib/t1bridge/machine-data/calibration.fscl
              exit 0
            fi
            sleep 1
          done
          echo "T1 configuration 2 unavailable" >&2
          exit 1
        '';
      };
    })
    (lib.mkIf managed {
      # Give the factory import timer a head start. After= waits for a running import.
      systemd.timers.mbp143-t1-approve = {
        wantedBy = [ "timers.target" ];
        timerConfig = { OnBootSec = "25s"; AccuracySec = "1s"; };
      };
    })
    (lib.mkIf cfg.warmup {
      assertions = [{
        assertion = managed && cfg.biometrics && (cfg.pam.sudo || cfg.pam.polkit || cfg.pam.screenLock);
        message = "Touch ID warmup requires managed biometrics and at least one active PAM integration.";
      }];
      # Do not pull storage into the initial transaction. Its conditions
      # must be evaluated after approval and only with an existing keybag.
      systemd.services.mbp143-t1-warmup = {
        description = "Prepare existing Touch ID storage without a biometric request";
        wantedBy = [ "mbp143-t1-approve.service" ];
        after = [ "mbp143-t1-approve.service" ];
        unitConfig = {
          ConditionPathExists = "/run/t1-lab-approved";
          ConditionFileNotEmpty = "/var/lib/t1bridge/touch-id/keybag.state";
        };
        serviceConfig = {
          Type = "oneshot";
          ExecStart = "${pkgs.systemd}/bin/systemctl --no-block --job-mode=fail start t1-xart-storage@t1ncm0.service";
          TimeoutStartSec = 5;
          NoNewPrivileges = true;
          ProtectSystem = "strict";
          ProtectHome = true;
          PrivateDevices = true;
          RestrictAddressFamilies = [ "AF_UNIX" ];
          CapabilityBoundingSet = "";
        };
      };
    })
    (lib.mkIf (cfg.autoApproveExisting || managed) {
      systemd.services.mbp143-t1-approve = {
        description = "Allow on-demand local T1 requests";
        wantedBy = lib.optional (!managed) "multi-user.target";
        requires = [ "nftables.service" "t1-ncm-ready@t1ncm0.service" ];
        after = [ "nftables.service" "t1-ncm-ready@t1ncm0.service" ]
          ++ lib.optional (managed && cfg.autoImport) "mbp143-t1-calibration.service";
        unitConfig.ConditionFileNotEmpty = [
          "/var/lib/t1bridge/machine-data/calibration.fscl"
        ] ++ lib.optional (!managed) "/var/lib/t1bridge/touch-id/keybag.state";
        serviceConfig = {
          Type = "oneshot";
          RemainAfterExit = true;
          NoNewPrivileges = true;
          RestrictAddressFamilies = [ "AF_UNIX" ];
          ProtectSystem = "full";
          ProtectHome = true;
          CapabilityBoundingSet = "";
          ExecStop = "${pkgs.coreutils}/bin/rm -f /run/t1-lab-approved";
        };
        script = ''
          set -eu
          test "$(cat /sys/class/dmi/id/product_name)" = MacBookPro14,3
          ${tools}/guard-t1-ncm t1ncm0
          install -m 0600 /dev/null /run/t1-lab-approved
        '';
      };
    })
    # Separate GDM conversation. Fail closed even on PAM_IGNORE and refuse
    # session creation or password changes through the biometric service.
    (lib.mkIf cfg.pam.screenLock {
      security.pam.services.gdm-fingerprint = let
        pam = name: control: {
          inherit name control;
          modulePath = "${config.security.pam.package}/lib/security/pam_${name}.so";
        };
        deny = utils.pam.autoOrderRules [ (pam "deny" "required") ];
      in {
        useDefaultRules = false;
        rules = {
          auth = utils.pam.autoOrderRules [
            ((pam "succeed_if" "[success=ok default=die]") // {
              args = [ "quiet" "user" "=" (if managed then cfg.enrollmentUser else "invalid") ];
            })
            (pam "shells" "required")
            (pam "nologin" "requisite")
            ((pam "faillock" "requisite") // { settings.preauth = true; })
            {
              name = "fprintd";
              control = "[success=ok default=die]";
              modulePath = "${lab.touchid-pam}/lib/security/pam_fprintd.so";
              args = [ "max-tries=1" "timeout=${toString cfg.pam.timeoutSeconds}" ];
            }
          ];
          account = utils.pam.autoOrderRules [ { name = "login"; control = "include"; modulePath = "login"; } ];
          password = deny;
          session = deny;
        };
      };
    })
    # GNOME Shell uses the user profile for unlock and GDM uses its own
    # profile for login. Keep the greeter password-only.
    (lib.mkIf (cfg.biometrics && config.services.displayManager.gdm.enable) {
      programs.dconf.profiles = lib.genAttrs [ "user" "gdm" ] (profile: {
        databases = lib.mkAfter [ {
          lockAll = true;
          settings."org/gnome/login-screen" = {
            enable-fingerprint-authentication = cfg.pam.screenLock && profile == "user";
            enable-password-authentication = true;
          };
        } ];
      });
    })
    (lib.mkIf cfg.biometrics {
      # NixOS GDM creates gdm-fingerprint even with services.fprintd.enablePam=false.
      # Register the matched pair separately from the optional PAM rules.
      services.dbus.packages = [ lab.touchid-fprintd ];
      systemd.packages = [ lab.touchid-fprintd ];
      environment.systemPackages = [ lab.touchid-fprintd lab.touchid-manager ];
      security.polkit.enable = true;
      security.polkit.extraConfig = ''
        polkit.addRule(function(action, subject) {
          if (action.id.indexOf("net.reactivated.fprint.") === 0 &&
              (!subject.local || !subject.active || action.id.endsWith(".setusername")))
            return polkit.Result.NO;
          ${lib.optionalString managed ''
            if (action.id.indexOf("net.reactivated.fprint.") === 0) {
              if (subject.user !== ${builtins.toJSON cfg.enrollmentUser}) return polkit.Result.NO;
              if (action.id === "net.reactivated.fprint.device.enroll")
                return polkit.Result.AUTH_ADMIN;
              if (action.id !== "net.reactivated.fprint.device.verify") return polkit.Result.NO;
            }
          ''}
        });
      '';
      systemd.tmpfiles.packages = [ units ];
      networking.nftables.enable = true;
      networking.nftables.tables.t1lab = { family = "inet"; content = builtins.readFile ../touchid/isolation.nft; };
      networking.firewall.enable = true;
      networking.firewall.extraInputRules = ''
        iifname "t1ncm0" ip6 saddr fe80::/10 ip6 daddr fe80::/10 tcp dport 61500 accept
      '';
      # After= alone also completes when the initial relay start fails.
      # Only gate the initial request. The broker owns later relay stop/start.
      systemd.services.mbp143-t1-ready = {
        description = "Wait for the existing T1 keybag relay before fingerprint requests";
        requires = [ "t1-xart-storage@t1ncm0.service" ];
        wants = [ "t1bridge-keybag.service" ];
        after = [ "t1-xart-storage@t1ncm0.service" "t1bridge-keybag.service" ];
        unitConfig.ConditionPathExists = [
          "/run/t1-lab-approved"
          "/var/lib/t1bridge/touch-id/keybag.state"
        ];
        serviceConfig = {
          Type = "oneshot";
          TimeoutStartSec = 12;
          NoNewPrivileges = true;
          ProtectSystem = "strict";
          ProtectHome = true;
          PrivateDevices = true;
          RestrictAddressFamilies = [ "AF_UNIX" ];
        };
        path = [ pkgs.systemd pkgs.coreutils ];
        script = builtins.readFile ../touchid/wait-relay.sh;
      };
      # Approval required. No enrollment or broker socket at boot.
      systemd.services.fprintd = {
        overrideStrategy = "asDropin";
        requires = [ "mbp143-t1-ready.service" "t1bridge-fingerprint.socket" "t1-touchid-auth.socket" "t1-xart-storage@t1ncm0.service" ];
        after = [ "mbp143-t1-ready.service" "t1bridge-fingerprint.socket" "t1-touchid-auth.socket" "t1-xart-storage@t1ncm0.service" ];
        unitConfig.ConditionPathExists = "/run/t1-lab-approved";
      };
    })
  ];
}
