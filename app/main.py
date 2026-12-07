"""Flask routes for the COMP 440 post-production database demo site."""
import csv
import io
import json
import re
import secrets
import time
from datetime import date, datetime

import pymysql
from markupsafe import Markup, escape
from flask import (Flask, Response, abort, flash, redirect, render_template,
                   request, send_file, url_for)

from . import content, db, sqlfiles

app = Flask(__name__)
app.secret_key = secrets.token_hex(16)

NAV = [
    ("Overview", "overview", "Part 1"),
    ("ER Diagram & Schema", "schema", "Parts 2–3"),
    ("Normalization", "normalization", "Part 4"),
    ("Tables & Data", "tables", "Part 5"),
    ("SQL Queries", "queries", "Part 6"),
    ("Indexes & EXPLAIN", "performance", "Parts 7–8"),
    ("Transactions", "transactions", "Part 9"),
    ("Advanced Feature", "feature", "Part 10"),
    ("Validation Tests", "validation", "Part 11"),
    ("Integration", "integration", "Part 13"),
    ("SQL Console", "console", "Live Q&A"),
]


@app.context_processor
def inject_globals():
    ep = request.endpoint or ""
    section = SECTIONS.get(ep, ep)
    return {"NAV": NAV, "active_section": section, "db_name": _safe_db_name()}


SECTIONS = {
    "start": "start",
    "table_view": "tables", "table_insert": "tables", "table_delete": "tables",
    "performance_compare": "performance", "performance_explain": "performance", "performance_index": "performance",
    "tx_deadline": "transactions", "tx_booking": "transactions",
    "integration_import": "integration",
}


def _safe_db_name():
    try:
        return db.database_name()
    except Exception:
        return "?"


@app.template_filter("breakable")
def breakable(text):
    """Allow long table names to wrap after each underscore."""
    return Markup("_<wbr>").join(escape(part) for part in str(text).split("_"))


@app.template_filter("is_draft")
def is_draft(text):
    return "DRAFT" in (text or "")


@app.template_filter("strip_draft")
def strip_draft(text):
    return re.sub(r"\s*\(DRAFT[^)]*\)", "", text or "").strip()


# --------------------------------------------------------------- setup gate
@app.before_request
def require_database():
    if request.endpoint in (None, "static", "setup", "setup_build", "reset"):
        return None
    ok, code, detail = db.status()
    if not ok:
        return render_template("setup.html", code=code, detail=detail), 503
    return None


@app.route("/setup")
def setup():
    ok, code, detail = db.status()
    if ok:
        return redirect(url_for("overview"))
    return render_template("setup.html", code=code, detail=detail)


@app.route("/setup/build", methods=["POST"])
@app.route("/reset", methods=["POST"], endpoint="reset")
def setup_build():
    try:
        n = db.rebuild_database()
        flash(f"Database rebuilt from sql/01–05 ({n} statements). All data is back to the original sample data.", "ok")
    except Exception as e:  # show the exact problem on the page
        flash(f"Rebuild failed: {e}", "error")
        return redirect(url_for("setup"))
    return redirect(request.form.get("next") or url_for("overview"))


# ------------------------------------------------------------------ Part 1
@app.route("/overview")
def overview():
    conn = db.connect()
    try:
        counts = []
        for t in db.table_list(conn):
            if t["type"] == "BASE TABLE":
                r = db.run(f"SELECT COUNT(*) FROM `{t['name']}`", conn=conn)
                counts.append((t["label"], r["rows"][0][0]))
        version = db.run("SELECT VERSION()", conn=conn)["rows"][0][0]
    finally:
        conn.close()
    return render_template("overview.html", c=content, counts=counts, version=version)


# -------------------------------------------------------------- Parts 2–3
@app.route("/schema")
def schema():
    conn = db.connect()
    try:
        tables = [t for t in db.table_list(conn) if t["type"] == "BASE TABLE"]
        detail = []
        for t in tables:
            cols = db.columns(t["name"], conn)
            detail.append({"label": t["label"], "name": t["name"], "columns": cols,
                           "constraints": db.constraints(t["name"], conn)})
        fks = db.foreign_keys(conn)
    finally:
        conn.close()
    return render_template("schema.html", tables=detail, mermaid=_mermaid(detail, fks), fks=fks)


