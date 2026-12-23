"""Install a packaged release after the old app exits; preserve user data."""
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import psutil

def install_update(zip_path, app_dir, app_exe, pid):
    app_dir=Path(app_dir).resolve()
    if app_exe.lower()!="ogtool.exe" or not (app_dir/app_exe).is_file():
        print("Update refused: expected the installed ogtool.exe.")
        return False
    stage=Path(tempfile.mkdtemp(prefix="ogtool-stage-",dir=app_dir.parent))
    backup=None
    moved=[]
    installed=[]
    try:
        try:
            psutil.Process(int(pid)).wait(timeout=120)
        except psutil.NoSuchProcess:
            pass
        with zipfile.ZipFile(zip_path) as archive:
            root=stage.resolve()
            for item in archive.infolist():
                target=(stage/item.filename).resolve()
                if not target.is_relative_to(root) or stat.S_ISLNK(item.external_attr>>16):
                    raise ValueError("Unsafe ZIP entry")
            archive.extractall(stage)
        source=stage/"ogtool"
        required=[app_exe,"_internal","install_update.exe"]
        if not (source/app_exe).is_file() or not (source/"_internal").is_dir() or not (source/"install_update.exe").is_file():
            raise ValueError("Incomplete packaged release")
        backup=Path(tempfile.mkdtemp(prefix=app_dir.name+"_backup_",dir=app_dir.parent))
        # Only replace program files. The database, imported names and user data stay in place.
        for name in required:
            dst=app_dir/name
            if dst.exists():
                os.replace(dst,backup/name)
                moved.append(name)
            os.replace(source/name,dst)
            installed.append(name)
        subprocess.Popen([str(app_dir/app_exe)],cwd=str(app_dir))
        try:
            os.remove(zip_path)
        except OSError:
            pass
        return True
    except Exception as exc:
        print("Update failed:",exc)
        for name in reversed(installed):
            dst=app_dir/name
            try:
                if dst.is_dir(): shutil.rmtree(dst)
                elif dst.exists(): dst.unlink()
            except OSError as error:
                print("Rollback removal failed:",error)
        for name in reversed(moved):
            try:
                os.replace(backup/name,app_dir/name)
            except OSError as error:
                print("Rollback restore failed:",error)
        if backup: print("Backup:",backup)
        return False
    finally:
        shutil.rmtree(stage,ignore_errors=True)

if __name__=="__main__" and len(sys.argv)==5:
    sys.exit(0 if install_update(*sys.argv[1:]) else 1)
