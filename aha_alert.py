"""Local product qualification lab. Python 3.10+."""
from scoring import score_account
import argparse
import hmac
import json
import os
import secrets
import sqlite3
import tempfile
import threading
from contextlib import closing
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
RULE = "first-week-v1"
CALL = "API Request Completed"
def connect(path):
    db = sqlite3.connect(path)
    db.executescript("""
    CREATE TABLE IF NOT EXISTS accounts(id TEXT PRIMARY KEY, name TEXT, staff INTEGER, plan TEXT, signup REAL);
    CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT);
    CREATE TABLE IF NOT EXISTS events(mid TEXT PRIMARY KEY, account TEXT, uid TEXT, name TEXT, ts REAL, status INTEGER);
    CREATE INDEX IF NOT EXISTS activity ON events(account,name,ts);
    CREATE TABLE IF NOT EXISTS alerts(account TEXT, rule TEXT, body TEXT, state TEXT,
        PRIMARY KEY(account,rule));
    """)
    return db


def timestamp(value):
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Use timezone-aware timestamps")
    return dt.timestamp()


def ingest(db, e):
    uid = e["userId"]
    match e["type"]:
        case "identify":
            db.execute("INSERT OR REPLACE INTO users VALUES(?,?)", (uid, e["traits"]["email"].lower()))
        case "group":
            t = e["traits"]
            db.execute("INSERT OR REPLACE INTO accounts VALUES(?,?,?,?,?)",
                       (e["groupId"], t["name"], int(t["employees"]), t["plan"], timestamp(t["createdAt"])))
        case "track":
            db.execute("INSERT OR IGNORE INTO events VALUES(?,?,?,?,?,?)",
                       (e["messageId"], e["context"]["groupId"], uid, e["event"],
                        timestamp(e["timestamp"]), int(e["properties"].get("status_code", 0))))
        case _:
            raise ValueError("Unknown event type")


def evaluate(db):
    report = []
    for aid, name, staff, plan, start in db.execute("SELECT * FROM accounts ORDER BY id"):
        calls, people = db.execute("""
            SELECT count(*), count(DISTINCT uid) FROM events
            WHERE account=? AND name=? AND status BETWEEN 200 AND 299
            AND ts>=? AND ts<?""", (aid, CALL, start, start+7*86400)).fetchone()
        emails = db.execute("""SELECT DISTINCT email FROM users JOIN events ON users.id=events.uid
                               WHERE account=?""", (aid,))
        fit, usage, score, reason = score_account(staff, [row[0] for row in emails], calls, people, plan)
        line = f"{name} | {calls} calls, {people} users | fit {fit} + usage {usage} = {score} | {reason}"
        report.append(line)
        if reason != "qualified":
            db.execute("DELETE FROM alerts WHERE account=? AND rule=? AND state='pending'", (aid,RULE))
        else:
            db.execute("INSERT OR IGNORE INTO alerts VALUES(?,?,?,'pending')", (aid,RULE,line))
    return report


def deliver(db, webhook=None):
    sent = 0
    for aid, rule, body in db.execute("SELECT account,rule,body FROM alerts WHERE state='pending'").fetchall():
        if webhook:
            payload = json.dumps({"text":body, "mrkdwn":False}).encode()
            try:
                with urlopen(Request(webhook, payload, {"Content-Type":"application/json"}),timeout=5) as r:
                    if r.read().strip()!=b"ok":
                        raise ValueError()
            except (OSError,ValueError):
                print("Slack failed. Alert pending for next batch.", flush=True)
                continue
        else:
            print("[dry run]", body, flush=True)
        with db:
            db.execute("UPDATE alerts SET state=? WHERE account=? AND rule=?",
                       ("sent" if webhook else "preview",aid,rule))
        sent += 1
    return sent


def process(db, batch, webhook=None):
    with db:
        for event in batch:
            ingest(db,event)
        report = evaluate(db)
    sent = deliver(db, webhook)
    return dict(accounts=report, events=db.execute("SELECT count(*) FROM events").fetchone()[0],
                delivered=sent, pending=db.execute("SELECT count(*) FROM alerts WHERE state='pending'").fetchone()[0])


