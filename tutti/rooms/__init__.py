"""Rooms: sources placed in a room, microphones placed and aimed in it, the room's response
between each pair from its geometry and surfaces (docs/rooms/ROOM_PLAN.md).

The engine is VST Experiments' `varimu/rooms/` at afe9c421 (docs/port/PORT_MANIFEST.md "The
room"), where the microphones and preamps stay; its record is docs/rooms/ROOM_LOOP_PLAN.md,
which the modules' docstrings cite by step (R1-R11). `crates/roomsim` is its GPU half (wgpu)
with a CPU reference per kernel.
"""
