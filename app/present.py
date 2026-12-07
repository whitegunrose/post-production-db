"""Presentation mode: a start screen and 9 screens, one presenter at a time.

Every demo here leaves the database exactly as it found it, so any screen
can be shown again (rehearsals, then the real presentation).
"""
import threading
import time

import pymysql
from flask import abort, redirect, render_template, request, url_for

from . import content, db, sqlfiles
from .erdraw import er_svg
from .main import (OVERLAP_SQL, TxLog, _explain, _explain_targets, _index_exists,
                   _mermaid, app, import_assets, run_test, sample_rows, strip_draft)

PRESENTERS = {p["key"]: p for p in content.PRESENTERS}
TOTAL = len(content.SCREENS)


def _presenter_screens(key):
    return [i + 1 for i, s in enumerate(content.SCREENS) if s[0] == key]


def _frame(n):
    """Shared context for the top bar of screen n."""
    key, eyebrow, template = content.SCREENS[n - 1]
    p = PRESENTERS[key]
    mine = _presenter_screens(key)
    progress = []
    for pr in content.PRESENTERS:
        progress.append({
            "color": pr["color"],
            "screens": [{"n": i, "done": i <= n, "current": i == n} for i in _presenter_screens(pr["key"])],
        })
    return {
        "n": n, "total": TOTAL, "p": p, "eyebrow": eyebrow, "template": template,
        "screen_of": f"Screen {mine.index(n) + 1} of {len(mine)}",
        "prev_url": url_for("present_screen", n=n - 1) if n > 1 else url_for("start"),
        "next_url": url_for("present_screen", n=n + 1) if n < TOTAL else url_for("start"),
        "progress": progress,
    }


@app.route("/")
def start():
    conn = db.connect()
    try:
        tables = [t for t in db.table_list(conn) if t["type"] == "BASE TABLE"]
        rows = sum(db.run(f"SELECT COUNT(*) FROM `{t['name']}`", conn=conn)["rows"][0][0] for t in tables)
    finally:
        conn.close()
    tests = sqlfiles.tests()
    return render_template("present/start.html", c=content, presenters=content.PRESENTERS,
                           tables=len(tables), rows=rows, queries=len(sqlfiles.queries()), tests=len(tests),
                           first_screen=url_for("present_screen", n=1))


@app.route("/present/<int:n>", methods=["GET", "POST"])
def present_screen(n):
    if not 1 <= n <= TOTAL:
        abort(404)
    ctx = _frame(n)
    builder = SCREEN_BUILDERS.get(n)
    if builder:
        ctx.update(builder())
    return render_template(ctx["template"], **ctx, c=content)


# ------------------------------------------------------------- screen data
CORE_TABLES = [("PROJECT", "projects"), ("SHOT", "shots"), ("VERSION", "versions"),
               ("ASSET", "media assets"), ("STAFF", "staff"), ("BOOKING", "room bookings")]


def _s1():
    conn = db.connect()
    try:
        all_counts = {}
        for t in db.table_list(conn):
            if t["type"] == "BASE TABLE":
                all_counts[t["label"]] = db.run(f"SELECT COUNT(*) FROM `{t['name']}`", conn=conn)["rows"][0][0]
    finally:
        conn.close()
    counts = [(label, all_counts.get(name, 0)) for name, label in CORE_TABLES]
    return {"counts": counts, "n_tables": len(all_counts), "n_rows": sum(all_counts.values())}


def _s2():
    conn = db.connect()
    try:
        tables = [t for t in db.table_list(conn) if t["type"] == "BASE TABLE"]
        detail = [{"label": t["label"], "name": t["name"], "columns": db.columns(t["name"], conn)} for t in tables]
        fks = db.foreign_keys(conn)
    finally:
        conn.close()
    return {"er": er_svg(detail, fks), "n_tables": len(detail), "n_fks": len({f["name"] for f in fks})}


def _s3():
    evidence = db.run(
        "SELECT r.RoomName, r.RoomType, COUNT(b.BookingID) AS Bookings "
        "FROM ROOM r LEFT JOIN BOOKING b ON b.RoomID = r.RoomID "
        "GROUP BY r.RoomID, r.RoomName, r.RoomType ORDER BY Bookings DESC, r.RoomName"
    )
    return {"d": content.DECOMPOSITION, "evidence": evidence}


