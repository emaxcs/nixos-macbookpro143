{ ... }: {
  fileSystems."/" = { device = "/dev/disk/by-label/test-root"; fsType = "ext4"; };
  fileSystems."/boot" = { device = "/dev/disk/by-label/test-esp"; fsType = "vfat"; };
}
