"""Database helpers: settings, connections, running SQL and explaining errors.

Every query that includes user input uses PyMySQL parameters (%s), so
values are never pasted into SQL text. Table and column names cannot be
parameters, so those are checked against information_schema first.
"""
import configparser
import time
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pymysql

ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = ROOT / "sql"
CONFIG_PATH = ROOT / "config.ini"

# Files that rebuild the database, in order (used by "Reset database").
BUILD_FILES = [
    "01_schema.sql",
    "02_constraints.sql",
    "03_indexes.sql",
    "04_features.sql",
    "05_sample_data.sql",
]


# ----------------------------------------------------------------- settings
def load_config():
    cfg = configparser.ConfigParser()
    if not CONFIG_PATH.exists():
        raise FileNotFoundError(
            "config.ini was not found. Copy config.example.ini to config.ini "
            "and enter your MySQL username and password."
        )
    cfg.read(CONFIG_PATH, encoding="utf-8")
    m = cfg["mysql"]
    return {
        "host": m.get("host", "127.0.0.1"),
        "port": m.getint("port", 3306),
        "user": m.get("user", "root"),
        "password": m.get("password", ""),
        "database": m.get("database", "post_production_db"),
        "app_port": cfg.getint("app", "port", fallback=8440),
    }


def connect(use_database=True, autocommit=True):
    c = load_config()
    return pymysql.connect(
        host=c["host"],
        port=c["port"],
        user=c["user"],
        password=c["password"],
        database=c["database"] if use_database else None,
        charset="utf8mb4",
        autocommit=autocommit,
        connect_timeout=5,
    )


def database_name():
    return load_config()["database"]


# ------------------------------------------------------------ status check
def status():
    """Return (ok, message, details) describing whether the site can run."""
    try:
        conn = connect(use_database=False)
    except FileNotFoundError as e:
        return False, "missing_config", str(e)
    except pymysql.MySQLError as e:
        return False, "no_connection", f"{e.args[0]}: {e.args[1] if len(e.args) > 1 else ''}"
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT VERSION()")
            version = cur.fetchone()[0]
            cur.execute(
                "SELECT COUNT(*) FROM information_schema.SCHEMATA WHERE SCHEMA_NAME = %s",
                (database_name(),),
            )
            exists = cur.fetchone()[0] > 0
    finally:
        conn.close()
    if not exists:
        return False, "no_database", version
    return True, "ok", version