def fixture():
    start = datetime(2026,1,1,tzinfo=timezone.utc)
    batch = []
    for aid,name,staff,size,count in [
        ("acme","Acme Logistics",250,2,130), ("solo","Solo Dev",1,1,120), ("slow","Slow Corp",120,1,40)]:
        ids = [f"{aid}-{i}" for i in range(size)]
        domain = "gmail.com" if aid=="solo" else aid+".example"
        for uid in ids:
            batch.extend([dict(type="identify", userId=uid, traits=dict(email=uid+"@"+domain)),
                          dict(type="group", userId=uid, groupId=aid,
                               traits=dict(name=name, employees=staff, plan="free", createdAt=start.isoformat()))])
        for i in range(count):
            batch.append(dict(type="track",userId=ids[i%size],context=dict(groupId=aid),
                              event=CALL,messageId=f"{aid}:{i}",timestamp=(start+timedelta(minutes=i+1)).isoformat(),
                              properties=dict(endpoint="/transcribe",status_code=200)))
    return batch


def server(path, key, port=8765, webhook=None):
    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path != "/events":
                return self.send_error(404)
            try:
                length = int(self.headers.get("Content-Length","0"))
                if not 0 < length <= 2_000_000:
                    return self.send_error(413)
                data = self.rfile.read(length)
                signature = hmac.digest(key,data,"sha256").hex()
                if not hmac.compare_digest(signature,self.headers.get("X-Signature","")):
                    return self.send_error(401)
                with closing(connect(path)) as db:
                    result = process(db,json.loads(data)["batch"],webhook)
            except (ValueError,KeyError,TypeError,AttributeError,OverflowError,sqlite3.ProgrammingError):
                return self.send_error(400)
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.end_headers()
            self.wfile.write(json.dumps(result).encode())
    return HTTPServer(("127.0.0.1",port),Handler)


def simulate(key, port=8765):
    batch = fixture()
    data = json.dumps(dict(batch=batch)).encode()
    headers = {"X-Signature":hmac.digest(key,data,"sha256").hex(),"Content-Type":"application/json"}
    with urlopen(Request(f"http://127.0.0.1:{port}/events",data,headers),timeout=20) as response:
        result = json.load(response)
    print(*result["accounts"],sep="\n")
    print(f'{len(batch)} messages | {result["events"]} stored activity events | {result["delivered"]} new alerts | {result["pending"]} pending')
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode",choices=["local","demo","serve","simulate","live"],default="demo",nargs="?")
    mode = parser.parse_args().mode
    if mode=="local":
        with closing(connect(ROOT/"pql.db")) as db:
            result = process(db, fixture())
            print(*result["accounts"], sep="\n")
            print("Stored API events:", result["events"], "| New dry-run alerts:", result["delivered"])
        return
    if mode=="demo":
        key = secrets.token_bytes(32)
        with tempfile.TemporaryDirectory() as tmp, server(Path(tmp)/"demo.db",key,0) as http:
            thread = threading.Thread(target=http.serve_forever,daemon=True)
            thread.start()
            try:
                first = simulate(key,http.server_port)
                print("\nReplaying identical batch...")
                second = simulate(key,http.server_port)
                if (first["delivered"],second["delivered"],second["events"]) != (1,0,290):
                    raise RuntimeError("Unexpected demo result")
            finally:
                http.shutdown()
                thread.join()
        return
    key = os.getenv("INGEST_SECRET","").encode()
    if len(key)<24:
        parser.error("Set INGEST_SECRET to a shared random value of at least 24 characters")
    if mode=="simulate":
        simulate(key)
        return
    webhook = None
    if mode=="live":
        webhook = os.getenv("SLACK_WEBHOOK_URL","")
        if not webhook.startswith("https://hooks.slack.com/services/"):
            parser.error("Provide a Slack incoming webhook in SLACK_WEBHOOK_URL")
    with server(ROOT/("live.db" if webhook else "pql.db"),key,webhook=webhook) as http:
        print(f"{mode} listening on http://127.0.0.1:8765/events",flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__=="__main__":
    main()
