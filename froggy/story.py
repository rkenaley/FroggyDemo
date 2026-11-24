"""
Froggy 16-Bit Metroidvania — Illustrated Cutscenes, Story Lore & Interactive Codex.
"""

from .constants import (
    math, pygame,
    INTERNAL_WIDTH, INTERNAL_HEIGHT,
    DEFAULT_FROGGY_STYLE, FROGGY_STYLE_MAP, STORY_HERO_LINEAGES,
    _get_overlay_surface, _get_small_ui_font,
)


STORY_CUTSCENES = {
    "prologue": {
        "title": "PROLOGUE: THE SEAL OF THE GOLDEN EYE",
        "exit_prompt": "[SPACE / ENTER] Begin Adventure",
        "panels": [
            {
                "heading": "I. THE GOLDEN EYE BENEATH THE ROOTS",
                "bg_key": "canopy",
                "music": "title",
                "accent": (110, 245, 165),
                "diorama": "elder_council",
                "lines": [
                    "Long ago, the World Tree drank from two lungs: Canopy Sun and Abyssal Spring.",
                    "Beneath its roots slept the Seal of the Golden Eye, guarded by Frog Wardens.",
                ],
            },
            {
                "heading": "II. THE SUNDERING OF FOUR SHARDS",
                "bg_key": "sanctum",
                "music": "temple",
                "accent": (255, 215, 90),
                "diorama": "shattered_seal",
                "lines": [
                    "A madness seized the deep biome lords. They shattered the Golden Master Key into four Jagged Shards.",
                    "Temple, Grotto, Magma Chasm, and Permafrost closed against the living pond above.",
                ],
            },
            {
                "heading": "III. THE FIVE CORRUPTED COLOSSI",
                "bg_key": "hound_palace",
                "music": "cavern",
                "accent": (255, 120, 95),
                "diorama": "boss_parade",
                "lines": [
                    "Emperor Mantis, Demon Shark, Dread Hound, Falo, and Giga Toad now hoard every stolen relic.",
                    "Unchecked frost creeps through the World Tree sap while ember ash stains ancient stone.",
                ],
            },
            {
                "heading": "IV. LEAP OF THE LAST HOPPER",
                "bg_key": "canopy",
                "music": "level",
                "accent": (95, 240, 225),
                "diorama": "hero_embark",
                "lines": [
                    "Take the Emerald Grapple, Young Hopper. Claim all Four Shards and reforge the Master Key.",
                    "Unseal Giga Toad's Colosseum Gate, ascend the World Tree, and restore the Golden Horizon.",
                ],
            },
        ],
    },
    "sanctuary_unsealed": {
        "title": "ACT V: THE COLOSSEUM GATE UNSEALED",
        "exit_prompt": "[SPACE / ENTER] Step Through Sanctuary",
        "panels": [
            {
                "heading": "I. THE MASTER KEY REFORGED",
                "bg_key": "toad_colosseum",
                "music": "victory",
                "accent": (255, 225, 95),
                "diorama": "master_gate_open",
                "lines": [
                    "All four Warden Shards chime in unison, knitting the Golden Eye back into one radiant Master Key.",
                    "Beyond Giga Toad's cracked arena, the Sanctuary Gate parts for the first time in an age.",
                ],
            },
            {
                "heading": "II. RELICS OF THE DEEP REALM",
                "bg_key": "sanctum",
                "music": "victory",
                "accent": (120, 235, 255),
                "diorama": "relic_constellation",
                "lines": [
                    "Five Titans fell, returning the Wardens' arsenal: Stomping Boots, Boomerang, Muhlaser, and Pearl.",
                    "Yet above this chamber drifts crisp pine wind. The true World Tree Crown rises far overhead.",
                ],
            },
            {
                "heading": "III. ASCEND THE ENDLESS TRUNK",
                "bg_key": "tree_ascent",
                "music": "tree_ascent",
                "accent": (135, 245, 145),
                "diorama": "tree_vista",
                "lines": [
                    "Enter Sanctuary Portal [7] to begin the climb up the towering Great Tree Ascent.",
                    "Where left and right wind endlessly around one bark trunk, only upward courage reaches sky.",
                ],
            },
        ],
    },
    "sky_epilogue": {
        "title": "FINALE: THE SKYFROG HORIZON",
        "exit_prompt": "[SPACE / ENTER] Claim Legend of Nimbus",
        "panels": [
            {
                "heading": "I. ABOVE ROOT AND FEVER",
                "bg_key": "tree_ascent",
                "music": "sky_clouds",
                "accent": (130, 235, 165),
                "diorama": "sky_ascent",
                "lines": [
                    "Branch by branch, wall-leap by leap, you rose above sunken gloom into bright open air.",
                    "Across wide sky chasms, grapple hook and red boomerang carried you past every peril.",
                ],
            },
            {
                "heading": "II. THE GOLDEN NIMBUS SHRINE",
                "bg_key": "sky_clouds",
                "music": "victory",
                "accent": (255, 230, 110),
                "diorama": "sky_crown",
                "lines": [
                    "Here rests the Skyfrog's Golden Horizon. Far below, both Canopy Sun and Abyssal Spring breathe free.",
                    "Elder Skyfrog bows: Hopper of the Four Shards, your name now crowns the World Tree forever.",
                ],
            },
            {
                "heading": "III. ENDLESS SKYWARD LEGEND",
                "bg_key": "sky_clouds",
                "music": "sky_clouds",
                "accent": (140, 240, 255),
                "diorama": "sky_finale",
                "lines": [
                    "Every secret alcove, relic, Boss Rush record, and Trial medal remains open for you to master.",
                    "Revisit the Story & Lore Codex anytime from Pause or Title Screen to relive your saga.",
                ],
            },
        ],
    },
}

