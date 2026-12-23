#!/usr/bin/env python3
"""Universal Username Finder. Keep next to handle_checker.py, run: py finder.py"""
import asyncio, json, random, re, sqlite3, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import handle_checker as hc

# ---- conservative public lookup adapters ----
# Prefer documented/public JSON endpoints where available.
hc.SITES["GitHub"] = (
    "https://api.github.com/users/{}",
    r"(?!-)(?!.*--)(?!.*-$)[A-Za-z0-9-]{1,39}",
    "1-39: letters, numbers, single -"
)
hc.SITES["Chess.com"] = (
    "https://api.chess.com/pub/player/{}",
    r"[A-Za-z0-9_-]{3,25}",
    "3-25: letters, numbers, _ -"
)
hc.SITES["Lichess"] = (
    "https://lichess.org/api/user/{}",
    r"[A-Za-z0-9_-]{2,20}",
    "2-20: letters, numbers, _ -"
)
hc.SITES["Minecraft"] = (
    "https://api.mojang.com/users/profiles/minecraft/{}",
    r"[A-Za-z0-9_]{3,16}",
    "3-16: letters, numbers, _"
)
hc.SITES["Matrix"] = (
    "https://matrix.org/_matrix/client/v3/register/available?username={}",
    r"[a-z0-9._-]{3,30}",
    "3-30: lowercase letters, numbers, . _ -"
)

for _site in ("GitHub", "Chess.com", "Lichess"):
    hc.SITES.pop(_site, None)

def classify(site, name, code, final, body):
    """Only label 'available' when the service explicitly confirms it."""
    body_l = (body or "").lower()

    if site == "Matrix":
        if code == 200:
            try:
                payload = json.loads(body or "{}")
            except json.JSONDecodeError:
                payload = {}
            if payload.get("available") is True:
                return "likely_available", "registration API explicitly confirms available"
            if payload.get("available") is False:
                return "taken", "registration API explicitly says unavailable"
        if code == 400 and "m_user_in_use" in body_l:
            return "taken", "registration API says username is in use"
        if code in (401, 403, 429):
            return "uncertain", f"API access/rate limit response (HTTP {code})"
        return "uncertain", f"Matrix API did not confirm availability (HTTP {code})"

    # These endpoints return a profile record only when an account exists.
    if site == "GitHub":
        if code == 200:
            try:
                payload = json.loads(body or "{}")
                if payload.get("login", "").casefold() == name.casefold():
                    return "taken", "GitHub API returned the matching account"
            except (json.JSONDecodeError, AttributeError):
                pass
            return "uncertain", "GitHub response did not identify the exact account"
        if code == 404:
            return "not_found_unverified", "GitHub API found no account; claimability not confirmed"

    if site == "Chess.com":
        if code == 200:
            try:
                payload = json.loads(body or "{}")
                if payload.get("username", "").casefold() == name.casefold():
                    return "taken", "Chess.com API returned the matching account"
            except (json.JSONDecodeError, AttributeError):
                pass
            return "uncertain", "Chess.com response did not identify the exact account"
        if code == 404:
            return "not_found_unverified", "Chess.com API found no profile; claimability not confirmed"

    if site == "Lichess":
        if code == 200:
            try:
                payload = json.loads(body or "{}")
                account = payload.get("username") or payload.get("id")
                if isinstance(account, str) and account.casefold() == name.casefold():
                    return "taken", "Lichess API returned the matching account"
            except (json.JSONDecodeError, AttributeError):
                pass
            return "uncertain", "Lichess response did not identify the exact account"
        if code == 404:
            return "not_found_unverified", "Lichess API found no profile; claimability not confirmed"

    if site == "Minecraft":
        if code == 200:
            try:
                payload = json.loads(body or "{}")
                if payload.get("name", "").casefold() == name.casefold():
                    return "taken", "Mojang API returned the matching profile"
            except (json.JSONDecodeError, AttributeError):
                pass
            return "uncertain", "Mojang response did not identify the exact profile"
        if code in (204, 404):
            return "not_found_unverified", "Mojang found no current profile; claimability not confirmed"

    if code in (401, 403, 429):
        return "uncertain", f"Access denied or rate limited (HTTP {code})"
    if code == 404:
        return "not_found_unverified", "Profile endpoint returned 404; username claimability is unverified"
    if code != 200:
        return "uncertain", f"HTTP {code}" if code else (body or "network error")

    # HTML profile pages frequently return generic pages, login walls, or soft-404s.
    # Do not infer either existence or availability from a generic HTTP 200.
    if re.search(r"/(login|signup|challenge|consent)(/|$)|consent\\.", final or "", re.I):
        return "uncertain", "login, challenge, or consent page"
    if site == "Steam" and (
        "g_rgprofiledata" in body_l
        or "the specified profile could not be found" in body_l
    ):
        if "the specified profile could not be found" in body_l:
            return "not_found_unverified", "Steam profile not found; custom URL may still be reserved"
        return "taken", "Steam profile data found"
    return "uncertain", "HTML response is inconclusive; no availability claim made"

