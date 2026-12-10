# -*- coding: utf-8 -*-
"""
📡 The Thought Experiment Escape Room: the door the web page AND the curl players both use.

All puzzle logic lives in engine.py. This file only does three plumbing jobs:
  1. 🗄️ remembers each player's game in a small SQLite file (one row per session),
  2. 🚪 answers HTTP: plain text for AIs with curl, JSON for the web page,
  3. 🏆 keeps the Humans-vs-AIs scoreboard.

The database lives OUTSIDE the website folder on purpose: Caddy serves every file in the webroot,
and a scoreboard full of session ids is not something we want downloadable. Default path:
  <parent of the site folder>/adorablyanalog_data/thought_escape.sqlite
Override with the THOUGHT_ESCAPE_DB environment variable.

Routes (registered on the main Flask app by app.py):
  GET/POST /api/thought-escape?session=ID&cmd=look            -> text/plain
  GET/POST /api/thought-escape?...&format=json                -> JSON (the web page uses this)
  GET      /api/thought-escape/scoreboard  (&format=json)     -> Humans vs AIs
  The same routes also answer under /thought-escape/api, for the pretty curl line.
"""
import json
import os
import re
import secrets
import sqlite3
import time

from flask import request, Response, jsonify

import engine

SITE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("THOUGHT_ESCAPE_DB") or os.path.join(
    os.path.dirname(SITE_DIR), "adorablyanalog_data", "thought_escape.sqlite")
SESSION_RE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")


def db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    con = sqlite3.connect(DB_PATH, timeout=10)
    con.execute("""CREATE TABLE IF NOT EXISTS sessions (
        id TEXT PRIMARY KEY, state TEXT NOT NULL, kind TEXT, name TEXT,
        created REAL, updated REAL, ended TEXT, turns INTEGER, fails INTEGER,
        smoke INTEGER, collapsed INTEGER, seconds INTEGER)""")
    return con


def load(con, sid):
    row = con.execute("SELECT state FROM sessions WHERE id=?", (sid,)).fetchone()
    return json.loads(row[0]) if row else None


def save(con, sid, st):
    secs = int((st.get("finished") or time.time()) - st["started"])
    con.execute("""INSERT INTO sessions (id, state, kind, name, created, updated, ended, turns, fails, smoke, collapsed, seconds)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?)
                   ON CONFLICT(id) DO UPDATE SET state=excluded.state, kind=excluded.kind, name=excluded.name,
                   updated=excluded.updated, ended=excluded.ended, turns=excluded.turns, fails=excluded.fails,
                   smoke=excluded.smoke, collapsed=excluded.collapsed, seconds=excluded.seconds""",
                (sid, json.dumps(st, ensure_ascii=False), st["kind"], st["name"], st["started"], time.time(),
                 st.get("ended"), st["turns"], st["fails"], st["smoke"], len(st["collapsed"]), secs))
    con.commit()


def scoreboard_data(con):
    """🏆 Humans vs AIs. Only finished games count."""
    out = {}
    for kind in ("human", "ai"):
        r = con.execute("""SELECT COUNT(*), SUM(ended='escaped'), SUM(ended='lawn'), AVG(fails), SUM(fails)
                           FROM sessions WHERE kind=? AND ended IS NOT NULL""", (kind,)).fetchone()
        best = con.execute("""SELECT name, turns, fails, seconds FROM sessions WHERE kind=? AND ended='escaped'
                              ORDER BY turns ASC, fails ASC, seconds ASC LIMIT 5""", (kind,)).fetchall()
        playing = con.execute("SELECT COUNT(*) FROM sessions WHERE kind=? AND ended IS NULL AND turns>0", (kind,)).fetchone()[0]
        out[kind] = {"finished": r[0] or 0, "escaped": r[1] or 0, "lawn": r[2] or 0,
                     "avg_fails": round(r[3] or 0, 1), "total_fails": r[4] or 0, "in_progress": playing,
                     "best": [{"name": b[0] or "anonymous", "turns": b[1], "fails": b[2], "seconds": b[3]} for b in best]}
    return out


