#!/usr/bin/env python3
"""Command line: py handle_checker.py NAME [NAME...]    Web UI: py handle_checker.py --web"""
import asyncio, csv, html, itertools, os, re, string, sys, time, urllib.error, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TIMEOUT, RETRIES = 10, 2
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) username-checker"

# site: (profile URL, allowed pattern, rule shown when invalid)
SITES = {
    "Instagram": ("https://www.instagram.com/{}/",
                  r"(?!\.)(?!.*\.\.)(?!.*\.$)[A-Za-z0-9._]{1,30}", "1-30: letters, numbers, . _"),
    "TikTok": ("https://www.tiktok.com/@{}",
               r"(?!.*\.$)[A-Za-z0-9._]{2,24}", "2-24: letters, numbers, . _"),
    "X": ("https://x.com/{}", r"[A-Za-z0-9_]{4,15}", "4-15: letters, numbers, _"),
    "YouTube": ("https://www.youtube.com/@{}",
                r"(?![._-])(?!.*[._-]$)[A-Za-z0-9._-]{3,30}", "3-30: letters, numbers, . _ -"),
    "GitHub": ("https://github.com/{}",
               r"(?!-)(?!.*--)(?!.*-$)[A-Za-z0-9-]{1,39}", "1-39: letters, numbers, single -"),
    "Steam": ("https://steamcommunity.com/id/{}", r"[A-Za-z0-9_-]{3,32}", "3-32: letters, numbers, _ -"),
    "Chess.com": ("https://api.chess.com/pub/player/{}", r"[A-Za-z0-9_-]{3,25}", "3-25: letters, numbers, _ -"),
    "Lichess": ("https://lichess.org/api/user/{}", r"[A-Za-z0-9_-]{2,20}", "2-20: letters, numbers, _ -"),
}
# No reliable public lookup: listed so you remember to check them by hand
MANUAL = ["Ubisoft", "Xbox", "PlayStation", "Discord", "Snapchat", "Facebook", "Reddit",
          "Twitch", "Threads", "Bluesky", "Pinterest"]
SCAN_SITES = ["GitHub", "Chess.com", "Lichess"]

