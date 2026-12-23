import os
import sys
import shutil
import tempfile
import subprocess
import threading
import webview
import updater
import tkinter as tk
from tkinter import messagebox
from http.server import ThreadingHTTPServer
import finder

APP_NAME = "ogtool"
CURRENT_VERSION = "1.0.2"
APP_EXE = os.path.basename(sys.executable) if getattr(sys, "frozen", False) else "ogtool.exe"


def check_for_updates():
    result = updater.check_update(CURRENT_VERSION)

    if not result.get("available"):
        return

    root = tk.Tk()
    root.withdraw()

    answer = messagebox.askyesno(
        APP_NAME,
        "Version " + result["version"] +
        " is available!\n\nInstall it now?"
    )

    root.destroy()

    if not answer:
        return

    app_dir = (
        os.path.dirname(sys.executable)
        if getattr(sys, "frozen", False)
        else os.path.dirname(os.path.abspath(__file__))
    )

    helper = os.path.join(app_dir, "install_update.exe")

    if not os.path.isfile(helper):
        messagebox.showerror(
            APP_NAME,
            "Update helper is missing. Please install the updated app."
        )
        return

    zip_path = os.path.join(
        tempfile.gettempdir(),
        "ogtool_update.zip"
    )

    if not updater.download_update(result["url"], zip_path):
        messagebox.showerror(APP_NAME, "Update download failed.")
        return

    helper_copy = os.path.join(
        tempfile.gettempdir(),
        "ogtool_install_helper.exe"
    )

    shutil.copy2(helper, helper_copy)

    subprocess.Popen([
        helper_copy,
        zip_path,
        app_dir,
        APP_EXE,
        str(os.getpid())
    ])

    sys.exit(0)


check_for_updates()

server = ThreadingHTTPServer(
    ("127.0.0.1", 8000),
    finder.App
)

threading.Thread(
    target=server.serve_forever,
    daemon=True
).start()

webview.create_window(
    APP_NAME,
    "http://127.0.0.1:8000",
    width=1250,
    height=850,
    min_size=(850, 600)
)

try:
    webview.start()
finally:
    server.shutdown()
    finder.db.close()
