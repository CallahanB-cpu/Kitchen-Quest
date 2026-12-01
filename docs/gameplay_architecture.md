# Kitchen Quest gameplay and developer guide

## Flow

The PySide6 client signs in through FastAPI, loads the player's progress and
challenge catalog in a worker thread, then opens the selected recipe in the
painted kitchen. The client records completed cooking actions and submits their
ordered history and elapsed time. FastAPI validates and scores that history,
saves the attempt and progression in one transaction, and returns the authoritative
result. The desktop shows that saved result and refreshes the hub.

Guest API-client calls use LocalGameService in memory. Signed-in requests always
use the server and surface connection failures. Guest progress is temporary;
the signed-in flow never falls back to guest data after a failed load or save.

## Cooking and scoring

- Prep gestures log slicing, chopping, dicing, and mincing with ingredient names.
- Mixing logs the ingredients combined, stirred, or whisked.
- Stove actions log ingredient names, burner heat, and actual cooking duration.
- Serving logs the plated ingredients and added seasonings.
- A step requiring several ingredients advances only after all targets have
  received its required action at its required station. Preparations can occur
  in separate gestures, such as dicing tomato and garlic individually.

The evaluator in `backend/gameplay/engine.py` uses the same action evidence on
the client and server. It matches recipe steps in order, requires all target
ingredients at the correct station, checks heat and positive cooking duration,
and reduces quality for durations outside each step's tolerance. Category
weights are Technique & Prep 15%, Heat & Cooking 35%, Seasoning 15%, and Sequence
& Time 35%. Categories without dedicated steps use the overall completion ratio.
Finishing within the time limit adds up to five accuracy points; overtime
reduces the sequence score.

Every required step must be complete, the last action must serve the dish,
and the timeline must be ordered and fit within the elapsed time. Incomplete
attempts cannot pass or earn XP. Empty actions, nonpositive/nonfinite elapsed
times, invalid enums, unknown ingredients, and malformed timing are rejected
by the API. Actions with missing ingredients, missing cooking durations, or an
off burner cannot satisfy a cooking step.

| Accuracy | Stars | XP |
|---|---|---|
| 90-100 | 3 | Base XP scaled by accuracy, plus 30 |
| 75-89.9 | 2 | Base XP scaled by accuracy, plus 15 |
| 50-74.9 | 1 | Base XP scaled by accuracy |
| Below 50 or incomplete | 0 | 0 |

## Progression, discovery, and achievements

| Level | Rank | Total XP |
|---|---|---|
| 1 | Prep Cook | 0 |
| 2 | Commis Chef | 100 |
| 3 | Chef de Partie | 250 |
| 4 | Sous Chef | 500 |
| 5 | Executive Chef | 850 |
| 6 | Master Chef | 1300 |

Beginner challenges require level 1, Intermediate level 2, and Advanced level 3.
The catalog includes required level, unlocked state, taught skills, and saved
best stars/score. Locked challenges can be previewed; attempting to submit one
before its level requirement returns 403. `/api/progress` includes unlocked
challenge IDs and the techniques taught by those challenges.

Recipe search matches title/description words. Difficulty filters and sorting
work on the loaded catalog. The dashboard and achievements use best results
per recipe, so replaying a recipe does not inflate recipe-star totals. The
First Star, Perfect Plate, Five Stars, and Recipe Explorer achievements are
derived from saved results and therefore survive sign-out without separate
achievement storage.

## Persistence and retries

The backend stores an attempt's canonical request hash and complete result.
The same user's identical submission returns that stored result instead of
adding an attempt, XP, stars, or completion counts again. PostgreSQL serializes
saves for an account with a row lock, and a database uniqueness constraint
protects repeated submissions. User XP and best results update in the same
transaction as the attempt. Local guest play follows the same retry and
best-star accounting rules in memory.

Migrate with Alembic before starting the backend. Importing the API does not
create schema. The latest migration preserves old records while adding request
hashes/results and catalog seed history. Defaults are seeded once, so deleting
the catalog does not repopulate it on the next request.

## API and administration

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/auth/register`, `/api/auth/login`, `/api/auth/me` | POST, POST, GET | Account/session operations |
| `/api/recipes`, `/api/recipes/{id}` | GET | Read recipe content |
| `/api/recipes`, `/api/recipes/{id}` | POST, PUT, DELETE | Admin recipe management |
| `/api/challenges`, `/api/challenges/{id}` | GET | Personalized catalog and full previews |
| `/api/challenges`, `/api/challenges/{id}` | POST, PUT, DELETE | Admin playable challenge management |
| `/api/challenges/{id}/attempts` | POST | Validate, score, and save an attempt |
| `/api/progress` | GET | Saved XP, rank, best results, unlocks, and skills |

All content and gameplay endpoints require a bearer token. Content writes
require the backend's admin role; a UI tab alone grants no access. Usernames,
recipe titles, ingredient names, units, quantities, and servings have bounds
and are validated after applicable whitespace normalization. Challenge content
checks ingredient/step uniqueness, ordered step numbers, known targets, usable
station/technique pairs, cooking times/heat, and a final Serve step.

The admin desktop uses structured forms rather than raw challenge JSON. It
loads, creates, edits, and deletes both content types asynchronously. Deleting
a challenge removes its attempts and per-challenge best records while keeping
earned XP; deleting a linked recipe leaves the challenge available.

## Verification

See [setup and test commands](frontend_setup.md). Coverage includes API requests
against fresh SQLite databases, scoring regressions, local/HTTP client behavior,
real Alembic upgrade/downgrade checks, admin form/CRUD checks, painted cooking
gestures, responsive loading, safe shutdown, retries, and server result display.
PostgreSQL acceptance tests use disposable schemas when explicitly configured.
The CI workflow runs the desktop/API suites on Windows and Linux and the
PostgreSQL checks against a separate service. Coverage XML is uploaded as an
artifact for each desktop test platform.
