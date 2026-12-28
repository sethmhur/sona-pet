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


def _elf_class(path):
    """ELF class of a file: '32', '64', or None when unknown."""
    try:
        with open(path, "rb") as handle:
            magic = handle.read(5)
    except OSError:
        return None
    if len(magic) < 5 or magic[:4] != b"\x7fELF":
        return None
    return {1: "32", 2: "64"}.get(magic[4])


def _ships_32bit(lib_dir):
    """True when a lib folder holds a 32-bit library."""
    try:
        names = sorted(os.listdir(lib_dir))
    except OSError:
        return False
    for name in names:
        if ".so" not in name:
            continue
        if _elf_class(os.path.join(lib_dir, name)) == "32":
            return True
    return False


def usable_dirs(dirs):
    """Drop folders from packages that ship 32-bit libraries.

    A 32-bit typelib or plugin folder sorts innocently among the
    64-bit ones, then kills the process when GI loads it. Folders
    with no readable libraries are kept.
    """
    kept = []
    for folder in dirs:
        folder = os.path.abspath(folder)
        if _ships_32bit(folder) or _ships_32bit(
                os.path.dirname(folder)):
            continue
        kept.append(folder)
    return kept


def _pygobject_path():
    """Site-packages for this interpreter's pygobject, if present."""
    want = "/python%d.%d/" % (sys.version_info[0], sys.version_info[1])
    fallback = None
    for path in sorted(glob.glob(
            "/nix/store/*-pygobject-*/lib/python3*/site-packages")):
        init = os.path.join(path, "gi", "__init__.py")
        if not os.path.exists(init):
            continue
        if want in path:
            return path
        if fallback is None:
            fallback = path
    return fallback


def ensure():
    """Make gi importable. Returns True when GTK can load."""
    if _gi_works():
        return True
    found = _pygobject_path()
    if found is not None and found not in sys.path:
        sys.path.insert(0, found)
    if not _gi_works():
        return False
    typelibs = usable_dirs(
        sorted(glob.glob("/nix/store/*/lib/girepository-1.0")))
    if typelibs:
        old = os.environ.get("GI_TYPELIB_PATH", "")
        combo = ":".join(typelibs)
        os.environ["GI_TYPELIB_PATH"] = combo + (":" + old if old else "")
    for cache in sorted(glob.glob("/nix/store/*-gdk-pixbuf-loaders.cache")):
        if os.path.isfile(cache):
            os.environ.setdefault("GDK_PIXBUF_MODULE_FILE", cache)
            break
    plugins = usable_dirs(
        sorted(glob.glob("/nix/store/*/lib/gstreamer-1.0")))
    if plugins:
        old = os.environ.get("GST_PLUGIN_SYSTEM_PATH", "")
        combo = ":".join(plugins)
        os.environ["GST_PLUGIN_SYSTEM_PATH"] = combo + (
            ":" + old if old else "")
    return True
