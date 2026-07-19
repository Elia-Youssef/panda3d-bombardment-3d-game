"""Generate deterministic QA screenshots for direct visual inspection.

Run from the Bombardment3DGame folder:

    python -B tests/capture.py

Set CAP_OUT to choose a different output directory. The default is tests/_screens/current.
"""

import os
from pathlib import Path
import sys

from panda3d.core import Filename, WindowProperties


GAME_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = GAME_DIR / "project" if (GAME_DIR / "project").is_dir() else GAME_DIR
sys.path.insert(0, str(PROJECT_DIR))

import main


OUTPUT_DIR = Path(
    os.environ.get("CAP_OUT", str(GAME_DIR / "tests" / "_screens" / "current"))
).resolve()
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

game = main.BombardmentGame()


def render(frames=6):
    for _ in range(frames):
        game.graphicsEngine.renderFrame()
    game.graphicsEngine.syncFrame()


def screenshot(name):
    render()
    path = OUTPUT_DIR / name
    if not game.win.saveScreenshot(Filename.fromOsSpecific(str(path))):
        raise RuntimeError("Unable to save {}".format(path))
    print("saved {}".format(path))


def run_to_end(dt=1.0 / 60.0):
    steps = 0
    while game.projectile is not None and steps < 5000:
        game._update_projectile(dt)
        steps += 1
    if game.projectile is not None:
        raise RuntimeError("Projectile did not resolve")


# Initial state with HUD, cannon, wall, and trajectory.
game.yaw = 0.0
game.pitch = 40.0
game._apply_aim()
game._update_arc()
screenshot("01_initial.png")

# Horizontal and vertical aim changes visibly rebuild the arc.
game.yaw = 38.0
game.pitch = 20.0
game._apply_aim()
game._update_arc()
screenshot("02_aim_right_low.png")

# Charging state with a half-filled power meter and extended preview.
game.reset_round()
game.yaw = 0.0
game.pitch = 35.0
game._apply_aim()
game.on_mouse_down()
game._update_charge(0.4)
game._update_arc()
screenshot("03_charging.png")
public_screenshot = os.environ.get("PUBLIC_SCREENSHOT")
if public_screenshot:
    public_path = Path(public_screenshot).resolve()
    public_path.parent.mkdir(parents=True, exist_ok=True)
    if not game.win.saveScreenshot(Filename.fromOsSpecific(str(public_path))):
        raise RuntimeError("Unable to save {}".format(public_path))
    print("saved {}".format(public_path))
game.on_mouse_up()
game._update_arc()
for _ in range(25):
    game._update_projectile(1.0 / 60.0)
screenshot("04_midflight.png")
run_to_end()

# Deterministic block hit with one missing block and score exactly 1.
game.reset_round()
target = game.blocks[len(game.blocks) // 2]
center = target["center"]
node = main.make_sphere_node(
    "capture_projectile", main.PROJECTILE_RADIUS, main.COLOR_PROJECTILE
)
node_path = game.render.attachNewNode(node)
node_path.setPos(center.x, center.y - 6.0, center.z)
game.projectile = {
    "np": node_path,
    "pos": main.Point3(center.x, center.y - 6.0, center.z),
    "vel": main.Vec3(0.0, 70.0, 0.0),
    "bounces": 0,
}
run_to_end()
screenshot("05_block_hit_score.png")

# Ground bounce captured immediately after vertical velocity reverses.
game.reset_round()
game.yaw = 0.0
game.pitch = 20.0
game._apply_aim()
game._fire(0.0)
for _ in range(4000):
    before = game.projectile["vel"].z
    game._update_projectile(1.0 / 120.0)
    if game.projectile is None:
        raise RuntimeError("Projectile ended before visible bounce")
    if before < 0.0 < game.projectile["vel"].z:
        break
else:
    raise RuntimeError("Ground bounce was not reached")
screenshot("06_ground_bounce.png")

# Zero-score round over serves as the failure state.
game.reset_round()
for _ in range(main.SHOTS_PER_ROUND):
    game._fire(0.5)
    game._end_shot()
screenshot("07_round_over_zero.png")

# Positive-score round over serves as the successful scoring state.
game.reset_round()
game.score = 3
game.shots_left = 0
game._refresh_hud()
game._check_round_over()
screenshot("08_round_over_score.png")

# Restart returns the full initial state.
game.on_restart()
game._update_arc()
screenshot("09_reset.png")

# A smaller supported window keeps anchored HUD elements readable and the scene framed.
properties = WindowProperties()
properties.setSize(960, 540)
game.win.requestProperties(properties)
render(12)
screenshot("10_resized.png")

game.destroy()
print("screenshots written to {}".format(OUTPUT_DIR))
