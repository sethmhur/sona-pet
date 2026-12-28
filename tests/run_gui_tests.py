"""Run the GTK display tests on a hidden Xvfb display.

Isolation, per Sona rules: own XDG_RUNTIME_DIR, HOME, and
XDG_CONFIG_HOME, own D-Bus session, own hidden display. Never the
person's real display. Usage: python3 tests/run_gui_tests.py
"""

import os
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def main():
    if os.environ.get("SONA_PET_GUI_WRAPPED") != "1":
        env = dict(os.environ, SONA_PET_GUI_WRAPPED="1")
        os.execvpe("dbus-run-session",
                   ["dbus-run-session", sys.executable, __file__] +
                   sys.argv[1:], env)
    tmp = tempfile.mkdtemp(prefix="sona-pet-gui-")
    runtime = os.path.join(tmp, "rt")
    home = os.path.join(tmp, "home")
    config = os.path.join(tmp, "config")
    shots = os.path.join(tmp, "shots")
    for folder in (runtime, home, config, shots):
        os.makedirs(folder, exist_ok=True)
    os.chmod(runtime, 0o700)
    display = None
    for number in range(99, 90, -1):
        lock = "/tmp/.X11-unix/X%d" % number
        if not os.path.exists(lock):
            display = ":%d" % number
            break
    if display is None:
        print("No free hidden display.")
        return 2
    env = dict(os.environ)
    env["XDG_RUNTIME_DIR"] = runtime
    env["HOME"] = home
    env["XDG_CONFIG_HOME"] = config
    env.pop("WAYLAND_DISPLAY", None)
    env["DISPLAY"] = display
    env["SONA_PET_SHOT_DIR"] = shots
    assert env["DISPLAY"] != ":0", "refusing the real display"
    xvfb = subprocess.Popen(
        ["Xvfb", display, "-nolisten", "tcp", "-screen", "0",
         "900x700x24"], env=env, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            if os.path.exists("/tmp/.X11-unix/X%s" % display[1:]):
                break
            time.sleep(0.1)
        else:
            print("Xvfb did not start.")
            return 2
        print("Hidden display:", display)
        print("Shots dir:", shots)
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "tests.test_gtk", "-v"],
            cwd=ROOT, env=env)
        print("Shots dir:", shots)
        return proc.returncode
    finally:
        xvfb.terminate()
        try:
            xvfb.wait(timeout=10)
        except subprocess.TimeoutExpired:
            xvfb.kill()


if __name__ == "__main__":
    sys.exit(main())