def _mermaid(tables, fks, keys_only=False):
    """Build a Mermaid ER diagram from the live schema (keys_only: PK/FK/UK columns only)."""
    fk_cols = {(f["table"].upper(), f["column"]) for f in fks}
    lines = ["erDiagram"]
    for t in tables:
        lines.append(f"    {t['label']} {{")
        for c in t["columns"]:
            ctype = re.sub(r"[^A-Za-z0-9_]", "_", c["data_type"].upper())
            keys = []
            if c["key"] == "PRI":
                keys.append("PK")
            if (t["label"], c["name"]) in fk_cols:
                keys.append("FK")
            if c["key"] == "UNI":
                keys.append("UK")
            if keys_only and not keys:
                continue
            lines.append(f"        {ctype} {c['name']} {','.join(keys)}".rstrip())
        lines.append("    }")
    # Each FK is one-to-many: a parent has zero or more children (o{).
    # A NOT NULL foreign key means each child has exactly one parent (||);
    # a nullable one means zero or one (|o).
    nullable = {(t["label"], c["name"]): c["nullable"] for t in tables for c in t["columns"]}
    for f in fks:
        child, parent = f["table"].upper(), f["ref_table"].upper()
        one = "|o" if nullable.get((child, f["column"]), True) else "||"
        lines.append(f'    {parent} {one}--o{{ {child} : "{f["column"]}"')
    return "\n".join(lines)


# ------------------------------------------------------------------ Part 4
@app.route("/normalization")
def normalization():
    evidence = db.run(
        "SELECT r.RoomName, r.RoomType, COUNT(b.BookingID) AS Bookings "
        "FROM ROOM r LEFT JOIN BOOKING b ON b.RoomID = r.RoomID "
        "GROUP BY r.RoomID, r.RoomName, r.RoomType ORDER BY r.RoomName"
    )
    joined = db.run(
        "SELECT b.BookingID, r.RoomName, r.RoomType, b.StartTime, b.EndTime "
        "FROM BOOKING b JOIN ROOM r ON b.RoomID = r.RoomID ORDER BY b.BookingID"
    )
    return render_template("normalization.html", d=content.DECOMPOSITION, evidence=evidence, joined=joined)


# ------------------------------------------------------------------ Part 5
@app.route("/tables")
def tables():
    conn = db.connect()
    try:
        rows = []
        for t in db.table_list(conn):
            if t["type"] != "BASE TABLE":
                continue
            n = db.run(f"SELECT COUNT(*) FROM `{t['name']}`", conn=conn)["rows"][0][0]
            rows.append({"label": t["label"], "name": t["name"], "count": n,
                         "pk": ", ".join(db.primary_key(t["name"], conn))})
    finally:
        conn.close()
    return render_template("tables.html", tables=rows)


def _table_context(name):
    real = db.resolve_table(name)
    if not real:
        abort(404)
    conn = db.connect()
    try:
        cols = db.columns(real, conn)
        pk = db.primary_key(real, conn)
        order = ", ".join(f"`{c}`" for c in pk) or "1"
        data = db.run(f"SELECT * FROM `{real}` ORDER BY {order} LIMIT 500", conn=conn)
        # Suggestions for foreign-key columns (you can still type any value).
        suggestions = {}
        for f in db.foreign_keys(conn):
            if f["table"].lower() != real.lower():
                continue
            label_col = next((c["name"] for c in db.columns(f["ref_table"], conn)
                              if c["data_type"] in ("varchar", "char") and c["key"] != "PRI"), None)
            sel = f"`{f['ref_column']}`" + (f", `{label_col}`" if label_col else "")
            r = db.run(f"SELECT {sel} FROM `{f['ref_table']}` ORDER BY 1 LIMIT 300", conn=conn)
            suggestions[f["column"]] = {"ref": f"{f['ref_table'].upper()}({f['ref_column']})",
                                        "options": r["rows"]}
        cons = db.constraints(real, conn)
    finally:
        conn.close()
    pk_idx = [data["columns"].index(c) for c in pk if c in data["columns"]]
    return {"label": real.upper(), "name": real, "columns": cols, "pk": pk, "pk_idx": pk_idx,
            "data": data, "suggestions": suggestions, "constraints": cons}


@app.route("/tables/<name>")
def table_view(name):
    return render_template("table.html", t=_table_context(name), result=None, form={})


def _clean(value, col):
    """Light input clean-up before sending to MySQL: blanks become NULL."""
    value = (value or "").strip()
    if value == "":
        return None
    if col["data_type"] in ("datetime", "timestamp"):
        value = value.replace("T", " ")
    return value


@app.route("/tables/<name>/insert", methods=["POST"])
def table_insert(name):
    t = _table_context(name)
    cols = [c for c in t["columns"] if not (c["auto"] and not request.form.get(c["name"], "").strip())]
    names = [c["name"] for c in cols]
    values = [_clean(request.form.get(c["name"]), c) for c in cols]
    # Let DEFAULT values apply when a column with a default is left blank.
    final_names, final_values = [], []
    for c, v in zip(cols, values):
        if v is None and c["default"] is not None:
            continue
        final_names.append(c["name"])
        final_values.append(v)
    sql = (f"INSERT INTO `{t['name']}` (" + ", ".join(f"`{n}`" for n in final_names) +
           ") VALUES (" + ", ".join(["%s"] * len(final_names)) + ")")
    result = db.run(sql, final_values)
    result["sql_display"] = _inline(sql, final_values)
    t = _table_context(name)
    if not result["error"]:
        flash(f"Inserted 1 row into {t['label']}.", "ok")
    return render_template("table.html", t=t, result=result, form=request.form)


