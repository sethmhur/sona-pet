"""Headless GTK checks: every name, property, and method we use exists.

Catches typos and wrong API without opening any window. Real widget
behavior is covered by tests/test_gtk.py on a hidden display.
"""

import ast
import os
import unittest

from sona_pet import gtk_env

HAVE_GI = gtk_env.ensure()

MODULES = ("Gtk", "Gdk", "Pango", "PangoCairo", "Gst", "Rsvg", "Atspi",
           "GdkPixbuf", "GLib", "GObject")

# Class name -> method names the front end calls on it.
METHODS = {
    "Gtk.Window": ["set_default_size", "set_title", "add", "show_all",
                   "destroy", "get_window", "get_size"],
    "Gtk.Dialog": ["add_buttons", "get_content_area", "run", "destroy",
                   "show_all", "set_default_response"],
    "Gtk.Box": ["pack_start", "add", "remove", "get_children", "show_all",
                "set_border_width", "set_spacing"],
    "Gtk.Grid": ["attach"],
    "Gtk.Label": ["set_text", "get_text", "set_markup", "set_line_wrap",
                  "set_selectable", "set_can_focus", "grab_focus",
                  "set_mnemonic_widget", "set_tooltip_text",
                  "get_accessible"],
    "Gtk.Entry": ["set_text", "get_text", "set_visibility",
                  "set_placeholder_text", "grab_focus"],
    "Gtk.TextView": ["set_wrap_mode", "set_editable", "get_buffer",
                     "grab_focus"],
    "Gtk.TextBuffer": ["set_text", "get_text", "get_start_iter",
                       "get_end_iter"],
    "Gtk.Button": ["connect", "set_label", "get_label", "clicked",
                   "grab_focus"],
    "Gtk.CheckButton": ["get_active"],
    "Gtk.RadioButton": ["get_active", "set_active", "set_can_focus",
                        "new_with_mnemonic",
                        "new_with_mnemonic_from_widget"],
    "Gtk.ComboBoxText": ["append", "remove_all", "set_active",
                         "set_active_id", "get_active", "get_active_id"],
    "Gtk.Frame": ["add"],
    "Gtk.Image": ["set_from_pixbuf", "set_from_icon_name", "clear",
                  "set_tooltip_text", "get_accessible"],
    "Gtk.ScrolledWindow": ["set_policy", "set_min_content_height", "add"],
    "Gtk.Stack": ["add", "remove", "set_visible_child",
                  "set_transition_type"],
    "Gtk.FileChooserDialog": ["get_filename"],
    "Gtk.MessageDialog": [],
    "Gtk.PrintOperation": ["set_job_name", "set_print_settings",
                           "set_export_filename", "run",
                           "set_n_pages", "connect"],
    "Gtk.PrintSettings": ["set", "get"],
    "Gtk.PrintContext": ["create_pango_layout", "get_width", "get_height",
                         "get_cairo_context"],
    "Gtk.CssProvider": ["load_from_data"],
    "Gtk.Settings": ["get_default", "set_property"],
    "Gtk.StyleContext": ["add_provider_for_screen"],
    "Gtk.AccelGroup": [],
    "Gdk.Screen": ["get_default"],
    "GdkPixbuf.Pixbuf": ["new_from_file", "get_width", "get_height",
                         "scale_simple", "savev"],
    "Pango.Layout": ["set_font_description", "set_width", "set_text",
                     "get_line_count"],
    "Pango.FontDescription": [],
    "Gst.Element": ["set_state"],
    "Gst.ElementFactory": ["make"],
    "Gst.Bus": ["add_signal_watch", "remove_signal_watch",
                "timed_pop_filtered", "connect"],
    "Rsvg.Handle": ["new_from_file", "get_dimensions", "get_pixbuf"],
}


def source_files():
    root = os.path.join(os.path.dirname(__file__), "..", "sona_pet")
    for name in sorted(os.listdir(root)):
        if name.startswith("gtk_") and name.endswith(".py"):
            yield os.path.join(root, name)


def collect_names():
    """Find Module.Name uses in our GTK sources via AST."""
    found = set()
    for path in source_files():
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute):
                value = node.value
                if isinstance(value, ast.Name) and value.id in MODULES:
                    found.add((value.id, node.attr))
    return found


def collect_kwargs():
    """Find constructor kwargs per GTK class via AST."""
    found = {}
    for path in source_files():
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read())
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            if isinstance(func, ast.Attribute) and isinstance(
                    func.value, ast.Name) and func.value.id in MODULES:
                cls = "%s.%s" % (func.value.id, func.attr)
                for word in node.keywords:
                    if word.arg:
                        found.setdefault(cls, set()).add(word.arg)
    return found


class GtkApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not HAVE_GI:
            raise unittest.SkipTest("no GTK bindings")
        import gi
        cls.modules = {}
        for name, version in (("Gtk", "3.0"), ("Gdk", "3.0"),
                              ("Pango", "1.0"), ("PangoCairo", "1.0"),
                              ("Gst", "1.0"), ("Rsvg", "2.0"),
                              ("Atspi", "2.0"), ("GdkPixbuf", "2.0")):
            gi.require_version(name, version)
        from gi.repository import (Atspi, Gdk, GdkPixbuf, GLib, GObject,
                                   Gst, Gtk, Pango, PangoCairo, Rsvg)
        cls.modules = {"Gtk": Gtk, "Gdk": Gdk, "Pango": Pango,
                       "PangoCairo": PangoCairo, "Gst": Gst,
                       "Rsvg": Rsvg, "Atspi": Atspi,
                       "GdkPixbuf": GdkPixbuf, "GLib": GLib,
                       "GObject": GObject}

    def test_names_exist(self):
        for module, name in sorted(collect_names()):
            self.assertTrue(hasattr(self.modules[module], name),
                            "%s.%s" % (module, name))

    def test_constructor_kwargs_are_properties(self):
        for cls_name, kwargs in sorted(collect_kwargs().items()):
            module, _, name = cls_name.partition(".")
            cls = getattr(self.modules[module], name)
            if not isinstance(cls, type):
                continue
            for kwarg in sorted(kwargs):
                self.assertIsNotNone(
                    cls.find_property(kwarg), "%s %s" % (cls_name, kwarg))

    def test_methods_exist(self):
        for cls_name, methods in sorted(METHODS.items()):
            module, _, name = cls_name.partition(".")
            cls = getattr(self.modules[module], name)
            for method in methods:
                self.assertTrue(hasattr(cls, method),
                                "%s.%s" % (cls_name, method))


if __name__ == "__main__":
    unittest.main()
