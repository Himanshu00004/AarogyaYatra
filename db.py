"""Tiny database layer: SQLite by default, PostgreSQL/Supabase when DATABASE_URL is set."""
import os, re, sqlite3
from pathlib import Path
from flask import g, current_app

BASE = Path(__file__).parent


def _connect():
    url = current_app.config.get("DATABASE_URL")
    if url:
        import psycopg
        from psycopg.rows import dict_row
        # prepare_threshold=None keeps Supabase's transaction pooler happy
        return psycopg.connect(url, row_factory=dict_row, prepare_threshold=None), True
    con = sqlite3.connect(current_app.config["SQLITE_PATH"])
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con, False


def get_db():
    if "db" not in g:
        g.db, g.is_pg = _connect()
    return g.db


def _run(sql, params):
    con = get_db()
    return con.execute(sql.replace("?", "%s") if g.is_pg else sql, tuple(params))


def query(sql, params=()):
    return [dict(r) for r in _run(sql, params).fetchall()]


def one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql, params=()):
    _run(sql, params)
    get_db().commit()


def insert(table, data):
    cols = ", ".join(data)
    marks = ", ".join("?" * len(data))
    pk = "" if table == "page_views" else " RETURNING id"
    cur = _run(f"INSERT INTO {table} ({cols}) VALUES ({marks}){pk}", data.values())
    new_id = dict(cur.fetchone())["id"] if pk else None
    get_db().commit()
    return new_id


def update(table, row_id, data):
    sets = ", ".join(f"{c} = ?" for c in data)
    execute(f"UPDATE {table} SET {sets} WHERE id = ?", [*data.values(), row_id])


def init_db():
    schema = (BASE / "schema.sql").read_text()
    con = get_db()
    if not g.is_pg:
        con.executescript(schema.replace("SERIAL PRIMARY KEY", "INTEGER PRIMARY KEY AUTOINCREMENT"))
    else:
        for stmt in filter(str.strip, schema.split(";")):
            con.execute(stmt)
        # Supabase exposes the public schema over its REST API: lock every table.
        for table in re.findall(r"CREATE TABLE IF NOT EXISTS (\w+)", schema):
            con.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
    con.commit()


def close_db(_=None):
    con = g.pop("db", None)
    if con is not None:
        con.close()
