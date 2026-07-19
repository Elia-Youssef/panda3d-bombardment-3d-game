# Window / engine configuration for the 3D Bombardment Game.
# Loaded by main.py before ShowBase starts. (window-title and win-size are applied
# from the constants in main.py so all tuning lives in one place.)

# Smooth edges on the solid-colored procedural geometry.
framebuffer-multisample 1
multisamples 4

# No audio is used; load the null audio library so no device is opened.
audio-library-name null