hc.classify = classify
AUTO = list(hc.SITES.keys())
# ---- manual platforms: name -> page where you check or claim ----
MANUAL = {k: "https://" + v for k, v in {
 "Ubisoft": "account.ubisoft.com", "Epic Games": "epicgames.com/account/personal",
 "PlayStation": "playstation.com", "Xbox": "xbox.com", "Riot": "account.riotgames.com",
 "Roblox": "roblox.com", "Battle.net": "account.battle.net", "Twitch": "twitch.tv/{}",
 "Instagram": "instagram.com/{}", "TikTok": "tiktok.com/@{}", "X": "x.com/{}",
 "Reddit": "reddit.com/user/{}", "Snapchat": "accounts.snapchat.com", "Facebook": "facebook.com/{}",
 "Pinterest": "pinterest.com/{}", "Threads": "threads.net/@{}", "Tumblr": "tumblr.com/{}",
 "YouTube": "youtube.com/@{}", "Discord": "discord.com/app", "Spotify": "spotify.com/account",
 "SoundCloud": "soundcloud.com/{}", "Kick": "kick.com/{}", "Patreon": "patreon.com/{}",
 "Telegram": "t.me/{}", "Bluesky": "bsky.app/profile/{}",
 "Mastodon": "joinmastodon.org", "Threads": "threads.net/@{}",
 "EA": "myaccount.ea.com", "Nintendo": "accounts.nintendo.com",
 "GOG": "gog.com", "Valorant": "account.riotgames.com",
 "Overwatch": "battle.net", "Minecraft": "minecraft.net",
 "LinkedIn": "linkedin.com/in/{}", "Medium": "medium.com/@{}",
 "GitLab": "gitlab.com/{}", "Flickr": "flickr.com/people/{}"}.items()}

def capability(site):
    if site in AUTO:
        return "PUBLIC PROFILE CHECK (indicative; not a reservation guarantee)"
    return "MANUAL / AUTHORIZED PLATFORM CHECK REQUIRED"

WORDS = ("ash bolt cinder drift echo ember fable flux frost gale glyph halo iris jade lumen lynx "
 "mist nova onyx orbit pike quartz raven rune sable shade slate thorn tide vale vex wisp wolf zephyr").split()

def make(style, length, digits, under, period):
    v, c = "aeiouy", "bdfghjklmnprstvz"
    if style == "words":
        name = random.choice(WORDS)
    elif style == "two words":
        name = random.choice(WORDS) + random.choice(WORDS)
    elif style == "gaming":
        name = random.choice(["x", "v", "z", "neo", "dark"]) + random.choice(WORDS)
    elif style == "random":
        name = random.choice(v + c) + "".join(random.choices(v + c + "qwx", k=length - 1))
    else:  # pronounceable
        start = random.randrange(2)
        name = "".join(random.choice((c, v)[(i + start) % 2]) for i in range(length))
    if digits:
        name = name[:-1] + random.choice("23456789")
    seps = ("_" if under else "") + ("." if period else "")
    if seps and len(name) > 3:
        i = random.randrange(1, len(name) - 1)
        name = name[:i] + random.choice(seps) + name[i + 1:]
    return name

import sys
from pathlib import Path

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
DB_PATH = APP_DIR / "finder.db"