def _schema_stats(conn):
    dbn = db.database_name()
    one = lambda sql: db.run(sql, (dbn,), conn)["rows"][0][0]
    demo_idx = {d["name"].lower() for d in sqlfiles.demo_indexes()}
    idx_names = {i["name"].lower() for i in db.indexes(conn=conn)}
    return [
        (one("SELECT COUNT(*) FROM information_schema.TABLES WHERE TABLE_SCHEMA=%s AND TABLE_TYPE='BASE TABLE'"), "tables"),
        (None, "sample rows"),
        (one("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=%s AND CONSTRAINT_TYPE='FOREIGN KEY'"), "foreign keys"),
        (one("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=%s AND CONSTRAINT_TYPE='UNIQUE'"), "UNIQUE keys"),
        (one("SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=%s AND CONSTRAINT_TYPE='CHECK'"), "CHECK rules"),
        (len(demo_idx & idx_names), "workload indexes"),
    ]


INVALID_INSERT = ("INSERT INTO SHOT (ProjectID, ShotName, DueDate) VALUES (%s, %s, %s)", (999, "MC_999_0010", "2026-12-20"))


def _s4():
    queries = sqlfiles.queries()
    try:
        sel = int(request.args.get("q", 2))
    except ValueError:
        sel = 2
    q = next((x for x in queries if x["num"] == sel), queries[0] if queries else None)
    conn = db.connect()
    try:
        stats = _schema_stats(conn)
        total = 0
        for t in db.table_list(conn):
            if t["type"] == "BASE TABLE":
                total += db.run(f"SELECT COUNT(*) FROM `{t['name']}`", conn=conn)["rows"][0][0]
        stats[1] = (total, "sample rows")
        result = db.run(q["statement"], conn=conn) if q else None
    finally:
        conn.close()
    demo = None
    if request.args.get("demo") == "fk":
        # Runs inside a transaction that is always rolled back.
        conn = db.connect(autocommit=False)
        try:
            conn.begin()
            demo = db.run(INVALID_INSERT[0], INVALID_INSERT[1], conn)
            demo["sql_display"] = "INSERT INTO SHOT (ProjectID, ShotName, DueDate)\nVALUES (999, 'MC_999_0010', '2026-12-20');"
        finally:
            conn.rollback()
            conn.close()
    return {"stats": stats, "queries": queries, "q": q, "result": result, "demo": demo}


def _s5():
    demo_idx = sqlfiles.demo_indexes()
    targets = _explain_targets()
    name = request.args.get("index", "idx_shot_due_status")
    d = next((x for x in demo_idx if x["name"] == name), demo_idx[0] if demo_idx else None)
    import re
    default_target = (re.search(r"Query (\d+)", d["purpose"]) or [None, "booking"])[1] if d else "booking"
    key = request.args.get("target", default_target)
    target = next((t for t in targets if t["key"] == key), targets[0])
    compare = None
    if d:
        conn = db.connect()
        try:
            table = db.resolve_table(d["table"], conn) or d["table"]
            existed = _index_exists(d["name"], table, conn)
            if existed:
                db.run(f"DROP INDEX `{d['name']}` ON `{table}`", conn=conn)
            before = _explain(target["sql"], conn)
            db.run(d["sql"].rstrip(";"), conn=conn)
            db.run(f"ANALYZE TABLE `{table}`", conn=conn)
            after = _explain(target["sql"], conn)
            if not existed:
                db.run(f"DROP INDEX `{d['name']}` ON `{table}`", conn=conn)
        finally:
            conn.close()
        compare = {"before": _cols(before["table"], ["table", "type", "key", "rows"]),
                   "after": _cols(after["table"], ["table", "type", "key", "rows"])}
    for x in demo_idx:
        m = re.search(r"Query (\d+)", x["purpose"])
        x["default_target"] = m.group(1) if m else "booking"
    return {"indexes": demo_idx, "sel": d, "targets": targets, "target": target, "compare": compare}


def _cols(result, wanted):
    if not result["columns"]:
        return result
    idx = [result["columns"].index(c) for c in wanted if c in result["columns"]]
    return {**result, "columns": [result["columns"][i] for i in idx], "rows": [[r[i] for i in idx] for r in result["rows"]]}


# ------------------------------------------------- Part 9: the booking race
RACE = {
    "room": 5, "project": 1, "date": "2026-12-09",
    "a": {"staff": 1, "label": "Tab A", "start": "10:00", "end": "12:00", "delay": 0.0},
    "b": {"staff": 2, "label": "Tab B", "start": "10:30", "end": "11:30", "delay": 1.0},
    "hold": 2.5,
}


