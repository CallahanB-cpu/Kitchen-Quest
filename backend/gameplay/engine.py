"""Gameplay simulation engine, action evaluator, and progression logic for Kitchen Quest."""

import copy
import math
import time
from typing import Any

from .models import (
    ActionType,
    AttemptResult,
    CookingStep,
    HeatLevel,
    IngredientItem,
    IngredientState,
    PlayerActionRecord,
    RecipeChallenge,
    Station,
    UserProgressData,
)

LEVEL_THRESHOLDS = [
    (1, 0, "Prep Cook"),
    (2, 100, "Commis Chef"),
    (3, 250, "Chef de Partie"),
    (4, 500, "Sous Chef"),
    (5, 850, "Executive Chef"),
    (6, 1300, "Master Chef"),
]

REQUIRED_LEVELS = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}


def required_level(difficulty: str) -> int:
    return REQUIRED_LEVELS.get(difficulty, 1)


def challenge_skills(challenge) -> list[str]:
    return sorted({step.required_action.value for step in challenge.steps})


class ProgressionManager:
    @staticmethod
    def get_level_info(total_xp: int) -> tuple[int, str, int, int]:
        """Returns (current_level, rank_title, xp_for_current_level, xp_for_next_level)."""
        current_lvl = 1
        current_title = "Prep Cook"
        current_base = 0
        next_threshold = 100

        for idx, (lvl, xp_thresh, title) in enumerate(LEVEL_THRESHOLDS):
            if total_xp >= xp_thresh:
                current_lvl = lvl
                current_title = title
                current_base = xp_thresh
                if idx + 1 < len(LEVEL_THRESHOLDS):
                    next_threshold = LEVEL_THRESHOLDS[idx + 1][1]
                else:
                    next_threshold = current_base + 1000  # Cap progression extension
            else:
                break

        return current_lvl, current_title, current_base, next_threshold

    @staticmethod
    def award_xp(current_total_xp: int, xp_to_add: int) -> tuple[int, int, str, bool]:
        """Returns (new_total_xp, new_level, new_title, did_level_up)."""
        old_lvl, _, _, _ = ProgressionManager.get_level_info(current_total_xp)
        new_total_xp = current_total_xp + max(0, xp_to_add)
        new_lvl, new_title, _, _ = ProgressionManager.get_level_info(new_total_xp)
        return new_total_xp, new_lvl, new_title, (new_lvl > old_lvl)


