import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from api import app


class APIWorkflow(unittest.TestCase):
    client = TestClient(app)

    def test_report_and_citation(self):
        body = {"question": "How many kWh for a motor drawing 7 kW for 2 hours?"}
        self.assertEqual(
            self.client.post("/ask", json=body).json()["action"], "calculate"
        )
        report = self.client.post("/report", json=body)
        self.assertIn("attachment", report.headers["content-disposition"])
        self.assertIn("14 kWh", report.text)
        self.assertIn("notes/energy.md", report.text)
        self.assertEqual(self.client.get("/notes/energy.md").status_code, 200)
        self.assertEqual(self.client.get("/notes/copilot.py").status_code, 404)

    def test_missing_and_invalid_input(self):
        self.assertEqual(
            self.client.post(
                "/ask", json={"question": "How many kWh did my pump use?"}
            ).json()["action"],
            "clarify",
        )
        self.assertEqual(
            self.client.post("/ask", json={"question": " "}).status_code, 422
        )

    @patch("api.model_answer", side_effect=RuntimeError("server down"))
    def test_unavailable_model(self, _model):
        self.assertEqual(
            self.client.post(
                "/ask", json={"question": "Explain COP", "engine": "model"}
            ).status_code,
            503,
        )