# --------------------------------------------------------- formatting values
def fmt(value):
    """Turn a MySQL value into display text (None stays None)."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, timedelta):
        return str(value)
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (bytes, bytearray)):
        return value.decode("utf-8", "replace")
    return value


# ------------------------------------------------------------- running SQL
def run(sql, params=None, conn=None):
    """Run one statement and return a result dict for the templates."""
    own = conn is None
    if own:
        conn = connect()
    result = {"sql": sql, "columns": [], "rows": [], "rowcount": 0, "error": None, "ms": 0}
    start = time.perf_counter()
    try:
        with conn.cursor() as cur:
            cur.execute(sql, params)
            if cur.description:
                result["columns"] = [d[0] for d in cur.description]
                result["rows"] = [[fmt(v) for v in row] for row in cur.fetchall()]
                result["rowcount"] = len(result["rows"])
            else:
                result["rowcount"] = cur.rowcount
    except pymysql.MySQLError as e:
        result["error"] = error_info(e)
    finally:
        result["ms"] = round((time.perf_counter() - start) * 1000, 2)
        if own:
            conn.close()
    return result


def error_info(exc):
    code = exc.args[0] if exc.args else None
    message = exc.args[1] if len(exc.args) > 1 else str(exc)
    return {"code": code, "message": message, "meaning": ERROR_MEANINGS.get(code, "")}


ERROR_MEANINGS = {
    1048: "NOT NULL: a required column was left empty.",
    1062: "UNIQUE / PRIMARY KEY: this value (or combination of values) already exists.",
    1146: "The table does not exist.",
    1264: "The number is out of range for the column's data type.",
    1292: "The value is not a valid date or time for this column.",
    1364: "NOT NULL: a required column has no value and no default.",
    1366: "The value has the wrong type for this column (for example, text in a number column).",
    1406: "The text is longer than the column allows.",
    1451: "FOREIGN KEY: other rows still refer to this row, so it cannot be deleted or changed.",
    1452: "FOREIGN KEY: the referenced row does not exist (no matching parent row).",
    1205: "Lock wait timeout: another transaction held the lock for too long.",
    1213: "Deadlock: two transactions were waiting on each other; one was rolled back.",
    3819: "CHECK constraint: the row breaks a rule defined with CHECK.",
}


def split_statements(text):
    """Split a .sql script into statements.

    Handles quoted strings, -- and # comments, /* */ comments, and the
    DELIMITER command used for triggers and procedures.
    """
    statements, buf = [], []
    delimiter = ";"
    i, n = 0, len(text)
    quote = None
    at_line_start = True
    while i < n:
        ch = text[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                buf.append(text[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
            i += 1
            continue
        if at_line_start:
            line_end = text.find("\n", i)
            line_end = n if line_end == -1 else line_end
            line = text[i:line_end].strip()
            if line.upper().startswith("DELIMITER "):
                delimiter = line.split(None, 1)[1].strip()
                i = line_end + 1
                continue
        if ch in ("'", '"', "`"):
            quote = ch
            buf.append(ch)
        elif text.startswith("--", i) and (i + 2 >= n or text[i + 2] in " \t\r\n"):
            j = text.find("\n", i)
            i = n if j == -1 else j
            continue
        elif ch == "#":
            j = text.find("\n", i)
            i = n if j == -1 else j
            continue
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            i = n if j == -1 else j + 2
            continue
        elif text.startswith(delimiter, i):
            stmt = "".join(buf).strip()
            if stmt:
                statements.append(stmt)
            buf = []
            i += len(delimiter)
            at_line_start = False
            continue
        else:
            buf.append(ch)
        at_line_start = ch == "\n"
        i += 1
    tail = "".join(buf).strip()
    if tail:
        statements.append(tail)
    return statements


def rebuild_database():
    """Drop and recreate the database from the numbered SQL files."""
    conn = connect(use_database=False)
    count = 0
    try:
        with conn.cursor() as cur:
            for name in BUILD_FILES:
                text = (SQL_DIR / name).read_text(encoding="utf-8")
                # The scripts use the name post_production_db; follow config.ini instead.
                text = text.replace("post_production_db", database_name())
                for stmt in split_statements(text):
                    try:
                        cur.execute(stmt)
                    except pymysql.MySQLError as e:
                        raise RuntimeError(
                            f"{name} failed on statement:\n{stmt[:300]}\n\n"
                            f"MySQL error {e.args[0]}: {e.args[1]}"
                        ) from e
                    count += 1
    finally:
        conn.close()
    return count


# --------------------------------------------------------- schema metadata
def table_list(conn=None):
    """Base tables and views in the project database, upper-cased for display."""
    r = run(
        "SELECT TABLE_NAME, TABLE_TYPE, TABLE_ROWS FROM information_schema.TABLES "
        "WHERE TABLE_SCHEMA = %s ORDER BY TABLE_NAME",
        (database_name(),),
        conn,
    )
    return [{"name": row[0], "label": row[0].upper(), "type": row[1]} for row in r["rows"]]


def resolve_table(name, conn=None):
    """Return the real table name if it exists (case-insensitive), else None.

    On Windows MySQL stores table names in lowercase by default, so the
    site never assumes the exact case.
    """
    for t in table_list(conn):
        if t["name"].lower() == name.lower():
            return t["name"]
    return None


def columns(table, conn=None):
    r = run(
        "SELECT COLUMN_NAME, COLUMN_TYPE, IS_NULLABLE, COLUMN_KEY, COLUMN_DEFAULT, EXTRA, DATA_TYPE "
        "FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s "
        "ORDER BY ORDINAL_POSITION",
        (database_name(), table),
        conn,
    )
    return [
        {
            "name": row[0],
            "type": row[1],
            "nullable": row[2] == "YES",
            "key": row[3],
            "default": row[4],
            "auto": "auto_increment" in (row[5] or ""),
            "data_type": row[6],
        }
        for row in r["rows"]
    ]


def primary_key(table, conn=None):
    r = run(
        "SELECT COLUMN_NAME FROM information_schema.KEY_COLUMN_USAGE "
        "WHERE TABLE_SCHEMA = %s AND TABLE_NAME = %s AND CONSTRAINT_NAME = 'PRIMARY' "
        "ORDER BY ORDINAL_POSITION",
        (database_name(), table),
        conn,
    )
    return [row[0] for row in r["rows"]]


def foreign_keys(conn=None):
    r = run(
        "SELECT k.TABLE_NAME, k.COLUMN_NAME, k.REFERENCED_TABLE_NAME, k.REFERENCED_COLUMN_NAME, k.CONSTRAINT_NAME "
        "FROM information_schema.KEY_COLUMN_USAGE k "
        "WHERE k.TABLE_SCHEMA = %s AND k.REFERENCED_TABLE_NAME IS NOT NULL "
        "ORDER BY k.TABLE_NAME, k.CONSTRAINT_NAME",
        (database_name(),),
        conn,
    )
    return [
        {"table": a, "column": b, "ref_table": c, "ref_column": d, "name": e}
        for a, b, c, d, e in r["rows"]
    ]


def constraints(table, conn=None):
    """All named constraints on a table: PRIMARY KEY, UNIQUE, FOREIGN KEY, CHECK."""
    db = database_name()
    r = run(
        "SELECT tc.CONSTRAINT_NAME, tc.CONSTRAINT_TYPE, "
        "       GROUP_CONCAT(k.COLUMN_NAME ORDER BY k.ORDINAL_POSITION SEPARATOR ', '), "
        "       MAX(k.REFERENCED_TABLE_NAME), "
        "       GROUP_CONCAT(k.REFERENCED_COLUMN_NAME ORDER BY k.ORDINAL_POSITION SEPARATOR ', ') "
        "FROM information_schema.TABLE_CONSTRAINTS tc "
        "LEFT JOIN information_schema.KEY_COLUMN_USAGE k "
        "  ON k.CONSTRAINT_SCHEMA = tc.CONSTRAINT_SCHEMA AND k.TABLE_NAME = tc.TABLE_NAME "
        " AND k.CONSTRAINT_NAME = tc.CONSTRAINT_NAME "
        "WHERE tc.TABLE_SCHEMA = %s AND tc.TABLE_NAME = %s "
        "GROUP BY tc.CONSTRAINT_NAME, tc.CONSTRAINT_TYPE "
        "ORDER BY FIELD(tc.CONSTRAINT_TYPE, 'PRIMARY KEY', 'UNIQUE', 'FOREIGN KEY', 'CHECK'), tc.CONSTRAINT_NAME",
        (db, table),
        conn,
    )
    checks = {}
    c = run(
        "SELECT CONSTRAINT_NAME, CHECK_CLAUSE FROM information_schema.CHECK_CONSTRAINTS "
        "WHERE CONSTRAINT_SCHEMA = %s",
        (db,),
        conn,
    )
    for name, clause in c["rows"]:
        checks[name] = clause
    out = []
    for name, ctype, cols, ref_table, ref_cols in r["rows"]:
        detail = cols or ""
        if ctype == "FOREIGN KEY":
            detail = f"{cols} → {ref_table.upper()}({ref_cols})"
        elif ctype == "CHECK":
            detail = checks.get(name, "")
        out.append({"name": name, "type": ctype, "detail": detail})
    return out


def indexes(table=None, conn=None):
    sql = (
        "SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE, "
        "       GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX SEPARATOR ', ') "
        "FROM information_schema.STATISTICS WHERE TABLE_SCHEMA = %s "
    )
    params = [database_name()]
    if table:
        sql += "AND TABLE_NAME = %s "
        params.append(table)
    sql += "GROUP BY TABLE_NAME, INDEX_NAME, NON_UNIQUE ORDER BY TABLE_NAME, INDEX_NAME"
    r = run(sql, params, conn)
    return [
        {"table": a, "name": b, "unique": c == 0, "columns": d}
        for a, b, c, d in r["rows"]
    ]
