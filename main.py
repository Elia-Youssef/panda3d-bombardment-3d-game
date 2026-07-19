"""Procedural Panda3D cannon game with deterministic, delta-time ballistics."""

import os

from panda3d.core import (
    loadPrcFile,
    loadPrcFileData,
    Filename,
    ClockObject,
    Vec3,
    Point3,
    CardMaker,
    LineSegs,
    TextNode,
    AntialiasAttrib,
)

_HERE = os.path.dirname(os.path.abspath(__file__))
_PRC = os.path.join(_HERE, "Config.prc")
if os.path.exists(_PRC):
    loadPrcFile(Filename.fromOsSpecific(_PRC))

from direct.showbase.ShowBase import ShowBase
from direct.gui.OnscreenText import OnscreenText
from direct.gui.DirectGui import DirectButton, DirectFrame, DirectWaitBar
from direct.gui import DirectGuiGlobals as DGG

from ballistics import (
    build_trajectory_points,
    clamp,
    launch_speed,
    swept_sphere_aabb_fraction,
)
from geometry import make_box_node, make_cylinder_node, make_sphere_node

WINDOW_TITLE = "3D Bombardment Game"
WIN_SIZE = (1280, 720)
BACKGROUND_COLOR = (0.53, 0.81, 0.92, 1.0)

COLOR_GROUND = (0.30, 0.55, 0.28, 1.0)
COLOR_CANNON_BARREL = (0.24, 0.25, 0.28, 1.0)
COLOR_CANNON_MUZZLE = (0.34, 0.36, 0.40, 1.0)
COLOR_CANNON_BASE = (0.16, 0.17, 0.19, 1.0)
COLOR_BLOCK_A = (0.62, 0.33, 0.20, 1.0)
COLOR_BLOCK_B = (0.74, 0.45, 0.28, 1.0)
COLOR_PROJECTILE = (0.97, 0.85, 0.16, 1.0)
COLOR_ARC = (1.0, 1.0, 1.0, 1.0)
COLOR_POWER_BG = (0.12, 0.12, 0.15, 1.0)
COLOR_POWER_FILL = (0.30, 0.80, 0.32, 1.0)


GROUND_HALF = 240.0
ARENA_MAX_DIST = 420.0


CANNON_POS = Point3(0.0, -55.0, 0.0)
BASE_HALF_X = 2.6
BASE_HALF_Y = 3.2
BASE_HEIGHT = 3.0
PIVOT_HEIGHT = 3.2
BARREL_RADIUS = 1.0
BARREL_LENGTH = 7.0
MUZZLE_RADIUS = 1.4
YAW_START = 0.0
PITCH_START = 40.0
YAW_MIN = -50.0
YAW_MAX = 50.0
PITCH_MIN = 12.0
PITCH_MAX = 72.0


GRAVITY = 32.0
SPEED_MIN = 56.0
SPEED_MAX = 98.0
PROJECTILE_RADIUS = 1.1
RESTITUTION = 0.5
GROUND_FRICTION = 0.72
REST_SPEED = 8.0
MAX_BOUNCES = 8
PHYSICS_STEP = 1.0 / 120.0
MAX_FRAME_DT = 0.25


CHARGE_RATE = 1.25
CHARGE_MAX = 1.0


ARC_MAX_T = 4.5
ARC_DRAW_DT = 0.05
ARC_THICKNESS = 3.0


BLOCK_SIZE = 4.0
WALL_COLS = 6
WALL_ROWS = 4
WALL_GAP = 0.2
WALL_ORIGIN = Point3(0.0, 70.0, 0.0)


SHOTS_PER_ROUND = 10


CAM_POS = (58.0, -118.0, 52.0)
CAM_LOOK = (0.0, 12.0, 9.0)
CAM_FOV = 60.0


def power_to_speed(power):
    return launch_speed(power, SPEED_MIN, SPEED_MAX, CHARGE_MAX)


def trajectory_points(start, direction, speed):
    return build_trajectory_points(
        start,
        direction,
        speed,
        GRAVITY,
        PHYSICS_STEP,
        ARC_MAX_T,
        ARC_DRAW_DT,
        PROJECTILE_RADIUS,
    )


