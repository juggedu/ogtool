#!/usr/bin/env python3
"""ogtool dashboard and local SQLite API."""
import csv
import io
import json
import os
import sqlite3
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from ogtool_generators import PRESETS, WORDS, generate, valid_name
from ogtool_platforms import PLATFORMS, DEFAULT, info, automatic, check, link
from ogtool_dashboard import PAGE

APP_DIR = Path(sys.executable).resolve().parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parent
DB_PATH = Path(os.environ.get("OGTOOL_DB_PATH", str(APP_DIR/"finder.db")))
db = sqlite3.connect(str(DB_PATH),check_same_thread=False,timeout=10)
db.row_factory = sqlite3.Row
lock = threading.RLock()
db.executescript("""
create table if not exists names(name text primary key, fav int default 0, claimed int default 0);
create table if not exists results(name text, site text, status text, at real, note text default '', primary key(name, site));
create table if not exists ogtool_meta(key text primary key, value text);
""")
for column,definition in (("meaning","text default ''"),("batch","text default ''"),("created","real default 0")):
    if column not in {r[1] for r in db.execute("pragma table_info(names)")}:
        db.execute(f"alter table names add column {column} {definition}")
if "note" not in {r[1] for r in db.execute("pragma table_info(results)")}:
    db.execute("alter table results add column note text default ''")
# Keep saved names, favorites, claimed flags, and results. Legacy pre-accuracy
# statuses are not trusted as confirmed; labels are downgraded instead of deleted.
if db.execute("pragma user_version").fetchone()[0] < 2:
    db.execute("update results set status='uncertain',note='Legacy result, recheck required' where status in ('likely_available','taken')")
db.execute("pragma user_version=3")
db.executescript("""
create index if not exists ogtool_names_batch on names(batch);
create index if not exists ogtool_results_site_status on results(site,status);
""")
db.commit()

def sql(query,*args):
    with lock,db:
        return db.execute(query,args).fetchall()

state_lock = threading.RLock()
state = {"running":False,"done":0,"total":0,"now":"","message":"Ready","batch":""}
stop_event = threading.Event()
worker = None
# Pauses survive multiple runs in the same app session.
paused_until = {}
last_request = {}
STATUSES = {"likely_available","taken","not_found_unverified","uncertain","invalid","manual_required"}
MANUAL_STATUSES = {"likely_available","taken","not_found_unverified","uncertain","manual_required"}

def update_state(**fields):
    with state_lock:
        state.update(fields)

def state_copy():
    with state_lock:
        return dict(state)

def selected_sites(values):
    if not isinstance(values,list):
        return []
    return list(dict.fromkeys(s for s in values if isinstance(s,str) and s in PLATFORMS))

def save_generation(cfg):
    generated = generate(cfg)
    batch = str(time.time_ns())
    with lock,db:
        db.executemany("""
            insert into names(name,meaning,batch,created) values(?,?,?,?)
            on conflict(name) do update set
             meaning=case when excluded.meaning!='' then excluded.meaning else names.meaning end,
             batch=excluded.batch,created=excluded.created
        """,[(r["name"],r["meaning"],batch,time.time()) for r in generated])
        db.execute("insert or replace into ogtool_meta(key,value) values('last_batch',?)",(batch,))
    update_state(batch=batch,message=f"Generated {len(generated)} unique candidates." if not state_copy()["running"] else state_copy()["message"])
    return {"count":len(generated),"batch":batch}

def last_batch():
    rows = sql("select value from ogtool_meta where key='last_batch'")
    return rows[0][0] if rows else ""

