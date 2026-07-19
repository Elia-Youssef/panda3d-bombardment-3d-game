"""Deterministic offscreen behavior suite for Bombardment3DGame.

Run from the Bombardment3DGame folder:

    python -B tests/test_logic.py
"""

import ast
import math
from pathlib import Path
import sys

from panda3d.core import GeomVertexReader, Point3, Vec3, Vec4, loadPrcFileData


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
WORKSPACE_LAYOUT = (GAME_DIR / "project").is_dir()
PROJECT_DIR = GAME_DIR / "project" if WORKSPACE_LAYOUT else GAME_DIR
sys.path.insert(0, str(PROJECT_DIR))

import main


game = main.BombardmentGame()
results = []


def check(name, condition):
    passed = bool(condition)
    results.append((name, passed))
    print("{} - {}".format("PASS" if passed else "FAIL", name))


def close_projectile():
    if game.projectile is not None:
        game.projectile["np"].removeNode()
        game.projectile = None


def clear_blocks():
    for block in game.blocks:
        block["np"].removeNode()
    game.blocks = []


def run_shot_to_end(dt=1.0 / 60.0, max_steps=5000):
    steps = 0
    while game.projectile is not None and steps < max_steps:
        game._update_projectile(dt)
        steps += 1
    return steps


def runtime_counts():
    from direct.interval.IntervalGlobal import ivalMgr

    return {
        "tasks": len(game.taskMgr.getTasks()),
        "events": tuple(sorted(game.getAllAccepting())),
        "render_nodes": game.render.findAllMatches("**").getNumPaths(),
        "ui_nodes": game.aspect2d.findAllMatches("**").getNumPaths(),
        "intervals": ivalMgr.getNumIntervals(),
        "collision_nodes": game.render.findAllMatches("**/+CollisionNode").getNumPaths(),
    }


def inject_shot(start, velocity, name="test_projectile"):
    node = main.make_sphere_node(
        name, main.PROJECTILE_RADIUS, main.COLOR_PROJECTILE
    )
    node_path = game.render.attachNewNode(node)
    node_path.setPos(start)
    game.projectile = {
        "np": node_path,
        "pos": Point3(start),
        "vel": Vec3(velocity),
        "bounces": 0,
    }


class FakeMouse:
    def __init__(self, x, y):
        self.x = x
        self.y = y

    def hasMouse(self):
        return True

    def getMouseX(self):
        return self.x

    def getMouseY(self):
        return self.y


BLOCK_COUNT = main.WALL_ROWS * main.WALL_COLS

# Initial state and fixed camera.
check("initial shots are 10", game.shots_left == 10)
check("initial score is 0", game.score == 0)
check("initial wall has 24 blocks", len(game.blocks) == BLOCK_COUNT)
check("round starts active", game.round_over is False)
camera_position = Point3(game.cam.getPos())
camera_hpr = Vec3(game.cam.getHpr())
check("camera starts at configured position", camera_position.almostEqual(main.Point3(*main.CAM_POS)))

# Power mapping clamps invalid values and remains strictly monotonic.
check("negative power clamps to minimum speed", main.power_to_speed(-5.0) == main.SPEED_MIN)
check("power above one clamps to maximum speed", main.power_to_speed(4.0) == main.SPEED_MAX)
check("more power produces more speed", main.power_to_speed(0.2) < main.power_to_speed(0.85))

color_node = main.make_box_node("color_probe", (1.0, 1.0, 1.0), main.COLOR_BLOCK_A)
color_reader = GeomVertexReader(color_node.getGeom(0).getVertexData(), "color")
check(
    "procedural vertex colors preserve RGBA channel order",
    color_reader.getData4f().almostEqual(Vec4(*main.COLOR_BLOCK_A), 1e-6),
)

