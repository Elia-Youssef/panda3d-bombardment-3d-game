# 3D Bombardment Game

[![CI](https://github.com/Elia-Youssef/panda3d-bombardment-3d-game/actions/workflows/ci.yml/badge.svg)](https://github.com/Elia-Youssef/panda3d-bombardment-3d-game/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A compact third-person artillery game built with Python and Panda3D. Aim a procedural cannon, hold the
left mouse button to charge a shot, follow the live trajectory preview, and demolish a stacked target
wall before the ten-shot round ends.

The project is original and self-contained. Every runtime visual is generated in code from Panda3D
geometry, solid vertex colors, built-in text, and line rendering. It does not load external models,
textures, audio, fonts, animations, or network resources.

![3D Bombardment Game gameplay](docs/screenshot.png)

## Features

- Third-person mouse aiming with horizontal cannon rotation and clamped elevation.
- Dashed trajectory preview that updates with aim direction and charged power.
- Hold-and-release firing with a visible power meter.
- Delta-time-based projectile motion with fixed physics substeps and gravity.
- Ground impact bounce with friction, restitution, and bounded projectile lifetime.
- Continuous swept sphere-to-box collision detection for fast and diagonal shots.
- Destructible six-by-four block wall with exact one-point scoring per hit.
- Ten-shot rounds with current score, remaining shots, final score, and a complete Restart path.
- Reset-safe task, event, scene-node, projectile, target, and HUD state.
- Procedural presentation with no third-party runtime assets.

## Requirements

- Python 3.13
- Panda3D 1.10.16

The release was verified with Python 3.13.3 and Panda3D 1.10.16 on Windows. Panda3D is the only
non-standard runtime dependency and is pinned in `requirements.txt`.

## Installation

Clone the repository and enter its directory:

```bash
git clone https://github.com/Elia-Youssef/panda3d-bombardment-3d-game.git
cd panda3d-bombardment-3d-game
```

Create a virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Or activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

Install the dependency:

```bash
python -m pip install -r requirements.txt
```

## Run

Launch from the repository directory containing `main.py`:

```bash
python main.py
```

The game opens in a 1280x720 window titled `3D Bombardment Game`.

## Controls

| Input | Action |
|---|---|
| Move mouse left or right | Rotate the cannon horizontally |
| Move mouse up or down | Raise or lower cannon elevation |
| Hold Left Mouse Button | Charge shot power and extend the preview |
| Release Left Mouse Button | Fire one projectile |
| Restart button | Reset score, shots, cannon, target, and round state |
| Esc | Exit cleanly |

## Gameplay

### Aiming and power

The fixed third-person camera keeps the cannon and target wall visible. Mouse movement adjusts yaw and
elevation, while the dashed arc previews the current shot. Holding the left mouse button fills the Power
meter and increases launch speed. Releasing the button fires from the cannon muzzle and hides the preview
until the shot resolves.

### Projectile physics

The projectile follows a gravity-driven arc. Live flight and trajectory preview share the same 120 Hz
fixed-step integration, keeping behavior consistent across frame rates. Ground contact reflects vertical
velocity and applies horizontal friction. Slow projectiles, excessive bounces, and out-of-bounds shots
resolve safely.

### Targets and scoring

The target is a six-column, four-row wall of procedural cubes. Continuous collision detection selects
the earliest contacted block, removes exactly that block, adds exactly one point, and ends the shot. The
current score and remaining shots stay visible throughout the round.

### Round flow and Restart

Each round begins with 10 shots. The tenth shot is allowed to resolve before the `Round Over` panel
appears, preserving its final hit and score. Restart works during active play or after round completion
and restores:

- score to 0;
- shots to 10;
- all 24 target blocks;
- cannon position and starting aim;
- trajectory preview and normal HUD state;
- clean task, event, node, interval, and collision counts.

## Project structure

```text
main.py                     Panda3D scene, input, HUD, round state, and gameplay controller
geometry.py                 Procedural box, sphere, and capped-cylinder mesh builders
ballistics.py               Launch, trajectory, distance, and swept-collision helpers
Config.prc                  Window, multisampling, and null-audio configuration
requirements.txt            Pinned Panda3D runtime dependency
test_all.py                 One-command automated test launcher
tests/test_logic.py         Deterministic behavior, integration, and integrity checks
tests/test_offscreen_smoke.py  Offscreen startup, render, reset, and cleanup smoke test
tests/run_tests.py          Complete test-suite runner
tests/capture.py            Deterministic internal visual-QA capture utility
docs/screenshot.png         Curated original gameplay screenshot
.github/workflows/ci.yml    Automated lint and offscreen test workflow
pyproject.toml              Ruff lint configuration
LICENSE                     MIT License
```

## Automated verification

Run the complete non-graphical suite from the repository root:

```bash
python -B test_all.py
```

The suite performs 68 deterministic checks plus an offscreen render smoke test. Coverage includes:

- registered mouse input paths and power-meter behavior;
- power bounds, monotonic launch speed, and trajectory updates;
- projectile rise, fall, ground bounce, and no-sink behavior;
- stable one-second projectile position at 30, 60, and 120 FPS;
- intended-block, high-speed, corner-hit, and corner-miss collision cases;
- exact scoring and ten-shot round-over timing;
- 50 repeated resets with stable task, event, node, UI, interval, and collision counts;
- protected entry point, UTF-8 parsing, text hygiene, and public-package integrity;
- offscreen construction, rendering, reset, and clean destruction.

The command exits nonzero if any check fails. GitHub Actions also runs Ruff and the complete suite under
an X virtual framebuffer.

## Manual stability checklist

1. Move the mouse across both axes and confirm cannon yaw, elevation, and trajectory update smoothly.
2. Hold the left mouse button and confirm the Power meter fills and the preview extends.
3. Release and confirm one visible yellow projectile launches and Shots Left decreases once.
4. Observe a complete downward arc and a ground bounce without sinking below the floor.
5. Hit the wall and confirm exactly one block disappears and Score increases by exactly one.
6. Resolve all ten shots and confirm `Round Over` appears with the correct final score.
7. Restart during active flight and after round completion; confirm the entire initial state returns.
8. Press Esc and confirm the window closes without a traceback or lingering process.

## Assets and originality

All runtime geometry, interface elements, colors, and text are generated by the source code. The
repository contains no third-party models, textures, audio, fonts, logos, characters, or other runtime
art. The screenshot under `docs/` was captured directly from this procedural game and is not a runtime
dependency.

## Scope and limitations

This project intentionally focuses on one desktop artillery encounter. It does not include audio,
imported art, rigid-body wall collapse, multiple simultaneous projectiles, moving targets, camera
controls, multiplayer, saved progression, upgrades, additional levels, or network features. A block hit
resolves the current shot, and the camera remains fixed for a clear view of the cannon and target.

## License

This project is available under the [MIT License](LICENSE).

## About

A procedural Panda3D cannon game featuring mouse-controlled aiming, charge-based firing, trajectory
previews, gravity and bounce physics, continuous target collision, scoring, and complete ten-shot rounds.