@app.route("/tables/<name>/delete", methods=["POST"])
def table_delete(name):
    t = _table_context(name)
    if not t["pk"]:
        abort(400)
    where = " AND ".join(f"`{c}` = %s" for c in t["pk"])
    vals = [request.form.get(f"pk_{c}") for c in t["pk"]]
    sql = f"DELETE FROM `{t['name']}` WHERE {where}"
    result = db.run(sql, vals)
    result["sql_display"] = _inline(sql, vals)
    t = _table_context(name)
    if not result["error"]:
        flash(f"Deleted {result['rowcount']} row(s) from {t['label']}.", "ok")
    return render_template("table.html", t=t, result=result, form={})


def _inline(sql, params):
    """Show a parameterized statement with its values, for display only."""
    out = sql
    for p in params:
        rep = "NULL" if p is None else "'" + str(p).replace("'", "''") + "'"
        out = out.replace("%s", rep, 1)
    return out


# ------------------------------------------------------------------ Part 6
@app.route("/queries")
def queries():
    items = []
    conn = db.connect()
    try:
        for q in sqlfiles.queries():
            items.append({**q, "result": db.run(q["statement"], conn=conn)})
    finally:
        conn.close()
    coverage = _coverage(items)
    return render_template("queries.html", items=items, coverage=coverage)


def _coverage(items):
    checks = [
        ("Joins (need 3)", r"\bJOIN\b", 3),
        ("Aggregate functions (need 2)", r"\b(COUNT|SUM|AVG|MIN|MAX)\s*\(", 2),
        ("GROUP BY (need 1)", r"\bGROUP\s+BY\b", 1),
        ("Subquery (need 1)", r"\(\s*SELECT\b", 1),
    ]
    out = []
    for label, pattern, need in checks:
        nums = [q["num"] for q in items if re.search(pattern, q["statement"], re.I)]
        out.append({"label": label, "nums": nums, "ok": len(nums) >= need})
    out.insert(0, {"label": "Meaningful queries (need 8)", "nums": [q["num"] for q in items], "ok": len(items) >= 8})
    return out


@app.route("/queries/<int:num>.csv")
def query_csv(num):
    q = sqlfiles.query(num) or abort(404)
    return _csv_response(db.run(q["statement"]), f"query_{num}.csv")


# -------------------------------------------------------------- Parts 7–8
BOOKING_CHECK_SQL = (
    "SELECT BookingID, StartTime, EndTime FROM BOOKING "
    "WHERE RoomID = 3 AND StartTime < '2026-11-30 12:00:00' AND EndTime > '2026-11-30 10:00:00'"
)


def _explain_targets():
    targets = [{"key": str(q["num"]), "label": f"Query {q['num']}: {strip_draft(q['question'])}", "sql": q["statement"]}
               for q in sqlfiles.queries()]
    targets.append({"key": "booking", "label": "Booking conflict check (Transactions page)", "sql": BOOKING_CHECK_SQL})
    return targets


def _index_exists(name, table, conn=None):
    return any(i["name"].lower() == name.lower() for i in db.indexes(table, conn))


@app.route("/performance")
def performance():
    conn = db.connect()
    try:
        all_idx = db.indexes(conn=conn)
        fk_names = {f["name"] for f in db.foreign_keys(conn)}
        demo = sqlfiles.demo_indexes()
        for d in demo:
            d["exists"] = _index_exists(d["name"], db.resolve_table(d["table"], conn) or d["table"], conn)
            m = re.search(r"Query (\d+)", d["purpose"])
            d["default_target"] = m.group(1) if m else "booking"
    finally:
        conn.close()
    demo_names = {d["name"].lower() for d in demo}
    for i in all_idx:
        if i["name"] == "PRIMARY":
            i["origin"] = "Primary key (automatic)"
        elif i["name"].lower() in demo_names:
            i["origin"] = "Workload index (03_indexes.sql)"
        elif i["name"] in fk_names:
            i["origin"] = "Foreign key (automatic)"
        elif i["unique"]:
            i["origin"] = "UNIQUE constraint (automatic)"
        else:
            i["origin"] = "Other"
        i["table"] = i["table"].upper()
    return render_template("performance.html", indexes=all_idx, demo=demo, targets=_explain_targets(),
                           compare=None)


