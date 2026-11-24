"""
Modularized Froggy 720p 16-Bit Metroidvania Engine Package.
"""

from .constants import *  # noqa: F401,F403
from .audio import RetroAudioEngine
from .assets import AssetManager
from .entities import (
    HangingVine, FireflySpore, Particle, SporeBoomerang, MuhlaserBeam,
    CollectiblePowerup, BaseEnemy, BossEnergyPearl, MossBeetle, BuzzFly,
    SoldierAnt, ShadowSpider, SteamParticle, PoisonGasCloud, ThermalHeatVent,
    StinkBug, IceWolfSpider, FrostWindLayer, AirBubble, RazorPiranha,
    AbyssalAngler, VoltJelly, FriendlyNPC,
)
from .bosses import (
    BossScytheWave, EmperorMantis, HoundFireball, HoundGroundSpike, DreadHoundBoss,
    GigaShockwave, GigaToadBoss, SnowballProjectile, CarrotBoomerang,
    ShieldSnowflakeProjectile, FaloSnowmanBoss, SharkToothTorpedo, AbyssalVortex,
    DemonSharkBoss, SkyLightningBolt, TempestRocBoss,
)
from .world import (
    SpeedrunTimer, BossRushManager, SettingsManager, SaveManager,
    DoorPortal, TileMapRoom, WorldManager,
)
from .player import SNESController, FroggyPlayer
from .story import (
    STORY_CUTSCENES, CODEX_CHAPTERS, CODEX_BOSSES, CODEX_RELICS, CODEX_ELDERS,
    _wrap_story_text, _extract_codex_progress, _is_codex_chapter_unlocked,
    _scale_sprite_to_height, StoryCutscene, LoreCodexMenu,
)
from .ui import (
    ShopMenu, draw_inventory_screen, SmoothCamera, draw_hud_and_minimap,
    draw_title_screen, draw_options_screen, draw_boss_trial_select_screen,
    draw_controls_explainer_screen, draw_game_over_screen, draw_pause_screen,
)
from .game import main
