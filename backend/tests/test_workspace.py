import json
from pathlib import Path
import tempfile
import unittest

from fastapi.testclient import TestClient
from sqlalchemy import select

from main import create_app
from review_store import ReviewRecord


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp.name) / "reviews.db"
        self.app = create_app(f"sqlite:///{self.db_path.as_posix()}", testing=True)
        self.client = TestClient(self.app)
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.temp.cleanup()

    def test_status_and_static_assets(self):
        status = self.client.get("/api/status")
        self.assertEqual(status.status_code, 200)
        self.assertEqual(status.json()["mode"], "local")
        self.assertFalse(status.json()["external_requests"])
        self.assertEqual(status.headers["cache-control"], "no-store")
        self.assertEqual(status.headers["x-content-type-options"], "nosniff")
        self.assertIn("frame-ancestors 'none'", status.headers["content-security-policy"])
        self.assertIn("Clasificador universal", self.client.get("/").text)
        self.assertEqual(self.client.get("/style.css").status_code, 200)
        self.assertEqual(self.client.get("/classifier.js").status_code, 200)
        self.assertEqual(self.client.get("/app.js").status_code, 200)

    def test_review_lifecycle_and_export(self):
        entry = self.client.post("/api/reviews", json={"module": "domain", "outcome": "reviewed"})
        self.assertEqual(entry.status_code, 201)
        row = entry.json()
        self.assertEqual(set(row), {"id", "module", "outcome", "created_at"})
        self.assertEqual(self.client.get("/api/reviews").json()["items"], [row])
        export = self.client.get("/api/reviews/export?fmt=json")
        self.assertEqual(export.status_code, 200)
        self.assertEqual(json.loads(export.text), {"reviews": [row]})
        self.assertIn("attachment", export.headers["content-disposition"])
        self.assertIn("domain", self.client.get("/api/reviews/export?fmt=md").text)
        self.assertEqual(self.client.get("/api/reviews/export?fmt=csv").status_code, 400)
        self.assertEqual(self.client.delete(f"/api/reviews/{row['id']}").status_code, 204)
        self.assertEqual(self.client.delete(f"/api/reviews/{row['id']}").status_code, 404)
        self.assertEqual(self.client.get("/api/reviews").json()["items"], [])

    def test_validation_does_not_echo_or_store_raw_input(self):
        invalid = self.client.post("/api/reviews", json={"module": "profile", "outcome": "reviewed", "indicator": "private-example"})
        self.assertEqual(invalid.status_code, 422)
        self.assertNotIn("private-example", invalid.text)
        self.assertEqual(self.client.post("/api/reviews", json={"module": "unknown", "outcome": "reviewed"}).status_code, 422)
        self.assertEqual(self.client.get("/api/reviews").json()["items"], [])
        with self.app.state.review_sessions() as db:
            self.assertEqual(db.scalars(select(ReviewRecord)).all(), [])

    def test_capacity_is_bounded(self):
        with self.app.state.review_sessions() as db:
            db.add_all(ReviewRecord(module="web", outcome="reviewed") for _ in range(100))
            db.commit()
        response = self.client.post("/api/reviews", json={"module": "web", "outcome": "follow_up"})
        self.assertEqual(response.status_code, 429)
        self.assertEqual(len(self.client.get("/api/reviews").json()["items"]), 100)

    def test_origin_and_host_controls(self):
        response = self.client.post("/api/reviews", headers={"Origin": "https://example.invalid"}, json={"module": "github", "outcome": "reviewed"})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.client.get("/api/status", headers={"Host": "example.invalid"}).status_code, 400)
        same_origin = self.client.post("/api/reviews", headers={"Origin": "http://testserver"}, json={"module": "github", "outcome": "reviewed"})
        self.assertEqual(same_origin.status_code, 201)

    def test_legacy_connectors_not_exposed(self):
        paths = {route.path for route in self.app.routes if hasattr(route, "path")}
        self.assertFalse(any(path.startswith(("/api/username", "/api/breaches", "/api/web", "/api/domain", "/api/ip", "/api/github", "/api/ai", "/api/history", "/api/auth")) for path in paths))


if __name__ == "__main__":
    unittest.main()
