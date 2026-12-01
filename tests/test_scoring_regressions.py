"""Prevent incomplete, forged, or mistimed cooking logs earning full rewards."""
import unittest

from gameplay.engine import CookingEvaluator, KitchenSimulator
from gameplay.models import ActionType, PlayerActionRecord, Station
from gameplay.recipes import get_challenge_by_id


class ScoringRegressionTests(unittest.TestCase):
    def setUp(self):
        self.challenge = get_challenge_by_id(1)
        self.evaluator = CookingEvaluator()

    def actions(self):
        records = []
        elapsed = 0.0
        for step in self.challenge.steps:
            elapsed += step.target_duration + 1
            parameters = {"heat": step.target_heat.value, "duration": step.target_duration} if step.target_heat else {}
            records.append(PlayerActionRecord(elapsed, step.station, step.required_action,
                                              list(step.target_ingredients), parameters))
        return records, elapsed + 1

    def test_empty_attempt_has_no_stars_xp_or_level_change(self):
        result = self.evaluator.evaluate(self.challenge, [], 1, existing_total_xp=99)
        self.assertEqual((result.accuracy_score, result.stars, result.xp_earned), (0, 0, 0))
        self.assertEqual(result.new_total_xp, 99)
        self.assertFalse(result.leveled_up)

    def test_cooking_requires_ingredients_heat_and_duration(self):
        for change in ("ingredients", "duration", "station", "serve"):
            actions, elapsed = self.actions()
            if change == "ingredients":
                actions[2].ingredient_names = ["Garlic"]
            elif change == "duration":
                actions[2].parameters.pop("duration")
            elif change == "station":
                actions[2].station = Station.MIXING
            else:
                actions.pop()
            with self.subTest(change=change):
                result = self.evaluator.evaluate(self.challenge, actions, elapsed)
                self.assertFalse(result.passed)
                self.assertEqual(result.xp_earned, 0)

    def test_wrong_heat_and_overcooking_reduce_the_score(self):
        actions, elapsed = self.actions()
        perfect = self.evaluator.evaluate(self.challenge, actions, elapsed)
        actions[2].parameters["heat"] = "high"
        hot = self.evaluator.evaluate(self.challenge, actions, elapsed)
        self.assertLess(hot.accuracy_score, perfect.accuracy_score)
        actions[2].parameters["duration"] = 20
        burnt = self.evaluator.evaluate(self.challenge, actions, elapsed + 20)
        self.assertLess(burnt.accuracy_score, hot.accuracy_score)

    def test_client_and_server_evaluate_the_same_action_evidence(self):
        actions, elapsed = self.actions()
        client = self.evaluator.evaluate(self.challenge, actions, elapsed, KitchenSimulator(self.challenge))
        server = self.evaluator.evaluate(self.challenge, actions, elapsed)
        self.assertEqual(client.to_dict(), server.to_dict())

    def test_step_needs_every_target_even_when_prepared_separately(self):
        sim = KitchenSimulator(get_challenge_by_id(4))
        for name in ("Tomato", "Garlic"):
            item = next(i for i in sim.pantry_items if i.name == name)
            sim.move_ingredient(item.id, Station.PREP)
            sim.perform_prep(ActionType.DICE, item.id)
            self.assertEqual(sim.current_step_index, 0 if name == "Tomato" else 1)

    def test_impossible_timing_does_not_award_xp(self):
        actions, elapsed = self.actions()
        for duration in (0, -1, .1):
            result = self.evaluator.evaluate(self.challenge, actions, duration)
            self.assertFalse(result.passed)
            self.assertEqual(result.xp_earned, 0)
