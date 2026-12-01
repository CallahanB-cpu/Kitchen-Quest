"""Local in-memory game service providing full gameplay and progression when offline."""

from typing import Any

from gameplay.engine import CookingEvaluator, ProgressionManager, required_level, challenge_skills
import hashlib
import json
from gameplay.models import (
    ActionType,
    PlayerActionRecord,
    Station,
)
from gameplay.recipes import get_challenge_by_id, get_default_challenges


class LocalGameService:
    def __init__(self, user_id: int = 1):
        self.user_id = user_id
        self.total_xp: int = 0
        self.current_level: int = 1
        self.rank_title: str = "Prep Cook"
        self.completed_attempts: list[dict[str, Any]] = []
        self.saved_results = {}

    def get_challenges(self) -> list[dict[str, Any]]:
        results = []
        for c in get_default_challenges():
            d = c.to_dict()
            # Find best stars from local attempts
            attempts = [a for a in self.completed_attempts if a["challenge_id"] == c.id]
            best_stars = max((a["stars"] for a in attempts), default=0)
            best_score = max((a["accuracy_score"] for a in attempts), default=0.0)
            d["best_stars"] = best_stars
            d["best_score"] = best_score
            d.update(required_level=required_level(c.difficulty),
                     unlocked=self.current_level >= required_level(c.difficulty), skills=challenge_skills(c))
            results.append(d)
        return results

    def get_challenge(self, challenge_id: int) -> dict[str, Any] | None:
        c = get_challenge_by_id(challenge_id)
        if not c:
            return None
        d = c.to_dict()
        attempts = [a for a in self.completed_attempts if a["challenge_id"] == c.id]
        d["best_stars"] = max((a["stars"] for a in attempts), default=0)
        d["best_score"] = max((a["accuracy_score"] for a in attempts), default=0.0)
        d.update(required_level=required_level(c.difficulty),
                 unlocked=self.current_level >= required_level(c.difficulty), skills=challenge_skills(c))
        return d

    def submit_attempt(
        self,
        challenge_id: int,
        actions_data: list[dict[str, Any]],
        time_taken_seconds: float,
    ) -> dict[str, Any]:
        challenge = get_challenge_by_id(challenge_id)
        if not challenge:
            raise ValueError("Challenge not found")
        request_hash = hashlib.sha256(json.dumps([challenge_id, actions_data, time_taken_seconds],
                                                 sort_keys=True, allow_nan=False).encode()).hexdigest()
        if request_hash in self.saved_results:
            return self.saved_results[request_hash]
        if self.current_level < required_level(challenge.difficulty):
            raise ValueError("Reach the required chef level to unlock this challenge")

        domain_actions: list[PlayerActionRecord] = []
        for a in actions_data:
            try:
                domain_actions.append(
                    PlayerActionRecord(
                        timestamp=float(a.get("timestamp", 0.0)),
                        station=Station(a["station"].lower()),
                        action_type=ActionType(a["action_type"].lower()),
                        ingredient_names=a.get("ingredient_names", []),
                        parameters=a.get("parameters", {}),
                    )
                )
            except (KeyError, ValueError, TypeError):
                raise ValueError("Invalid cooking action") from None

        evaluator = CookingEvaluator()
        result = evaluator.evaluate(
            challenge,
            domain_actions,
            time_taken_seconds,
            existing_total_xp=self.total_xp,
        )

        self.total_xp = result.new_total_xp
        self.current_level = result.new_level
        self.rank_title = result.rank_title

        attempt_dict = result.to_dict()
        self.completed_attempts.append(attempt_dict)
        self.saved_results[request_hash] = attempt_dict
        return attempt_dict

    def get_progress(self) -> dict[str, Any]:
        lvl, title, base_xp, next_xp = ProgressionManager.get_level_info(self.total_xp)
        passed = [a for a in self.completed_attempts if a["passed"]]
        unique_challenges = len(set(a["challenge_id"] for a in passed))
        total_stars = sum(max((a["stars"] for a in passed if a["challenge_id"] == c.id), default=0)
                          for c in get_default_challenges())
        unlocked = [c for c in get_default_challenges() if lvl >= required_level(c.difficulty)]

        return {
            "user_id": self.user_id,
            "total_xp": self.total_xp,
            "current_level": lvl,
            "rank_title": title,
            "current_level_base_xp": base_xp,
            "next_level_xp": next_xp,
            "completed_challenges_count": unique_challenges,
            "total_stars": total_stars,
            "unlocked_challenge_ids": [c.id for c in unlocked],
            "unlocked_skills": sorted({skill for c in unlocked for skill in challenge_skills(c)}),
        }

