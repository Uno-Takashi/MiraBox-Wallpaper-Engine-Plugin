"""A simulated Wallpaper Engine: processes, files, the command line and the audio sessions, in memory.

Used by the command line's --simulator, by the plugin when WALLPAPER_CONTROLS_SIMULATOR=1 (the smoke tests of the
frozen binary) and by the end-to-end test. It runs anywhere and touches nothing outside this process.
"""

from .engine import SIM_FOLDER, SIM_WORKSHOP, Simulation, png_bytes

__all__ = ["SIM_FOLDER", "SIM_WORKSHOP", "Simulation", "png_bytes"]
