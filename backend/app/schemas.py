from datetime import datetime
import math
import json
from typing import Annotated, Any, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator
try:
    from gameplay.models import ActionType, HeatLevel, IngredientState, Station
except ImportError:
    from backend.gameplay.models import ActionType, HeatLevel, IngredientState, Station
from .models import Role

Difficulty = Literal["Beginner", "Intermediate", "Advanced"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
PositiveAmount = Annotated[float, Field(gt=0, le=99999999.99, allow_inf_nan=False)]


class IngredientCreate(BaseModel):
    name: Name


class IngredientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str


class RecipeIngredientIn(BaseModel):
    name: Name
    quantity: Annotated[float, Field(ge=0.01, le=99999999.99, multiple_of=0.01, allow_inf_nan=False)] | None = None
    unit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)] | None = None


class RecipeIngredientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    ingredient: IngredientOut
    quantity: float | None
    unit: str | None


class RecipeCreate(BaseModel):
    title: Title
    description: str | None = None
    instructions: str | None = None
    servings: int | None = Field(default=None, ge=1, le=1000)
    ingredients: list[RecipeIngredientIn] = Field(default_factory=list, max_length=100)


class RecipeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    instructions: str | None
    servings: int | None
    ingredients: list[RecipeIngredientOut]


class UserCreate(BaseModel):
    username: Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=3, max_length=50)]
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    role: Role


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# Gameplay & Challenge schemas
class ChallengeIngredientIn(BaseModel):
    id: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    name: Name
    quantity: PositiveAmount = 1
    unit: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=30)] = "pcs"
    icon: str = Field(default="", max_length=20)
    state: Literal["raw"] = "raw"
    current_station: Literal["pantry"] = "pantry"


class CookingStepIn(BaseModel):
    step_number: int = Field(ge=1)
    title: Title
    instruction: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
    station: Station
    required_action: ActionType
    target_ingredients: list[Name] = Field(default_factory=list, max_length=100)
    target_state: IngredientState | None = None
    target_heat: HeatLevel | None = None
    target_duration: float = Field(default=0, ge=0, le=3600, allow_inf_nan=False)
    duration_tolerance: float = Field(default=3, ge=0, le=3600, allow_inf_nan=False)
    required_clicks: int = Field(default=3, ge=1, le=100)
    hint: str = Field(default="", max_length=5000)


class ChallengeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    recipe_id: int | None = None
    title: str
    description: str | None = None
    difficulty: str = "Beginner"
    servings: int = 1
    base_xp: int = 100
    time_limit_seconds: int = 120
    chef_tip: str | None = None
    ingredients: list[dict[str, Any]] = Field(default_factory=list)
    steps: list[dict[str, Any]] = Field(default_factory=list)
    best_stars: int = 0
    best_score: float = 0.0
    required_level: int = 1
    unlocked: bool = True
    skills: list[str] = Field(default_factory=list)


class ChallengeCreate(BaseModel):
    title: Title
    description: str | None = None
    difficulty: Difficulty = "Beginner"
    servings: int = Field(default=1, ge=1, le=1000)
    base_xp: int = Field(default=100, ge=1, le=1000)
    time_limit_seconds: int = Field(default=120, ge=1, le=3600)
    chef_tip: str | None = None
    recipe_id: int | None = None
    ingredients: list[dict[str, Any]] = Field(min_length=1, max_length=100)
    steps: list[dict[str, Any]] = Field(min_length=1, max_length=100)


class ChallengeUpdate(BaseModel):
    title: Title | None = None
    description: str | None = None
    difficulty: Difficulty | None = None
    servings: int | None = Field(default=None, ge=1, le=1000)
    base_xp: int | None = Field(default=None, ge=1, le=1000)
    time_limit_seconds: int | None = Field(default=None, ge=1, le=3600)
    chef_tip: str | None = None
    recipe_id: int | None = None
    ingredients: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=100)
    steps: list[dict[str, Any]] | None = Field(default=None, min_length=1, max_length=100)


class PlayerActionIn(BaseModel):
    timestamp: float = Field(default=0.0, ge=0, allow_inf_nan=False)
    station: Station
    action_type: ActionType
    ingredient_names: list[Name] = Field(default_factory=list, max_length=100)
    parameters: dict[str, Any] = Field(default_factory=dict)

    @field_validator("parameters")
    @classmethod
    def validate_parameters(cls, value):
        try:
            encoded = json.dumps(value, allow_nan=False)
        except (ValueError, TypeError):
            raise ValueError("Action parameters must contain finite JSON values") from None
        if len(encoded) > 4096:
            raise ValueError("Action parameters are too large")
        if "duration" in value:
            duration = value["duration"]
            if isinstance(duration, bool) or not isinstance(duration, (int, float)) or not math.isfinite(duration) or duration < 0:
                raise ValueError("Duration must be a finite, nonnegative number")
        if "heat" in value:
            HeatLevel(value["heat"])
        return value


class AttemptSubmitIn(BaseModel):
    actions: list[PlayerActionIn] = Field(min_length=1, max_length=2000)
    time_taken_seconds: float = Field(gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_timeline(self):
        times = [a.timestamp for a in self.actions]
        if times != sorted(times) or times[-1] > self.time_taken_seconds + 0.15:
            raise ValueError("Action times must be ordered and within the attempt duration")
        if sum(a.parameters.get("duration", 0) for a in self.actions) > self.time_taken_seconds + 0.15:
            raise ValueError("Cooking durations exceed the attempt duration")
        return self


class AttemptOut(BaseModel):
    challenge_id: int
    accuracy_score: float
    stars: int
    xp_earned: int
    time_taken_seconds: float
    passed: bool
    feedback: list[str] = Field(default_factory=list)
    category_scores: dict[str, float] = Field(default_factory=dict)
    new_total_xp: int
    new_level: int
    rank_title: str
    leveled_up: bool


class ChallengeProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    challenge_id: int
    best_stars: int
    best_score: float
    best_time_seconds: float | None = None
    attempts_count: int
    completed: bool
    first_completed_at: datetime | None = None
    last_attempt_at: datetime | None = None


class UserProgressOut(BaseModel):
    user_id: int
    total_xp: int
    current_level: int
    rank_title: str
    current_level_base_xp: int
    next_level_xp: int
    completed_challenges_count: int
    total_stars: int
    challenges: list[ChallengeProgressOut] = Field(default_factory=list)
    unlocked_challenge_ids: list[int] = Field(default_factory=list)
    unlocked_skills: list[str] = Field(default_factory=list)