def _book(staff, start, end, safe, hold, delay, out, key):
    """One coordinator's booking transaction (same steps as the Transactions page)."""
    time.sleep(delay)
    conn = db.connect(autocommit=False)
    log = TxLog(conn)
    lock = " FOR UPDATE" if safe else ""
    room, project = RACE["room"], RACE["project"]
    booking_id = None
    try:
        conn.begin()
        log.note("Begin", "START TRANSACTION")
        if safe:
            s = log.step("Lock the room", "SELECT RoomID, RoomName FROM ROOM WHERE RoomID = %s FOR UPDATE", (room,))
            if s["error"]:
                raise RuntimeError("Could not lock the room.")
        else:
            log.note("Lock the room", "Skipped: no lock in unsafe mode")
        s = log.step("Check for an overlapping booking",
                     "SELECT BookingID, StartTime, EndTime FROM BOOKING WHERE RoomID = %s AND StartTime < %s AND EndTime > %s" + lock,
                     (room, end, start))
        if s["error"] or s["rows"]:
            raise RuntimeError("Room already booked for part of that time.")
        time.sleep(hold)
        s = log.step("Save the booking",
                     "INSERT INTO BOOKING (ProjectID, StaffID, RoomID, StartTime, EndTime) VALUES (%s, %s, %s, %s, %s)",
                     (project, staff, room, start, end))
        if s["error"]:
            raise RuntimeError("Insert failed.")
        with conn.cursor() as cur:
            cur.execute("SELECT LAST_INSERT_ID()")
            booking_id = cur.fetchone()[0]
        conn.commit()
        log.note("COMMIT", "Booking saved")
        log.outcome = "committed"
    except RuntimeError as e:
        conn.rollback()
        log.note("ROLLBACK", str(e))
        log.outcome = "failed"
    except pymysql.MySQLError as e:
        conn.rollback()
        info = db.error_info(e)
        log.note("ROLLBACK", f"MySQL error {info['code']}: {info['message']}")
        log.outcome = "failed"
    finally:
        conn.close()
    out[key] = {"log": log, "id": booking_id}


def _s6():
    if request.method != "POST":
        return {"race": None, "mode": request.args.get("mode", "safe"), "R": RACE}
    safe = request.form.get("mode", "safe") == "safe"
    d = RACE["date"]
    out = {}
    threads = [
        threading.Thread(target=_book, args=(RACE[k]["staff"], f"{d} {RACE[k]['start']}:00", f"{d} {RACE[k]['end']}:00",
                                             safe, RACE["hold"], RACE[k]["delay"], out, k))
        for k in ("a", "b")
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    overlaps = db.run(OVERLAP_SQL)
    # Put the data back the way it was so the race can be run again.
    created = [out[k]["id"] for k in ("a", "b") if out.get(k) and out[k]["id"]]
    if created:
        db.run("DELETE FROM BOOKING WHERE BookingID IN (" + ",".join(["%s"] * len(created)) + ")", created)
    double = len(created) == 2
    return {"race": out, "mode": "safe" if safe else "unsafe", "overlaps": overlaps, "double": double,
            "created": created, "R": RACE}


def _s7():
    view_name = (sqlfiles.view_names() or ["SHOT_PROGRESS"])[0]
    real = db.resolve_table(view_name) or view_name
    view = db.run(f"SELECT ShotName, ShotStatus, DueDate, VersionCount, LatestApproval FROM `{real}` "
                  "ORDER BY DueDate")
    results = [run_test(t) for t in sqlfiles.tests()]
    return {"view_name": view_name.upper(), "view": view, "tests": results,
            "passed": sum(r["passed"] for r in results), "nosql": content.NOSQL}


def _s8():
    report = None
    if request.method == "POST":
        report = import_assets(sample_rows("bad_fk"), dry_run=False, filename="asset_ingest_bad_fk.csv")
    team = [{**p, "text": content.CONTRIBUTIONS.get(p["key"], "")} for p in content.PRESENTERS]
    return {"report": report, "reflection": content.REFLECTION, "team": team}


def _s9():
    sql = request.form.get("sql", "") if request.method == "POST" else ""
    results = []
    if sql.strip():
        conn = db.connect()
        try:
            for stmt in db.split_statements(sql):
                results.append(db.run(stmt, conn=conn))
                if results[-1]["error"]:
                    break
        finally:
            conn.close()
    return {"sql": sql, "results": results}


SCREEN_BUILDERS = {1: _s1, 2: _s2, 3: _s3, 4: _s4, 5: _s5, 6: _s6, 7: _s7, 8: _s8, 9: _s9}
