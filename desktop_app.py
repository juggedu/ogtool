"""Windows desktop launcher for ogtool."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from http.server import ThreadingHTTPServer

APP_NAME = "ogtool"
CURRENT_VERSION = "1.1.0"

def check_for_updates():
    # Do not run a binary updater against source code or an unpackaged test run.
    if not getattr(sys,"frozen",False) or Path(sys.executable).name.lower()!="ogtool.exe":
        return
    import tkinter as tk
    from tkinter import messagebox
    import updater
    app_dir=Path(sys.executable).resolve().parent
    result=updater.check_update(CURRENT_VERSION)
    if not result.get("available"):
        return
    root=tk.Tk()
    root.withdraw()
    try:
        if not messagebox.askyesno(APP_NAME,"Version "+result["version"]+" is available.\n\nInstall it now?",parent=root):
            return
        helper=app_dir/"install_update.exe"
        if not helper.is_file():
            messagebox.showerror(APP_NAME,"Update helper is missing.",parent=root)
            return
        staging=Path(tempfile.mkdtemp(prefix="ogtool-download-"))
        zip_path=staging/"ogtool-update.zip"
        if not updater.download_update(result["url"],str(zip_path)):
            messagebox.showerror(APP_NAME,"Update download failed.",parent=root)
            shutil.rmtree(staging,ignore_errors=True)
            return
        helper_copy=staging/"install_update.exe"
        shutil.copy2(helper,helper_copy)
        subprocess.Popen([str(helper_copy),str(zip_path),str(app_dir),"ogtool.exe",str(os.getpid())],cwd=str(staging))
    except Exception as exc:
        messagebox.showerror(APP_NAME,"Could not start update: "+str(exc),parent=root)
        return
    finally:
        root.destroy()
    sys.exit(0)

def main():
    import webview
    check_for_updates()
    import finder
    # Each instance gets its own loopback port rather than conflicting with other apps.
    server=ThreadingHTTPServer(("127.0.0.1",0),finder.App)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    webview.create_window(APP_NAME,f"http://127.0.0.1:{server.server_port}",width=1250,height=850,min_size=(850,600))
    try:
        webview.start()
    finally:
        server.shutdown()
        server.server_close()
        finder.shutdown()

if __name__=="__main__":
    main()