CODEX_CHAPTERS = [
    {
        "id": "prologue",
        "title": "PROLOGUE: THE GOLDEN EYE",
        "act_label": "OPENING SAGA",
        "bg_key": "canopy",
        "cutscene_id": "prologue",
        "unlock_always": True,
        "summary": (
            "When the Deep Colossi tore the Golden Master Key into four shards, warm Canopy and icy "
            "Caverns fell out of balance. Only one Hopper retains the Emerald Grapple."
        ),
    },
    {
        "id": "act1",
        "title": "ACT I: SUNLESS TEMPLE",
        "act_label": "CANOPY & PALACE",
        "bg_key": "temple",
        "unlock_rooms": ("entrance_hall", "chimney_tower", "grapple_cavern", "boss_sanctum"),
        "unlock_boss": "boss_sanctum",
        "summary": (
            "Under Mossbeard's watch and Mossmantle's bazaar, Froggy climbs moss ruins into the "
            "Sunless Palace to pierce Emperor Mantis's carapace and claim Key Shard I."
        ),
    },
    {
        "id": "act2",
        "title": "ACT II: ABYSSAL GROTTO",
        "act_label": "SUNKEN DEPTHS",
        "bg_key": "shark_sanctum",
        "unlock_rooms": ("sunken_grotto", "shark_sanctum", "shark_treasury"),
        "unlock_boss": "shark_sanctum",
        "summary": (
            "Sinking below flooded ruins beside Elder Nautilus, Froggy braves Demon Shark's vortex "
            "charges to reclaim the Abyssal Pearl and master the subterranean tide."
        ),
    },
    {
        "id": "act3",
        "title": "ACT III: MAGMA & FROST",
        "act_label": "CHASM & SPRINGS",
        "bg_key": "hound_palace",
        "unlock_rooms": (
            "volcanic_chasm", "volcanic_depths", "hound_sanctum", "hound_treasury",
            "frost_ascent", "frost_springs", "falo_arena", "falo_shrine",
        ),
        "unlock_boss": "hound_sanctum",
        "summary": (
            "Between volcanic geysers and blue permafrost, Froggy endures Dread Hound's feints for "
            "Key Shard II and breaks Falo's six-flake shield for Shard IV and Falo's Heart."
        ),
    },
    {
        "id": "act4",
        "title": "ACT IV: TOAD COLOSSEUM",
        "act_label": "SHARD CONVERGENCE",
        "bg_key": "toad_colosseum",
        "unlock_rooms": ("toad_colosseum",),
        "unlock_boss": "toad_colosseum",
        "summary": (
            "Deep beneath ancient bleachers, Giga Toad's rage grows faster with every wound. Toppling "
            "the Colosseum brawler yields Key Shard III, uniting the Golden Master Key."
        ),
    },
    {
        "id": "act5",
        "title": "ACT V: GATE UNSEALED",
        "act_label": "SANCTUARY CHAMBER",
        "bg_key": "sanctum",
        "cutscene_id": "sanctuary_unsealed",
        "unlock_flag": "sanctuary_epilogue_seen",
        "unlock_rooms": ("victory_chamber",),
        "summary": (
            "Four shards fuse inside the Sanctuary Gate lock, opening Level 2's hidden portal toward "
            "the trunk of the endless World Tree above the subterranean vaults."
        ),
    },
    {
        "id": "finale",
        "title": "FINALE: SKYFROG HORIZON",
        "act_label": "WORLD TREE CROWN",
        "bg_key": "sky_clouds",
        "cutscene_id": "sky_epilogue",
        "unlock_flag": "sky_epilogue_seen",
        "unlock_rooms": ("l2_sky_summit",),
        "summary": (
            "After wrapping around the Great Tree trunk and clearing cloud gaps by grapple and red "
            "boomerang, Froggy stands atop the Golden Nimbus Shrine beside Elder Skyfrog."
        ),
    },
]

CODEX_BOSSES = [
    {
        "room_id": "boss_sanctum",
        "anim_key": "mantis",
        "frame_key": "armored_right",
        "name": "EMPEROR MANTIS",
        "title": "USURPER OF SUNLESS TEMPLE",
        "biome": "Sunless Mantis Palace",
        "shard": "Key Shard I (Mantis)",
        "relic": "Iron Stomping Boots",
        "lore": (
            "Once chief guardian of temple orchards, his chitin hardened with fevered amber. "
            "Shatter his armored guard with heavy stomps before dodging frantic Phase 3 blades."
        ),
    },
    {
        "room_id": "shark_sanctum",
        "anim_key": "shark",
        "frame_key": "idle",
        "name": "ABYSSAL DEMON SHARK",
        "title": "SOVEREIGN OF FLOODED VAULTS",
        "biome": "Underwater Sanctum",
        "shard": "Sunken Gate Lock",
        "relic": "Abyssal Pearl",
        "lore": (
            "An apex terror of dark coral pillars. Immune to surface stomps and armored in crimson "
            "scales, it summons crushing currents until slammed mid-charge into stone walls."
        ),
    },
    {
        "room_id": "hound_sanctum",
        "anim_key": "hound",
        "frame_key": "idle",
        "name": "DREAD HOUND COLOSSUS",
        "title": "EMBER TITAN OF CHASM HALL",
        "biome": "Volcanic Obsidian Hall",
        "shard": "Key Shard II (Hound)",
        "relic": "Magma Traversal Key",
        "lore": (
            "Sworn sentinel of the forge until molten madness twisted its howls into floor spikes "
            "and cross-hall flame jets. Watch its feints closely and swing high on palace hooks."
        ),
    },
    {
        "room_id": "falo_arena",
        "anim_key": "falo",
        "frame_key": "idle",
        "name": "FALO: BLIZZARD WARDEN",
        "title": "FROST CONJURER OF SPRINGS",
        "biome": "Permafrost Snow Arena",
        "shard": "Key Shard IV (Falo)",
        "relic": "Falo's Heart (Ice Spell)",
        "lore": (
            "A spectral snowman spinning six glacial plates while swirling snow drains Froggy's heat. "
            "Bait all six orbiting flakes or cleanse at warm embers to expose his icy core."
        ),
    },
    {
        "room_id": "toad_colosseum",
        "anim_key": "toad",
        "frame_key": "idle",
        "name": "GIGA TOAD",
        "title": "MAD CHAMPION OF COLOSSEUM",
        "biome": "Colosseum Arena",
        "shard": "Key Shard III (Toad)",
        "relic": "Master Gate Access",
        "lore": (
            "An armored heavyweight fallen hero of the pond. Every blow spikes his pulse, making "
            "his seismic slams and dashes steadily faster until the Colosseum floor trembles."
        ),
    },
    {
        "room_id": "l2_sky_sanctum",
        "anim_key": "roc",
        "frame_key": "idle",
        "name": "TEMPEST ROC",
        "title": "SOVEREIGN OF NIMBUS AERIE",
        "biome": "Level 2: Nimbus Sky Sanctuary",
        "shard": "Skyward Crown Challenge",
        "relic": "Mastery of Wind & Grapple",
        "lore": (
            "An ancient storm raptor wheeling above the World Tree's highest cloud arch. Parry "
            "its diagonal gale swoops with boomerangs before delivering aerial crown stomps."
        ),
    },
]