@app.route("/performance/index", methods=["POST"])
def performance_index():
    name, action = request.form["name"], request.form["action"]
    d = next((x for x in sqlfiles.demo_indexes() if x["name"] == name), None) or abort(404)
    table = db.resolve_table(d["table"]) or d["table"]
    sql = d["sql"].rstrip(";") if action == "create" else f"DROP INDEX `{d['name']}` ON `{table}`"
    r = db.run(sql)
    if r["error"]:
        flash(f"MySQL error {r['error']['code']}: {r['error']['message']}", "error")
    else:
        flash(f"{'Created' if action == 'create' else 'Dropped'} index {name}.", "ok")
    return redirect(url_for("performance"))


@app.route("/performance/compare")
def performance_compare():
    name = request.args.get("index")
    key = request.args.get("target")
    d = next((x for x in sqlfiles.demo_indexes() if x["name"] == name), None) or abort(404)
    target = next((t for t in _explain_targets() if t["key"] == key), None) or abort(404)
    conn = db.connect()
    try:
        table = db.resolve_table(d["table"], conn) or d["table"]
        existed = _index_exists(d["name"], table, conn)
        db.run(f"ANALYZE TABLE `{table}`", conn=conn)
        if existed:
            db.run(f"DROP INDEX `{d['name']}` ON `{table}`", conn=conn)
        before = _explain(target["sql"], conn)
        db.run(d["sql"].rstrip(";"), conn=conn)
        db.run(f"ANALYZE TABLE `{table}`", conn=conn)
        after = _explain(target["sql"], conn)
        if not existed:  # leave the index the way it was
            db.run(f"DROP INDEX `{d['name']}` ON `{table}`", conn=conn)
    finally:
        conn.close()
    compare = {"index": d, "target": target, "before": before, "after": after, "restored_without": not existed}
    return render_template("performance.html", indexes=None, demo=None, targets=_explain_targets(), compare=compare)


KEY_EXPLAIN_COLS = ["table", "type", "possible_keys", "key", "rows", "Extra"]


def _explain(sql, conn):
    full = db.run("EXPLAIN " + sql, conn=conn)
    slim = dict(full)
    if full["columns"]:
        idx = [full["columns"].index(c) for c in KEY_EXPLAIN_COLS if c in full["columns"]]
        slim["columns"] = [full["columns"][i] for i in idx]
        slim["rows"] = [[r[i] for i in idx] for r in full["rows"]]
    return {"table": full, "slim": slim, "tree": db.run("EXPLAIN FORMAT=TREE " + sql, conn=conn)}


@app.route("/performance/explain")
def performance_explain():
    key = request.args.get("target")
    target = next((t for t in _explain_targets() if t["key"] == key), None) or abort(404)
    conn = db.connect()
    try:
        ex = _explain(target["sql"], conn)
        analyze = db.run("EXPLAIN ANALYZE " + target["sql"], conn=conn)
    finally:
        conn.close()
    return render_template("explain.html", target=target, ex=ex, analyze=analyze)


# ------------------------------------------------------------------ Part 9
def _options():
    conn = db.connect()
    try:
        return {
            "shots": db.run("SELECT s.ShotID, s.ShotName, s.DueDate, s.StartDate, p.ProjectTitle FROM SHOT s "
                            "JOIN PROJECT p ON p.ProjectID = s.ProjectID ORDER BY s.ShotID", conn=conn)["rows"],
            "staff": db.run("SELECT StaffID, StaffName, JobTitle FROM STAFF ORDER BY StaffID", conn=conn)["rows"],
            "projects": db.run("SELECT ProjectID, ProjectTitle FROM PROJECT ORDER BY ProjectID", conn=conn)["rows"],
            "rooms": db.run("SELECT RoomID, RoomName, RoomType FROM ROOM ORDER BY RoomID", conn=conn)["rows"],
            "assignments": db.run("SELECT ProjectID, StaffID FROM PROJECT_ASSIGNMENT", conn=conn)["rows"],
        }
    finally:
        conn.close()


@app.route("/transactions")
def transactions():
    return render_template("transactions.html", o=_options(), log=None, kind=None, form={},
                           tx_sql=sqlfiles.file_text("07_transaction.sql"))


class TxLog:
    """Records each step of a transaction for display."""

    def __init__(self, conn):
        self.conn = conn
        self.steps = []
        self.outcome = None

    def step(self, label, sql, params=(), fetch=True):
        started = datetime.now()
        t0 = time.perf_counter()
        entry = {"label": label, "sql": _inline(sql, params) if params else sql,
                 "at": started.strftime("%H:%M:%S.%f")[:-3], "rows": None, "columns": None,
                 "error": None, "affected": None}
        try:
            with self.conn.cursor() as cur:
                cur.execute(sql, params or None)
                if cur.description and fetch:
                    entry["columns"] = [d[0] for d in cur.description]
                    entry["rows"] = [[db.fmt(v) for v in r] for r in cur.fetchall()]
                else:
                    entry["affected"] = cur.rowcount
        except pymysql.MySQLError as e:
            entry["error"] = db.error_info(e)
        entry["ms"] = round((time.perf_counter() - t0) * 1000, 1)
        self.steps.append(entry)
        return entry

    def note(self, label, text):
        self.steps.append({"label": label, "note": text, "at": datetime.now().strftime("%H:%M:%S.%f")[:-3]})


