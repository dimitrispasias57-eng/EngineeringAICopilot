import unittest
from unittest.mock import patch

from model_router import model_answer


class ModelTools(unittest.TestCase):
    def test_return_cited_passage(self):
        with patch("model_router.choose_route", return_value="cooling_note"):
            self.assertIn("(notes/heat-removal.md)", model_answer("What is COP?")[1])

    def test_power_basis_checked_independently_of_route(self):
        with patch("model_router.choose_route", return_value="electrical_meter"):
            response = model_answer(
                "A cooler removes 30 kW of heat for 2 h. How many kWh?"
            )[1]
            self.assertTrue(response.startswith("Please clarify"))
            self.assertIn("COP", response)

    def test_cannot_calculate_a_tariff_or_partial_range(self):
        with patch("model_router.choose_route", return_value="electrical_meter"):
            self.assertEqual(
                model_answer("What is the cost of 8 kWh?")[1],
                "No supporting note found.",
            )
            self.assertTrue(
                model_answer("A fan draws 5-10 kW for 2 h. How many kWh?")[
                    1
                ].startswith("Please clarify")
            )
