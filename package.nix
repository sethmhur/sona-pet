# Sona Pet, packaged the way a nixpkgs package is written.
#
# Sona Community builds it with pkgs.callPackage and the catalog's own
# nixpkgs, so every input below comes from nixpkgs. The program itself
# is plain Python with GTK 3 and GStreamer: this installs its files and
# wraps the starter with the paths it needs at run time.
{ lib
, stdenv
, python3
, gtk3
, atk
, cairo
, gdk-pixbuf
, glib
, pango
, gobject-introspection
, librsvg
, webp-pixbuf-loader
, adwaita-icon-theme
, gsettings-desktop-schemas
, gst_all_1
, wrapGAppsHook3
, makeWrapper
, copyDesktopItems
, makeDesktopItem
}:

let
  pythonEnv = python3.withPackages (ps: [ ps.pygobject3 ]);
in
stdenv.mkDerivation {
  pname = "sona-pet";
  version = "2.0.0";

  src = ./.;

  nativeBuildInputs = [
    copyDesktopItems
    gobject-introspection
    makeWrapper
    wrapGAppsHook3
  ];

  buildInputs = [
    adwaita-icon-theme
    atk
    cairo
    gdk-pixbuf
    glib
    gsettings-desktop-schemas
    gst_all_1.gst-plugins-base
    gst_all_1.gst-plugins-good
    gst_all_1.gst-plugins-ugly
    gst_all_1.gstreamer
    gtk3
    librsvg
    pango
    pythonEnv
    webp-pixbuf-loader
  ];

  desktopItems = [
    (makeDesktopItem {
      name = "sona-pet";
      exec = "sona-pet";
      desktopName = "Sona Pet";
      comment = "Accessible tests and drills";
      categories = [ "Education" ];
    })
  ];

  dontBuild = true;

  installPhase = ''
    runHook preInstall

    install -Dm755 sona-pet "$out/bin/sona-pet"
    substituteInPlace "$out/bin/sona-pet" \
      --replace-fail "/usr/bin/env python3" "${pythonEnv}/bin/python"
    mkdir -p "$out/share/sona-pet"
    cp -r sona_pet "$out/share/sona-pet/sona_pet"

    runHook postInstall
  '';

  # What the starter needs besides what wrapGAppsHook already sets:
  # the program's own modules, the typelibs it opens (Gtk, Gst, Rsvg
  # and what they rest on), and the GStreamer plugins that play sounds.
  preFixup = ''
    gappsWrapperArgs+=(
      --prefix PYTHONPATH : "$out/share/sona-pet"
      --prefix GI_TYPELIB_PATH : "${glib}/lib/girepository-1.0:${atk}/lib/girepository-1.0:${cairo}/lib/girepository-1.0:${gdk-pixbuf}/lib/girepository-1.0:${pango}/lib/girepository-1.0:${gtk3}/lib/girepository-1.0:${librsvg}/lib/girepository-1.0:${gst_all_1.gstreamer}/lib/girepository-1.0"
      --prefix GST_PLUGIN_SYSTEM_PATH : "${gst_all_1.gst-plugins-base}/lib/gstreamer-1.0:${gst_all_1.gst-plugins-good}/lib/gstreamer-1.0:${gst_all_1.gst-plugins-ugly}/lib/gstreamer-1.0"
    )
    if [ -n "''${GDK_PIXBUF_MODULE_FILE-}" ]; then
      gappsWrapperArgs+=(--set GDK_PIXBUF_MODULE_FILE "$GDK_PIXBUF_MODULE_FILE")
    fi
  '';

  meta = {
    mainProgram = "sona-pet";
  };
}
