# Frontend setup

The desktop app uses FastAPI for sign-in, the challenge catalog, and saved
results. The `backend` dependency group in `uv.lock` includes the API server
and database libraries. Install `uv` and run the following commands from
the repository root in two PowerShell terminals.

## Start the backend

The existing backend supports SQLite for local development and PostgreSQL for
configured deployments. The SQLite setup below uses a local database file, so
you can test registration, sign-in, and saved recipe progress without running
a separate database server. FastAPI creates the SQLite tables at startup.

The command below generates a fresh signing key in the current PowerShell
session. Keep the generated value private.

Random key temporarily set.
```powershell
$env:DATABASE_URL = 'sqlite:///./backend/kitchen_quest.db'
$env:SECRET_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
uv run --locked --group backend uvicorn --app-dir backend app.main:app --host 127.0.0.1 --port 8000
```

To use PostgreSQL, point `DATABASE_URL` at a PostgreSQL database prepared
for the app. See `backend/.env.example` for the configuration format.

## Start the frontend

Leave the API terminal running and open a second terminal at the repository
root.

```powershell
uv run --locked --group backend -m frontend
```

The frontend uses `http://localhost:8000` by default. If the API runs at another
address, set `KITCHEN_QUEST_API_URL` in the frontend terminal before launching.

## What to demonstrate

1. Start the existing backend separately. Its documentation should be
   available at `http://localhost:8000/docs`. Have an existing normal account and,
   for the Admin tab, an existing admin account ready.
2. Select **User** and sign in with the normal account. The frontend sends
   form-urlencoded credentials to `POST /api/auth/login`, then calls
   `GET /api/auth/me` with the returned bearer token. The signed-in hub shows
   the challenge catalog and saved progress.
3. Sign out and try an incorrect password. The login page should show an error
   and remain open. Repeat on the Admin tab with the normal account: the frontend
   should require the User tab. An admin account must use the Admin tab.
4. To demonstrate a database update **when database work is authorized and the
   existing backend is ready**, choose **Create an account** on the User tab.
   Enter an unused username (3-50 characters) and password (8-128 characters).
   Registration calls the existing `POST /api/auth/register` endpoint; the
   backend owns persistence. After the confirmation, sign in with that account.
   Have the database owner refresh their existing users-table view to show the
   new ID, normalized username, and `user` role. No database browser or direct
   database access is added to the frontend. Creating an account performs a real
   write; normal login only reads account data and issues a token.
5. Stop the backend and attempt a login. A connection error should appear without
   freezing the page. Network calls time out after 10 seconds per request.

**Remember username** stores only the username for each tab in local Qt settings.
Passwords are cleared after success; tokens remain in memory and are dropped on
sign-out or window close. Sign-out ends the local session; the current backend
does not provide a token-revocation endpoint. Password reset is not implemented
by the backend; its link explains that it is unavailable.

## The painted kitchen and scored challenges

- **Cook Recipe** opens the selected challenge in the painted kitchen. Drag
  recipe ingredients from the counter into the current station. The counter
  shows each ingredient's quantity, location, and prep state.
- Choose slice, chop, dice, or mince on the cutting board and follow the knife
  guides. Dicing uses cuts in two directions. At the mixing bowl, drag the
  spoon around the guide to stir or whisk. The pot requires a rolling boil,
  a slow drop, and turning off the heat. For pan cooking, hold over the cookware
  and release in the gold timing zone. Drag the food onto the plate to serve.
- The recipe keeps its clock, results, and backend scoring. Serving submits
  the action history and elapsed time for saved XP and stars.

## Tests without a separate database

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
uv run --locked -m unittest discover -s frontend/tests -v
$env:DATABASE_URL = 'sqlite:///:memory:'
uv run --locked --group backend -m unittest discover -s tests -v
```

HTTP tests use a local fake server and check request encoding, bearer tokens,
backend roles, registration, malformed responses, and connection failures.
UI checks use Qt's offscreen mode and a fake client, covering login, registration,
remembered usernames, safe shutdown during a request, and sign-out. UI checks require PySide6. The backend tests use in-memory SQLite in the
commands above. PostgreSQL acceptance testing uses a separate setup.