# Mouse coordinates exercise the real aim-update path in both axes.
watcher = game.mouseWatcherNode
game.mouseWatcherNode = FakeMouse(1.0, 1.0)
game._update_aim()
right_yaw = game.yaw
high_pitch = game.pitch
_, right_direction = game._muzzle_pos_dir()
game.mouseWatcherNode = FakeMouse(-1.0, -1.0)
game._update_aim()
left_yaw = game.yaw
low_pitch = game.pitch
_, left_direction = game._muzzle_pos_dir()
game.mouseWatcherNode = watcher
check("mouse right increases yaw", right_yaw == main.YAW_MAX and right_direction.x > 0.0)
check("mouse left decreases yaw", left_yaw == main.YAW_MIN and left_direction.x < 0.0)
check("mouse up increases elevation", high_pitch == main.PITCH_MAX)
check("mouse down decreases elevation", low_pitch == main.PITCH_MIN)

# The trajectory preview updates with aim and charge, and higher power extends it.
game.reset_round()
game.yaw = -20.0
game.pitch = 35.0
game._apply_aim()
game.charge = 0.0
game._update_arc()
arc_key_low = game._arc_key
arc_low = game.arc_line
start, direction = game._muzzle_pos_dir()
low_points = main.trajectory_points(start, direction, main.power_to_speed(0.0))
game.yaw = 20.0
game.charge = 1.0
game._apply_aim()
game._update_arc()
high_points = main.trajectory_points(
    *game._muzzle_pos_dir(), main.power_to_speed(1.0)
)
check("trajectory arc is visible before firing", game.arc_line is not None)
check("trajectory arc rebuilds when aim and charge change", game._arc_key != arc_key_low and game.arc_line != arc_low)
check("higher power preview travels farther", high_points[-1].y > low_points[-1].y)

# Registered mouse events charge, display the meter, release, and consume one shot.
game.reset_round()
game.messenger.send("mouse1")
check("mouse-down event begins charging", game.charging is True)
check("power meter appears while charging", not game.power_bar.isHidden() and not game.power_label.isHidden())
game._update_charge(0.4)
check("power meter fills with elapsed time", math.isclose(game.charge, 0.5, abs_tol=1e-9) and math.isclose(game.power_bar["value"], 50.0, abs_tol=1e-9))
game.messenger.send("mouse1-up")
check("mouse-up event fires one projectile", game.projectile is not None and game.shots_left == 9)
check("power meter hides after release", game.power_bar.isHidden() and game.power_label.isHidden())
close_projectile()

# Fire is defensively guarded and invalid power is bounded.
game.reset_round()
check("first guarded fire succeeds", game._fire(-2.0) is True)
first_projectile = game.projectile["np"]
check("invalid low power uses minimum speed", math.isclose(game.projectile["vel"].length(), main.SPEED_MIN, rel_tol=1e-6))
check("fire decrements exactly once", game.shots_left == 9)
check("second fire while projectile lives is rejected", game._fire(1.0) is False and game.projectile["np"] == first_projectile and game.shots_left == 9)
close_projectile()
game.shots_left = 0
check("fire with no shots is rejected", game._fire(0.5) is False and game.projectile is None and game.shots_left == 0)

# Flight rises, falls, and remains frame-rate stable through fixed physics substeps.
def position_after_one_second(frame_dt):
    game.reset_round()
    clear_blocks()
    game.yaw = 0.0
    game.pitch = 45.0
    game._apply_aim()
    game._fire(0.75)
    frame_count = round(1.0 / frame_dt)
    for _ in range(frame_count):
        game._update_projectile(frame_dt)
    return Point3(game.projectile["pos"])


positions = [position_after_one_second(1.0 / rate) for rate in (30, 60, 120)]
check("projectile position is stable at 30, 60, and 120 FPS", positions[0].almostEqual(positions[1], 1e-5) and positions[1].almostEqual(positions[2], 1e-5))

game.reset_round()
clear_blocks()
game.yaw = 0.0
game.pitch = 45.0
game._apply_aim()
game._fire(1.0)
rose = False
fell = False
previous_z = game.projectile["pos"].z
for _ in range(600):
    if game.projectile is None:
        break
    game._update_projectile(1.0 / 60.0)
    if game.projectile is not None:
        current_z = game.projectile["pos"].z
        rose = rose or current_z > previous_z + 1e-6
        fell = fell or (rose and current_z < previous_z - 1e-6)
        previous_z = current_z
