"""Run the signed-in desktop kitchen from the repository root."""

from pathlib import Path
import sys

def main():
    # The gameplay package lives beside FastAPI under backend/.
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
    if __package__:
        from .login_ui import main as run_frontend
    else:
        from login_ui import main as run_frontend

    return run_frontend()

if __name__ == '__main__':
    raise SystemExit(main())