class KitchenSimulator:
    """Simulates an active cooking challenge session."""

    def __init__(self, challenge: RecipeChallenge):
        self.challenge = copy.deepcopy(challenge)
        self.current_station: Station = Station.PANTRY
        self.pantry_items: list[IngredientItem] = copy.deepcopy(challenge.ingredients)
        self.prep_board: list[IngredientItem] = []
        self.mixing_bowl: list[IngredientItem] = []
        self.stove_pan: list[IngredientItem] = []
        self.plate: list[IngredientItem] = []

        self.stove_heat: HeatLevel = HeatLevel.OFF
        self.stove_cook_seconds: float = 0.0
        self.start_time: float = time.time()
        self.action_history: list[PlayerActionRecord] = []
        self.current_step_index: int = 0
        self._step_actions_start = 0
        self.is_finished: bool = False
        self.seasonings_added: set[str] = set()

    def get_items_at_station(self, station: Station) -> list[IngredientItem]:
        if station == Station.PANTRY:
            return self.pantry_items
        elif station == Station.PREP:
            return self.prep_board
        elif station == Station.MIXING:
            return self.mixing_bowl
        elif station == Station.STOVE:
            return self.stove_pan
        elif station == Station.PLATING:
            return self.plate
        return []

    def move_ingredient(self, item_id: str, target_station: Station) -> bool:
        """Move an ingredient from its current station to target station."""
        for station_list in (self.pantry_items, self.prep_board, self.mixing_bowl, self.stove_pan, self.plate):
            for i, item in enumerate(station_list):
                if item.id == item_id:
                    if station_list is self.get_items_at_station(target_station):
                        return False  # Already at the target station
                    station_list.pop(i)
                    item.current_station = target_station
                    self.get_items_at_station(target_station).append(item)
                    if station_list is self.stove_pan and not self.stove_pan:
                        self.stove_cook_seconds = 0.0  # Emptied pan starts a fresh batch
                    # Only record moves that are real gameplay actions; moving to the
                    # cutting board or back to the pantry is just rearranging.
                    if target_station in (Station.MIXING, Station.STOVE):
                        self._record_action(
                            target_station, ActionType.COMBINE, [item.name],
                            {"target_station": target_station.value},
                        )
                    elif target_station == Station.PLATING:
                        self._record_action(
                            target_station, ActionType.ADD_TO_PLATE, [item.name],
                            {"target_station": target_station.value},
                        )
                    if target_station in (Station.MIXING, Station.STOVE, Station.PLATING):
                        self._check_step_advancement()
                    return True
        return False

    def perform_prep(self, action: ActionType, item_id: str | None = None) -> bool:
        """Perform chopping/slicing/dicing on prep cutting board."""
        target_items = [i for i in self.prep_board if item_id is None or i.id == item_id]
        if not target_items:
            return False

        transformed_names = []
        for item in target_items:
            if action == ActionType.SLICE:
                item.state = IngredientState.SLICED
            elif action == ActionType.CHOP:
                item.state = IngredientState.CHOPPED
            elif action == ActionType.DICE:
                item.state = IngredientState.DICED
            elif action == ActionType.MINCE:
                item.state = IngredientState.MINCED
            transformed_names.append(item.name)

        self._record_action(Station.PREP, action, transformed_names)
        self._check_step_advancement()
        return True

    def perform_mix(self, action: ActionType) -> bool:
        """Mix/whisk ingredients in the mixing bowl."""
        if not self.mixing_bowl:
            return False

        names = [i.name for i in self.mixing_bowl]
        for item in self.mixing_bowl:
            item.state = IngredientState.MIXED

        self._record_action(Station.MIXING, action, names)
        self._check_step_advancement()
        return True

    def set_stove_heat(self, heat: HeatLevel) -> None:
        """Set heat level of the active burner."""
        self.stove_heat = heat
        self._record_action(Station.STOVE, ActionType.HEAT_SET, [], {"heat": heat.value})

    def cook_tick(self, delta_seconds: float) -> None:
        """Advance time for ingredients in the stove pan."""
        if self.stove_heat == HeatLevel.OFF or not self.stove_pan:
            return

        heat_factor = {
            HeatLevel.LOW: 0.8,
            HeatLevel.MEDIUM: 1.0,
            HeatLevel.HIGH: 1.6,
        }.get(self.stove_heat, 1.0)

        effective_cook_time = delta_seconds * heat_factor
        self.stove_cook_seconds += effective_cook_time

        # Update ingredient state based on effective cook duration
        for item in self.stove_pan:
            if self.stove_cook_seconds < 2.0:
                item.state = IngredientState.COOKING
            elif self.stove_cook_seconds <= 8.5:
                item.state = IngredientState.PERFECT
            elif self.stove_cook_seconds <= 12.0:
                item.state = IngredientState.OVERCOOKED
            else:
                item.state = IngredientState.BURNT

    def perform_stove_action(self, action: ActionType, duration_seconds: float = 4.0) -> bool:
        """Execute a cooking action on the stove for a specified duration."""
        if not self.stove_pan or self.stove_heat == HeatLevel.OFF:
            return False

        self.cook_tick(duration_seconds)
        names = [i.name for i in self.stove_pan]
        self._record_action(
            Station.STOVE,
            action,
            names,
            {"duration": duration_seconds, "heat": self.stove_heat.value},
        )
        self._check_step_advancement()
        return True

    def add_seasoning(self, seasoning_name: str) -> None:
        """Add seasoning (salt, pepper, herbs) to active station or plate."""
        self.seasonings_added.add(seasoning_name.lower())
        action_map = {
            "salt": ActionType.SEASON_SALT,
            "pepper": ActionType.SEASON_PEPPER,
            "herbs": ActionType.SEASON_HERBS,
            "fresh basil": ActionType.SEASON_HERBS,
        }
        action = action_map.get(seasoning_name.lower(), ActionType.GARNISH)
        self._record_action(self.current_station, action, [seasoning_name])
        self._check_step_advancement()

    def finish_and_serve(self) -> AttemptResult:
        """Finish cooking session and evaluate."""
        self.is_finished = True
        elapsed = time.time() - self.start_time
        served = sorted({item.name for item in self.plate} | self.seasonings_added)
        self._record_action(Station.PLATING, ActionType.SERVE, served, {"time_taken": elapsed})

        evaluator = CookingEvaluator()
        result = evaluator.evaluate(self.challenge, self.action_history, elapsed, self)
        return result

    def _record_action(
        self,
        station: Station,
        action: ActionType,
        ingredients: list[str],
        params: dict[str, Any] | None = None,
    ) -> None:
        rec = PlayerActionRecord(
            timestamp=time.time() - self.start_time,
            station=station,
            action_type=action,
            ingredient_names=ingredients,
            parameters=params or {},
        )
        self.action_history.append(rec)

    def _check_step_advancement(self) -> None:
        if self.current_step_index >= len(self.challenge.steps):
            return
        step = self.challenge.steps[self.current_step_index]
        # Check if the recent actions satisfied this step
        if not self.action_history:
            return
        matching = [a for a in self.action_history[self._step_actions_start:]
                    if a.action_type == step.required_action and a.station == step.station]
        names = {name.casefold() for a in matching for name in a.ingredient_names}
        if matching and all(name.casefold() in names for name in step.target_ingredients):
            self.current_step_index += 1
            self._step_actions_start = len(self.action_history)


