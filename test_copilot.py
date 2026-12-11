import unittest

from copilot import answer, energy_report, lookup
from evaluate import CASES, score


class FirstWorkflow(unittest.TestCase):
    def test_decision_cases(self):
        for question, action, required, expected in CASES:
            with self.subTest(question=question):
                self.assertTrue(score(answer(question), action, required, expected))

    def test_equipment_name_does_not_imply_thermal_output(self):
        question = "How many kWh did my heat pump drawing 4 kW use for half an hour?"
        self.assertIn("**2 kWh**", answer(question))
        missing = answer("How much electricity did my heat pump use in 2 hours?")
        self.assertIn("electrical input power", missing)
        self.assertNotIn("COP", missing)

    def test_equipment_specific_cop_needs_measurements(self):
        self.assertIn(
            "Please clarify the measured", answer("What is the COP of my chiller?")
        )

    def test_multiple_intervals_need_separation(self):
        result = answer(
            "How many kWh for a motor drawing 2 kW for 10 minutes and 20 minutes?"
        )
        self.assertIn("one constant-load interval", result)

    def test_out_of_scope_calculation_is_not_guessed(self):
        for question in (
            "How many kWh did a motor drawing 10 kW save over 1 hour?",
            "How many kWh would a motor drawing 12 kW use for 25% of 2 hours?",
            "How many kWh of heat does a chiller remove in 2 hours?",
        ):
            self.assertEqual(answer(question), "No supporting note found.")

    def test_reference_questions(self):
        for question, citation in [
            ("How do I convert kW and minutes to kWh?", "notes/energy.md"),
            ("What is the coefficient of performance?", "notes/heat-removal.md"),
        ]:
            with self.subTest(question=question):
                self.assertIn(citation, lookup(question))

    def test_unsupported(self):
        for question in ("", "What is bearing fatigue?"):
            self.assertEqual(lookup(question), "No supporting note found.")

    def test_meter_examples(self):
        for kw, minutes, expected in [(1, 60, "1"), (32.7, 5, "2.725"), (10, 0, "0")]:
            self.assertIn(f"**{expected} kWh**", energy_report(kw, minutes))

    def test_invalid_inputs(self):
        for kw, minutes in [(-1, 5), (1, -5), (float("nan"), 1), (1, float("inf"))]:
            with self.assertRaises(ValueError):
                energy_report(kw, minutes)
