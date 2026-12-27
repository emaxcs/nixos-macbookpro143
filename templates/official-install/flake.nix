{
  description = "Local MacBookPro14,3 NixOS configuration";
  inputs = {
    mbp143.url = "path:./mbp143-source";
    nixpkgs.follows = "mbp143/nixpkgs";
  };
  outputs = { nixpkgs, mbp143, ... }: {
    nixosConfigurations.macbookpro143 = nixpkgs.lib.nixosSystem {
      system = "x86_64-linux";
      modules = [
        ./configuration.nix
        ./mbp143.nix
        mbp143.nixosModules.default
        { nix.settings.experimental-features = [ "nix-command" "flakes" ]; }
      ];
    };
  };
}