CODEX_RELICS = [
    {
        "id": "has_stomping_boots",
        "icon_source": "relic",
        "icon_key": "stomping_boots",
        "name": "IRON STOMPING BOOTS",
        "tier": "CORE MOBILITY RELIC",
        "origin": "Sunken Frog Temple Hall",
        "lore": (
            "Spiked brass greaves forged for heavy frog knights. Crushes armored beetle shells, "
            "shatters brittle floor tiles, and breaks Mantis chitin defenses."
        ),
    },
    {
        "id": "has_red_boomerang",
        "icon_source": "relic",
        "icon_key": "red_boomerang",
        "name": "RED FLAME BOOMERANG",
        "tier": "SWING-READY RANGED RELIC",
        "origin": "Emperor Mantis Sanctum",
        "lore": (
            "Carved from cinnabar rootwood. Curves cleanly back through air and water, and fires "
            "even mid-grapple swing to clear sky beasts and smash distant crumble blocks."
        ),
    },
    {
        "id": "has_muhlaser",
        "icon_source": "relic",
        "icon_key": "muhlaser",
        "name": "MUHLASER BEAM CORE",
        "tier": "SANCTUM ARTILLERY",
        "origin": "Vault 5C (Hound Treasury)",
        "lore": (
            "Focused golden solar prism stolen from the ancient observatory. Pierces stone seals "
            "and dense armor in Adventure (sealed out of Boss Rush for pure duel mastery)."
        ),
    },
    {
        "id": "has_falo_heart",
        "icon_source": "relic",
        "icon_key": "falo_heart",
        "name": "FALO'S HEART (STAR)",
        "tier": "QUICK-SLOT ELEMENTAL",
        "origin": "Dropped by Falo Warden",
        "lore": (
            "Falo's condensed crystalline core. Bind to [L / Q] to hurl freezing stars that chill "
            "magma foes and briefly bridge molten pools into walkable frost paths."
        ),
    },
    {
        "id": "has_abyssal_pearl",
        "icon_source": "relic",
        "icon_key": "abyssal_pearl",
        "name": "ABYSSAL PEARL",
        "tier": "DEEP TIDE BLESSING",
        "origin": "Demon Shark Sanctum",
        "lore": (
            "Luminous sea orb granting boundless lung reserves underwater and swift swimming thrusts "
            "against sunken grotto currents and abyssal whirlpools."
        ),
    },
    {
        "id": "has_vitality_heart",
        "icon_source": "relic",
        "icon_key": "vitality_heart",
        "name": "ANCIENT VITALITY HEART",
        "tier": "LONGEVITY VESSEL",
        "origin": "Bioluminescent Grapple Cavern",
        "lore": (
            "Crystallized pulse of the World Tree's golden sap. Permanently expands Froggy's heart "
            "vessel capacity from 5 to 6 maximum HP across every zone."
        ),
    },
    {
        "id": "has_master_key",
        "icon_source": "key",
        "icon_key": "master",
        "name": "SEAL OF THE GOLDEN EYE",
        "tier": "REFORGED MASTER KEY",
        "origin": "4 Warden Shards United",
        "lore": (
            "The complete royal Master Key wrought from Mantis, Hound, Toad, and Falo Shards. "
            "Draws back the Colosseum Gate and awakens Level 2's World Tree Portal."
        ),
    },
]

CODEX_ELDERS = [
    {
        "room_id": "level_1",
        "sprite_key": "npc_elder",
        "name": "ELDER MOSSBEARD",
        "domain": "Canopy Sanctuary Keeper",
        "zone_label": "Level 1: Lush Canopy",
        "lore": (
            "Oldest surviving lorekeeper of the sunny canopy. Sends young Hoppers down to reclaim "
            "all four Master Key shards while restoring warmth, breath, and vigor on every visit."
        ),
    },
    {
        "room_id": "entrance_hall",
        "sprite_key": "npc_shopkeeper",
        "name": "ELDER MOSSMANTLE",
        "domain": "Ancient Relic Merchant",
        "zone_label": "Canopy Village Bazaar",
        "lore": (
            "Shrewd trader hoarding bug-essence flasks at the crossroads above Mantis's temple. "
            "Trades eaten insects for Heart Nectar, Chill Draughts, Warmth Broth, and Oxygen Reeds."
        ),
    },
    {
        "room_id": "frost_springs",
        "sprite_key": "npc_elder",
        "name": "ELDER FROSTCROAK",
        "domain": "Tundra Thermometer Sage",
        "zone_label": "Frost Springs Alcove",
        "lore": (
            "Monitors the single cold/heat gauge governing subterranean frost and magma. Teaches "
            "seekers to break Falo's six orbiting ice plates rather than rush headlong."
        ),
    },
    {
        "room_id": "sunken_grotto",
        "sprite_key": "npc_elder",
        "name": "ELDER NAUTILUS",
        "domain": "Abyssal Tide Observer",
        "zone_label": "Sunken Grotto Vault",
        "lore": (
            "Shell-reading mystic resting beside the sunken ruins. Warns explorers never to stomp "
            "the armored Demon Shark from above and instead turn its own wall crashes against it."
        ),
    },
    {
        "room_id": "volcanic_chasm",
        "sprite_key": "npc_elder",
        "name": "HERMIT PYRO",
        "domain": "Magma Forge Anchorite",
        "zone_label": "Volcanic Chasm Ledge",
        "lore": (
            "Quiet amphibian smith perched above obsidian pools. Counsels agility on ceiling "
            "hooks whenever Dread Hound's feints erupt into floor spikes and hall-wide flames."
        ),
    },
    {
        "room_id": "l2_tree_ascent",
        "sprite_key": "npc_elder",
        "name": "BRANCH ELDER TIMBER",
        "domain": "World Tree Climber",
        "zone_label": "Level 2: Great Tree Trunk",
        "lore": (
            "Tends the spiral bark paths above the Sanctuary portal. Reminds climbers that left "
            "and right curve seamlessly round one ancient cylinder up toward the clouds."
        ),
    },
    {
        "room_id": "l2_sky_summit",
        "sprite_key": "npc_elder",
        "name": "ELDER SKYFROG",
        "domain": "Crown Custodian of Nimbus",
        "zone_label": "Level 2: Skyfrog Horizon",
        "lore": (
            "Keeper of the Golden Nimbus Shrine above the clouds. Greets every Warden who survives "
            "the grapple skyway and engraves their legend into the Story Codex."
        ),
    },
]


def _wrap_story_text(text, font, max_px):
    """Wraps text cleanly into lines whose rendered width never exceeds `max_px`."""
    if not text:
        return []
    words = text.split()
    lines = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if not current or font.size(candidate)[0] <= max_px:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _extract_codex_progress(world=None, player=None, save_data=None):
    """Collects unified story unlock state from live adventure objects or disk save."""
    if world is not None and player is not None:
        return {
            "visited_rooms": set(getattr(world, "visited_rooms", set())),
            "defeated_bosses": set(getattr(world, "defeated_bosses", set())),
            "master_door_unlocked": bool(getattr(world, "master_door_unlocked", False)),
            "level_2_unlocked": bool(getattr(world, "level_2_unlocked", False)),
            "sanctuary_epilogue_seen": bool(getattr(world, "sanctuary_epilogue_seen", False)),
            "sky_epilogue_seen": bool(getattr(world, "sky_epilogue_seen", False)),
            "key_fragments": set(getattr(player, "key_fragments", set())),
            "relic_flags": {
                r["id"]: bool(getattr(player, r["id"], False))
                for r in CODEX_RELICS
            },
        }
    sd = save_data or {}
    relic_flags = {r["id"]: bool(sd.get(r["id"], False)) for r in CODEX_RELICS}
    return {
        "visited_rooms": set(sd.get("visited_rooms", [])),
        "defeated_bosses": set(sd.get("defeated_bosses", [])),
        "master_door_unlocked": bool(sd.get("master_door_unlocked", False)),
        "level_2_unlocked": bool(sd.get("level_2_unlocked", False)),
        "sanctuary_epilogue_seen": bool(sd.get("sanctuary_epilogue_seen", False)),
        "sky_epilogue_seen": bool(sd.get("sky_epilogue_seen", False)),
        "key_fragments": set(sd.get("key_fragments", [])),
        "relic_flags": relic_flags,
    }