def query_filters(params):
    def get(k,default=""):
        return params.get(k,[default])[0]
    sites = selected_sites(get("sites",",".join(DEFAULT)).split(","))
    where, args = [], []
    q = get("q").lower()[:100]
    if q:
        where.append("(instr(lower(n.name),?)>0 or instr(lower(n.meaning),?)>0)")
        args.extend((q,q))
    scope = get("scope","all")
    if scope == "batch":
        where.append("n.batch=?")
        args.append(last_batch() or "__no_batch__")
    if get("fav") == "1":
        where.append("n.fav=1")
    if get("claimed") == "1":
        where.append("n.claimed=1")
    try:
        length = int(get("length","0"))
        if 1 <= length <= 32:
            where.append("length(n.name)=?")
            args.append(length)
    except ValueError:
        pass
    category = get("kind")
    conditions = {
        "letters":"n.name not glob '*[^a-z]*'",
        "digits":"n.name not glob '*[^0-9]*'",
        "mixed":"n.name glob '*[a-z]*' and n.name glob '*[0-9]*'",
        "words":"n.meaning!=''",
        "symbols":"n.name glob '*[._-]*'",
    }
    if category in conditions:
        where.append("("+conditions[category]+")")
    status = get("status")
    if sites:
        slots = ",".join("?" for _ in sites)
        if status in STATUSES:
            where.append(f"exists(select 1 from results r where r.name=n.name and r.site in ({slots}) and r.status=?)")
            args.extend(sites+[status])
        elif status=="all_free":
            where.append(f"(select count(*) from results r where r.name=n.name and r.site in ({slots}) and r.status='likely_available')=?")
            args.extend(sites+[len(sites)])
        elif status=="unchecked":
            where.append(f"(select count(*) from results r where r.name=n.name and r.site in ({slots}))<?")
            args.extend(sites+[len(sites)])
    elif status:
        where.append("0")
    return (" where "+" and ".join(where) if where else ""), args,sites