def get(url):
    """One real GET. Returns (status, final_url, body, retry_after)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-US,en"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.url, r.read(2_000_000).decode("utf-8", "replace"), None
    except urllib.error.HTTPError as e:
        return e.code, url, e.read(2000).decode("utf-8", "replace"), e.headers.get("Retry-After")
    except Exception as e:
        return None, url, type(e).__name__, None

def classify(site, name, code, final, body):
    if code == 404:
        return "likely_available", "profile not found"
    if code != 200:
        return "uncertain", f"HTTP {code}" if code else body
    if re.search(r"/(login|signup|challenge|consent)|consent\.", final):
        return "uncertain", "login or consent wall"
    n, b = name.lower(), body.lower()
    if site == "Steam" and "the specified profile could not be found" in b:
        return "likely_available", "profile not found"
    found = {
        "Steam": "g_rgprofiledata" in b,
        "Chess.com": True,
        "Lichess": True,
        "GitHub": True,
        "YouTube": f"youtube.com/@{n}" in b,
        "TikTok": f'"uniqueid":"{n}"' in b,
        "Instagram": f"(@{n})" in b or f"(&#064;{n})" in b,
        "X": f'"screen_name":"{n}"' in b,
    }[site]
    if found:
        return "taken", "profile found"
    if site == "TikTok" and '"statuscode":10221' in b:
        return "likely_available", "profile not found"
    return "uncertain", "page gave no clear answer"

async def check(site, name, limit):
    template, pattern, rule = SITES[site]
    url = template.format(urllib.parse.quote(name))
    if not re.fullmatch(pattern, name):
        return name, site, "invalid", rule, url
    async with limit:
        for attempt in range(RETRIES + 1):
            code, final, body, retry = await asyncio.to_thread(get, url)
            if code != 429:
                break
            wait = int(retry) if retry and retry.isdigit() else 2 ** (attempt + 1)
            if attempt == RETRIES or wait > 30:
                return name, site, "uncertain", "rate limited, try later", url
            await asyncio.sleep(wait)
    status, note = classify(site, name, code, final, body)
    return name, site, status, note, url

async def run(names):
    limits = {s: asyncio.Semaphore(1) for s in SITES}  # one request per site at a time
    return await asyncio.gather(*(check(s, n, limits[s]) for n in names for s in SITES))

def parse(text):
    return list(dict.fromkeys(n.lstrip("@") for n in re.split(r"[\s,]+", text) if n))[:20]

class Web(BaseHTTPRequestHandler):
    def do_GET(self):
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        text = query.get("names", [""])[0]
        e = html.escape
        rows = "".join(
            f"<tr><td>{e(n)}</td><td>{s}</td><td>{st}</td><td>{e(note)}</td>"
            f'<td><a href="{e(u)}" target="_blank" rel="noreferrer">{e(u)}</a></td></tr>'
            for n, s, st, note, u in asyncio.run(run(parse(text))))
        page = (f'<!doctype html><meta charset="utf-8"><title>Username checker</title>'
                f'<style>body{{font-family:sans-serif;margin:2em}}td,th{{padding:4px 10px;text-align:left}}</style>'
                f'<h1>Username checker</h1><form><input name="names" value="{e(text)}" size="40">'
                f'<button>Check</button></form><table><tr><th>Name<th>Site<th>Status<th>Note<th>Link</tr>{rows}</table>')
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(page.encode())

def candidates(kind):
    if kind in ("3", "4"):
        return ("".join(c) for c in itertools.product(string.ascii_lowercase, repeat=int(kind)))
    if not os.path.exists("words.txt"):
        url = "https://raw.githubusercontent.com/dwyl/english-words/master/words_alpha.txt"
        urllib.request.urlretrieve(url, "words.txt")
    with open("words.txt") as f:
        return [w for w in f.read().split() if 3 <= len(w) <= 15]

def scan(kind, site):
    """Slow, resumable scan of one site. Results are added to a CSV."""
    path = f"scan_{kind}_{site}.csv"
    done = set()
    if os.path.exists(path):
        with open(path, newline="") as f:
            done = {row[0] for row in csv.reader(f) if row}
    limit, limited = asyncio.Semaphore(1), 0
    with open(path, "a", newline="") as f:
        for name in candidates(kind):
            if name in done:
                continue
            _, _, status, note, url = asyncio.run(check(site, name, limit))
            if note.startswith(("rate limited", "HTTP 403", "HTTP 429")):
                limited += 1
                if limited == 3:
                    return print("The site is limiting requests. Stopping; run again later to resume.")
            elif status != "uncertain":
                limited = 0
                csv.writer(f).writerow([name, status, url])
                f.flush()
            print(name, status, note)
            time.sleep(2)

def main():
    args = sys.argv[1:]
    if args == ["--web"]:
        print("Open http://127.0.0.1:8000  (Ctrl+C to stop)")
        ThreadingHTTPServer(("127.0.0.1", 8000), Web).serve_forever()
    if args[:1] == ["--scan"]:
        if len(args) == 3 and args[1] in ("3", "4", "words") and args[2] in SCAN_SITES:
            return scan(args[1], args[2])
        return print("Use: --scan 3|4|words " + "|".join(SCAN_SITES))
    names = parse(" ".join(args) or input("Usernames: "))
    print(f"{'NAME':<18} {'SITE':<11}{'STATUS':<18}{'NOTE':<33} LINK")
    for n, s, st, note, u in asyncio.run(run(names)):
        print(f"{n:<18} {s:<11}{st:<18}{note:<33} {u}")
    print("Check by hand:", ", ".join(MANUAL))

if __name__ == "__main__":
    main()