class BombardmentGame(ShowBase):
    def __init__(self):

        loadPrcFileData("", "window-title {}".format(WINDOW_TITLE))
        loadPrcFileData("", "win-size {} {}".format(WIN_SIZE[0], WIN_SIZE[1]))
        super().__init__()

        self.clock = ClockObject.getGlobalClock()
        self.disableMouse()
        self.setBackgroundColor(*BACKGROUND_COLOR)
        self.render.setAntialias(AntialiasAttrib.MAuto)

        self.blocks = []
        self.projectile = None
        self.arc_line = None
        self._arc_key = None
        self.score = 0
        self.shots_left = SHOTS_PER_ROUND
        self.round_over = False
        self.charging = False
        self.charge = 0.0
        self.over_restart = False
        self.yaw = YAW_START
        self.pitch = PITCH_START

        self._build_ground()
        self._build_cannon()
        self._build_hud()
        self._setup_camera()
        self._setup_input()

        self.reset_round()

        self.taskMgr.add(self._update, "bombard-update")

    def _build_ground(self):
        cm = CardMaker("ground")
        cm.setFrame(-GROUND_HALF, GROUND_HALF, -GROUND_HALF, GROUND_HALF)
        self.ground = self.render.attachNewNode(cm.generate())
        self.ground.setP(-90.0)
        self.ground.setColor(*COLOR_GROUND)
        self.ground.setTwoSided(True)

    def _build_cannon(self):
        self.cannon = self.render.attachNewNode("cannon")
        self.cannon.setPos(CANNON_POS)

        base_np = self.cannon.attachNewNode(
            make_box_node(
                "cannon_base",
                (BASE_HALF_X, BASE_HALF_Y, BASE_HEIGHT * 0.5),
                COLOR_CANNON_BASE,
            )
        )
        base_np.setPos(0.0, 0.0, BASE_HEIGHT * 0.5)
        base_np.setTwoSided(True)

        self.cannon_yaw = self.cannon.attachNewNode("cannon_yaw")
        self.cannon_yaw.setPos(0.0, 0.0, PIVOT_HEIGHT)
        self.cannon_pitch = self.cannon_yaw.attachNewNode("cannon_pitch")

        barrel_np = self.cannon_pitch.attachNewNode(
            make_cylinder_node(
                "barrel", BARREL_RADIUS, BARREL_LENGTH, COLOR_CANNON_BARREL
            )
        )
        barrel_np.setTwoSided(True)

        muzzle_np = self.cannon_pitch.attachNewNode(
            make_sphere_node("muzzle", MUZZLE_RADIUS, COLOR_CANNON_MUZZLE)
        )
        muzzle_np.setPos(0.0, BARREL_LENGTH, 0.0)
        muzzle_np.setTwoSided(True)

        self.muzzle_np = self.cannon_pitch.attachNewNode("muzzle_marker")
        self.muzzle_np.setPos(0.0, BARREL_LENGTH + MUZZLE_RADIUS, 0.0)

    def _build_target(self):
        half = BLOCK_SIZE * 0.5
        step = BLOCK_SIZE + WALL_GAP
        for row in range(WALL_ROWS):
            for col in range(WALL_COLS):
                x = (col - (WALL_COLS - 1) * 0.5) * step + WALL_ORIGIN.x
                z = half + row * step
                y = WALL_ORIGIN.y
                color = COLOR_BLOCK_A if (row + col) % 2 == 0 else COLOR_BLOCK_B
                node = make_box_node("block", (half, half, half), color)
                np = self.render.attachNewNode(node)
                np.setPos(x, y, z)
                np.setTwoSided(True)
                self.blocks.append({"np": np, "center": Point3(x, y, z), "half": half})

    def _setup_camera(self):
        self.cam.setPos(*CAM_POS)
        self.cam.lookAt(*CAM_LOOK)
        self.camLens.setFov(CAM_FOV)

    def _build_hud(self):
        self.score_text = OnscreenText(
            text="Score: 0",
            parent=self.a2dTopLeft,
            align=TextNode.ALeft,
            pos=(0.08, -0.12),
            scale=0.07,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.6),
            mayChange=True,
        )
        self.shots_text = OnscreenText(
            text="Shots Left: {}".format(SHOTS_PER_ROUND),
            parent=self.a2dTopLeft,
            align=TextNode.ALeft,
            pos=(0.08, -0.22),
            scale=0.07,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.6),
            mayChange=True,
        )

        self.restart_btn = DirectButton(
            parent=self.a2dTopRight,
            text="Restart",
            text_scale=0.7,
            scale=0.08,
            pos=(-0.42, 0, -0.14),
            pad=(0.35, 0.22),
            command=self.on_restart,
        )
        self.restart_btn.bind(DGG.WITHIN, self._set_over_restart, [True])
        self.restart_btn.bind(DGG.WITHOUT, self._set_over_restart, [False])

        self.round_panel = DirectFrame(
            parent=self.aspect2d,
            frameColor=(0.02, 0.03, 0.05, 0.78),
            frameSize=(-0.78, 0.78, -0.38, 0.38),
            pos=(0.0, 0.0, 0.08),
        )
        self.round_panel.setBin("fixed", 20)
        self.round_panel.setDepthTest(False)
        self.round_panel.setDepthWrite(False)

        self.round_over_text = OnscreenText(
            text="",
            parent=self.round_panel,
            align=TextNode.ACenter,
            pos=(0.0, 0.13),
            scale=0.10,
            fg=(1.0, 0.85, 0.2, 1.0),
            shadow=(0, 0, 0, 0.7),
            mayChange=True,
        )
        self.round_over_text.setBin("fixed", 21)
        self.round_over_text.setDepthTest(False)
        self.round_over_text.setDepthWrite(False)
        self.round_panel.hide()
        self.round_over_text.hide()

        self.power_label = OnscreenText(
            text="Power",
            parent=self.a2dBottomCenter,
            align=TextNode.ACenter,
            pos=(0.0, 0.28),
            scale=0.055,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.6),
        )
        self.power_label.hide()
        self.power_bar = DirectWaitBar(
            parent=self.a2dBottomCenter,
            value=0,
            range=100,
            pos=(0.0, 0.0, 0.2),
            scale=(0.5, 1.0, 0.12),
            frameColor=COLOR_POWER_BG,
            barColor=COLOR_POWER_FILL,
            frameSize=(-1.0, 1.0, -0.12, 0.12),
        )
        self.power_bar.hide()

        self.controls_text = OnscreenText(
            text="Move mouse to aim   |   Hold Left Mouse to charge   |   Release to fire",
            parent=self.a2dBottomCenter,
            align=TextNode.ACenter,
            pos=(0.0, 0.06),
            scale=0.045,
            fg=(1, 1, 1, 1),
            shadow=(0, 0, 0, 0.6),
        )

    def _set_over_restart(self, value, event=None):

        self.over_restart = value

    def _refresh_hud(self):
        self.score_text.setText("Score: {}".format(self.score))
        self.shots_text.setText("Shots Left: {}".format(self.shots_left))

    def _setup_input(self):
        self.accept("mouse1", self.on_mouse_down)
        self.accept("mouse1-up", self.on_mouse_up)
        self.accept("escape", self.userExit)

    def on_mouse_down(self):
        if self.round_over or self.over_restart:
            return
        if self.projectile is not None or self.shots_left <= 0:
            return
        self.charging = True
        self.charge = 0.0
        self.power_bar["value"] = 0
        self.power_bar.show()
        self.power_label.show()

    def on_mouse_up(self):
        if not self.charging:
            return
        self.charging = False
        self.power_bar.hide()
        self.power_label.hide()
        if self.round_over or self.shots_left <= 0 or self.projectile is not None:
            self.charge = 0.0
            return
        self._fire(self.charge)
        self.charge = 0.0

    def on_restart(self):
        self.reset_round()

    def reset_round(self):
        for blk in self.blocks:
            blk["np"].removeNode()
        self.blocks = []
        self._build_target()

        if self.projectile is not None:
            self.projectile["np"].removeNode()
            self.projectile = None
        if self.arc_line is not None:
            self.arc_line.removeNode()
            self.arc_line = None
        self._arc_key = None

        self.score = 0
        self.shots_left = SHOTS_PER_ROUND
        self.round_over = False
        self.charging = False
        self.charge = 0.0
        self.yaw = YAW_START
        self.pitch = PITCH_START
        self.cannon.setPos(CANNON_POS)
        self._apply_aim()

        self.round_over_text.setText("")
        self.round_panel.hide()
        self.round_over_text.hide()
        self.power_bar["value"] = 0
        self.power_bar.hide()
        self.power_label.hide()
        self._refresh_hud()

    def _muzzle_pos_dir(self):
        start = self.muzzle_np.getPos(self.render)
        direction = self.render.getRelativeVector(self.cannon_pitch, Vec3(0, 1, 0))
        direction.normalize()
        return start, direction

    def _fire(self, power):
        if self.round_over or self.projectile is not None or self.shots_left <= 0:
            return False
        speed = power_to_speed(power)
        start, direction = self._muzzle_pos_dir()
        vel = Vec3(direction) * speed
        node = make_sphere_node("projectile", PROJECTILE_RADIUS, COLOR_PROJECTILE)
        np = self.render.attachNewNode(node)
        np.setTwoSided(True)
        np.setPos(start)
        self.projectile = {"np": np, "pos": Point3(start), "vel": vel, "bounces": 0}
        self.shots_left -= 1
        self._refresh_hud()
        return True

    def _end_shot(self):
        if self.projectile is not None:
            self.projectile["np"].removeNode()
            self.projectile = None
        self._check_round_over()

    def _check_round_over(self):
        if (not self.round_over) and self.shots_left <= 0 and self.projectile is None:
            self.round_over = True
            self.round_over_text.setText(
                "Round Over\nFinal Score: {}\nClick Restart to play again".format(
                    self.score
                )
            )
            self.round_panel.show()
            self.round_over_text.show()

    def _apply_aim(self):

        self.cannon_yaw.setH(-self.yaw)
        self.cannon_pitch.setP(self.pitch)

    def _update_aim(self):
        mw = self.mouseWatcherNode
        if not mw.hasMouse():
            return
        mx = mw.getMouseX()
        my = mw.getMouseY()
        self.yaw = clamp(
            YAW_MIN + (YAW_MAX - YAW_MIN) * (mx + 1.0) * 0.5, YAW_MIN, YAW_MAX
        )
        self.pitch = clamp(
            PITCH_MIN + (PITCH_MAX - PITCH_MIN) * (my + 1.0) * 0.5, PITCH_MIN, PITCH_MAX
        )
        self._apply_aim()

    def _update_charge(self, dt):
        if not self.charging:
            return
        self.charge = min(CHARGE_MAX, self.charge + CHARGE_RATE * dt)
        self.power_bar["value"] = self.charge * 100.0

    def _update_arc(self):
        if self.round_over or self.projectile is not None:
            if self.arc_line is not None:
                self.arc_line.removeNode()
                self.arc_line = None
            self._arc_key = None
            return

        power = self.charge
        key = (round(self.yaw, 2), round(self.pitch, 2), round(power, 3))
        if self.arc_line is not None and key == self._arc_key:
            return
        self._arc_key = key
        if self.arc_line is not None:
            self.arc_line.removeNode()
            self.arc_line = None

        speed = power_to_speed(power)
        start, direction = self._muzzle_pos_dir()

        pts = trajectory_points(start, direction, speed)

        ls = LineSegs("arc")
        ls.setThickness(ARC_THICKNESS)
        ls.setColor(*COLOR_ARC)
        for i in range(len(pts) - 1):
            if i % 2 == 0:
                ls.moveTo(pts[i])
                ls.drawTo(pts[i + 1])
        self.arc_line = self.render.attachNewNode(ls.create())

    def _swept_block_hit(self, p0, p1):
        best = None
        best_fraction = None
        for blk in self.blocks:
            fraction = swept_sphere_aabb_fraction(
                p0,
                p1,
                blk["center"],
                blk["half"],
                PROJECTILE_RADIUS,
            )
            if fraction is not None and (
                best_fraction is None or fraction < best_fraction
            ):
                best = blk
                best_fraction = fraction
        return best, best_fraction

    def _update_projectile(self, dt):
        remaining = clamp(dt, 0.0, MAX_FRAME_DT)
        while remaining > 1e-9 and self.projectile is not None:
            step = min(PHYSICS_STEP, remaining)
            self._step_projectile(step)
            remaining -= step

    def _step_projectile(self, dt):
        if self.projectile is None:
            return
        pr = self.projectile
        v = pr["vel"]
        old = Point3(pr["pos"])
        v.z -= GRAVITY * dt
        new = pr["pos"] + v * dt

        ground_fraction = None
        if new.z <= PROJECTILE_RADIUS:
            height_change = old.z - new.z
            if height_change > 0.0:
                ground_fraction = clamp(
                    (old.z - PROJECTILE_RADIUS) / height_change, 0.0, 1.0
                )
            else:
                ground_fraction = 0.0

        hit, hit_fraction = self._swept_block_hit(old, new)
        if hit is not None and (
            ground_fraction is None or hit_fraction <= ground_fraction
        ):
            hit["np"].removeNode()
            self.blocks.remove(hit)
            self.score += 1
            self._refresh_hud()
            impact = old + (new - old) * hit_fraction
            pr["pos"] = impact
            pr["np"].setPos(impact)
            self._end_shot()
            return

        if ground_fraction is not None:
            new = old + (new - old) * ground_fraction
            new.z = PROJECTILE_RADIUS
            if v.z < 0.0:
                v.z = -v.z * RESTITUTION
            v.x *= GROUND_FRICTION
            v.y *= GROUND_FRICTION
            pr["bounces"] += 1
            if v.length() < REST_SPEED or pr["bounces"] >= MAX_BOUNCES:
                pr["pos"] = new
                pr["np"].setPos(new)
                self._end_shot()
                return

        if new.length() > ARENA_MAX_DIST or new.y < CANNON_POS.y - 30.0:
            self._end_shot()
            return

        pr["pos"] = new
        pr["np"].setPos(new)

    def _update(self, task):
        dt = clamp(self.clock.getDt(), 0.0, MAX_FRAME_DT)
        self._update_aim()
        self._update_charge(dt)
        self._update_arc()
        self._update_projectile(dt)
        return task.cont


def main():
    BombardmentGame().run()


if __name__ == "__main__":
    main()
