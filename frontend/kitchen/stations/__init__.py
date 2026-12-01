"""Playable cooking stations."""

from .base import StationScreen, StationScene
from .boiling import BoilingScene
from .cutting import CuttingScene
from .mixing import MixingScene
from .sizzling import SizzlingScene

SCENE_CLASSES = {
    'cutting': CuttingScene,
    'mixing': MixingScene,
    'boiling': BoilingScene,
    'sizzling': SizzlingScene,
}

__all__ = ['StationScreen', 'StationScene', 'SCENE_CLASSES',
           'CuttingScene', 'BoilingScene', 'SizzlingScene', 'MixingScene']