db = sqlite3.connect(str(DB_PATH), check_same_thread=False)
lock = threading.Lock()
db.executescript("""create table if not exists names(name text primary key, fav int default 0, claimed int default 0);
create table if not exists results(name text, site text, status text, at real, note text default '', primary key(name, site));""")
# Upgrade an existing database created by older versions.
columns = {row[1] for row in db.execute("pragma table_info(results)").fetchall()}
if "note" not in columns:
    db.execute("alter table results add column note text default ''")
    db.commit()
def sql(q, *a):
    with lock, db:
        return db.execute(q, a).fetchall()

# Previous versions treated generic HTTP 200/404 responses as definitive.
# Clear those old cached classifications once, then preserve this version's results.
if db.execute("pragma user_version").fetchone()[0] < 2:
    db.execute("delete from results")
    db.execute("pragma user_version = 2")
    db.commit()

state = {"running": False, "now": "", "done": 0, "total": 0, "message": "",
         "batch": 0, "started": 0}

def scan(cfg):
    """Continuously check fresh candidate batches until the user presses Stop.

    Uses only the public checks in handle_checker.py. Each platform is serialized
    and paced; platforms that rate-limit or deny requests are paused, not bypassed.
    """
    try:
        length = min(15, max(3, int(cfg["length"])))
        count = min(5000, max(1, int(cfg["count"])))
        sites = [s for s in cfg["sites"] if s in AUTO]
        if not sites:
            state["message"] = "Select at least one supported automatic platform."
            return

        state.update(done=0, total=0, message="", now="", batch=0,
                     started=time.time())

        async def run_forever():
            global_sem = asyncio.Semaphore(4)
            site_sems = {site: asyncio.Semaphore(1) for site in sites}
            site_locks = {site: asyncio.Lock() for site in sites}
            last_request = {site: 0.0 for site in sites}
            paused_until = {site: 0.0 for site in sites}

            async def check_one(name, site):
                if not state["running"]:
                    return
                cached = sql(
                    "select 1 from results where name=? and site=? and status!='uncertain' and at>?",
                    name, site, time.time() - 86400
                )
                if cached:
                    state["done"] += 1
                    return
                if time.time() < paused_until[site]:
                    state["done"] += 1
                    return
                try:
                    async with site_locks[site]:
                        if not state["running"]:
                            return
                        if time.time() < paused_until[site]:
                            return
                        # Keep requests to each service slow and sequential.
                        delay = 2.0 - (time.time() - last_request[site])
                        if delay > 0:
                            await asyncio.sleep(delay)
                        if not state["running"]:
                            return
                        state["now"] = f"{name} on {site}"
                        async with global_sem:
                            result = await asyncio.wait_for(
                                hc.check(site, name, site_sems[site]), timeout=20
                            )
                        last_request[site] = time.time()
                    _, _, status, note, _ = result
                    if note.startswith(("rate limited", "HTTP 403", "HTTP 429")):
                        paused_until[site] = time.time() + 15 * 60
                        state["message"] += (
                            f"{site} paused for 15 minutes after a rate-limit/denial response. "
                        )
                        status = "uncertain"
                    sql("insert or replace into results(name,site,status,at,note) values(?,?,?,?,?)",
                        name, site, status, time.time(), note)
                except asyncio.TimeoutError:
                    sql("insert or replace into results(name,site,status,at,note) values(?,?,?,?,?)",
                        name, site, "uncertain", time.time(), "Request timed out; no conclusion")
                except Exception as exc:
                    state["message"] = (state["message"] +
                        f"{site}/{name}: {str(exc)[:120]}. ")
                finally:
                    state["done"] += 1

            while state["running"]:
                names = set()
                # Keep producing a fresh batch; no fixed overall run time.
                for _ in range(count * 30):
                    if len(names) >= count:
                        break
                    names.add(make(cfg["style"], length, cfg["digits"],
                                   cfg["under"], cfg["period"]))
                if not names:
                    await asyncio.sleep(1)
                    continue
                for name in names:
                    sql("insert or ignore into names(name) values(?)", name)
                state["batch"] += 1
                state["total"] += len(names) * len(sites)
                # Process small chunks so large requested batches do not create
                # tens of thousands of waiting tasks in memory at once.
                ordered_names = list(names)
                for offset in range(0, len(ordered_names), 100):
                    if not state["running"]:
                        break
                    chunk = ordered_names[offset:offset + 100]
                    tasks = [check_one(name, site) for name in chunk for site in sites]
                    await asyncio.gather(*tasks)
                # Brief pause between batches; Stop is checked before next batch.
                if state["running"]:
                    await asyncio.sleep(1)

        asyncio.run(run_forever())
    except Exception as e:
        state["message"] = f"Scan stopped: {e}"
    finally:
        state.update(running=False, now="")

