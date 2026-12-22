import os
import sqlite3
from datetime import datetime, timezone

from flask import Flask, abort, flash, g, jsonify, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "local-development-key")
app.config["DATABASE"] = os.environ.get("INCIDENT_DB", os.path.join(app.instance_path, "incidents.sqlite3"))
STATUSES = ("Open", "Investigating", "Resolved")
SEVERITIES = ("Low", "Medium", "High", "Critical")


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(os.path.abspath(app.config["DATABASE"])), exist_ok=True)
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("""CREATE TABLE IF NOT EXISTS incidents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            service TEXT NOT NULL,
            severity TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            details TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )""")
    return g.db


@app.teardown_appcontext
def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def validate_incident(data):
    title = (data.get("title") or "").strip()
    service = (data.get("service") or "").strip()
    severity = data.get("severity", "Medium")
    details = (data.get("details") or "").strip()
    errors = []
    if not title:
        errors.append("Add a short incident title.")
    if not service:
        errors.append("Enter the affected service.")
    if severity not in SEVERITIES:
        errors.append("Choose a valid severity.")
    return {"title": title, "service": service, "severity": severity, "details": details}, errors


def create_incident(data):
    values, errors = validate_incident(data)
    if errors:
        return None, errors
    db = get_db()
    cursor = db.execute(
        "INSERT INTO incidents (title, service, severity, details, created_at) VALUES (?, ?, ?, ?, ?)",
        (values["title"], values["service"], values["severity"], values["details"], datetime.now(timezone.utc).isoformat(timespec="seconds")),
    )
    db.commit()
    return cursor.lastrowid, []


@app.get("/")
def index():
    db = get_db()
    status = request.args.get("status", "")
    query = "SELECT * FROM incidents"
    params = []
    if status in STATUSES:
        query += " WHERE status = ?"
        params.append(status)
    query += " ORDER BY CASE severity WHEN 'Critical' THEN 0 WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, id DESC"
    incidents = db.execute(query, params).fetchall()
    counts = {item: db.execute("SELECT COUNT(*) FROM incidents WHERE status = ?", (item,)).fetchone()[0] for item in STATUSES}
    return render_template("index.html", incidents=incidents, counts=counts, statuses=STATUSES, severities=SEVERITIES, selected=status)


@app.post("/incidents")
def add_incident():
    _, errors = create_incident(request.form)
    if errors:
        for error in errors:
            flash(error, "error")
        return redirect(url_for("index"))
    flash("Incident logged.", "success")
    return redirect(url_for("index"))


@app.post("/incidents/<int:incident_id>/status")
def update_status(incident_id):
    status = request.form.get("status")
    if status not in STATUSES:
        abort(400, "Invalid status")
    db = get_db()
    cursor = db.execute("UPDATE incidents SET status = ? WHERE id = ?", (status, incident_id))
    if cursor.rowcount == 0:
        abort(404)
    db.commit()
    flash("Incident status updated.", "success")
    return redirect(url_for("index"))


@app.get("/api/incidents")
def api_list_incidents():
    rows = get_db().execute("SELECT * FROM incidents ORDER BY id DESC").fetchall()
    return jsonify([dict(row) for row in rows])


@app.post("/api/incidents")
def api_create_incident():
    incident_id, errors = create_incident(request.get_json(silent=True) or {})
    if errors:
        return jsonify({"errors": errors}), 400
    row = get_db().execute("SELECT * FROM incidents WHERE id = ?", (incident_id,)).fetchone()
    return jsonify(dict(row)), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
