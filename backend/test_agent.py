"""Offline workflow checks. No credentials or live services needed."""
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from pymongo.errors import ServerSelectionTimeoutError
from backend import agent, main
from backend.rag import pipeline


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(main.app)

    def test_reject_before_writing(self):
        with patch.object(agent,"complete") as llm, patch.object(agent,"save_analysis") as save:
            for plan, expected in [('{"intent":"prediction"}',422),('{"intent":"unsupported"}',422),
                                   ('{"intent":"other"}',502),('{"intent":"support"}',502)]:
                llm.return_value = plan
                self.assertEqual(self.client.post("/agent",json={"question":"Test"}).status_code,expected)
            save.assert_not_called()

    def test_failed_retrieval_is_not_saved(self):
        with patch.object(agent,"complete",return_value='{"intent":"support","support_query":"Advice?"}'), \
             patch.object(pipeline,"search", side_effect=RuntimeError()),patch.object(agent,"save_analysis") as save:
            r = self.client.post("/agent",json={"question":"Advice?"})
            self.assertEqual(r.status_code,503)
            save.assert_not_called()

    def test_db_unavailable(self):
        with patch.object(agent,"complete",return_value='{"intent":"prediction"}'), \
             patch.object(agent,"records",side_effect=ServerSelectionTimeoutError("private")):
            r = self.client.post("/agent",json={"question":"ETA?","order":main.sample})
            self.assertEqual(r.status_code,503)
            self.assertNotIn("private",r.text)
            self.assertEqual(self.client.post("/predict",json=main.sample).status_code,200)
