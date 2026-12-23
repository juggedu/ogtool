"""Public API checks and explicit manual review. No account credentials or private endpoints."""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

PLATFORMS = {
    "TikTok": ("https://www.tiktok.com/@{}", "Manual", r"[a-z0-9._]{2,24}"),
    "Instagram": ("https://www.instagram.com/{}/", "Manual", r"[a-z0-9._]{1,30}"),
    "Ubisoft": ("https://account.ubisoft.com/", "Manual", None),
    "Xbox": ("https://www.xbox.com/", "Manual", None),
    "Discord": ("https://discord.com/", "Manual", r"[a-z0-9._]{2,32}"),
    "Telegram": ("https://t.me/{}", "Manual", r"[a-z0-9_]{5,32}"),
    "YouTube": ("https://www.youtube.com/@{}", "YouTube API", r"[a-z0-9._-]{3,30}"),
    "Matrix": ("https://matrix.org/", "Matrix API", r"[a-z0-9._-]{3,30}"),
    "Minecraft": ("https://www.minecraft.net/", "Manual", r"[a-z0-9_]{3,16}"),
    "Steam": ("https://steamcommunity.com/id/{}", "Manual", r"[a-z0-9_-]{3,32}"),
    "X": ("https://x.com/{}", "Manual", r"[a-z0-9_]{4,15}"),
}
DEFAULT = list(PLATFORMS)[:7]
KEY = os.environ.get("OGTOOL_YOUTUBE_API_KEY","").strip()

def automatic(site):
    return site == "Matrix" or (site == "YouTube" and bool(KEY))

def info():
    return [{
        "name": site,
        "mode": "API" if automatic(site) else "Manual",
        "note": (
            "Explicit server availability; not a reservation." if site == "Matrix" else
            "Official channel lookup. No channel found does not mean claimable." if site == "YouTube" and KEY else
            "Manual review; optional authorized YouTube Data API key can enable channel lookup." if site == "YouTube" else
            "Use the official platform to verify; no reliable unrestricted public availability endpoint configured."
        )
    } for site in PLATFORMS]

def link(site, name):
    return PLATFORMS[site][0].format(urllib.parse.quote(name,safe=""))

def syntax_issue(site,name):
    pattern = PLATFORMS[site][2]
    if pattern and not re.fullmatch(pattern,name):
        return "Outside the usual supported handle format; special/reserved handles may differ."
    if site == "TikTok" and name.endswith("."):
        return "A standard TikTok username cannot end with a period."
    if site == "Instagram" and (name.startswith(".") or name.endswith(".") or ".." in name):
        return "Outside the usual Instagram handle format."
    if site == "Discord" and ".." in name:
        return "Consecutive periods are not supported in standard usernames."
    return ""

def request_json(url):
    req = urllib.request.Request(url, headers={"User-Agent":"ogtool/1.1 username lookup","Accept":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=10) as response:
            return response.status,json.loads(response.read(1_000_000)),False
    except urllib.error.HTTPError as error:
        try:
            body = json.loads(error.read(100_000))
        except Exception:
            body = {}
        return error.code,body,error.code in (401,403,429)
    except Exception:
        return None,{},False

def check(site,name):
    issue = syntax_issue(site,name)
    if issue:
        return "invalid",issue,False
    if not automatic(site):
        return "manual_required","Needs manual verification on the official platform.",False
    if site == "Matrix":
        url = "https://matrix.org/_matrix/client/v3/register/available?" + urllib.parse.urlencode({"username":name})
        code,body,paused = request_json(url)
        if isinstance(body,dict):
            if code == 200 and body.get("available") is True:
                return "likely_available","Matrix server explicitly confirmed availability.",False
            if code == 400 and body.get("errcode") == "M_USER_IN_USE":
                return "taken","Matrix server reports the username in use.",False
            if code == 400 and body.get("errcode") == "M_INVALID_USERNAME":
                return "invalid","Matrix rejected the username format.",False
        return "uncertain",f"Matrix did not confirm availability (HTTP {code or 'unavailable'}).",paused
    url = "https://www.googleapis.com/youtube/v3/channels?" + urllib.parse.urlencode({"part":"id","forHandle":name,"key":KEY})
    code,body,paused = request_json(url)
    if code == 200 and isinstance(body,dict) and isinstance(body.get("items"),list):
        if body["items"]:
            return "taken","Official YouTube API returned a matching channel.",False
        return "not_found_unverified","No channel matched; handle claimability is not confirmed.",False
    return "uncertain",f"YouTube lookup inconclusive (HTTP {code or 'unavailable'}).",paused