@app.route("/transactions/deadline", methods=["POST"])
def tx_deadline():
    f = request.form
    shot_id, new_due = f.get("shot_id"), f.get("new_due")
    changed_by, reason, outcome = f.get("changed_by"), f.get("reason") or None, f.get("outcome", "commit")
    errors = []
    if not (shot_id or "").isdigit():
        errors.append("Choose a shot.")
    if not (changed_by or "").isdigit():
        errors.append("Choose who is making the change.")
    try:
        datetime.strptime(new_due or "", "%Y-%m-%d")
    except ValueError:
        errors.append("Enter the new due date as YYYY-MM-DD.")
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("transactions") + "#deadline")

    before = _shot_state(shot_id)
    conn = db.connect(autocommit=False)
    log = TxLog(conn)
    try:
        log.note("Begin", "START TRANSACTION")
        conn.begin()
        s = log.step("1. Lock the shot's row and read its current due date",
                     "SELECT ShotID, ShotName, DueDate FROM SHOT WHERE ShotID = %s FOR UPDATE", (shot_id,))
        if s["error"] or not s["rows"]:
            raise RuntimeError("Shot not found.")
        old_due = s["rows"][0][2]
        s = log.step("2. Record the change in SHOT_DUE_DATE_HISTORY",
                     "INSERT INTO SHOT_DUE_DATE_HISTORY (ShotID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason) "
                     "VALUES (%s, %s, %s, CURDATE(), %s, %s)", (shot_id, old_due, new_due, changed_by, reason))
        if s["error"]:
            raise RuntimeError("Step 2 failed.")
        update_value = None if outcome == "fail" else new_due
        s = log.step("3. Update the shot's due date" + (" (simulated bug: sends NULL)" if outcome == "fail" else ""),
                     "UPDATE SHOT SET DueDate = %s WHERE ShotID = %s", (update_value, shot_id))
        if s["error"]:
            raise RuntimeError("Step 3 failed.")
        if outcome == "rollback":
            conn.rollback()
            log.note("End", "ROLLBACK — cancelled on purpose, so both changes are undone.")
            log.outcome = "rolled_back"
        else:
            conn.commit()
            log.note("End", "COMMIT — both changes are saved together.")
            log.outcome = "committed"
    except RuntimeError as e:
        conn.rollback()
        log.note("End", f"ROLLBACK — {e} Neither change is saved, including step 2.")
        log.outcome = "failed"
    finally:
        conn.close()
    after = _shot_state(shot_id)
    return render_template("transactions.html", o=_options(), log=log, kind="deadline", form=f,
                           before=before, after=after, tx_sql=sqlfiles.file_text("07_transaction.sql"))


def _shot_state(shot_id):
    conn = db.connect()
    try:
        return {
            "shot": db.run("SELECT ShotID, ShotName, StartDate, DueDate FROM SHOT WHERE ShotID = %s", (shot_id,), conn),
            "history": db.run("SELECT ShotHistoryID, OldDueDate, NewDueDate, ChangedDate, ChangedBy, Reason "
                              "FROM SHOT_DUE_DATE_HISTORY WHERE ShotID = %s ORDER BY ShotHistoryID", (shot_id,), conn),
        }
    finally:
        conn.close()


OVERLAP_SQL = (
    "SELECT a.BookingID AS BookingA, b.BookingID AS BookingB, r.RoomName, "
    "a.StartTime AS StartA, a.EndTime AS EndA, b.StartTime AS StartB, b.EndTime AS EndB "
    "FROM BOOKING a JOIN BOOKING b ON a.RoomID = b.RoomID AND a.BookingID < b.BookingID "
    "AND a.StartTime < b.EndTime AND b.StartTime < a.EndTime "
    "JOIN ROOM r ON r.RoomID = a.RoomID"
)


