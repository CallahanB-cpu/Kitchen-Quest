## Frontend Setup

## Run the frontend

Start the FastAPI backend from `origin/main` with PostgreSQL and sign in
with a backend account. From the repository root, run
`uv run --locked -m frontend`. The API address defaults to
`http://localhost:8000`. Set `KITCHEN_QUEST_API_URL` to use another server.

After sign-in, the recipe browser displays the lessons returned by
`/api/challenges`. Sign in again to refresh the list. **Open practice kitchen**
launches the built-in veggie stir-fry challenge. The catalog cards are
read-only, and the practice session keeps XP locally for that session.

Run `uv run --locked main.py` to launch the same practice kitchen without
sign-in or a backend.

## Kitchen simulation

The simulation is a painted 2D kitchen. All artwork is drawn with QPainter, so
no image assets are required. Three equipment items double as the station
buttons; hovering one paints a white highlight and clicking it replaces the
kitchen view with that station's screen.

| Station | Equipment | Interaction |
|---|---|---|
| Cutting | Cutting board and knife | Align the knife tip with the guide and click to make five precise cuts. |
| Boiling | Pot on the cooktop | Bring the water to a rolling boil, drag in three portions slowly, and turn the heat off at 100%. |
| Sizzling | Pan on the cooktop | Add the pantry ingredient, then hit FLIP while the moving marker is in the golden zone. Three golden flips finish the dish. |

The pantry shows the ingredients required by the practice challenge.
Each station has safety tips, a progress readout, animated feedback, a completion card, and
**Cook again** / **Back to kitchen** actions. Escape also returns to the
kitchen. Completing all three stations awards 75 XP; replays never award the
same station twice. The kitchen hub updates its step chips, progress bar, XP
total, and the green completion badges on the equipment.

## Tests

The simulation has a headless unittest suite. From the repository root:

```powershell
$env:QT_QPA_PLATFORM='offscreen'
uv run --locked -m unittest discover -s tests -v
```

The tests cover station navigation, cutting precision, pantry choices, boiling safety,
flip timing, and quest XP.

## Frontend layout

- `frontend/__main__.py`: desktop login entry point.
- `frontend/screens/`: sign-in and the authenticated recipe browser.
- `frontend/kitchen/`: 2D kitchen hub, station items, and the painted background.
- `frontend/kitchen/stations/`: the cutting, boiling, and sizzling mini-games.
- `frontend/api_client.py`: shared FastAPI client from the backend branch.
- `tests/`: headless simulation tests.

Keep authorization, challenge validation, scoring, and progress persistence in
the backend. The frontend should not talk directly to PostgreSQL.
