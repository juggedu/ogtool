"""GitHub release update discovery. Never downgrade a newer local version."""
import os
import re
from urllib.parse import urlparse
import requests

GITHUB_API="https://api.github.com/repos/juggedu/universal-username-finder/releases/latest"
ASSET_NAME="ogtool-windows-x64.zip"
def version_tuple(s):
    match=re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)",s)
    return tuple(map(int,match.groups())) if match else None

def trusted_url(url):
    u=urlparse(url)
    return u.scheme=="https" and u.netloc=="github.com" and u.path.startswith("/juggedu/universal-username-finder/releases/download/") and u.path.endswith("/"+ASSET_NAME)

def check_update(current_version):
    try:
        response=requests.get(GITHUB_API,timeout=10)
        response.raise_for_status()
        release=response.json()
        latest=release["tag_name"].lstrip("v")
        a,b=version_tuple(latest),version_tuple(current_version)
        if not a or not b or a<=b:
            return {"available":False}
        asset=next((item for item in release.get("assets",[]) if item["name"]==ASSET_NAME),None)
        if not asset or not trusted_url(asset.get("browser_download_url","")):
            return {"available":False,"error":"Expected release ZIP is missing."}
        return {"available":True,"version":latest,"url":asset["browser_download_url"],"release_url":release.get("html_url","")}
    except Exception as error:
        return {"available":False,"error":str(error)}

def download_update(url,destination):
    if not trusted_url(url):
        return False
    try:
        with requests.get(url,timeout=60,stream=True) as response:
            response.raise_for_status()
            with open(destination,"wb") as file:
                for chunk in response.iter_content(chunk_size=65536):
                    if chunk:
                        file.write(chunk)
        return True
    except Exception:
        if os.path.exists(destination):
            os.remove(destination)
        return False
