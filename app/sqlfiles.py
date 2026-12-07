"""Read the demo SQL files so the site always shows what is in sql/.

Edit the .sql files and refresh the page; no Python changes needed.
"""
import re

from .db import SQL_DIR, split_statements


def _read(name):
    return (SQL_DIR / name).read_text(encoding="utf-8")


def _blocks(text, marker):
    """Split text into blocks that each start with a '-- <marker> N:' line."""
    pattern = re.compile(rf"^--\s*{marker}\s+(\d+)\s*:\s*(.*)$", re.M | re.I)
    matches = list(pattern.finditer(text))
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        yield int(m.group(1)), m.group(2).strip(), text[m.end():end]


def _field(body, name):
    m = re.search(rf"^--\s*{name}\s*:\s*(.*)$", body, re.M | re.I)
    return m.group(1).strip() if m else ""


def _sql_only(body):
    """Body text without its leading comment lines, trimmed."""
    lines = body.strip("\n").splitlines()
    while lines and (lines[0].strip().startswith("--") or not lines[0].strip()):
        lines.pop(0)
    sql = "\n".join(lines).strip()
    # Drop trailing section banners that belong to the next block.
    sql = re.sub(r"\n--\s*=+[\s\S]*$", "", sql).strip()
    return sql


def queries():
    """[{num, question, features, sql}] from 06_queries.sql."""
    out = []
    for num, question, body in _blocks(_read("06_queries.sql"), "Query"):
        sql = _sql_only(body)
        stmts = split_statements(sql)
        out.append(
            {
                "num": num,
                "question": question,
                "features": _field(body, "Features"),
                "sql": sql.rstrip(";").strip(),
                "statement": stmts[0] if stmts else "",
            }
        )
    return out


def query(num):
    for q in queries():
        if q["num"] == num:
            return q
    return None


def tests():
    """[{num, name, rule, structure, expect, statements, sql}] from 08_tests.sql."""
    out = []
    for num, name, body in _blocks(_read("08_tests.sql"), "Test"):
        sql = _sql_only(body)
        out.append(
            {
                "num": num,
                "name": name,
                "rule": _field(body, "Rule"),
                "structure": _field(body, "Structure"),
                "expect": _field(body, "Expect").lower(),
                "statements": split_statements(sql),
                "sql": sql,
            }
        )
    return out


INDEX_RE = re.compile(
    r"CREATE\s+(UNIQUE\s+)?INDEX\s+`?(\w+)`?\s+ON\s+`?(\w+)`?\s*\(([^)]*)\)", re.I
)


def demo_indexes():
    """[{name, table, columns, purpose, sql}] from 03_indexes.sql."""
    text = _read("03_indexes.sql")
    out = []
    for m in INDEX_RE.finditer(text):
        # The comment lines directly above the CREATE INDEX describe its purpose.
        before = text[: m.start()].rstrip("\n").splitlines()
        purpose = []
        while before and before[-1].strip().startswith("--") and not before[-1].strip().startswith("-- ="):
            purpose.insert(0, before.pop().strip()[2:].strip())
        out.append(
            {
                "name": m.group(2),
                "table": m.group(3),
                "columns": ", ".join(c.strip() for c in m.group(4).split(",")),
                "purpose": " ".join(purpose),
                "sql": m.group(0) + ";",
            }
        )
    return out


def file_text(name):
    return _read(name)


def view_definition():
    """The CREATE VIEW statement(s) from 04_features.sql."""
    return [s for s in split_statements(_read("04_features.sql")) if s.upper().startswith("CREATE VIEW")]


def view_names():
    names = []
    for s in view_definition():
        m = re.match(r"CREATE\s+VIEW\s+`?(\w+)`?", s, re.I)
        if m:
            names.append(m.group(1))
    return names
