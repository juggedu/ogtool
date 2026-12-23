import os
import sys
import requests

GITHUB_API = "https://api.github.com/repos/juggedu/universal-username-finder/releases/latest"

def check_update(current_version):
    try:
        response = requests.get(GITHUB_API, timeout=15)
        response.raise_for_status()

        release = response.json()
        latest = release["tag_name"].lstrip("v")

        if latest == current_version:
            return {"available": False}

        asset = next(
            (
                item for item in release.get("assets", [])
                if item["name"] == "ogtool-windows-x64.zip"
            ),
            None
        )

        if not asset:
            return {
                "available": False,
                "error": "The latest release does not contain the ogtool ZIP."
            }

        return {
            "available": True,
            "version": latest,
            "url": asset["browser_download_url"],
            "release_url": release["html_url"]
        }

    except Exception as error:
        return {
            "available": False,
            "error": str(error)
        }

def download_update(url, destination):
    try:
        response = requests.get(url, timeout=60, stream=True)
        response.raise_for_status()

        with open(destination, "wb") as file:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    file.write(chunk)

        return True

    except Exception:
        if os.path.exists(destination):
            os.remove(destination)
        return False