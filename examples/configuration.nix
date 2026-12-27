# Import inputs.mbp143.nixosModules.default in your existing system flake.
# This is a fragment, not a complete installation or disk configuration.
{ ... }:
{
  hardware.macbookpro143 = {
    enable = true;
    experimentalAcknowledged = false;
    touchbar.enable = false;
    audio.enable = false;
    wifi.nvramFile = null;
    power = {
      nvmeD3coldWorkaround = false;
      s2idle = false;
    };
  };
}
