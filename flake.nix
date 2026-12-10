{
  description = "Component inventory desktop UI";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs = { self, nixpkgs }:
    let
      system = "x86_64-linux";
      pkgs = nixpkgs.legacyPackages.${system};
      python = pkgs.python3.withPackages (ps: [ ps.tkinter ]);
      uiBinary = pkgs.writeShellApplication {
        name = "component-inventory-ui";
        text = ''
          exec ${python}/bin/python3 ${self}/ui_app.py
        '';
      };
      uiDesktopItem = pkgs.makeDesktopItem {
        name = "component-inventory-ui";
        desktopName = "Component Inventory";
        comment = "Browse and search the electronic component inventory";
        exec = "component-inventory-ui";
        categories = [ "Utility" ];
      };
      uiPackage = pkgs.symlinkJoin {
        name = "component-inventory-ui";
        paths = [ uiBinary uiDesktopItem ];
      };
      uiApp = {
        type = "app";
        program = "${uiPackage}/bin/component-inventory-ui";
      };
    in
    {
      packages.${system}.default = uiPackage;

      apps.${system} = {
        ui = uiApp;
        default = uiApp;
      };

      devShells.${system}.default = pkgs.mkShell {
        packages = [ python ];
      };
    };
}