def data(params):
    where,args,sites = query_filters(params)
    try:
        page = max(1,int(params.get("page",["1"])[0]))
        size = min(100,max(10,int(params.get("size",["40"])[0])))
    except ValueError:
        page,size=1,40
    with lock:
        count = db.execute("select count(*) from names n"+where,args).fetchone()[0]
        page = min(page,max(1,(count+size-1)//size))
        rows = db.execute("select n.* from names n"+where+" order by n.created desc,n.name limit ? offset ?",[*args,size,(page-1)*size]).fetchall()
        output = [dict(row) | {"sites":{},"notes":{}} for row in rows]
        by_name = {row["name"]:row for row in output}
        if by_name:
            marks = ",".join("?" for _ in by_name)
            for result in db.execute(f"select * from results where name in ({marks})",tuple(by_name)):
                row = by_name[result["name"]]
                row["sites"][result["site"]] = result["status"]
                row["notes"][result["site"]] = result["note"]
        total = db.execute("select count(*) from names").fetchone()[0]
        favs = db.execute("select count(*) from names where fav=1").fetchone()[0]
        stats = {"available":0,"taken":0,"review":0,"checked":0}
        if sites:
            slots = ",".join("?" for _ in sites)
            for key,query in (
                ("available","status='likely_available'"),
                ("taken","status='taken'"),
                ("review","status in ('manual_required','uncertain','not_found_unverified')"),
                ("checked","status not in ('manual_required','')"),
            ):
                stats[key] = db.execute(f"select count(distinct name) from results where site in ({slots}) and {query}",sites).fetchone()[0]
    return {"rows":output,"count":count,"page":page,"size":size,"total":total,"favorites":favs,"stats":stats,"state":state_copy(),"lastBatch":last_batch()}

def record(name,site,status,note,preserve=False):
    with lock,db:
        old=db.execute("select status,note from results where name=? and site=?",(name,site)).fetchone()
        if preserve and old and old["status"] not in ("uncertain","manual_required"):
            return
        if preserve and old and (old["note"] or "").startswith("Manual:"):
            return
        db.execute("insert or replace into results(name,site,status,at,note) values(?,?,?,?,?)",(name,site,status,time.time(),note))

def run_scan(names,sites):
    try:
        for name in names:
            for site in sites:
                if stop_event.is_set():
                    return
                update_state(now=f"{name} · {site}")
                if automatic(site):
                    # Keep manual confirmations and recent reliable API answers.
                    old=sql("select status,at,note from results where name=? and site=?",name,site)
                    if old and ((old[0]["note"] or "").startswith("Manual:") or (old[0]["status"] in ("taken","likely_available","invalid","not_found_unverified") and time.time()-old[0]["at"]<86400)):
                        pass
                    elif time.monotonic()<paused_until.get(site,0):
                        record(name,site,"uncertain","Platform paused after access denial or rate limit.",True)
                    else:
                        delay=max(0,2-(time.monotonic()-last_request.get(site,0)))
                        if stop_event.wait(delay):
                            return
                        status,note,pause = check(site,name)
                        last_request[site]=time.monotonic()
                        if pause:
                            paused_until[site]=time.monotonic()+900
                        record(name,site,status,note)
                else:
                    status,note,_=check(site,name)
                    record(name,site,status,note,True)
                with state_lock:
                    state["done"]+=1
    except Exception as exc:
        update_state(message=f"Scan ended with an error: {type(exc).__name__}")
    finally:
        with state_lock:
            if not state["message"].startswith("Scan ended"):
                state["message"]=("Stopped" if stop_event.is_set() else "Check finished. Open manual results to verify them.")
            state.update(running=False,now="")

def start_scan(payload):
    global worker
    sites=selected_sites(payload.get("sites"))
    if not sites:
        raise ValueError("Select at least one platform.")
    raw=payload.get("names")
    if not isinstance(raw,list):
        raise ValueError("Choose names to check.")
    names=list(dict.fromkeys(n for n in raw if valid_name(n)))
    if not names:
        raise ValueError("There are no names to check.")
    if len(names)>100:
        raise ValueError("Check up to 100 names per batch.")
    names=[n for n in names if sql("select 1 from names where name=?",n)]
    if not names:
        raise ValueError("Generate or import names first.")
    with state_lock:
        if state["running"]:
            raise ValueError("Stop the running check first.")
        stop_event.clear()
        state.update(running=True,done=0,total=len(names)*len(sites),now="",message="Checking selected batch")
        worker=threading.Thread(target=run_scan,args=(names,sites),daemon=True)
        worker.start()
    return {"started":len(names)}

def shutdown():
    stop_event.set()
    if worker and worker.is_alive():
        worker.join(timeout=13)
    if not worker or not worker.is_alive():
        with lock:
            db.close()

def manual_result(payload):
    name,site,status=payload.get("name"),payload.get("site"),payload.get("status")
    if not valid_name(name) or not isinstance(site,str) or site not in PLATFORMS or not isinstance(status,str) or status not in MANUAL_STATUSES:
        raise ValueError("Invalid result.")
    if not sql("select 1 from names where name=?",name):
        raise ValueError("Name not found.")
    if state_copy()["running"]:
        raise ValueError("Stop the scan before editing results.")
    note=str(payload.get("note","")).strip()[:250]
    record(name,site,status,"Manual: "+(note or "Recorded by you; not an API confirmation."))
    return {"ok":True}

def settings():
    data={}
    for row in sql("select key,value from ogtool_meta where key in ('view','sites')"):
        try: data[row["key"]]=json.loads(row["value"])
        except (ValueError,TypeError): pass
    return data

def save_settings(payload):
    if "view" in payload:
        if payload["view"] not in ("table","compact","cards"): raise ValueError("Invalid layout.")
        sql("insert or replace into ogtool_meta(key,value) values('view',?)",json.dumps(payload["view"]))
    if "sites" in payload:
        sql("insert or replace into ogtool_meta(key,value) values('sites',?)",json.dumps(selected_sites(payload["sites"])))
    return {"ok":True}

def export_csv(params):
    where,args,sites=query_filters(params)
    out=io.StringIO()
    writer=csv.writer(out)
    writer.writerow(["username","meaning","favorite","claimed",*sites])
    with lock:
        rows=db.execute("select n.name,n.meaning,n.fav,n.claimed from names n"+where+" order by n.name",args).fetchall()
        for row in rows:
            results={r["site"]:r["status"] for r in db.execute("select site,status from results where name=?",(row["name"],))}
            writer.writerow([*row,*(results.get(s,"unchecked") for s in sites)])
    return out.getvalue()

class App(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass
    def local(self):
        port=self.server.server_address[1]
        return self.headers.get("Host") in (f"127.0.0.1:{port}",f"localhost:{port}")
    def send(self,body,kind="application/json",code=200,extra=None):
        if not isinstance(body,str):
            body=json.dumps(body,ensure_ascii=False)
        raw=body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type",kind+"; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Referrer-Policy","no-referrer")
        if extra:
            for k,v in extra.items(): self.send_header(k,v)
        self.end_headers()
        try: self.wfile.write(raw)
        except (BrokenPipeError,ConnectionResetError): pass
    def do_GET(self):
        if not self.local():
            return self.send({"error":"Forbidden"},code=403)
        url=urlparse(self.path)
        params=parse_qs(url.query,keep_blank_values=True)
        if url.path=="/":
            return self.send(PAGE,"text/html")
        if url.path=="/config":
            return self.send({"platforms":info(),"defaults":DEFAULT,"presets":PRESETS,"wordCount":len(WORDS),"version":"1.1.0","settings":settings()})
        if url.path=="/data":
            return self.send(data(params))
        if url.path=="/export":
            return self.send(export_csv(params),"text/csv",extra={"Content-Disposition":'attachment; filename="ogtool-results.csv"'})
        return self.send({"error":"Not found"},code=404)
    def do_POST(self):
        if not self.local() or self.headers.get("X-Finder")!="1" or self.headers.get("Origin") not in (None,"http://"+self.headers.get("Host","")):
            return self.send({"error":"Forbidden"},code=403)
        try:
            size=int(self.headers.get("Content-Length","0"))
            if not 0<size<=2_000_000: raise ValueError("Request size is invalid.")
            body=json.loads(self.rfile.read(size))
            if not isinstance(body,dict): raise ValueError("Expected a JSON object.")
            if self.path=="/generate": result=save_generation(body)
            elif self.path=="/start": result=start_scan(body)
            elif self.path=="/stop": stop_event.set(); result={"ok":True}
            elif self.path=="/manual": result=manual_result(body)
            elif self.path=="/settings": result=save_settings(body)
            elif self.path=="/mark":
                name,field=body.get("name"),body.get("field")
                if not valid_name(name) or field not in ("fav","claimed"): raise ValueError("Invalid action.")
                sql(f"update names set {field}=1-{field} where name=?",name); result={"ok":True}
            elif self.path=="/link":
                name,site=body.get("name"),body.get("site")
                if not valid_name(name) or site not in PLATFORMS: raise ValueError("Invalid platform or name.")
                # Fixed official domain, no arbitrary URL from the browser.
                webbrowser.open(link(site,name)); result={"ok":True}
            elif self.path=="/import":
                if not (APP_DIR/"names.txt").is_file(): raise ValueError("No names.txt next to the app. Choose a file instead.")
                if (APP_DIR/"names.txt").stat().st_size>1_000_000: raise ValueError("names.txt is too large; split into smaller files.")
                result={"names":(APP_DIR/"names.txt").read_text(encoding="utf-8-sig",errors="replace")}
            else: return self.send({"error":"Not found"},code=404)
            return self.send(result)
        except (ValueError,TypeError,KeyError) as exc:
            return self.send({"error":str(exc)},code=400)
        except Exception:
            return self.send({"error":"Operation failed. Try again."},code=500)

if __name__=="__main__":
    server=ThreadingHTTPServer(("127.0.0.1",8000),App)
    print("ogtool dashboard: http://127.0.0.1:8000")
    if "--no-browser" not in sys.argv:
        webbrowser.open("http://127.0.0.1:8000")
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close(); shutdown()
