"""
Froggy 16-Bit Metroidvania — Global Constants, Color Palette & Surface/Font Caches.
"""

import asyncio
import copy
import io
import json
import math
import os
import random
import struct
import sys
import time
import wave
import pygame

if getattr(sys, "frozen", False):
    _bundle = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    PROJECT_ROOT = (
        _bundle
        if os.path.exists(os.path.join(_bundle, "assets"))
        else os.path.dirname(os.path.abspath(sys.executable))
    )
else:
    PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Initialize high-resolution Windows timer for locked, jitter-free 60 FPS
if sys.platform == "win32":
    import ctypes
    try:
        ctypes.windll.winmm.timeBeginPeriod(1)
    except Exception:
        pass

def create_silhouette_flash(sprite_surface, color=(255, 255, 255, 220)):
    """
    Creates an authentic 32-bit sprite silhouette flash matching the exact pixel alpha outline,
    eliminating rectangular bounding-box visual flashing artifacts.
    """
    if sprite_surface is None:
        return None
    flash = sprite_surface.copy()
    flash.fill((color[0], color[1], color[2], 0), special_flags=pygame.BLEND_RGB_MAX)
    return flash


def draw_sprite_with_flash(surface, sprite, sx, sy, flash_timer, blend_color=(255, 255, 255)):
    """Blits a sprite and overlays a crisp pixel-accurate silhouette flash when hit."""
    if sprite is None:
        return
    surface.blit(sprite, (sx, sy))
    if flash_timer > 0 and (flash_timer // 2) % 2 == 1:
        flash_surf = create_silhouette_flash(sprite, blend_color)
        if flash_surf:
            surface.blit(flash_surf, (sx, sy))


_OVERLAY_SURF_CACHE = {}


def _get_overlay_surface(width, height, rgba):
    """Returns a cached semi-transparent surface so modals never allocate every frame."""
    key = (width, height, rgba)
    surf = _OVERLAY_SURF_CACHE.get(key)
    if surf is None:
        if len(_OVERLAY_SURF_CACHE) > 32:
            _OVERLAY_SURF_CACHE.clear()
        surf = pygame.Surface((width, height), pygame.SRCALPHA)
        surf.fill(rgba)
        _OVERLAY_SURF_CACHE[key] = surf
    return surf


_MODAL_HEADER_FONT_CACHE = {}


def _get_modal_header_font(size=18):
    """Returns a cached Impact header font sized to fit compact modal header bars."""
    font = _MODAL_HEADER_FONT_CACHE.get(size)
    if font is None:
        font = pygame.font.SysFont("impact", size, bold=True)
        _MODAL_HEADER_FONT_CACHE[size] = font
    return font


_ROTATED_SURF_CACHE = {}


def _get_rotated_surface(surf, angle):
    """Returns a cached rotated surface (e.g., horizontal floor/ceiling airlock doors)."""
    key = (id(surf), angle)
    cached = _ROTATED_SURF_CACHE.get(key)
    if cached is None:
        if len(_ROTATED_SURF_CACHE) > 32:
            _ROTATED_SURF_CACHE.clear()
        cached = pygame.transform.rotate(surf, angle)
        _ROTATED_SURF_CACHE[key] = cached
    return cached


try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    import generate_assets
    HAS_ASSET_GENERATOR = True
except ImportError:
    HAS_ASSET_GENERATOR = False

try:
    import midi_writer
    HAS_MIDI_WRITER = True
except ImportError:
    HAS_MIDI_WRITER = False


TILE_SIZE = 16

INTERNAL_WIDTH = 640
INTERNAL_HEIGHT = 360
WINDOW_SCALE = 2
WINDOW_WIDTH = INTERNAL_WIDTH * WINDOW_SCALE   # 1280 px (720p HD Width)
WINDOW_HEIGHT = INTERNAL_HEIGHT * WINDOW_SCALE # 720 px  (720p HD Height)

TARGET_FPS = 60

# --- Platformer Physics Tuning (Measured in Pixels per Frame at 60 FPS) ---
# Tuned down slightly per user request for lush, readable 16-bit platformer feel:
GRAVITY = 0.28                 # Downward acceleration added to velocity_y each frame (soft floaty feel)
MAX_FALL_SPEED = 6.8           # Terminal velocity so falls feel smooth and readable
WALL_SLIDE_SPEED = 1.4         # Reduced fall speed when clinging to a vertical wall
MOVE_ACCEL = 0.52              # How fast Froggy builds horizontal speed on the ground
AIR_ACCEL = 0.36               # Horizontal authority while in mid-air
GROUND_FRICTION = 0.72         # Snappy horizontal ground stop with damped sliding
AIR_DRAG = 0.90                # Controlled horizontal air drag (less slippery float)
MAX_RUN_SPEED = 3.6            # Top horizontal running speed
JUMP_VELOCITY = -6.5           # Instant upward velocity when pressing A or B (tuned for 0.28 gravity)
DOUBLE_JUMP_VELOCITY = -5.8    # Boost for the second mid-air jump
VARIABLE_JUMP_CUTOFF = 0.45    # Multiplies upward speed if player releases A/B early
WALL_JUMP_X_SPEED = 4.2        # Horizontal push-off speed when jumping off a wall
WALL_JUMP_Y_SPEED = -6.4       # Vertical launch speed when jumping off a wall
WALL_JUMP_LOCK_FRAMES = 10     # Frames of locked horizontal input so you cleanly leave the wall
COYOTE_TIME_FRAMES = 6         # Grace frames allowing a jump just after walking off a ledge
JUMP_BUFFER_FRAMES = 6         # Remembers a jump press made slightly before touching the ground

# --- Super Castlevania IV Tongue & Pendulum Grapple Constants ---
TONGUE_EXTEND_SPEED = 14.0
TONGUE_RETRACT_SPEED = 15.0
TONGUE_MAX_LENGTH = 145.0
TONGUE_HOLD_FRAMES = 7
SWING_GRAVITY = 0.011
SWING_DAMPING = 0.985          # Increased pendulum damping for controlled, weighted swing motion
SWING_PUMP_FORCE = 0.0022
SWING_REEL_SPEED = 1.5
SWING_MIN_LENGTH = 28.0

# --- Health & Combat Constants ---
PLAYER_MAX_HP = 5
PLAYER_INVULN_FRAMES = 65
ENEMY_STUN_FRAMES = 210
BOSS_MAX_HP = 7
BOSS_MAX_HP_HOUND = 16
BOSS_MAX_HP_TOAD = 90
BOSS_MAX_HP_FALO = 84
BOSS_MAX_HP_SHARK = 85
BOSS_MAX_HP_ROC = 80
BOSS_WEAK_EXPOSED_FRAMES = 210
MUHLASER_MAX_CHARGE = 180      # Up to 3.0 seconds (180 frames at 60 FPS) for mega frogbeam!

# --- Metroidvania Screen Transitions ---
TRANSITION_FADE_SPEED = 18
DOOR_COOLDOWN_FRAMES = 36

# --- Color Palette (16-Bit SNES Inspired RGB Tuples) ---
COLOR_BG_GRID = (26, 38, 56)
COLOR_TONGUE_PINK = (242, 107, 148)
COLOR_TONGUE_TIP = (255, 175, 205)
COLOR_SPORE_CYAN = (80, 245, 210)
COLOR_BOOMERANG_RED = (255, 60, 80)
COLOR_HUD_TEXT = (230, 245, 255)
COLOR_DOOR_GLOW = (90, 235, 255)
COLOR_HEART_RED = (235, 65, 85)
COLOR_HEART_EMPTY = (60, 45, 70)
COLOR_BOSS_CORE = (255, 70, 210)
COLOR_BOSS_GOLD = (255, 215, 70)
COLOR_GRAPPLE_GOLD = (255, 215, 70)


FROGGY_ANIM_FRAME_SPECS = (
    ("idle", ["froggy_idle_0.png", "froggy_idle_1.png", "froggy_idle_2.png", "froggy_idle_3.png"]),
    ("run", ["froggy_run_0.png", "froggy_run_1.png", "froggy_run_2.png", "froggy_run_3.png"]),
    ("jump", ["froggy_jump_0.png", "froggy_jump_1.png"]),
    ("fall", ["froggy_fall_0.png", "froggy_fall_1.png"]),
    ("wall_slide", ["froggy_wall_0.png", "froggy_wall_1.png"]),
    ("tongue", ["froggy_tongue_0.png", "froggy_tongue_1.png"]),
    ("swim", ["froggy_swim_0.png", "froggy_swim_1.png", "froggy_swim_2.png", "froggy_swim_3.png"]),
    ("swing", ["froggy_swing_0.png", "froggy_swing_1.png"]),
    ("hurt", ["froggy_hurt_0.png"]),
)

FROGGY_STYLES = (
    {
        "id": "classic",
        "name": "CLASSIC EMERALD",
        "short_label": "CLASSIC",
        "tagline": "Original 16-Bit Green Frog & Crimson Scarf",
        "subdir": "sprites",
        "swatches": ((75, 195, 75), (215, 50, 55), (235, 185, 65)),
    },
    {
        "id": "azure_shinobi",
        "name": "AZURE SHINOBI",
        "short_label": "AZURE",
        "tagline": "Generative Cobalt Treefrog & Saffron Band",
        "subdir": os.path.join("sprites", "styles", "azure_shinobi"),
        "swatches": ((30, 115, 240), (35, 210, 215), (250, 200, 45)),
    },
    {
        "id": "crimson_dart",
        "name": "CRIMSON DART",
        "short_label": "CRIMSON",
        "tagline": "Generative Scarlet Dart-Frog & Ivory Scarf",
        "subdir": os.path.join("sprites", "styles", "crimson_dart"),
        "swatches": ((235, 65, 30), (245, 245, 245), (55, 225, 115)),
    },
)
FROGGY_STYLE_MAP = {s["id"]: s for s in FROGGY_STYLES}
DEFAULT_FROGGY_STYLE = "azure_shinobi"


import world_data
from world_data import (
    WORLD_BLUEPRINTS,
    TILE_LEGEND,
    ZONE_THEMES,
    list_zones,
    get_zone,
    create_blank_zone,
    save_zone,
)


_CACHED_SMALL_UI_FONT = None


def _get_small_ui_font():
    global _CACHED_SMALL_UI_FONT
    if _CACHED_SMALL_UI_FONT is None:
        _CACHED_SMALL_UI_FONT = pygame.font.SysFont("monospace", 9, bold=True)
    return _CACHED_SMALL_UI_FONT


# =============================================================================
# CHAPTER 12B. OVERARCHING STORYTELLING, DIORAMA CUTSCENES & LORE CODEX
# =============================================================================

STORY_HERO_LINEAGES = {
    "classic": (
        "CANOPY HOPPER",
        "Line of the moss-cloaked pond runners who kept the sunlit surface awake.",
    ),
    "azure_shinobi": (
        "TIDAL SHINOBI",
        "Line of the sapphire tree-scouts bound by saffron sash to deep springs.",
    ),
    "crimson_dart": (
        "EMBER-BLOODED DART",
        "Line of the scarlet cavern leapers forged to brave ember and frost alike.",
    ),
}