@app.route("/transactions/booking", methods=["POST"])
def tx_booking():
    f = request.form
    project, staff, room = f.get("project_id"), f.get("staff_id"), f.get("room_id")
    start, end = (f.get("start") or "").replace("T", " "), (f.get("end") or "").replace("T", " ")
    safe = f.get("mode", "safe") == "safe"
    try:
        hold = max(0, min(20, int(f.get("hold") or 0)))
    except ValueError:
        hold = 0
    errors = []
    for label, v in (("project", project), ("staff member", staff), ("room", room)):
        if not (v or "").isdigit():
            errors.append(f"Choose a {label}.")
    try:
        s_dt = datetime.strptime(start[:16], "%Y-%m-%d %H:%M")
        e_dt = datetime.strptime(end[:16], "%Y-%m-%d %H:%M")
        if e_dt <= s_dt:
            errors.append("The end time must be after the start time.")
    except ValueError:
        errors.append("Enter a start and end date and time.")
    if errors:
        for e in errors:
            flash(e, "error")
        return redirect(url_for("transactions") + "#booking")

    conn = db.connect(autocommit=False)
    log = TxLog(conn)
    lock = " FOR UPDATE" if safe else ""
    try:
        log.note("Begin", "START TRANSACTION" + ("" if safe else "  (unsafe mode: no locks)"))
        conn.begin()
        if safe:
            s = log.step("1. Lock the room so only one booking for it is processed at a time",
                         "SELECT RoomID, RoomName FROM ROOM WHERE RoomID = %s FOR UPDATE", (room,))
            if s["error"] or not s["rows"]:
                raise RuntimeError("Room not found.")
        else:
            log.note("1. Lock the room", "Skipped in unsafe mode.")
        s = log.step("2. Check that the staff member is assigned to the project",
                     "SELECT ProjectID, StaffID, JobTitle FROM PROJECT_ASSIGNMENT WHERE ProjectID = %s AND StaffID = %s",
                     (project, staff))
        if s["error"] or not s["rows"]:
            raise RuntimeError("That staff member is not assigned to this project.")
        s = log.step("3. Check for an overlapping booking in this room",
                     "SELECT BookingID, StartTime, EndTime FROM BOOKING "
                     "WHERE RoomID = %s AND StartTime < %s AND EndTime > %s" + lock, (room, end, start))
        if s["error"] or s["rows"]:
            raise RuntimeError("The room is already booked for part of that time.")
        s = log.step("4. Check that the staff member is not booked elsewhere at that time",
                     "SELECT BookingID, RoomID, StartTime, EndTime FROM BOOKING "
                     "WHERE StaffID = %s AND StartTime < %s AND EndTime > %s" + lock, (staff, end, start))
        if s["error"] or s["rows"]:
            raise RuntimeError("The staff member already has a booking at that time.")
        if hold:
            log.note("Pause", f"Waiting {hold} s before saving (simulates a slow user or network). "
                              "Submit a second booking for the same room from another tab now.")
            time.sleep(hold)
        s = log.step("5. Save the booking",
                     "INSERT INTO BOOKING (ProjectID, StaffID, RoomID, StartTime, EndTime) VALUES (%s, %s, %s, %s, %s)",
                     (project, staff, room, start, end))
        if s["error"]:
            raise RuntimeError("The insert failed.")
        conn.commit()
        log.note("End", "COMMIT — booking saved.")
        log.outcome = "committed"
    except RuntimeError as e:
        conn.rollback()
        log.note("End", f"ROLLBACK — {e}")
        log.outcome = "failed"
    finally:
        conn.close()
    overlaps = db.run(OVERLAP_SQL)
    return render_template("transactions.html", o=_options(), log=log, kind="booking", form=f,
                           overlaps=overlaps, safe=safe, tx_sql=sqlfiles.file_text("07_transaction.sql"))


# ----------------------------------------------------------------- Part 10
@app.route("/feature")
def feature():
    views = []
    conn = db.connect()
    try:
        for stmt, name in zip(sqlfiles.view_definition(), sqlfiles.view_names()):
            real = db.resolve_table(name, conn) or name
            views.append({"name": name.upper(), "sql": stmt, "result": db.run(f"SELECT * FROM `{real}`", conn=conn)})
        checks = db.run(
            "SELECT tc.TABLE_NAME, cc.CONSTRAINT_NAME, cc.CHECK_CLAUSE "
            "FROM information_schema.CHECK_CONSTRAINTS cc "
            "JOIN information_schema.TABLE_CONSTRAINTS tc "
            "  ON tc.CONSTRAINT_SCHEMA = cc.CONSTRAINT_SCHEMA AND tc.CONSTRAINT_NAME = cc.CONSTRAINT_NAME "
            "WHERE cc.CONSTRAINT_SCHEMA = %s ORDER BY tc.TABLE_NAME", (db.database_name(),), conn)
    finally:
        conn.close()
    return render_template("feature.html", views=views, checks=checks,
                           constraints_sql=sqlfiles.file_text("02_constraints.sql"))


