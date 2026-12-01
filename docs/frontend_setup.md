# Frontend setup

The desktop app uses the FastAPI backend for sign-in, the challenge catalog,
and saved challenge results. Run the backend separately with PostgreSQL and
create accounts through its existing registration or administration flow.

## Install and run (PowerShell)

From the repository root:

```powershell
uv run --locked -m frontend
```

The address defaults to `http://localhost:8000`, so the environment variable is
optional for local development. Set it before launching if the backend runs on
another address.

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
- **Open 2D practice kitchen** launches the veggie stir-fry lesson. Its pantry
  lets you swap ingredients, and the cutting, mixing, boiling, and sizzling
  stations award practice XP for the session.

For standalone practice without sign-in, run `uv run --locked main.py`.

## Checks without a database

```powershell
$env:PYTHONPATH = (Resolve-Path backend).Path
uv run --locked -m unittest discover -s frontend/tests -v
uv run --locked -m unittest tests.test_kitchen_simulation -v
```

HTTP tests use a local fake server and check request encoding, bearer tokens,
backend roles, registration, malformed responses, and connection failures.
UI checks use Qt's offscreen mode and a fake client, covering login, registration,
remembered usernames, safe shutdown during a request, and sign-out. UI checks are
skipped if PySide6 is not installed. No tests connect to PostgreSQL or create real
accounts. Real backend/database acceptance testing remains a separate step.
