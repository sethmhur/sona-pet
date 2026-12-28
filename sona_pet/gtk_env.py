"""Find this system's GTK bindings and set up paths. Import first.

On Sona (NixOS) the pieces exist but are not on the default paths:
PyGObject lives in the Nix store and the typelibs are scattered
across store paths. ensure() wires them up. On systems where gi
already imports, it does nothing.
"""

import glob
import os
import sys


def _gi_works():
    try:
        import gi
        return hasattr(gi, "require_version")
    except ImportError:
        return False


def ensure():
    """Make gi importable. Returns True when GTK can load."""
    if _gi_works():
        return True
    for path in sorted(glob.glob(
            "/nix/store/*-pygobject-*/lib/python3*/site-packages")):
        init = os.path.join(path, "gi", "__init__.py")
        if os.path.exists(init) and path not in sys.path:
            sys.path.insert(0, path)
            break
    if not _gi_works():
        return False
    typelibs = sorted(glob.glob("/nix/store/*/lib/girepository-1.0"))
    if typelibs:
        old = os.environ.get("GI_TYPELIB_PATH", "")
        combo = ":".join(typelibs)
        os.environ["GI_TYPELIB_PATH"] = combo + (":" + old if old else "")
    for cache in sorted(glob.glob("/nix/store/*-gdk-pixbuf-loaders.cache")):
        if os.path.isfile(cache):
            os.environ.setdefault("GDK_PIXBUF_MODULE_FILE", cache)
            break
    plugins = sorted(glob.glob("/nix/store/*/lib/gstreamer-1.0"))
    if plugins:
        old = os.environ.get("GST_PLUGIN_SYSTEM_PATH", "")
        combo = ":".join(plugins)
        os.environ["GST_PLUGIN_SYSTEM_PATH"] = combo + (
            ":" + old if old else "")
    return True