def _is_codex_chapter_unlocked(chapter, progress):
    if chapter.get("unlock_always"):
        return True
    u_flag = chapter.get("unlock_flag")
    if u_flag and progress.get(u_flag, False):
        return True
    u_boss = chapter.get("unlock_boss")
    if u_boss and u_boss in progress["defeated_bosses"]:
        return True
    for r_id in chapter.get("unlock_rooms", ()):
        if r_id in progress["visited_rooms"]:
            return True
    return False


def _scale_sprite_to_height(surf, target_h, flip=False):
    """Aspect-preserving integer/pixel-crisp scale helper for diorama & codex art."""
    if surf is None or target_h <= 0:
        return None
    w, h = surf.get_width(), surf.get_height()
    if h <= 0:
        return None
    scale = target_h / float(h)
    new_w = max(8, int(round(w * scale)))
    out = pygame.transform.scale(surf, (new_w, int(target_h)))
    if flip:
        out = pygame.transform.flip(out, True, False)
    return out


class StoryCutscene:
    """
    Illustrated multi-panel cutscene renderer for Prologue, Sanctuary Unseal, and Sky Epilogue.
    Caches scaled viewport backgrounds so rendering runs smoothly at full 60 FPS.
    """

    VIEW_RECT = pygame.Rect(28, 36, 584, 198)
    BOX_RECT = pygame.Rect(28, 240, 584, 104)

    def __init__(self, cutscene_id, assets, enemy_anims=None, animations=None, hero_style_id=None):
        self.cutscene_id = cutscene_id if cutscene_id in STORY_CUTSCENES else "prologue"
        self.spec = STORY_CUTSCENES[self.cutscene_id]
        self.panels = self.spec["panels"]
        self.assets = assets
        self.enemy_anims = enemy_anims or {}
        self.animations = animations or {}
        self.hero_style_id = hero_style_id if hero_style_id in FROGGY_STYLE_MAP else DEFAULT_FROGGY_STYLE
        self.panel_index = 0
        self.anim_timer = 0
        self.revealed_chars = 0
        self._bg_cache = {}
        self._sprite_cache = {}

    @property
    def current_panel(self):
        return self.panels[self.panel_index]

    @property
    def total_panel_chars(self):
        return sum(len(line) for line in self.current_panel["lines"])

    def _get_panel_bg(self, bg_key):
        if bg_key in self._bg_cache:
            return self._bg_cache[bg_key]
        raw = None
        if self.assets is not None:
            raw = self.assets.backgrounds.get(bg_key) or self.assets.backgrounds.get("canopy")
        if raw is not None:
            scaled = pygame.transform.smoothscale(raw, (self.VIEW_RECT.width, self.VIEW_RECT.height))
        else:
            scaled = pygame.Surface((self.VIEW_RECT.width, self.VIEW_RECT.height))
            scaled.fill((16, 26, 42))
        self._bg_cache[bg_key] = scaled
        return scaled

    def _get_cached_sprite(self, cache_key, raw_surf, target_h, flip=False):
        if cache_key in self._sprite_cache:
            return self._sprite_cache[cache_key]
        scaled = _scale_sprite_to_height(raw_surf, target_h, flip=flip)
        self._sprite_cache[cache_key] = scaled
        return scaled

    def _go_to_panel(self, new_idx, audio=None):
        new_idx = max(0, min(len(self.panels) - 1, new_idx))
        if new_idx == self.panel_index:
            return
        self.panel_index = new_idx
        self.revealed_chars = 0
        if audio is not None:
            audio.play_sfx("cursor")
            music_track = self.current_panel.get("music")
            if music_track:
                audio.play_music(music_track)

    def start_music(self, audio):
        if audio is not None:
            track = self.current_panel.get("music")
            if track:
                audio.play_music(track)

    def update(self):
        self.anim_timer += 1
        total = self.total_panel_chars
        if self.revealed_chars < total:
            self.revealed_chars = min(total, self.revealed_chars + 2)

    def handle_input(self, controller, key_events, audio=None):
        """Processes keyboard & gamepad input; returns 'NONE', 'DONE', or 'SKIP'."""
        skip_hit = False
        advance_hit = False
        prev_hit = False
        for ev in key_events:
            if ev.type != pygame.KEYDOWN:
                continue
            if ev.key == pygame.K_ESCAPE:
                skip_hit = True
            elif ev.key in (pygame.K_SPACE, pygame.K_RETURN, pygame.K_z, pygame.K_k, pygame.K_RIGHT, pygame.K_d):
                advance_hit = True
            elif ev.key in (pygame.K_LEFT, pygame.K_a, pygame.K_BACKSPACE):
                prev_hit = True

        if controller is not None:
            if (
                controller.just_pressed.get("A")
                or controller.just_pressed.get("B")
                or controller.just_pressed.get("START")
                or controller.just_pressed.get("RIGHT")
            ):
                advance_hit = True
            elif controller.just_pressed.get("SELECT"):
                skip_hit = True
            elif controller.just_pressed.get("LEFT"):
                prev_hit = True

        if skip_hit:
            if audio is not None:
                audio.play_sfx("select")
            return "SKIP"

        if prev_hit and self.panel_index > 0:
            self._go_to_panel(self.panel_index - 1, audio=audio)
            return "NONE"

        if advance_hit:
            total = self.total_panel_chars
            if self.revealed_chars < total:
                self.revealed_chars = total
                if audio is not None:
                    audio.play_sfx("npc_talk")
                return "NONE"
            if self.panel_index < len(self.panels) - 1:
                self._go_to_panel(self.panel_index + 1, audio=audio)
                return "NONE"
            if audio is not None:
                audio.play_sfx("select")
            return "DONE"
        return "NONE"

    def _draw_glow(self, surface, light_key, cx, cy):
        if self.assets is None:
            return
        lt = self.assets.lights.get(light_key)
        if lt is not None:
            surface.blit(lt, (cx - lt.get_width() // 2, cy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

    def _get_hero_frame(self, state_name="idle"):
        bucket = self.animations.get("right", {}) if self.animations else {}
        frames = bucket.get(state_name) or bucket.get("idle") or []
        if not frames:
            return None
        if state_name == "jump":
            return frames[-1]
        return frames[(self.anim_timer // 12) % len(frames)]

    def _draw_diorama(self, surface, small_font):
        """Renders panel-specific staged pixel-art sprites inside VIEW_RECT."""
        vr = self.VIEW_RECT
        mode = self.current_panel.get("diorama", "hero_embark")
        t = self.anim_timer
        cx, cy = vr.centerx, vr.centery

        # Ground moss/stone shelf at bottom of viewport so standing characters feel grounded
        shelf_rect = pygame.Rect(vr.x + 2, vr.bottom - 26, vr.width - 4, 24)
        surface.blit(_get_overlay_surface(shelf_rect.width, shelf_rect.height, (10, 16, 28, 175)), shelf_rect.topleft)
        pygame.draw.line(surface, self.current_panel["accent"], (vr.x + 12, vr.bottom - 26), (vr.right - 12, vr.bottom - 26), 1)

        if mode == "elder_council":
            self._draw_glow(surface, "cyan", cx - 105, vr.bottom - 52)
            self._draw_glow(surface, "emerald", cx + 100, vr.bottom - 48)
            elders = self.enemy_anims.get("npc_elder", [])
            if elders:
                ef = self._get_cached_sprite("elder_council_e", elders[0], 66, flip=False)
                if ef:
                    surface.blit(ef, (cx - 135, vr.bottom - 88))
            hero = self._get_hero_frame("idle")
            if hero:
                hf = _scale_sprite_to_height(hero, 48, flip=True)
                if hf:
                    surface.blit(hf, (cx + 75, vr.bottom - 72 + int(math.sin(t * 0.08) * 2)))
            totem = self.assets.props.get("checkpoint_totem") if self.assets else None
            if totem:
                tf = self._get_cached_sprite("cut_totem", totem, 54)
                if tf:
                    self._draw_glow(surface, "gold", cx, vr.bottom - 56)
                    surface.blit(tf, (cx - tf.get_width() // 2, vr.bottom - 78))

        elif mode == "shattered_seal":
            door = self.assets.special_tiles.get("master_key_door_states", [None])[0] if self.assets else None
            if door:
                df = self._get_cached_sprite("cut_door_0", door, 86)
                if df:
                    self._draw_glow(surface, "gold", cx, cy - 8)
                    surface.blit(df, (cx - df.get_width() // 2, vr.bottom - 110))
            for idx, kname in enumerate(("mantis", "hound", "toad", "falo")):
                ico = self.assets.key_icons.get(kname) if self.assets else None
                if ico:
                    ang = t * 0.03 + idx * (math.pi * 0.5)
                    ox = int(cx + math.cos(ang) * 145)
                    oy = int(cy - 10 + math.sin(ang) * 48)
                    self._draw_glow(surface, "gold", ox, oy)
                    si = self._get_cached_sprite(f"cut_k_{kname}", ico, 32)
                    if si:
                        surface.blit(si, (ox - si.get_width() // 2, oy - si.get_height() // 2))

        elif mode == "boss_parade":
            boss_specs = (
                ("mantis", "armored_right", 70, cx - 195),
                ("shark", "idle", 58, cx - 98),
                ("hound", "idle", 76, cx),
                ("falo", "idle", 74, cx + 102),
                ("toad", "idle", 76, cx + 195),
            )
            for bkey, fkey, th, bx in boss_specs:
                surf = self.enemy_anims.get(bkey, {}).get(fkey)
                if surf:
                    bob = int(math.sin(t * 0.07 + bx * 0.02) * 3)
                    self._draw_glow(surface, "crimson", bx, vr.bottom - th // 2 - 26 + bob)
                    sb = self._get_cached_sprite(f"parade_{bkey}", surf, th)
                    if sb:
                        surface.blit(sb, (bx - sb.get_width() // 2, vr.bottom - 26 - th + bob))

        elif mode == "hero_embark":
            run_surf = self._get_hero_frame("run") or self._get_hero_frame("idle")
            self._draw_glow(surface, "player", cx, cy - 4)
            if run_surf:
                bob = int(abs(math.sin(t * 0.14)) * -8)
                hs = _scale_sprite_to_height(run_surf, 68)
                if hs:
                    surface.blit(hs, (cx - hs.get_width() // 2, vr.bottom - 94 + bob))
            lineage_title, lineage_desc = STORY_HERO_LINEAGES.get(
                self.hero_style_id, STORY_HERO_LINEAGES[DEFAULT_FROGGY_STYLE]
            )
            style_meta = FROGGY_STYLE_MAP[self.hero_style_id]
            badge = small_font.render(f"CHOSEN STYLE: {style_meta['name']}  ·  {lineage_title}", True, (255, 225, 110))
            sub = small_font.render(lineage_desc, True, (205, 235, 250))
            surface.blit(badge, (cx - badge.get_width() // 2, vr.y + 12))
            surface.blit(sub, (cx - sub.get_width() // 2, vr.y + 26))

        elif mode == "master_gate_open":
            states = self.assets.special_tiles.get("master_key_door_states", []) if self.assets else []
            door = states[-1] if states else None
            if door:
                df = self._get_cached_sprite("cut_door_open", door, 96)
                if df:
                    self._draw_glow(surface, "gold", cx, cy - 10)
                    surface.blit(df, (cx - df.get_width() // 2, vr.bottom - 120))
            mkey = self.assets.key_icons.get("master") if self.assets else None
            if mkey:
                lift = int(math.sin(t * 0.08) * 5)
                mk = self._get_cached_sprite("cut_mkey", mkey, 42)
                if mk:
                    self._draw_glow(surface, "gold", cx + 115, cy - 12 + lift)
                    surface.blit(mk, (cx + 115 - mk.get_width() // 2, cy - 32 + lift))
            hero = self._get_hero_frame("idle")
            if hero:
                hf = _scale_sprite_to_height(hero, 54)
                if hf:
                    surface.blit(hf, (cx - 140, vr.bottom - 80))

        elif mode == "relic_constellation":
            hero = self._get_hero_frame("idle")
            if hero:
                self._draw_glow(surface, "cyan", cx, cy + 12)
                hf = _scale_sprite_to_height(hero, 58)
                if hf:
                    surface.blit(hf, (cx - hf.get_width() // 2, vr.bottom - 84))
            relic_order = ("stomping_boots", "red_boomerang", "muhlaser", "falo_heart", "abyssal_pearl")
            for idx, rkey in enumerate(relic_order):
                ico = self.assets.relic_icons.get(rkey) if self.assets else None
                if ico:
                    rx = cx - 180 + idx * 90
                    ry = vr.y + 48 + int(math.sin(t * 0.06 + idx) * 6)
                    self._draw_glow(surface, "gold", rx, ry)
                    si = self._get_cached_sprite(f"cut_rel_{rkey}", ico, 34)
                    if si:
                        surface.blit(si, (rx - si.get_width() // 2, ry - si.get_height() // 2))

        elif mode in ("tree_vista", "sky_ascent", "sky_crown", "sky_finale"):
            hero_state = "jump" if mode in ("tree_vista", "sky_ascent") else "idle"
            hero = self._get_hero_frame(hero_state)
            bob = int(math.sin(t * 0.09) * 5)
            self._draw_glow(surface, "gold", cx, cy - 6)
            if hero:
                hf = _scale_sprite_to_height(hero, 60)
                if hf:
                    hx = cx - 75 if mode == "sky_crown" else cx - hf.get_width() // 2
                    surface.blit(hf, (hx, vr.bottom - 88 + bob))
            elders = self.enemy_anims.get("npc_elder", [])
            if elders and mode in ("sky_ascent", "sky_crown"):
                ef = self._get_cached_sprite("cut_sky_elder", elders[0], 64, flip=True)
                if ef:
                    self._draw_glow(surface, "cyan", cx + 88, vr.bottom - 60)
                    surface.blit(ef, (cx + 88 - ef.get_width() // 2, vr.bottom - 88))
            mkey = self.assets.key_icons.get("master") if self.assets else None
            if mkey and mode in ("sky_crown", "sky_finale"):
                mk = self._get_cached_sprite("cut_sky_mkey", mkey, 36)
                if mk:
                    surface.blit(mk, (cx + 18, vr.y + 38 + int(math.cos(t * 0.07) * 4)))

        # Subtle sparkle particles matching scene mood
        for i in range(10):
            sx = vr.x + int((i * 61 + t * (0.9 if "sky" in mode else 0.5)) % vr.width)
            sy = vr.y + int((i * 29 + math.sin(t * 0.04 + i) * 14) % (vr.height - 28))
            pygame.draw.circle(surface, self.current_panel["accent"], (sx, sy), 2 if i % 3 == 0 else 1)

    def draw(self, surface, menu_font, hud_font):
        """Renders the full 640x360 cutscene frame with scaled artwork, border & typewriter box."""
        surface.fill((8, 12, 22))
        small_font = _get_small_ui_font()
        panel = self.current_panel
        accent = panel["accent"]

        # 1. Top Act / Header Bar
        title_txt = f"{self.spec['title']}  ({self.panel_index + 1}/{len(self.panels)})"
        t_img = menu_font.render(title_txt, True, accent)
        surface.blit(t_img, (self.VIEW_RECT.x, 12))
        skip_img = small_font.render("[ESC] Skip Cutscene", True, (165, 190, 220))
        surface.blit(skip_img, (self.VIEW_RECT.right - skip_img.get_width(), 15))

        # 2. Diorama Viewport
        vr = self.VIEW_RECT
        bg_surf = self._get_panel_bg(panel["bg_key"])
        surface.blit(bg_surf, vr.topleft)
        surface.blit(_get_overlay_surface(vr.width, vr.height, (10, 16, 28, 86)), vr.topleft)
        self._draw_diorama(surface, small_font)
        pygame.draw.rect(surface, accent, vr, 2, border_radius=6)

        # 3. Narrative Comic Dialogue Box
        br = self.BOX_RECT
        surface.blit(_get_overlay_surface(br.width, br.height, (12, 18, 32, 238)), br.topleft)
        pygame.draw.rect(surface, accent, br, 2, border_radius=6)

        head_img = menu_font.render(panel["heading"], True, (255, 225, 105))
        surface.blit(head_img, (br.x + 14, br.y + 8))

        # Typewriter slicing across combined narrative lines
        full_lines = panel["lines"]
        budget = self.revealed_chars
        rendered_rows = []
        max_px = br.width - 28
        for raw_line in full_lines:
            if budget <= 0:
                break
            chunk = raw_line[:budget]
            budget -= len(raw_line)
            rendered_rows.extend(_wrap_story_text(chunk, hud_font, max_px))

        for idx, line_str in enumerate(rendered_rows[:4]):
            l_img = hud_font.render(line_str, True, (232, 242, 255))
            surface.blit(l_img, (br.x + 14, br.y + 26 + idx * 13))

        # Footer navigation prompt inside narrative box
        is_last = (self.panel_index == len(self.panels) - 1) and (self.revealed_chars >= self.total_panel_chars)
        action_prompt = self.spec["exit_prompt"] if is_last else "[SPACE / ENTER] Next Panel"
        nav_img = small_font.render(f"[LEFT] Prev   |   {action_prompt}", True, (165, 225, 245))
        surface.blit(nav_img, (br.x + 14, br.bottom - 18))

        # Page indicator dots on right of footer
        dot_x0 = br.right - 14 - (len(self.panels) - 1) * 14
        for idx in range(len(self.panels)):
            dcol = accent if idx == self.panel_index else (70, 90, 120)
            pygame.draw.circle(surface, dcol, (dot_x0 + idx * 14, br.bottom - 12), 4 if idx == self.panel_index else 3)


class LoreCodexMenu:
    """
    Interactive Story & Lore Codex accessible from Title Screen and Pause Menu.
    4 categories: CHAPTERS, COLOSSI, RELICS, ELDERS.
    """

    TABS = ("CHAPTERS", "COLOSSI", "RELICS", "ELDERS")

    def __init__(self, assets, enemy_anims=None, progress=None):
        self.assets = assets
        self.enemy_anims = enemy_anims or {}
        base_progress = _extract_codex_progress()
        if progress:
            for k, v in progress.items():
                if k == "relic_flags" and isinstance(v, dict):
                    base_progress["relic_flags"].update(v)
                else:
                    base_progress[k] = v
        self.progress = base_progress
        self.tab_index = 0
        self.item_index = 0
        self.anim_timer = 0
        self.status_banner = ""
        self.status_timer = 0
        self._bg_thumb_cache = {}
        self._icon_cache = {}

    def _current_entries(self):
        return (CODEX_CHAPTERS, CODEX_BOSSES, CODEX_RELICS, CODEX_ELDERS)[self.tab_index]

    def _get_thumb_bg(self, bg_key):
        if bg_key in self._bg_thumb_cache:
            return self._bg_thumb_cache[bg_key]
        raw = self.assets.backgrounds.get(bg_key) or self.assets.backgrounds.get("canopy") if self.assets else None
        if raw is not None:
            surf = pygame.transform.smoothscale(raw, (342, 96))
        else:
            surf = pygame.Surface((342, 96))
            surf.fill((18, 28, 44))
        self._bg_thumb_cache[bg_key] = surf
        return surf

    def _get_icon(self, key, raw_surf, target_h):
        ck = (key, target_h)
        if ck in self._icon_cache:
            return self._icon_cache[ck]
        scaled = _scale_sprite_to_height(raw_surf, target_h)
        self._icon_cache[ck] = scaled
        return scaled

    def handle_input(self, controller, key_events, audio=None):
        """Returns ('NONE', None), ('CLOSE', None), or ('REPLAY_CUTSCENE', cutscene_id)."""
        self.anim_timer += 1
        if self.status_timer > 0:
            self.status_timer -= 1
            if self.status_timer == 0:
                self.status_banner = ""

        close_hit = False
        up_hit = False
        down_hit = False
        left_hit = False
        right_hit = False
        action_hit = False

        for ev in key_events:
            if ev.type != pygame.KEYDOWN:
                continue
            if ev.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_TAB, pygame.K_i):
                close_hit = True
            elif ev.key in (pygame.K_UP, pygame.K_w):
                up_hit = True
            elif ev.key in (pygame.K_DOWN, pygame.K_s):
                down_hit = True
            elif ev.key in (pygame.K_LEFT, pygame.K_a):
                left_hit = True
            elif ev.key in (pygame.K_RIGHT, pygame.K_d):
                right_hit = True
            elif ev.key in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_z, pygame.K_k, pygame.K_y):
                action_hit = True

        if controller is not None:
            if controller.just_pressed.get("SELECT") or controller.just_pressed.get("START"):
                close_hit = True
            if controller.just_pressed.get("UP"):
                up_hit = True
            if controller.just_pressed.get("DOWN"):
                down_hit = True
            if controller.just_pressed.get("LEFT"):
                left_hit = True
            if controller.just_pressed.get("RIGHT"):
                right_hit = True
            if controller.just_pressed.get("A") or controller.just_pressed.get("B") or controller.just_pressed.get("Y"):
                action_hit = True

        if close_hit:
            if audio:
                audio.play_sfx("cursor")
            return ("CLOSE", None)

        if left_hit or right_hit:
            delta = -1 if left_hit else 1
            self.tab_index = (self.tab_index + delta) % len(self.TABS)
            self.item_index = 0
            self.status_banner = ""
            if audio:
                audio.play_sfx("cursor")
            return ("NONE", None)

        entries = self._current_entries()
        if up_hit or down_hit:
            delta = -1 if up_hit else 1
            self.item_index = (self.item_index + delta) % len(entries)
            self.status_banner = ""
            if audio:
                audio.play_sfx("cursor")
            return ("NONE", None)

        if action_hit and self.tab_index == 0:
            entry = entries[self.item_index]
            cid = entry.get("cutscene_id")
            if cid:
                if _is_codex_chapter_unlocked(entry, self.progress):
                    if audio:
                        audio.play_sfx("select")
                    return ("REPLAY_CUTSCENE", cid)
                self.status_banner = "PLAY THROUGH THIS ACT IN ADVENTURE TO UNLOCK REPLAY"
                self.status_timer = 150
                if audio:
                    audio.play_sfx("cooldown")
        return ("NONE", None)

    def _entry_status(self, tab_idx, entry):
        if tab_idx == 0:
            unlocked = _is_codex_chapter_unlocked(entry, self.progress)
            return ("UNLOCKED" if unlocked else "CHRONICLE", (105, 245, 165) if unlocked else (165, 180, 205), unlocked)
        if tab_idx == 1:
            slain = entry["room_id"] in self.progress["defeated_bosses"]
            return ("VANQUISHED" if slain else "AT LARGE", (255, 215, 85) if slain else (255, 125, 115), slain)
        if tab_idx == 2:
            owned = self.progress["relic_flags"].get(entry["id"], False)
            return ("OWNED" if owned else "HIDDEN", (100, 245, 225) if owned else (175, 190, 215), owned)
        met = entry["room_id"] in self.progress["visited_rooms"]
        return ("VISITED" if met else "KEEPER", (130, 235, 255) if met else (165, 185, 215), met)

    def draw(self, surface, menu_font, hud_font):
        """Renders the 4-tab Story & Lore Codex cleanly onto 640x360 canvas."""
        small_font = _get_small_ui_font()
        bg = (self.assets.backgrounds.get("sanctum") or self.assets.backgrounds.get("canopy")) if self.assets else None
        if bg is not None:
            surface.blit(bg, (0, 0))
        else:
            surface.fill((12, 18, 30))
        surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (8, 13, 24, 226)), (0, 0))

        outer = pygame.Rect(16, 12, INTERNAL_WIDTH - 32, INTERNAL_HEIGHT - 24)
        surface.blit(_get_overlay_surface(outer.width, outer.height, (14, 22, 38, 228)), outer.topleft)
        pygame.draw.rect(surface, (85, 210, 175), outer, 2, border_radius=6)

        # Header + Completion Summary
        title_img = menu_font.render("STORY & LORE CODEX", True, (255, 225, 95))
        surface.blit(title_img, (28, 20))
        acts_done = sum(1 for ch in CODEX_CHAPTERS if _is_codex_chapter_unlocked(ch, self.progress))
        slain_cnt = sum(1 for b in CODEX_BOSSES if b["room_id"] in self.progress["defeated_bosses"])
        relic_cnt = sum(1 for r in CODEX_RELICS if self.progress["relic_flags"].get(r["id"], False))
        stat_str = f"ACTS {acts_done}/{len(CODEX_CHAPTERS)}  ·  COLOSSI {slain_cnt}/{len(CODEX_BOSSES)}  ·  RELICS {relic_cnt}/{len(CODEX_RELICS)}"
        stat_img = small_font.render(stat_str, True, (150, 235, 255))
        surface.blit(stat_img, (outer.right - stat_img.get_width() - 12, 22))

        # 4 Tabs
        for t_idx, tab_name in enumerate(self.TABS):
            tr = pygame.Rect(26 + t_idx * 149, 44, 143, 22)
            active = (t_idx == self.tab_index)
            pygame.draw.rect(surface, (36, 62, 92) if active else (20, 30, 48), tr, border_radius=4)
            pygame.draw.rect(surface, (105, 245, 215) if active else (75, 95, 130), tr, 2 if active else 1, border_radius=4)
            t_lbl = small_font.render(tab_name, True, (255, 255, 255) if active else (155, 175, 205))
            surface.blit(t_lbl, (tr.centerx - t_lbl.get_width() // 2, tr.y + 6))

        # Left List Pane
        entries = self._current_entries()
        self.item_index %= len(entries)
        list_rect = pygame.Rect(24, 74, 228, 240)
        surface.blit(_get_overlay_surface(list_rect.width, list_rect.height, (10, 16, 28, 205)), list_rect.topleft)
        pygame.draw.rect(surface, (70, 105, 145), list_rect, 1, border_radius=4)

        for idx, entry in enumerate(entries):
            is_sel = (idx == self.item_index)
            row_rect = pygame.Rect(list_rect.x + 6, list_rect.y + 6 + idx * 32, list_rect.width - 12, 28)
            if is_sel:
                pygame.draw.rect(surface, (36, 58, 92), row_rect, border_radius=4)
                pygame.draw.rect(surface, (255, 215, 85), row_rect, 1, border_radius=4)
            status_lbl, status_col, _ = self._entry_status(self.tab_index, entry)
            raw_name = entry.get("name") or entry.get("title", "")
            short_name = raw_name if len(raw_name) <= 24 else raw_name[:22] + ".."
            n_img = small_font.render(short_name, True, (255, 255, 255) if is_sel else (180, 200, 225))
            s_img = small_font.render(status_lbl, True, status_col)
            surface.blit(n_img, (row_rect.x + 6, row_rect.y + 3))
            surface.blit(s_img, (row_rect.x + 6, row_rect.y + 15))

        # Right Dossier Pane
        detail_rect = pygame.Rect(258, 74, 358, 240)
        surface.blit(_get_overlay_surface(detail_rect.width, detail_rect.height, (12, 20, 34, 215)), detail_rect.topleft)
        pygame.draw.rect(surface, (90, 165, 205), detail_rect, 1, border_radius=4)

        sel = entries[self.item_index]
        status_lbl, status_col, unlocked_bool = self._entry_status(self.tab_index, sel)

        # Top Diorama Showcase inside Right Pane
        view_rect = pygame.Rect(detail_rect.x + 8, detail_rect.y + 8, 342, 96)
        bg_key = sel.get("bg_key") or sel.get("room_id", "canopy")
        bg_map = {
            "boss_sanctum": "temple",
            "shark_sanctum": "shark_sanctum",
            "hound_sanctum": "hound_palace",
            "hound_palace": "hound_palace",
            "falo_arena": "falo_arena",
            "toad_colosseum": "toad_colosseum",
            "level_1": "canopy",
            "entrance_hall": "canopy",
            "frost_springs": "falo_arena",
            "sunken_grotto": "underwater",
            "volcanic_chasm": "volcanic",
            "l2_tree_ascent": "tree_ascent",
            "l2_sky_summit": "sky_clouds",
            "l2_sky_sanctum": "sky_clouds",
        }
        surface.blit(self._get_thumb_bg(bg_map.get(bg_key, bg_key)), view_rect.topleft)
        surface.blit(_get_overlay_surface(view_rect.width, view_rect.height, (8, 12, 22, 132)), view_rect.topleft)
        pygame.draw.rect(surface, status_col, view_rect, 1, border_radius=4)

        # Draw Representative Sprite on Left of Diorama Box
        sprite_box_cx = view_rect.x + 56
        sprite_box_cy = view_rect.centery
        art_surf = None
        if self.tab_index == 0:
            art_surf = self.assets.key_icons.get("master") if self.assets else None
            art_h = 44
        elif self.tab_index == 1:
            art_surf = self.enemy_anims.get(sel["anim_key"], {}).get(sel["frame_key"])
            art_h = 68
        elif self.tab_index == 2:
            if sel["icon_source"] == "relic" and self.assets:
                art_surf = self.assets.relic_icons.get(sel["icon_key"])
            elif self.assets:
                art_surf = self.assets.key_icons.get(sel["icon_key"])
            art_h = 48
        else:
            frames = self.enemy_anims.get(sel["sprite_key"], [])
            art_surf = frames[0] if frames else None
            art_h = 66

        if art_surf is not None:
            lt = self.assets.lights.get("gold" if unlocked_bool else "cyan") if self.assets else None
            if lt is not None:
                surface.blit(lt, (sprite_box_cx - lt.get_width() // 2, sprite_box_cy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
            scaled_art = self._get_icon(f"{self.tab_index}_{self.item_index}", art_surf, art_h)
            if scaled_art is not None:
                surface.blit(scaled_art, (sprite_box_cx - scaled_art.get_width() // 2, sprite_box_cy - scaled_art.get_height() // 2))

        # Metadata Column Right of Sprite (subtle dark scrim guarantees high legibility over bright skies/sunbeams)
        meta_x = view_rect.x + 110
        meta_max_w = view_rect.right - meta_x - 10
        meta_scrim = pygame.Rect(meta_x - 6, view_rect.y + 6, view_rect.right - meta_x, view_rect.height - 12)
        surface.blit(_get_overlay_surface(meta_scrim.width, meta_scrim.height, (8, 12, 22, 165)), meta_scrim.topleft)
        badge_img = small_font.render(f"STATUS: {status_lbl}", True, status_col)
        surface.blit(badge_img, (meta_x, view_rect.y + 10))
        if self.tab_index == 0:
            meta_lines = [sel["act_label"], sel["title"]]
        elif self.tab_index == 1:
            meta_lines = [sel["title"], f"BIOME: {sel['biome']}", f"SHARD: {sel['shard']}"]
        elif self.tab_index == 2:
            meta_lines = [sel["tier"], f"ORIGIN: {sel['origin']}"]
        else:
            meta_lines = [sel["domain"], f"LOCATION: {sel['zone_label']}"]

        my = view_rect.y + 26
        for mline in meta_lines:
            for wline in _wrap_story_text(mline, small_font, meta_max_w)[:2]:
                m_img = small_font.render(wline, True, (220, 238, 255))
                surface.blit(m_img, (meta_x, my))
                my += 13

        # Narrative Bio Body
        title_line = sel.get("name") or sel.get("title", "")
        bio_head = menu_font.render(title_line, True, (255, 220, 95))
        surface.blit(bio_head, (detail_rect.x + 12, detail_rect.y + 112))
        bio_text = sel.get("lore") or sel.get("summary", "")
        bio_lines = _wrap_story_text(bio_text, hud_font, detail_rect.width - 24)
        for idx, bline in enumerate(bio_lines[:5]):
            b_img = hud_font.render(bline, True, (224, 236, 252))
            surface.blit(b_img, (detail_rect.x + 12, detail_rect.y + 132 + idx * 14))

        # Replay Action Pill on Cutscene Chapters
        if self.tab_index == 0 and sel.get("cutscene_id"):
            pill_col = (105, 245, 195) if unlocked_bool else (120, 135, 160)
            pill_lbl = "[ENTER / SPACE] Replay Cutscene" if unlocked_bool else "[LOCKED] Reach Act in Adventure to Replay"
            p_img = small_font.render(pill_lbl, True, pill_col)
            surface.blit(p_img, (detail_rect.x + 12, detail_rect.bottom - 18))

        if self.status_banner:
            sb_img = small_font.render(self.status_banner, True, (255, 195, 100))
            surface.blit(sb_img, (outer.centerx - sb_img.get_width() // 2, detail_rect.bottom - 32))

        footer = "[UP/DOWN] Entry   [LEFT/RIGHT] Category   [ENTER] Replay   [ESC/TAB] Back"
        f_img = small_font.render(footer, True, (165, 210, 235))
        surface.blit(f_img, ((INTERNAL_WIDTH - f_img.get_width()) // 2, outer.bottom - 16))

