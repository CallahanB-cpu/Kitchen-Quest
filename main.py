"""Run the standalone 2D kitchen simulation.

The desktop app's login flow lives in ``frontend.__main__``; this module is the
quick way to launch the kitchen on its own.
"""

from frontend.kitchen.demo import main

if __name__ == '__main__':
    raise SystemExit(main())
