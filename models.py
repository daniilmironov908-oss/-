import sqlite3
from contextlib import contextmanager

DB_PATH = "monitor.db"


@contextmanager
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with open("schema.sql", encoding="utf-8") as f:
        sql = f.read()
    with get_db() as db:
        db.executescript(sql)


def upsert_source(name, url):
    with get_db() as db:
        row = db.execute(
            "SELECT id FROM sources WHERE name=?", (name,)
        ).fetchone()
        if row:
            db.execute("UPDATE sources SET url=? WHERE id=?", (url, row["id"]))
            return row["id"]
        cur = db.execute(
            "INSERT INTO sources(name,url) VALUES(?,?)", (name, url)
        )
        return cur.lastrowid


def upsert_metric(source_id, name, unit=None):
    with get_db() as db:
        row = db.execute(
            "SELECT id FROM metrics WHERE source_id=? AND name=?",
            (source_id, name),
        ).fetchone()
        if row:
            db.execute("UPDATE metrics SET unit=? WHERE id=?", (unit, row["id"]))
            return row["id"]
        cur = db.execute(
            "INSERT INTO metrics(source_id,name,unit) VALUES(?,?,?)",
            (source_id, name, unit),
        )
        return cur.lastrowid


def add_measurement(metric_id, value, measured_at):
    with get_db() as db:
        db.execute(
            "INSERT INTO measurements(metric_id,value,measured_at) VALUES(?,?,?)",
            (metric_id, value, measured_at),
        )


def get_measurements(metric_id=None, source_id=None, date_from=None, date_to=None, limit=1000):
    q = """SELECT m.id, mt.name AS metric, s.name AS source, m.value,
                  m.measured_at, mt.unit
           FROM measurements m
           JOIN metrics mt ON mt.id = m.metric_id
           JOIN sources s  ON s.id  = mt.source_id
           WHERE 1=1"""
    params = []
    if metric_id:
        q += " AND m.metric_id=?"
        params.append(metric_id)
    if source_id:
        q += " AND mt.source_id=?"
        params.append(source_id)
    if date_from:
        q += " AND m.measured_at >= ?"
        params.append(date_from)
    if date_to:
        q += " AND m.measured_at <= ?"
        params.append(date_to)
    q += " ORDER BY m.measured_at DESC LIMIT ?"
    params.append(limit)
    with get_db() as db:
        return [dict(r) for r in db.execute(q, params).fetchall()]


def aggregates(metric_id, date_from, date_to):
    with get_db() as db:
        row = db.execute(
            """SELECT AVG(value) AS avg, MIN(value) AS min,
                      MAX(value) AS max, COUNT(*) AS cnt
               FROM measurements
               WHERE metric_id=? AND measured_at BETWEEN ? AND ?""",
            (metric_id, date_from, date_to),
        ).fetchone()
        return dict(row) if row else None


def get_thresholds():
    with get_db() as db:
        return [dict(r) for r in db.execute(
            """SELECT t.*, m.name AS metric
               FROM thresholds t
               JOIN metrics m ON m.id = t.metric_id
               WHERE t.enabled=1"""
        ).fetchall()]