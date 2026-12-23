import os
import sys
import time
import shutil
import zipfile
import tempfile
import subprocess
import psutil

def install_update(zip_path, app_dir, app_exe, pid):
    app_dir = os.path.abspath(app_dir)
    staging = tempfile.mkdtemp(prefix="ogtool_update_")
    backup = app_dir + "_backup"

    try:
        # Wait for the old app process to exit.
        try:
            process = psutil.Process(int(pid))
            process.wait(timeout=120)
        except psutil.NoSuchProcess:
            pass

        # Extract and validate the release.
        with zipfile.ZipFile(zip_path, "r") as archive:
            root = os.path.realpath(staging)

            for item in archive.infolist():
                target = os.path.realpath(
                    os.path.join(staging, item.filename)
                )
                if not target.startswith(root + os.sep):
                    raise ValueError("Unsafe ZIP path")

            archive.extractall(staging)

        source = os.path.join(staging, "ogtool")

        if not os.path.isfile(os.path.join(source, app_exe)):
            raise ValueError("App executable missing")

        # Back up the current app.
        if os.path.exists(backup):
            shutil.rmtree(backup)

        shutil.copytree(app_dir, backup)

        # Preserve the database.
        database = os.path.join(app_dir, "finder.db")
        saved_database = None

        if os.path.exists(database):
            saved_database = os.path.join(staging, "finder.db")
            shutil.copy2(database, saved_database)

        # Replace application files.
        for name in os.listdir(source):
            src = os.path.join(source, name)
            dst = os.path.join(app_dir, name)

            if os.path.isdir(src):
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)

        if saved_database:
            shutil.copy2(saved_database, database)

        os.remove(zip_path)
        subprocess.Popen([os.path.join(app_dir, app_exe)])
        return True

    except Exception as error:
        print("Update failed:", error)

        # Restore the previous app if replacement failed.
        if os.path.exists(backup):
            for name in os.listdir(backup):
                src = os.path.join(backup, name)
                dst = os.path.join(app_dir, name)

                if os.path.isdir(src):
                    if os.path.exists(dst):
                        shutil.rmtree(dst)
                    shutil.copytree(src, dst)
                else:
                    shutil.copy2(src, dst)

        return False

    finally:
        shutil.rmtree(staging, ignore_errors=True)


if __name__ == "__main__" and len(sys.argv) == 5:
    install_update(*sys.argv[1:])