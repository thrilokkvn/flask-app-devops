import os
import tempfile
import unittest

from app import app


class IncidentAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        app.config.update(TESTING=True, DATABASE=os.path.join(self.temp_dir.name, "test.sqlite3"))
        self.client = app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_dashboard_shows_incident_log_form(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Log an incident", response.data)
        self.assertIn(b"Recent incidents", response.data)

    def test_create_incident_and_update_status(self):
        response = self.client.post("/incidents", data={"title": "API latency", "service": "catalog-api", "severity": "High", "details": "p95 above threshold"})
        self.assertEqual(response.status_code, 302)
        data = self.client.get("/api/incidents").get_json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["title"], "API latency")
        self.client.post(f"/incidents/{data[0]['id']}/status", data={"status": "Investigating"})
        self.assertEqual(self.client.get("/api/incidents").get_json()[0]["status"], "Investigating")

    def test_api_rejects_missing_required_fields(self):
        response = self.client.post("/api/incidents", json={"title": "Broken"})
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.get_json()["errors"])

    def test_api_creates_incident(self):
        response = self.client.post("/api/incidents", json={"title": "Queue stalled", "service": "worker", "severity": "Critical"})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.get_json()["status"], "Open")


if __name__ == "__main__":
    unittest.main()