# ----------------------------------------------------------------- Part 11
def run_test(t):
    conn = db.connect(autocommit=False)
    outcome = {"error": None, "columns": [], "rows": [], "affected": None, "executed": []}
    try:
        conn.begin()
        with conn.cursor() as cur:
            for stmt in t["statements"]:
                outcome["executed"].append(stmt)
                cur.execute(stmt)
                if cur.description:
                    outcome["columns"] = [d[0] for d in cur.description]
                    outcome["rows"] = [[db.fmt(v) for v in r] for r in cur.fetchall()]
                else:
                    outcome["affected"] = cur.rowcount
    except pymysql.MySQLError as e:
        outcome["error"] = db.error_info(e)
    finally:
        conn.rollback()  # tests never change the data
        conn.close()

    exp = t["expect"]
    if exp.startswith("error"):
        codes = [int(x) for x in re.findall(r"\d+", exp)]
        passed = outcome["error"] is not None and (not codes or outcome["error"]["code"] in codes)
        actual = (f"Rejected — error {outcome['error']['code']}" if outcome["error"] else "Accepted (no error)")
    elif exp.startswith("rows"):
        want = int(re.findall(r"\d+", exp)[0])
        passed = outcome["error"] is None and len(outcome["rows"]) == want
        actual = f"error {outcome['error']['code']}" if outcome["error"] else f"{len(outcome['rows'])} row(s)"
    else:
        passed = outcome["error"] is None
        actual = f"Rejected — error {outcome['error']['code']}" if outcome["error"] else "Accepted"
    return {**t, "outcome": outcome, "passed": passed, "actual": actual}


@app.route("/validation")
def validation():
    results = [run_test(t) for t in sqlfiles.tests()]
    return render_template("validation.html", results=results,
                           passed=sum(r["passed"] for r in results), ran_at=datetime.now().strftime("%H:%M:%S"))


# ----------------------------------------------------------------- Part 13
ASSET_FIELDS = ["ProjectID", "FileName", "AssetType", "StorageLocation", "Checksum",
                "IngestDate", "IngestedBy", "RetentionStatus"]


@app.route("/integration")
def integration():
    tables_ = [t for t in db.table_list()]
    code = _code_sample()
    return render_template("integration.html", tables=tables_, report=None, code=code)


def _code_sample():
    src = (db.ROOT / "app" / "main.py").read_text(encoding="utf-8")
    m = re.search(r"(        s = log\.step\(\"5\. Save the booking\",[\s\S]*?\(project, staff, room, start, end\)\))", src)
    return m.group(1) if m else ""


def _validate_asset_row(i, row):
    errs = []
    for f in ("ProjectID", "FileName", "AssetType", "StorageLocation", "Checksum", "IngestDate", "IngestedBy"):
        if not (row.get(f) or "").strip():
            errs.append(f"{f} is required")
    for f in ("ProjectID", "IngestedBy"):
        v = (row.get(f) or "").strip()
        if v and not v.isdigit():
            errs.append(f"{f} must be a whole number")
    cs = (row.get("Checksum") or "").strip().lower()
    if cs and not re.fullmatch(r"[0-9a-f]{64}", cs):
        errs.append("Checksum must be 64 hexadecimal characters (SHA-256)")
    d = (row.get("IngestDate") or "").strip()
    if d:
        try:
            datetime.strptime(d, "%Y-%m-%d")
        except ValueError:
            errs.append("IngestDate must be YYYY-MM-DD")
    if len((row.get("FileName") or "")) > 200:
        errs.append("FileName is longer than 200 characters")
    return [f"Row {i}: {e}" for e in errs]


def import_assets(rows, dry_run=False, filename=""):
    """Validate every row, then insert them all in ONE transaction (all or nothing)."""
    report = {"file": filename, "errors": [], "steps": [], "outcome": None, "rows": len(rows)}
    for i, row in enumerate(rows, start=2):  # row 1 is the header
        report["errors"].extend(_validate_asset_row(i, row))
    if report["errors"]:
        report["outcome"] = "rejected_validation"
        return report
    conn = db.connect(autocommit=False)
    try:
        conn.begin()
        with conn.cursor() as cur:
            for i, row in enumerate(rows, start=2):
                vals = [(row.get(f) or "").strip() or None for f in ASSET_FIELDS]
                if vals[-1] is None:
                    vals[-1] = "Active"
                vals[4] = vals[4].lower()
                try:
                    cur.execute(
                        "INSERT INTO ASSET (ProjectID, FileName, AssetType, StorageLocation, Checksum, "
                        "IngestDate, IngestedBy, RetentionStatus) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", vals)
                    report["steps"].append(f"Row {i}: inserted {vals[1]} (AssetID {cur.lastrowid})")
                except pymysql.MySQLError as e:
                    info = db.error_info(e)
                    report["errors"].append(f"Row {i}: MySQL error {info['code']} — {info['message']} {info['meaning']}")
                    raise
        if dry_run:
            conn.rollback()
            report["outcome"] = "dry_run"
        else:
            conn.commit()
            report["outcome"] = "committed"
    except pymysql.MySQLError:
        conn.rollback()
        report["outcome"] = "rejected_database"
    finally:
        conn.close()
    return report


