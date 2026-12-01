"""Pointer gestures for kitchen tools."""

from math import atan2, pi, tau


class BowlMotion:
    def __init__(self, rect, turns):
        self.rect = rect
        self.goal = turns * tau
        self.travel = 0.0
        self.angle = None

    @property
    def progress(self):
        return min(1.0, abs(self.travel) / self.goal)

    def follow(self, point):
        offset = point - self.rect.center()
        x = offset.x() / (self.rect.width() / 2)
        y = offset.y() / (self.rect.height() / 2)
        radius_squared = x * x + y * y
        if not 0.40 <= radius_squared <= 1.70:
            self.angle = None
            return False
        angle = atan2(y, x)
        if self.angle is not None:
            delta = (angle - self.angle + pi) % tau - pi
            if abs(delta) <= pi / 2:
                self.travel += delta
        self.angle = angle
        return True
