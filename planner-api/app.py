"""Daymark single-workspace API. Run 'python app.py init' before Gunicorn."""
import os
import sys
from datetime import date
from flask import Flask, request, abort, jsonify
import psycopg
from psycopg.rows import dict_row
from werkzeug.exceptions import HTTPException

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16384


def db():
    return psycopg.connect(connect_timeout=4, row_factory=dict_row)


def init():
    with db() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(140531)")
        conn.execute("""
            CREATE TABLE IF NOT EXISTS goals (
                id serial PRIMARY KEY, name varchar(100) NOT NULL,
                starts date NOT NULL, ends date NOT NULL,
                CHECK (ends - starts BETWEEN 0 AND 29)
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id serial PRIMARY KEY,
                goal_id int NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
                day date NOT NULL, title varchar(300) NOT NULL,
                done boolean NOT NULL DEFAULT false
            );
            CREATE INDEX IF NOT EXISTS tasks_by_goal ON tasks(goal_id, day);
        """)


@app.errorhandler(HTTPException)
def http_error(e):
    return jsonify(error=e.description), e.code


@app.errorhandler(psycopg.Error)
def db_error(e):
    app.logger.error("Database error %s", type(e).__name__)
    return jsonify(error="Database unavailable. Please retry."), 503


def data():
    value = request.get_json(silent=True)
    if not isinstance(value, dict):
        abort(400, "Expected a JSON object.")
    return value


def field(obj, key, limit):
    value = obj.get(key)
    if not isinstance(value, str) or not 0 < len(value.strip()) <= limit or '\x00' in value:
        abort(400, f"Enter a {key} of 1–{limit} characters.")
    return value.strip()


def parse_day(obj, key):
    try:
        value = date.fromisoformat(obj.get(key, ""))
        if value.isoformat() == obj[key]:
            return value
    except (TypeError, ValueError):
        pass
    abort(400, "Use YYYY-MM-DD dates.")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    with db() as conn:
        conn.execute("SELECT g.id, t.id FROM goals g JOIN tasks t ON t.goal_id=g.id LIMIT 0")
    return {"status": "ready"}


@app.get("/api/goals")
def goals():
    with db() as conn:
        rows = conn.execute("""
            SELECT g.id, g.name, g.starts::text, g.ends::text,
                COALESCE(json_agg(json_build_object('id',t.id,'day',t.day,
                    'title',t.title,'done',t.done) ORDER BY t.day,t.id)
                    FILTER (WHERE t.id IS NOT NULL), '[]') AS tasks
            FROM goals g LEFT JOIN tasks t ON g.id=t.goal_id
            GROUP BY g.id ORDER BY g.id DESC
        """).fetchall()
    return jsonify(rows)


@app.post("/api/goals")
def create_goal():
    obj = data()
    start, end = parse_day(obj, "starts"), parse_day(obj, "ends")
    if not 0 <= (end - start).days < 30:
        abort(400, "Choose between 1 and 30 days, including both dates.")
    with db() as conn:
        row = conn.execute("INSERT INTO goals(name,starts,ends) VALUES (%s,%s,%s) RETURNING id",
                           (field(obj, "name", 100), start, end)).fetchone()
    return row, 201


@app.post("/api/goals/<int:gid>/tasks")
def create_task(gid):
    obj = data()
    day = parse_day(obj, "day")
    with db() as conn:
        row = conn.execute("""
            INSERT INTO tasks(goal_id,day,title)
            SELECT id,%s,%s FROM goals WHERE id=%s AND %s BETWEEN starts AND ends RETURNING id
        """, (day, field(obj, "title", 300), gid, day)).fetchone()
        if not row:
            abort(400, "Select an existing goal and a day inside its range.")
    return row, 201


@app.patch("/api/tasks/<int:tid>")
def edit_task(tid):
    obj = data()
    if 'done' in obj and type(obj['done']) is not bool:
        abort(400, "done must be true or false.")
    if not {'title', 'done'}.intersection(obj):
        abort(400, "Provide a title or completion status.")
    title = field(obj, 'title', 300) if 'title' in obj else None
    with db() as conn:
        result = conn.execute("""
            UPDATE tasks SET title=COALESCE(%s,title), done=COALESCE(%s,done) WHERE id=%s
        """, (title, obj.get('done'), tid))
        if not result.rowcount:
            abort(404)
    return "", 204


@app.delete("/api/tasks/<int:tid>")
def delete_task(tid):
    with db() as conn:
        if not conn.execute("DELETE FROM tasks WHERE id=%s", (tid,)).rowcount:
            abort(404)
    return "", 204


@app.delete("/api/goals/<int:gid>")
def delete_goal(gid):
    with db() as conn:
        if not conn.execute("DELETE FROM goals WHERE id=%s", (gid,)).rowcount:
            abort(404)
    return "", 204


if __name__ == "__main__" and sys.argv[1:] == ["init"]:
    init()