class CookingEvaluator:
    """Score evidence in the action log identically on the client and server."""

    def evaluate(self, challenge, actions, elapsed_time, sim=None, existing_total_xp=0):
        feedback = []
        categories = {"Technique & Prep": [], "Heat & Cooking": [], "Seasoning": []}
        cursor = 0
        completed = 0
        for step in challenge.steps:
            targets = {name.casefold() for name in step.target_ingredients}
            seen = set()
            matching = []
            end = cursor
            for index in range(cursor, len(actions)):
                action = actions[index]
                if action.action_type != step.required_action or action.station != step.station:
                    continue
                matching.append(action)
                seen.update(name.casefold() for name in action.ingredient_names)
                end = index + 1
                if targets <= seen:
                    break
            coverage = len(targets & seen) / len(targets) if targets else float(bool(matching))
            quality = coverage
            valid = bool(matching) and targets <= seen
            if step.station == Station.STOVE and step.required_action != ActionType.HEAT_SET:
                durations = [a.parameters.get("duration", 0) for a in matching]
                duration = sum(d for d in durations if isinstance(d, (int, float)) and math.isfinite(d))
                if duration <= 0:
                    quality = 0.0
                    valid = False
                    feedback.append(f"{step.title}: Record a cooking duration.")
                elif step.target_duration > 0:
                    deviation = max(0.0, abs(duration - step.target_duration) - step.duration_tolerance)
                    quality *= max(0.0, 1 - deviation / max(1.0, step.target_duration))
                if step.target_heat:
                    if any(a.parameters.get("heat") in (None, HeatLevel.OFF.value) for a in matching):
                        valid = False
                        quality = 0
                    elif any(a.parameters.get("heat") != step.target_heat.value for a in matching):
                        quality *= 0.5
                        feedback.append(f"{step.title}: Use {step.target_heat.value} heat.")
            if valid:
                completed += 1
                cursor = end
            else:
                feedback.append(f"Complete {step.title} with all required ingredients at the correct station.")
            category = ("Technique & Prep" if step.station in (Station.PREP, Station.MIXING)
                        else "Heat & Cooking" if step.station == Station.STOVE else "Seasoning")
            categories[category].append(quality * 100)

        ratio = completed / max(1, len(challenge.steps))
        scores = {key: sum(values) / len(values) if values else ratio * 100
                  for key, values in categories.items()}
        sequence = ratio * 100
        if elapsed_time > challenge.time_limit_seconds:
            sequence = max(0, sequence - min(20, (elapsed_time - challenge.time_limit_seconds) * 0.5))
            feedback.append("Try to finish within the recipe time limit.")
        scores["Sequence & Time"] = sequence
        score = (scores["Technique & Prep"] * .15 + scores["Heat & Cooking"] * .35
                 + scores["Seasoning"] * .15 + sequence * .35)
        served = bool(actions) and actions[-1].action_type == ActionType.SERVE and actions[-1].station == Station.PLATING
        timeline = (math.isfinite(elapsed_time) and elapsed_time > 0
                    and all(math.isfinite(a.timestamp) and 0 <= a.timestamp <= elapsed_time + .15 for a in actions)
                    and all(a.timestamp <= b.timestamp for a, b in zip(actions, actions[1:])))
        total_cooking = sum(a.parameters.get("duration", 0) for a in actions
                            if isinstance(a.parameters.get("duration", 0), (int, float)))
        complete = bool(challenge.steps) and completed == len(challenge.steps) and served and timeline and 0 <= total_cooking <= elapsed_time + .15
        if complete and elapsed_time <= challenge.time_limit_seconds:
            score += 5
        if not complete:
            score = min(49.0, score)
            feedback.insert(0, "Finish every recipe step and serve the dish to earn XP.")
        score = round(max(0.0, min(100.0, score)), 1)
        stars = (3 if score >= 90 else 2 if score >= 75 else 1 if score >= 50 else 0) if complete else 0
        xp = int(challenge.base_xp * score / 100 + (30 if stars == 3 else 15 if stars == 2 else 0)) if stars else 0
        total, level, title, leveled = ProgressionManager.award_xp(existing_total_xp, xp)
        if stars:
            feedback.insert(0, f"Dish complete! You earned {stars} star(s).")
        return AttemptResult(challenge.id, score, stars, xp, elapsed_time, stars > 0,
                             feedback, scores, total, level, title, leveled)