check("trajectory visibly rises then falls", rose and fell)

# Ground bounce reflects downward velocity and never sinks below the sphere radius.
game.reset_round()
clear_blocks()
game.yaw = 0.0
game.pitch = 30.0
game._apply_aim()
game._fire(0.9)
bounced = False
below_ground = False
for _ in range(4000):
    if game.projectile is None:
        break
    vertical_before = game.projectile["vel"].z
    game._update_projectile(1.0 / 60.0)
    if game.projectile is not None:
        below_ground = below_ground or game.projectile["pos"].z < main.PROJECTILE_RADIUS - 1e-6
        bounced = bounced or (vertical_before < 0.0 < game.projectile["vel"].z)
check("projectile bounces from the ground", bounced)
check("projectile never sinks below ground", not below_ground)

# Precise swept collision removes the intended earliest block and scores once.
game.reset_round()
target = game.blocks[len(game.blocks) // 2]
target_center = target["center"]
inject_shot(
    Point3(target_center.x, target_center.y - 6.0, target_center.z),
    Vec3(0.0, 70.0, 0.0),
)
starting_blocks = len(game.blocks)
run_shot_to_end(1.0 / 60.0, 60)
check("hit removes the intended block", target not in game.blocks)
check("hit removes exactly one block", len(game.blocks) == starting_blocks - 1)
check("hit adds exactly one point", game.score == 1)
check("shot ends after one block hit", game.projectile is None)

game.reset_round()
target = game.blocks[len(game.blocks) // 2]
target_center = target["center"]
inject_shot(
    Point3(target_center.x, target_center.y - 20.0, target_center.z),
    Vec3(0.0, 5000.0, 0.0),
    "fast_projectile",
)
starting_blocks = len(game.blocks)
game._update_projectile(0.04)
check("very fast shot cannot tunnel through a block", target not in game.blocks and len(game.blocks) == starting_blocks - 1)
check("very fast shot still scores exactly once", game.score == 1 and game.projectile is None)

miss_fraction = main.swept_sphere_aabb_fraction(
    Point3(-10.0, 3.2, 0.0), Point3(10.0, 3.2, 0.0), Point3(0.0), 2.0, 1.0
)
corner_fraction = main.swept_sphere_aabb_fraction(
    Point3(-10.0, 2.5, 0.0), Point3(10.0, 2.5, 0.0), Point3(0.0), 2.0, 1.0
)
check("swept collision rejects a near-corner miss", miss_fraction is None)
check("swept collision detects a near-corner hit", corner_fraction is not None)

# Ten shots reach zero, wait for the tenth outcome, and show exact final text.
game.reset_round()
clear_blocks()
for shot_index in range(10):
    check("shot {} fires".format(shot_index + 1), game._fire(0.5) is True)
    if shot_index == 9:
        check("round waits for tenth projectile to resolve", game.shots_left == 0 and game.round_over is False)
    game._end_shot()
check("round ends after exactly ten resolved shots", game.round_over is True and game.shots_left == 0)
check("round-over message uses exact text and final score", game.round_over_text.getText() == "Round Over\nFinal Score: 0\nClick Restart to play again")
check("round-over message is visible", not game.round_over_text.isHidden())
check("round-over contrast panel is visible", not game.round_panel.isHidden())

# A positive score is retained in the final-score display.
game.reset_round()
game.score = 3
game.shots_left = 0
game._check_round_over()
check("round-over display reports the current positive score", "Final Score: 3" in game.round_over_text.getText())

# Reset is idempotent and clears every transient without growing runtime resources.
game.reset_round()
baseline_counts = runtime_counts()
for _ in range(50):
    game._update_arc()
    game.on_mouse_down()
    game._update_charge(0.1)
    game._fire(0.6)
    game.score = 9
    game.cannon.setPos(4.0, 5.0, 6.0)
    game.reset_round()
check("50 repeated resets preserve runtime resource counts", runtime_counts() == baseline_counts)
check("reset restores score, shots, wall, and active state", game.score == 0 and game.shots_left == 10 and len(game.blocks) == BLOCK_COUNT and game.round_over is False)
check("reset restores cannon position", game.cannon.getPos().almostEqual(main.CANNON_POS))
check("reset restores cannon aim", game.yaw == main.YAW_START and game.pitch == main.PITCH_START)
check("reset clears projectile, arc, and charge", game.projectile is None and game.arc_line is None and game.charging is False and game.charge == 0.0)
check("reset hides transient HUD", game.round_panel.isHidden() and game.round_over_text.isHidden() and game.power_bar.isHidden() and game.power_label.isHidden())
check("camera stays fixed through gameplay and resets", game.cam.getPos().almostEqual(camera_position) and game.cam.getHpr().almostEqual(camera_hpr))

# Static project integrity: parse every Python file, keep exact entry guard, and load no assets.
python_files = sorted(PROJECT_DIR.glob("*.py")) + sorted(
    (GAME_DIR / "tests").glob("*.py")
)
parse_ok = True
for python_file in python_files:
    try:
        ast.parse(python_file.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeError):
        parse_ok = False
check("all shipped and test Python files parse as UTF-8", parse_ok)

source = (PROJECT_DIR / "main.py").read_text(encoding="utf-8")
source_tree = ast.parse(source)
has_protected_main = any(
    isinstance(node, ast.If)
    and isinstance(node.test, ast.Compare)
    and isinstance(node.test.left, ast.Name)
    and node.test.left.id == "__name__"
    and any(isinstance(comparator, ast.Constant) and comparator.value == "__main__" for comparator in node.test.comparators)
    for node in source_tree.body
)
check("main.py has a protected entry point", has_protected_main)
check("main.py exposes a main function", callable(main.main))
check("source has no broad exception handlers", not any(isinstance(node, ast.ExceptHandler) and (node.type is None or isinstance(node.type, ast.Name) and node.type.id in {"Exception", "BaseException"}) for node in ast.walk(source_tree)))
check("source contains no runtime asset loaders", all(name not in source for name in ("loadModel", "loadTexture", "loadSfx", "loadMusic", "loadFont")))

required_project_files = {
    ".gitignore",
    "Config.prc",
    "README.md",
    "ballistics.py",
    "geometry.py",
    "main.py",
    "requirements.txt",
    "test_all.py",
    "docs",
}
generated_root_names = {
    ".coverage",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "__pycache__",
    "build",
    "dist",
    "htmlcov",
    "venv",
}
actual_project_files = {
    path.name
    for path in PROJECT_DIR.iterdir()
    if path.name not in generated_root_names and not path.name.endswith(".egg-info")
}
if WORKSPACE_LAYOUT:
    inventory_ok = actual_project_files == required_project_files
else:
    allowed_standalone_files = required_project_files | {
        ".git",
        ".github",
        ".ruff.toml",
        "LICENSE",
        "LICENSE.md",
        "LICENSE.txt",
        "pyproject.toml",
        "ruff.toml",
        "setup.cfg",
        "tests",
        "tox.ini",
    }
    inventory_ok = (
        required_project_files | {"tests"}
    ) <= actual_project_files <= allowed_standalone_files
check("project contains only intended public source files", inventory_ok)

text_files = [path for path in GAME_DIR.rglob("*") if path.is_file() and (path.suffix.lower() in {".py", ".md", ".txt", ".prc", ".csv"} or path.name == ".gitignore")]
text_hygiene_ok = True
for text_file in text_files:
    data = text_file.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        text_hygiene_ok = False
        continue
    if data.startswith(b"\xef\xbb\xbf") or any(character in text for character in ("\u2014", "\u00a0", "\u200b", "\u00ad")):
        text_hygiene_ok = False
check("authored and supplied text passes encoding hygiene", text_hygiene_ok)

passed = sum(1 for _, ok in results if ok)
total = len(results)
print("\n{} / {} checks passed".format(passed, total))
game.destroy()
sys.exit(0 if passed == total else 1)
