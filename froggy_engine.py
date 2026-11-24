"""
===============================================================================
FROGGY - 720p 16-BIT METROIDVANIA (Backwards-Compatible Engine Facade)
===============================================================================
The core engine has been modularized into the `froggy/` package:
  - froggy/constants.py : Tuning constants, palettes, font/surface caches
  - froggy/audio.py     : Procedural SNES SFX synthesizer & MIDI music engine
  - froggy/assets.py    : Hybrid PNG asset loader & 4-bit autotiler
  - froggy/entities.py  : Ambient props, weapons, regular enemies & NPCs
  - froggy/bosses.py    : All 6 Colossus bosses & signature projectiles
  - froggy/world.py     : TileMapRoom, WorldManager, SaveManager & BossRushManager
  - froggy/player.py    : SNESController & FroggyPlayer movement/combat
  - froggy/story.py     : StoryCutscene, LoreCodexMenu & lore data
  - froggy/ui.py        : SmoothCamera, HUD/minimap, ShopMenu & screens
  - froggy/game.py      : Async main game loop

All public symbols remain re-exported at top level for existing tools and tests.
===============================================================================
"""

from froggy import *  # noqa: F401,F403
import froggy.constants as _c
import world_data  # noqa: F401
from froggy.constants import (
    _get_overlay_surface,
    _get_modal_header_font,
    _get_rotated_surface,
    _get_small_ui_font,
    _OVERLAY_SURF_CACHE,
    _MODAL_HEADER_FONT_CACHE,
    _ROTATED_SURF_CACHE,
    np,
    generate_assets,
    midi_writer,
)
from froggy.story import (
    _wrap_story_text,
    _extract_codex_progress,
    _is_codex_chapter_unlocked,
    _scale_sprite_to_height,
)

asyncio = _c.asyncio

if __name__ == "__main__":
    asyncio.run(main())
