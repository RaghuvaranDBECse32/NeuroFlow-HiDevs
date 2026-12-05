import os
import tempfile
import unittest

try:
    from fastapi.testclient import TestClient
except Exception:  # fastapi/httpx not installed
    TestClient = None


@unittest.skipIf(TestClient is None, "fastapi test deps not installed")
class ApiTests(unittest.TestCase):
    def setUp(self):
        os.environ["NEUROFLOW_TOKEN"] = "secret"
        os.environ["NEUROFLOW_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
        import importlib
        import backend.main as m
        importlib.reload(m)
        self.c = TestClient(m.app)
        self.h = {"Authorization": "Bearer secret"}

    def test_health_has_request_id(self):
        r = self.c.get("/health")
        self.assertEqual(r.status_code, 200)
        self.assertIn("x-request-id", r.headers)

    def test_auth_required_and_metrics(self):
        self.assertEqual(self.c.get("/metrics").status_code, 401)
        self.assertIn("neuroflow_requests_total", self.c.get("/metrics", headers=self.h).text)

    def test_ingest_query_roundtrip(self):
        r = self.c.post("/ingest", headers=self.h, files={"file": ("a.txt", b"pgvector stores embeddings")})
        self.assertEqual(r.status_code, 202)
        q = self.c.post("/query", headers=self.h, json={"query": "pgvector"}).json()
        self.assertIn("pgvector", self.c.get(f"/query/{q['query_id']}", headers=self.h).json()["answer"])

    def test_rejects_bad_file(self):
        r = self.c.post("/ingest", headers=self.h, files={"file": ("a.exe", b"x")})
        self.assertEqual(r.status_code, 415)


if __name__ == "__main__":
    unittest.main()
