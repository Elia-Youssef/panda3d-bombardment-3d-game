"""Construct, render, reset, and destroy the real game through an offscreen window."""

from pathlib import Path
import sys

from panda3d.core import loadPrcFileData


loadPrcFileData(
    "",
    "\n".join(
        (
            "window-type offscreen",
            "audio-library-name null",
            "show-frame-rate-meter false",
            "notify-level error",
            "sync-video false",
        )
    ),
)

GAME_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = GAME_DIR / "project" if (GAME_DIR / "project").is_dir() else GAME_DIR
sys.path.insert(0, str(PROJECT_DIR))

import main


game = main.BombardmentGame()
for _ in range(5):
    game.graphicsEngine.renderFrame()
assert game.win is not None
assert game.render is not None
assert len(game.blocks) == main.WALL_ROWS * main.WALL_COLS
game._update_arc()
assert game.arc_line is not None
game.reset_round()
assert game.projectile is None
game.destroy()
print("PASS - offscreen startup, render, reset, and clean destroy")
