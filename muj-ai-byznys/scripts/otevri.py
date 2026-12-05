"""The one door that opens a file or folder in the person's own program: a folder in Explorer, Finder or the Linux file
manager; with `text`, a file in a text editor (Notepad, TextEdit). False when nothing could open it (no screen)."""
import os
import subprocess
import sys


def otevri(path, text=False):
    path = str(path)
    if os.name == "nt" and not text:
        try:
            os.startfile(path)  # explorer.exe exits 1 even when it opened, so its code proves nothing
            return True
        except OSError:
            return False
    if os.name == "nt":
        cmd = [os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "notepad.exe"), path]
    elif sys.platform == "darwin":
        cmd = ["open", "-t", path] if text else ["open", path]
    elif os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        cmd = ["xdg-open", path]
    else:
        return False  # no screen: never claim it is open
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=os.name != "nt")
        return True
    except OSError:
        return False
