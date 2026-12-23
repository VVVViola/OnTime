"""Offline negative cases. Run from the project root with python -m unittest backend.rag.test_api."""
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend.main import app
from backend.rag import pipeline


class ApiTests(unittest.TestCase):
    def test_open_docs(self):
        with TestClient(app) as client:
            response = client.get("/")
            self.assertEqual(response.history[0].status_code, 307)
            self.assertEqual(response.url.path, "/docs")
            self.assertEqual(response.status_code, 200)
            self.assertIn("Swagger UI", response.text)
            self.assertNotIn("/", client.get("/openapi.json").json()["paths"])

    def test_ask_failures(self):
        client = TestClient(app)
        def post():
            return client.post("/ask", json={"question":"Who should I contact?"})
        hit = dict(id="D01-eta", similarity=0.6, metadata=dict(heading="ETA",url="https://example.org"))
        with patch.object(pipeline, "search", return_value=[hit]) as search, patch.object(pipeline, "generate") as generate:
            for text in ("unreferenced", "fabricated [D99-unknown]", None):
                generate.return_value = text
                self.assertEqual(post().status_code, 502)
            generate.return_value = "INSUFFICIENT"
            self.assertTrue(post().json()["insufficient_evidence"])
            for status in (429, 503, 504):
                error = RuntimeError("sensitive provider details")
                error.status_code = status
                generate.side_effect = error
                response = post()
                self.assertEqual(response.status_code, status)
                self.assertNotIn("sensitive", response.text)
            search.side_effect = RuntimeError("unavailable")
            self.assertEqual(post().status_code, 503)
            self.assertEqual(client.get("/health").status_code, 200)