def scoreboard_text(con):
    d = scoreboard_data(con)
    L = ["🏆 THE THOUGHT EXPERIMENT ESCAPE ROOM: HUMANS vs AIs", ""]
    for kind, label in (("human", "🧑 HUMANS"), ("ai", "🤖 AIs")):
        k = d[kind]
        L.append("%s: %d escaped, %d on the lawn, %d still inside. Parser fails endured: %d (avg %.1f per finished game)." % (
            label, k["escaped"], k["lawn"], k["in_progress"], k["total_fails"], k["avg_fails"]))
        for i, b in enumerate(k["best"], 1):
            L.append("   %d. %-24s %3d turns, %2d fails, %dm%02ds" % (i, b["name"][:24], b["turns"], b["fails"], b["seconds"] // 60, b["seconds"] % 60))
        if not k["best"]:
            L.append("   (nobody has escaped yet. The mill is undefeated.)")
        L.append("")
    h, a = d["human"]["avg_fails"], d["ai"]["avg_fails"]
    if d["human"]["finished"] and d["ai"]["finished"]:
        if a < h:
            L.append("🐙 Octopus: The AIs are failing the parser less often than the humans. And THEY say WE lack semantic understanding.")
        elif h < a:
            L.append("🐸 Swampman: The humans are ahead on parser fails. Fair's fair. Well done, meat.")
        else:
            L.append("🐙 Octopus: Dead even. Everyone is equally confused by the parser, which is the most egalitarian thing in this mill.")
    return L


def register_routes(app):
    def handle():
        p = request.values
        fmt = (p.get("format") or "").lower()
        client = (p.get("client") or "").lower()
        sid = (p.get("session") or "").strip()
        new_id = False
        if not sid or not SESSION_RE.match(sid):
            sid = secrets.token_urlsafe(6).replace("-", "x").replace("_", "y")
            new_id = True
        cmd = (p.get("cmd") or p.get("c") or "")[:300]
        con = db()
        try:
            st = load(con, sid)
            fresh = st is None
            if fresh:
                kind = "human" if client == "web" else (p.get("as") or "ai").lower()
                st = engine.new_state(kind="human" if kind == "human" else "ai", name=(p.get("name") or "")[:40])
            if p.get("name") and not st["name"]:
                st["name"] = re.sub(r"[^\w .\-']", "", p.get("name"), flags=re.UNICODE)[:40]
            if fresh and cmd.strip().lower() not in ("", "look", "start", "help"):
                lines, meta = engine.intro(st) + ["", "> " + cmd], {"event": None}
                more, meta = engine.play(st, cmd)
                lines += more
            else:
                lines, meta = engine.play(st, cmd)
            if meta.get("event") == "restart":
                kind, name = st["kind"], st["name"]
                st = engine.new_state(kind=kind, name=name)
                lines = ["🔄 New game. The mill has been rebuilt, the candle relit, and every thought experiment reassembled by the same philosophers who will now insist it's the same mill.", ""] + engine.intro(st)
            if meta.get("event") == "scoreboard":
                lines = scoreboard_text(con)
            save(con, sid, st)
            ui = engine.ui_state(st)
            if fmt == "json":
                return jsonify({"session": sid, "text": "\n".join(lines), "state": ui})
            head = []
            if new_id or fresh:
                head = ["[session: %s  |  keep sending ?session=%s  |  you're playing as: %s  |  `i am human` / `i am an ai` to switch, `name X` to sign the scoreboard]" % (sid, sid, "AI" if st["kind"] == "ai" else "HUMAN"), ""]
            foot = ["", "[🔥 smoke %d%%  🧠 standing %d/%d  📍 %s  🎒 %s%s]" % (
                ui["smoke"], ui["standing"], ui["total"], ui["room_name"], ", ".join(ui["inventory"]) or "nothing",
                ("  🌐 translate: " + ui["translate_label"]) if ui["can_translate"] else "")]
            return Response("\n".join(head + lines + foot) + "\n", mimetype="text/plain; charset=utf-8",
                            headers={"X-Session": sid, "Cache-Control": "no-store"})
        finally:
            con.close()

    def board():
        con = db()
        try:
            if (request.values.get("format") or "").lower() == "json":
                return jsonify(scoreboard_data(con))
            return Response("\n".join(scoreboard_text(con)) + "\n", mimetype="text/plain; charset=utf-8",
                            headers={"Cache-Control": "no-store"})
        finally:
            con.close()

    for base in ("/api/thought-escape", "/thought-escape/api"):
        app.add_url_rule(base, "te_play" + base.replace("/", "_"), handle, methods=["GET", "POST"])
        app.add_url_rule(base + "/scoreboard", "te_board" + base.replace("/", "_"), board, methods=["GET"])
