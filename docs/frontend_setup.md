# Frontend and backend setup

Use Python 3.11+ and uv. Run commands from the repository root in PowerShell.
`uv.lock` is the installation source for the desktop, backend, and test dependencies.
The pip requirements files list the same direct runtime versions; the backend
requirements no longer require the Unix-only uvloop package on Windows.

## Install and migrate

```powershell
uv sync --locked --group backend --group dev
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:DATABASE_URL = 'sqlite:///./backend/kitchen_quest.db'
$env:SECRET_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
uv run --locked --group backend python -m alembic -c backend/alembic.ini upgrade head
```

Run migrations before starting the API, including when upgrading an existing
SQLite installation. Importing the API no longer creates or silently changes
schema. The latest migration adds stored attempt results, submission deduplication,
and a marker preventing deleted default challenges from being seeded again.
Existing accounts, attempts, and XP are preserved. Back up an existing database
before upgrading it.
The migration chain can also adopt the previous unversioned schema created by
the old API's `create_all()` startup behavior.

For PostgreSQL, set `DATABASE_URL` to a `postgresql+psycopg://` connection URL
for the application database and run the same migration command. The connection
must have permission to create/alter the app tables. See `backend/.env.example`.
Use a persistent, private signing key for a configured deployment; changing it
invalidates existing access tokens. Keep that key outside source control.

## Start the API

Leave the database and signing-key variables set in the API terminal:

```powershell
uv run --locked --group backend uvicorn --app-dir backend app.main:app --host 127.0.0.1 --port 8000
```

API documentation is at `http://127.0.0.1:8000/docs`. The initial catalog is seeded
once on its first request. Deleting content through the administrator UI does not
bring it back on the next refresh.

## Start the desktop app

In a second terminal at the repository root:

```powershell
uv run --locked --group backend -m frontend
```

The desktop uses `http://localhost:8000`. Set `KITCHEN_QUEST_API_URL` before
launching if the API runs elsewhere. Register a normal account with **Create an
account**, then sign in on the User tab. Usernames are trimmed, lowercased, and
validated after normalization; passwords are 8-128 characters.

Create an administrator from the API terminal:

```powershell
uv run --locked --group backend python -m app.create_admin
```

Use the Admin tab to sign in. Administrators open the content-management screen,
with separate Challenges and Recipes tabs. Create/edit forms accept ingredients,
quantities, instructions, and, for challenges, ordered techniques, target
ingredients, heat, and duration. Challenge steps must end with Serve. Deleting a
challenge removes its attempts and best-star records; previously earned XP is
kept. Deleting a linked recipe leaves the playable challenge intact.

## Play and saved results

Search, filter by difficulty, sort, or preview a recipe before cooking. Locked
recipes remain previewable; their buttons show the required chef level.
Beginner recipes unlock at level 1, Intermediate at level 2, and Advanced at
level 3. The server enforces these requirements when saving attempts. The hub
shows the skills taught by unlocked recipes, saved best stars, dashboard totals,
and achievements derived from those saved best results.

Drag recipe ingredients to the work surface. Follow the knife guides to cut,
trace circles to stir/whisk, lower food slowly into boiling water, and release
pan cooking in the gold timing zone. Steps requiring several ingredients stay
open until every target is prepared. Plate the food, add seasonings, turn off
the stove, and serve.

Catalog loads, recipe loads, admin operations, and attempt saves run off the Qt
UI thread. The result dialog shows the server's score, XP total, and level-up
state after a successful save. If saving fails, the stopped dish stays open and
**Retry saving result** sends the same evidence again. A retry retrieves the
original saved result without awarding extra XP. Leaving an unsaved dish asks
whether to discard it. Closing during a request waits for that request to finish.

**Remember username** stores only the username per role in Qt settings. Passwords
are cleared after successful sign-in. Tokens stay in memory and are dropped on
sign-out/close. Password reset and server-side token revocation remain outside
the current backend; the reset link explains its availability.

## Run checks

The standard checks use disposable SQLite databases, fake HTTP services, and
Qt offscreen mode. They do not use an existing application database.

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
$env:DATABASE_URL = 'sqlite:///:memory:'
$env:QT_QPA_PLATFORM = 'offscreen'
uv run --locked --group backend --group dev python -m unittest discover -s tests -v
uv run --locked --group backend --group dev python -m unittest discover -s frontend/tests -v
```

The PostgreSQL cases skip unless a test connection is supplied. To run them,
use a separate PostgreSQL test database whose account can create schemas:

```powershell
$env:KITCHEN_QUEST_TEST_DATABASE_URL = 'postgresql+psycopg://test_user:test_password@127.0.0.1:5432/kitchen_quest_test'
uv run --locked --group backend --group dev python -m unittest tests.test_postgres -v
```

Each PostgreSQL check creates and drops its own `kitchen_quest_test_*` schema.
The suite runs actual migrations, HTTP authentication/authorization, content
CRUD, scoring, retries, and persistence. It also checks upgrades from the
previous release and reverses/reapplies the latest migration while preserving
saved progress. GitHub Actions provides a disposable PostgreSQL service for
these checks and runs the remaining suites on both Windows and Linux.