@app.route("/integration/import", methods=["POST"])
def integration_import():
    upload = request.files.get("file")
    dry_run = request.form.get("dry_run") == "on"
    if not upload or not upload.filename:
        report = {"file": "", "errors": ["Choose a CSV file."], "steps": [], "outcome": None, "rows": 0}
        return render_template("integration.html", tables=db.table_list(), report=report, code=_code_sample())
    text = upload.read().decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    missing = [f for f in ASSET_FIELDS[:-1] if f not in (reader.fieldnames or [])]
    if missing:
        report = {"file": upload.filename, "errors": ["Missing columns in the header: " + ", ".join(missing)],
                  "steps": [], "outcome": None, "rows": 0}
        return render_template("integration.html", tables=db.table_list(), report=report, code=_code_sample())
    report = import_assets(list(reader), dry_run, upload.filename)
    return render_template("integration.html", tables=db.table_list(), report=report, code=_code_sample())


def sample_rows(kind):
    """The sample ingest manifests, as rows of {column: value}."""
    import hashlib
    good = [
        ("1", "A003_C001_1203.mov", "Camera Original", "/vault01/midnight_crossing/camera/", "2026-12-03", "10", "Active"),
        ("1", "MC_020_0050_v001.exr", "Render", "/vault01/midnight_crossing/vfx/", "2026-12-04", "10", "Active"),
        ("2", "QH_102_cameraB_day4.mxf", "Camera Original", "/vault02/quiet_harbor/camera/", "2026-12-04", "10", "Active"),
    ]
    rows = [[p, fn, t, loc, hashlib.sha256(fn.encode()).hexdigest(), d, by, ret] for p, fn, t, loc, d, by, ret in good]
    if kind == "bad":
        rows[1][4] = "not-a-real-checksum"          # fails input validation
        rows[2][5] = "12/04/2026"                     # wrong date format
    elif kind == "bad_fk":
        rows[2][0] = "99"                             # project 99 does not exist -> FK error 1452
    elif kind != "good":
        return None
    return [dict(zip(ASSET_FIELDS, r)) for r in rows]


@app.route("/integration/sample/<kind>.csv")
def sample_csv(kind):
    rows = sample_rows(kind)
    if rows is None:
        abort(404)
    out = io.StringIO()
    w = csv.DictWriter(out, fieldnames=ASSET_FIELDS)
    w.writeheader()
    w.writerows(rows)
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=asset_ingest_{kind}.csv"})


@app.route("/export/<name>.csv")
def export_table(name):
    real = db.resolve_table(name) or abort(404)
    return _csv_response(db.run(f"SELECT * FROM `{real}`"), f"{real.upper()}.csv")


def _csv_response(result, filename):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(result["columns"])
    for r in result["rows"]:
        w.writerow(["" if v is None else v for v in r])
    return Response(out.getvalue(), mimetype="text/csv",
                    headers={"Content-Disposition": f"attachment; filename={filename}"})


@app.route("/api/shot-progress")
def api_shot_progress():
    r = db.run("SELECT * FROM SHOT_PROGRESS ORDER BY ProjectTitle, ShotName")
    data = [dict(zip(r["columns"], row)) for row in r["rows"]]
    return Response(json.dumps(data, indent=2, default=str), mimetype="application/json")


@app.route("/api/projects/<int:project_id>")
def api_project(project_id):
    conn = db.connect()
    try:
        p = db.run("SELECT * FROM PROJECT WHERE ProjectID = %s", (project_id,), conn)
        if not p["rows"]:
            return Response(json.dumps({"error": "Project not found"}), status=404, mimetype="application/json")
        shots = db.run("SELECT ShotID, ShotName, ShotStatus, DueDate FROM SHOT WHERE ProjectID = %s", (project_id,), conn)
        clients = db.run("SELECT c.ClientName FROM CLIENT c JOIN PROJECT_CLIENT pc ON pc.ClientID = c.ClientID "
                         "WHERE pc.ProjectID = %s", (project_id,), conn)
    finally:
        conn.close()
    body = dict(zip(p["columns"], p["rows"][0]))
    body["clients"] = [r[0] for r in clients["rows"]]
    body["shots"] = [dict(zip(shots["columns"], r)) for r in shots["rows"]]
    return Response(json.dumps(body, indent=2, default=str), mimetype="application/json")


# ------------------------------------------------------------- SQL console
@app.route("/console", methods=["GET", "POST"])
def console():
    sql = request.form.get("sql", "") if request.method == "POST" else request.args.get("sql", "")
    results = []
    if request.method == "POST" and sql.strip():
        conn = db.connect()
        try:
            for stmt in db.split_statements(sql):
                results.append(db.run(stmt, conn=conn))
                if results[-1]["error"]:
                    break
        finally:
            conn.close()
    return render_template("console.html", sql=sql, results=results, tables=db.table_list())


# Presentation mode registers its routes on the same app.
from . import present  # noqa: E402,F401
