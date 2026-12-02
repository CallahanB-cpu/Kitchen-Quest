# Kitchen Quest Setup Guide

Kitchen Quest has two parts: a backend server (runs in Docker) and the desktop app (runs with Python). Start the backend first, then launch the app.

## What you need

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (open it and wait until it says it is running)
- [Python](https://www.python.org/downloads/) 3.11 to 3.13
- Git

## 1. Get the code

```powershell
git clone https://github.com/Jonathan510T/Kitchen-Quest.git
cd Kitchen-Quest
```

## 2. Create the `.env` file

In the project root (next to `docker-compose.yml`), create a file named `.env`:

```
POSTGRES_PASSWORD=choose-a-password
SECRET_KEY=paste-a-long-random-string
```

- Use letters and numbers only in the password. Symbols such as `@`, `/`, `:` and `$` break the database connection.
- Generate a secret key with:
  ```powershell
  python -c "import secrets; print(secrets.token_urlsafe(32))"
  ```

## 3. Start the backend

```powershell
docker compose up --build
```

The first run takes a few minutes. When you see the server listening on port 8000, open <http://localhost:8000/docs>. If the API documentation loads, the backend is ready.

Leave this terminal open. To run it in the background, use `docker compose up --build -d` instead.

## 4. Install and launch the app

Open a second terminal in the project folder.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:PYTHONPATH = "backend"
python -m frontend.login_ui
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export PYTHONPATH=backend
python -m frontend.login_ui
```

After the first time, you only need to activate the virtual environment, set `PYTHONPATH`, and run the last command.

## 5. Sign in

1. On the **User** tab, click **Create an account**.
2. Choose a username (3-50 characters) and a password (8-128 characters).
3. Sign in with your new account and pick a recipe to start cooking.

## Admin account

Admins are created from the command line, not in the app. With the backend running:

```powershell
docker compose exec api python -m app.create_admin
```

Sign in from the **Admin** tab with that account.

## Stopping and resetting

| Goal | Command |
|---|---|
| Stop the backend (keeps data) | `docker compose down` |
| Start it again | `docker compose up` |
| Stop and delete all data | `docker compose down -v` |

## Troubleshooting

**`docker` is not recognized or "command not found"**
Docker Desktop is not installed, or the terminal was opened before installing it. Install it and restart your terminal.

**`Cannot connect to the Docker daemon`**
Docker Desktop is not running. Open it and wait until it reports the engine is running.

**`set POSTGRES_PASSWORD in .env` or `set SECRET_KEY in .env`**
The `.env` file is missing, is not in the project root, or is missing one of the two values.

**Database password errors after changing `POSTGRES_PASSWORD`**
Postgres keeps the password from the first run. Run `docker compose down -v` to wipe the data, then start again.

**"Cannot reach the Kitchen Quest server"**
The backend is not running, or the address is wrong. Check that <http://localhost:8000/docs> loads.

**"Your session has expired"**
Sign-in tokens last 60 minutes. Sign out and sign back in.