def data():
    rows = {n: {"name": n, "fav": f, "claimed": c, "sites": {}} for n, f, c in sql("select * from names")}
    for n, s, st, _, note in sql("select name,site,status,at,note from results"):
        rows[n]["sites"][s] = st
        rows[n].setdefault("notes", {})[s] = note
    return {"state": state, "auto": AUTO, "manual": MANUAL, "caps": {s: capability(s) for s in [*AUTO, *MANUAL]}, "rows": list(rows.values())}

PAGE = """<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Username Finder — Accuracy Edition</title>
<style>body{margin:0;padding:24px;background:#141318;color:#eceaf2;font:15px system-ui}h1{margin:0 0 16px}
input,select,button{background:#222029;color:inherit;border:1px solid #3b3748;border-radius:6px;padding:7px 10px;margin:0 6px 8px 0}
button{cursor:pointer}#go{background:#6d4aff;font-weight:700}progress{width:100%;accent-color:#5b8cff}
.wrap{overflow-x:auto}table{border-collapse:collapse;width:100%}td,th{padding:8px;border-bottom:1px solid #2d2a37;text-align:left;white-space:nowrap}
.likely_available{color:#4ade80;font-weight:700}.taken{color:#f87171;font-weight:700}.not_found_unverified,.uncertain,.invalid{color:#facc15}.checking{color:#60a5fa}a{color:#a9b8ff}</style>
<h1>Universal Username Finder · Accuracy Edition</h1>
<select id=style><option>pronounceable<option>random<option>words<option>two words<option>gaming</select>
<label>Length <input id=length type=number value=5 min=3 max=15></label><label>How many <input id=count type=number value=100 max=5000></label>
<label><input type=checkbox id=digits>Number</label><label><input type=checkbox id=under>Underscore</label><label><input type=checkbox id=period>Period</label>
<div id=boxes></div><button id=go>Start discovery</button><button id=stop>Stop</button>
<progress id=bar value=0></progress><p id=stats></p>
<input id=q placeholder="Search names"><label><input type=checkbox id=favs>Favorites only</label><label><input type=checkbox id=all>Confirmed available on all selected</label>
<p>Continuous scan runs until you press Stop. Only an explicit API availability response is green. Confirmed matching profiles are red. Profile-not-found is yellow because the name may be reserved or unavailable to claim. Inconclusive checks are yellow. HTML-only platforms are never guessed from generic page responses.</p><div class=wrap><table id=t></table></div>
<p id=links></p><details><summary>How each platform is checked</summary><p id=caps></p></details>
<script>
const $=i=>document.getElementById(i);let D,picked='';
const selectedSites=()=>[...$('boxes').querySelectorAll(':checked')].map(x=>x.value);
const post=(u,b)=>fetch(u,{method:'POST',headers:{'X-Finder':'1'},body:JSON.stringify(b)}).then(load);
function draw(){
const S=D.state;
const free=r=>Object.values(r.sites).filter(x=>x==='likely_available').length;
const every=r=>{const ss=selectedSites();return ss.length>0&&ss.every(site=>r.sites[site]==='likely_available')};
const rank=r=>{
  const vals=Object.values(r.sites);
  if(vals.includes('likely_available')) return 0;
  if(vals.length>0&&vals.every(x=>x==='taken')) return 2;
  return 1;
};
$('bar').max=S.total||1;$('bar').value=S.done;
$('stats').textContent=`Continuous scan · batch ${S.batch||0}. Generated ${D.rows.length}, checked ${D.rows.filter(r=>Object.keys(r.sites).length).length}, explicitly confirmed available somewhere ${D.rows.filter(free).length}, on 2+ ${D.rows.filter(r=>free(r)>1).length}, confirmed available on all selected ${D.rows.filter(every).length}. ${S.running?'Checking '+S.now:'Idle.'} ${S.message}`;
const rows=D.rows.filter(r=>r.name.includes($('q').value)&&(!$('favs').checked||r.fav)&&(!$('all').checked||every(r)))
.sort((a,b)=>rank(a)-rank(b)||free(b)-free(a)||a.name.length-b.name.length).slice(0,300);
$('t').innerHTML='<tr><th>Name<th>Confirmed free'+D.auto.map(s=>'<th>'+s).join('')+'<th>Actions'+rows.map(r=>`<tr><td>${r.name}<td>${free(r)}`+
D.auto.map(s=>{const v=S.now==r.name+' on '+s?'checking':r.sites[s]||'';const note=(r.notes&&r.notes[s])||'';const labels={likely_available:'CONFIRMED AVAILABLE',taken:'TAKEN',not_found_unverified:'NOT FOUND*',uncertain:'UNKNOWN',invalid:'INVALID',checking:'CHECKING'};return`<td class=${v} title="${note.replaceAll('&','&amp;').replaceAll('"','&quot;').replaceAll('<','&lt;')}">${labels[v]||v}`}).join('')+
`<td><button data-a=fav data-n=${r.name}>${r.fav?'★':'☆'}</button><button data-a=copy data-n=${r.name}>Copy</button><button data-a=claimed data-n=${r.name}>${r.claimed?'Claimed ✓':'Mark claimed'}</button><button data-a=links data-n=${r.name}>Other sites</button>`).join('');
$('links').innerHTML=picked&&'Check '+picked+' by hand: '+Object.entries(D.manual).map(([k,u])=>`<a target=_blank rel=noreferrer href="${u.replace('{}',picked)}">${k}</a>`).join(', ');
}
async function load(){D=await(await fetch('/data')).json();$('caps').innerHTML=Object.entries(D.caps).map(([k,v])=>k+': '+v).join('<br>')+'<br><br>Manual platforms, including Ubisoft and Xbox, open their official pages. *NOT FOUND does not mean claimable. Only explicit API responses are shown as confirmed available.';if(!$('boxes').innerHTML)$('boxes').innerHTML=D.auto.map(s=>`<label><input type=checkbox value="${s}" checked>${s}</label> `).join('');draw()}
$('t').onclick=e=>{const{a,n}=e.target.dataset;if(a=='copy')navigator.clipboard.writeText(n);else if(a=='links'){picked=n;draw();$('links').scrollIntoView()}else if(a)post('/mark',{name:n,field:a})};
$('go').onclick=()=>post('/start',{style:$('style').value,length:$('length').value,count:$('count').value,digits:$('digits').checked,under:$('under').checked,period:$('period').checked,sites:[...$('boxes').querySelectorAll(':checked')].map(x=>x.value)});
$('stop').onclick=()=>post('/stop',{});$('q').oninput=$('favs').onchange=$('all').onchange=draw;load();setInterval(load,1000)
</script>"""

class App(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, body, kind="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())
    def local(self):
        return self.headers.get("Host") in ("127.0.0.1:8000", "localhost:8000")
    def do_GET(self):
        if not self.local():
            return self.send("{}", code=403)
        if self.path == "/data":
            return self.send(json.dumps(data()))
        self.send(PAGE, "text/html")
    def do_POST(self):
        if not self.local() or self.headers.get("X-Finder") != "1":
            return self.send("{}", code=403)
        b = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/start" and not state["running"]:
            state["running"] = True
            threading.Thread(target=scan, args=(b,), daemon=True).start()
        elif self.path == "/stop":
            state["running"] = False
        elif self.path == "/mark" and b["field"] in ("fav", "claimed"):
            sql(f"update names set {b['field']}=1-{b['field']} where name=?", b["name"])
        self.send("{}")

if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), App)
    print("Open http://127.0.0.1:8000  (Ctrl+C to quit)")
    webbrowser.open("http://127.0.0.1:8000")
    server.serve_forever()
