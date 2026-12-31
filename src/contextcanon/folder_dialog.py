"""Desktop picker for the loopback GUI. Never register a folder on selection."""
import os
import shutil
import subprocess
import sys

from .dependency_core import GraphError


def choose_folder():
    if os.name != "nt" and not (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        raise GraphError("No desktop display available")
    if os.name == "nt":
        program = os.path.join(os.environ["SystemRoot"], "System32", "WindowsPowerShell",
                               "v1.0", "powershell.exe")
        command = [program, "-NoProfile", "-STA", "-Command", """
Add-Type -AssemblyName System.Windows.Forms
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$picker = New-Object System.Windows.Forms.FolderBrowserDialog
$picker.Description = 'Choose a local project folder'
$picker.ShowNewFolderButton = $false
if ($picker.ShowDialog() -eq 'OK') { [Console]::Write($picker.SelectedPath) }
"""]
    elif shutil.which("zenity"):
        command = ["zenity", "--file-selection", "--directory", "--title=Choose a local project folder"]
    elif shutil.which("kdialog"):
        command = ["kdialog", "--getexistingdirectory"]
    else:
        # Run Tk on its own main thread. A server worker cannot own its event loop.
        command = [sys.executable, "-I", "-c", """
from tkinter import filedialog
import sys
sys.stdout.buffer.write(filedialog.askdirectory(mustexist=True).encode("utf-8"))
"""]
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                timeout=300, check=False)
        if result.returncode == 0:
            return result.stdout.decode("utf-8").rstrip("\r\n")
        if command[0] in ("zenity", "kdialog") and result.returncode == 1:
            return ""
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
        pass
    raise GraphError("Folder picker unavailable. Paste the absolute folder path instead.")
