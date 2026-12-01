"""Entry point for the standalone 2D kitchen simulation.

Run with ``python -m frontend.kitchen.demo`` (or ``python main.py``).
The full application starts at the login screen in ``frontend.__main__``.
"""

import sys

from PySide6.QtWidgets import QApplication

from .window import KitchenWindow

# Backwards-compatible name for the old demo entry class.
Main = KitchenWindow


def main():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName('Kitchen Quest')
    window = KitchenWindow()
    window.show()
    return app.exec()
