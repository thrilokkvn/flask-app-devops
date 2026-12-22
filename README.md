# Opslog: Incident Desk

Opslog is a small Flask backend application for recording production and infrastructure incidents. It stores incidents in SQLite, tracks severity and status, and provides a dashboard with status counts, severity ordering, and status filtering. It also exposes a JSON API for creating and listing incidents.

## Run locally

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # macOS/Linux
   source .venv/bin/activate
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   ```

2. Install Flask:

   ```bash
   python -m pip install -r requirements.txt
   ```

3. Start the app:

   ```bash
   python app.py
   ```

4. Visit http://127.0.0.1:5000. SQLite data is stored in `instance/incidents.sqlite3` by default. Set `INCIDENT_DB` to use another database path.

## Use the JSON API

List incidents:

```bash
curl http://127.0.0.1:5000/api/incidents
```

Create an incident:

```bash
curl -X POST http://127.0.0.1:5000/api/incidents \
  -H "Content-Type: application/json" \
  -d '{"title":"Checkout errors","service":"checkout-api","severity":"High","details":"Elevated 5xx responses"}'
```

The API accepts `title`, `service`, `severity` (`Low`, `Medium`, `High`, or `Critical`) and optional `details`. New incidents start as `Open`.

## Run tests

With the virtual environment active:

```bash
python -m unittest discover -s tests -v
```

The tests cover dashboard rendering, incident creation through the UI and API, validation, and status updates. They use a temporary SQLite database.
