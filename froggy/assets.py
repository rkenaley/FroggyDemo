"""
Froggy 16-Bit Metroidvania — Hybrid PNG Asset Loader & 4-Bit Auto-Tile Registry.
"""

from .constants import (
    math, os, pygame, sys,
    TILE_SIZE, HAS_ASSET_GENERATOR, generate_assets,
    FROGGY_ANIM_FRAME_SPECS, FROGGY_STYLES, FROGGY_STYLE_MAP, DEFAULT_FROGGY_STYLE,
    PROJECT_ROOT,
)


class AssetManager:
    """
    Loads all generated PNG assets from `assets/` (auto-generating them first
    via `generate_assets.py` if missing) and provides instant fallbacks.
    """
    def __init__(self):
        if getattr(sys, 'frozen', False):
            _bundle_dir = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(sys.executable)))
            self.base_dir = os.path.join(_bundle_dir, "assets")
            if not os.path.exists(self.base_dir):
                self.base_dir = os.path.join(os.path.dirname(os.path.abspath(sys.executable)), "assets")
        else:
            self.base_dir = os.path.join(PROJECT_ROOT, "assets")
        if HAS_ASSET_GENERATOR:
            generate_assets.build_all_assets(force=False)

        self.autotiles = {
            "jungle": {},
            "sanctum": {},
            "ice": {},
            "volcanic": {},
            "underwater": {},
            "tree_ascent": {},
            "sky_clouds": {},
        }
        self.special_tiles = {}
        self.relic_icons = {}
        self.props = {}
        self.lights = {}
        self.backgrounds = {}
        self.parallax_mid = {}

        self._load_all()

    def _load_png(self, subdir, filename, convert_alpha=True):
        path = os.path.join(self.base_dir, subdir, filename)
        if os.path.exists(path):
            img = pygame.image.load(path)
            return img.convert_alpha() if convert_alpha else img.convert()
        return None

    def _load_all(self):
        # 1. Load 16-variant 4-bit Auto-Tile Sets (Jungle, Sanctum, Glacial Ice, Volcanic, Underwater, Tree Ascent & Sky Clouds)
        fallback_colors = {
            "jungle": (56, 72, 102),
            "sanctum": (62, 28, 54),
            "ice": (65, 125, 195),
            "volcanic": (95, 32, 24),
            "underwater": (28, 95, 118),
            "tree_ascent": (48, 96, 52),
            "sky_clouds": (205, 230, 250),
        }
        for theme, prefix in [
            ("jungle", "terrain"),
            ("sanctum", "sanctum"),
            ("ice", "ice"),
            ("volcanic", "volcanic"),
            ("underwater", "underwater"),
            ("tree_ascent", "tree_ascent"),
            ("sky_clouds", "sky_clouds"),
        ]:
            for mask in range(16):
                surf = self._load_png("tiles", f"{prefix}_{mask}.png")
                if surf is None:
                    surf = pygame.Surface((16, 16))
                    surf.fill(fallback_colors.get(theme, (56, 72, 102)))
                self.autotiles[theme][mask] = surf
            alt = self._load_png("tiles", f"{prefix}_15_alt.png")
            self.autotiles[theme]["15_alt"] = alt if alt else self.autotiles[theme][15]

        # 2. Load Special Interactive Tiles (Grapple Idol, Doors, Animated Water, Magma, Waterfall Mist, Bubble Vents)
        self.special_tiles["grapple"] = [
            self._load_png("tiles", "grapple_0.png"),
            self._load_png("tiles", "grapple_1.png"),
        ]
        self.special_tiles["door"] = [
            self._load_png("tiles", f"door_{i}.png") for i in range(4)
        ]
        self.special_tiles["boss_door"] = [
            self._load_png("tiles", f"boss_door_{i}.png") for i in range(4)
        ]
        self.special_tiles["water"] = [
            self._load_png("tiles", f"water_{i}.png") for i in range(4)
        ]
        self.special_tiles["lava"] = [
            self._load_png("tiles", f"lava_{i}.png") for i in range(4)
        ]
        self.special_tiles["waterfall"] = [
            self._load_png("tiles", f"waterfall_{i}.png") for i in range(4)
        ]
        self.special_tiles["bubble_vent"] = [
            self._load_png("tiles", f"bubble_vent_{i}.png") for i in range(2)
        ]
        self.special_tiles["burrow_rock"] = [
            self._load_png("tiles", f"burrow_rock_{i}.png") for i in range(2)
        ]
        self.special_tiles["master_key_door"] = self._load_png("tiles", "master_key_door.png")
        self.special_tiles["master_key_door_states"] = [
            self._load_png("tiles", f"master_key_door_state_{i}.png") for i in range(5)
        ]
        self.special_tiles["metroid_door_cyan"] = self._load_png("tiles", "metroid_door_cyan.png")
        self.special_tiles["metroid_door_red"] = self._load_png("tiles", "metroid_door_red.png")

        # 2B. Key Fragments & Master Key Icons
        self.key_icons = {
            "mantis": self._load_png("sprites", "key_fragment_mantis.png"),
            "hound": self._load_png("sprites", "key_fragment_hound.png"),
            "toad": self._load_png("sprites", "key_fragment_toad.png"),
            "falo": self._load_png("sprites", "key_fragment_falo.png"),
            "master": self._load_png("sprites", "master_key.png"),
        }

        # 2C. Cached Relic & Power-Up Icons (eliminates per-frame disk I/O)
        pearl_icon = self._load_png("sprites", "abyssal_pearl.png")
        if pearl_icon is None:
            pearl_icon = pygame.Surface((16, 16), pygame.SRCALPHA)
            pygame.draw.circle(pearl_icon, (45, 225, 245, 190), (8, 8), 7)
            pygame.draw.circle(pearl_icon, (195, 252, 255), (8, 8), 5)
            pygame.draw.circle(pearl_icon, (255, 255, 255), (6, 6), 2)
        self.relic_icons = {
            "stomping_boots": self._load_png("sprites", "powerup_boots.png"),
            "red_boomerang": self._load_png("sprites", "powerup_red_boomerang.png"),
            "muhlaser": self._load_png("sprites", "powerup_muhlaser.png"),
            "vitality_heart": self._load_png("sprites", "powerup_heart_container.png"),
            "falo_heart": self._load_png("sprites", "powerup_falo_heart.png"),
            "abyssal_pearl": pearl_icon,
        }

        # 3. Load Lush Foliage & Storytelling Props
        self.props["fern"] = [self._load_png("props", f"fern_{i}.png") for i in range(3)]
        self.props["grass"] = [self._load_png("props", f"grass_{i}.png") for i in range(2)]
        self.props["shroom_cyan"] = self._load_png("props", "shroom_cyan.png")
        self.props["shroom_magenta"] = self._load_png("props", "shroom_magenta.png")
        self.props["shroom_gold"] = self._load_png("props", "shroom_gold.png")
        self.props["frog_statue"] = self._load_png("props", "frog_statue.png")
        self.props["mantis_totem"] = self._load_png("props", "mantis_totem.png")
        self.props["checkpoint_totem"] = self._load_png("props", "checkpoint_totem.png")

        # 4. Load Additive Radial Light Maps (`BLEND_RGB_ADD`)
        for lname in ("cyan", "emerald", "gold", "magenta", "crimson", "orange", "player"):
            lsurf = self._load_png("fx", f"light_{lname}.png", convert_alpha=False)
            if lsurf is None:
                lsurf = pygame.Surface((64, 64))
            self.lights[lname] = lsurf

        # 5. Load 640x360 16-Bit Pixel-Art Backgrounds & Parallax Layers
        for bg_key in (
            "canopy", "temple", "cavern", "sanctum", "hound_palace",
            "toad_colosseum", "falo_arena", "shark_sanctum",
            "ice", "volcanic", "underwater",
        ):
            ai_bg = self._load_png("backgrounds", f"bg_{bg_key}.png", convert_alpha=False)
            proc_bg = self._load_png("backgrounds", f"proc_{bg_key}_sky.png", convert_alpha=False)
            self.backgrounds[bg_key] = ai_bg if ai_bg is not None else proc_bg
            self.parallax_mid[bg_key] = self._load_png("backgrounds", f"parallax_{bg_key}_mid.png", convert_alpha=True)

        l2_tree_bg = self._load_png("backgrounds", "bg_l2_tree.png", convert_alpha=False)
        if l2_tree_bg is not None:
            self.backgrounds["tree_ascent"] = l2_tree_bg
        l2_sky_bg = self._load_png("backgrounds", "bg_l2_sky.png", convert_alpha=False)
        if l2_sky_bg is not None:
            self.backgrounds["sky_clouds"] = l2_sky_bg

        # 5B. High-Fidelity Hand-Drawn Legend of Mana Style Layered Backgrounds
        jungle_bg = self._load_png("backgrounds", "jungle_ruins_bg.png", convert_alpha=False)
        if jungle_bg is not None:
            self.backgrounds["canopy"] = jungle_bg
            self.backgrounds["temple"] = jungle_bg

    def build_froggy_animations(self, style="classic"):
        """Loads 32x32 Froggy sprites for the selected style (with flip for left-facing)."""
        style_meta = FROGGY_STYLE_MAP.get(style, FROGGY_STYLE_MAP["classic"])
        style_subdir = style_meta["subdir"]
        animations = {"right": {}, "left": {}}
        for state_name, filenames in FROGGY_ANIM_FRAME_SPECS:
            valid_list = []
            for fname in filenames:
                surf = self._load_png(style_subdir, fname)
                if surf is None and style_subdir != "sprites":
                    surf = self._load_png("sprites", fname)
                if surf is not None:
                    valid_list.append(surf)
            if not valid_list:
                fallback = pygame.Surface((32, 32), pygame.SRCALPHA)
                fallback.fill((65, 175, 75))
                valid_list = [fallback]
            animations["right"][state_name] = valid_list
            animations["left"][state_name] = [
                pygame.transform.flip(surf, True, False) for surf in valid_list
            ]
        return animations

    def build_enemy_animations(self):
        """Loads all troop enemies, Colossus bosses, and power-up relics."""
        # 1. Spiked Moss Beetle
        b0 = self._load_png("sprites", "beetle_0.png")
        b1 = self._load_png("sprites", "beetle_1.png")
        if b0 is None: b0 = pygame.Surface((24, 20), pygame.SRCALPHA)
        if b1 is None: b1 = b0
        b_stun = pygame.transform.flip(b0, False, True)

        # 2. Neon Buzzfly
        f0 = self._load_png("sprites", "fly_0.png")
        f1 = self._load_png("sprites", "fly_1.png")
        if f0 is None: f0 = pygame.Surface((20, 20), pygame.SRCALPHA)
        if f1 is None: f1 = f0

        # 3. Soldier Ant ('N')
        a0 = self._load_png("sprites", "ant_0.png")
        a1 = self._load_png("sprites", "ant_1.png")
        a_chg = self._load_png("sprites", "ant_charge.png")
        if a0 is None: a0 = pygame.Surface((24, 22), pygame.SRCALPHA)
        if a1 is None: a1 = a0
        if a_chg is None: a_chg = a0
        a_stun = pygame.transform.flip(a0, False, True)

        # 4. Shadow Spider ('W')
        sp0 = self._load_png("sprites", "spider_0.png")
        sp1 = self._load_png("sprites", "spider_1.png")
        sp_drop = self._load_png("sprites", "spider_drop.png")
        if sp0 is None: sp0 = pygame.Surface((24, 22), pygame.SRCALPHA)
        if sp1 is None: sp1 = sp0
        if sp_drop is None: sp_drop = sp0
        sp_stun = pygame.transform.flip(sp0, False, True)

        # 5. Emperor Mantis Boss ('M')
        m_arm_r = self._load_png("sprites", "mantis_armored.png")
        m_arm_1_r = self._load_png("sprites", "mantis_armored_1.png") or m_arm_r
        m_dive_r = self._load_png("sprites", "mantis_dive.png") or m_arm_r
        m_exp_r = self._load_png("sprites", "mantis_exposed.png")
        m_exp_1_r = self._load_png("sprites", "mantis_exposed_1.png") or m_exp_r
        m_enr_r = self._load_png("sprites", "mantis_enraged.png") or m_arm_r

        def _flip_opt(surf):
            return pygame.transform.flip(surf, True, False) if surf is not None else None

        m_arm_l = _flip_opt(m_arm_r)
        m_arm_1_l = _flip_opt(m_arm_1_r)
        m_dive_l = _flip_opt(m_dive_r)
        m_exp_l = _flip_opt(m_exp_r)
        m_exp_1_l = _flip_opt(m_exp_1_r)
        m_enr_l = _flip_opt(m_enr_r)

        # 6. The Dread Hound Colossus Boss ('H')
        h_idle = self._load_png("sprites", "hound_idle.png")
        h_idle_1 = self._load_png("sprites", "hound_idle_1.png")
        h_lunge = self._load_png("sprites", "hound_lunge.png")
        h_dazed = self._load_png("sprites", "hound_dazed.png")
        h_howl = self._load_png("sprites", "hound_howl.png")
        h_flame = self._load_png("sprites", "hound_flame.png")
        h_proj = self._load_png("sprites", "hound_projectile.png")

        # 6B. Giga Toad Melee Brawler Boss ('Q') - Multi-frame Battletoad generative animation suite
        t_idle = self._load_png("sprites", "toad_idle.png")
        t_idle_1 = self._load_png("sprites", "toad_idle_1.png")
        t_walk_0 = self._load_png("sprites", "toad_walk_0.png")
        t_walk_1 = self._load_png("sprites", "toad_walk_1.png")
        t_slam = self._load_png("sprites", "toad_slam.png")
        t_punch = self._load_png("sprites", "toad_punch.png")
        t_dazed = self._load_png("sprites", "toad_dazed.png")
        t_enrage = self._load_png("sprites", "toad_enraged.png")
        t_idle_frames = [f for f in (self._load_png("sprites", f"toad_idle_{i}.png") for i in range(4)) if f is not None]
        t_walk_frames = [f for f in (self._load_png("sprites", f"toad_walk_{i}.png") for i in range(6)) if f is not None]
        t_slam_frames = [f for f in (self._load_png("sprites", f"toad_slam_{i}.png") for i in range(4)) if f is not None]
        t_punch_frames = [f for f in (self._load_png("sprites", f"toad_punch_{i}.png") for i in range(4)) if f is not None]
        t_dazed_frames = [f for f in (self._load_png("sprites", f"toad_dazed_{i}.png") for i in range(4)) if f is not None]
        t_enraged_frames = [f for f in (self._load_png("sprites", f"toad_enraged_{i}.png") for i in range(4)) if f is not None]

        # 7. Collectible Power-ups & Special Weapon Sprites
        p_boots = self._load_png("sprites", "powerup_boots.png")
        p_red_boom = self._load_png("sprites", "powerup_red_boomerang.png")
        p_muhlaser = self._load_png("sprites", "powerup_muhlaser.png")
        boom_red = self._load_png("sprites", "boomerang_red.png")

        # 8. Icy World Enemies: Stink Bug, Ice Wolf Spider & Falo Snowman Boss
        sb0 = self._load_png("sprites", "stink_bug_0.png")
        sb1 = self._load_png("sprites", "stink_bug_1.png")
        sp_camo = self._load_png("sprites", "ice_spider_camo.png")
        sp_stalk = self._load_png("sprites", "ice_spider_stalk.png")
        sp_leap = self._load_png("sprites", "ice_spider_leap.png")
        f_idle = self._load_png("sprites", "falo_idle.png")
        f_idle_1 = self._load_png("sprites", "falo_idle_1.png")
        f_throw = self._load_png("sprites", "falo_throw.png")
        f_throw_1 = self._load_png("sprites", "falo_throw_1.png")
        f_vuln = self._load_png("sprites", "falo_vulnerable.png")
        f_melt = self._load_png("sprites", "falo_melt.png")

        # 8B. Underwater Enemies & Demon Shark Boss
        pir0 = self._load_png("sprites", "piranha_0.png")
        pir1 = self._load_png("sprites", "piranha_1.png")
        if pir0 is None: pir0 = pygame.Surface((28, 20), pygame.SRCALPHA)
        if pir1 is None: pir1 = pir0
        ang0 = self._load_png("sprites", "angler_0.png")
        ang1 = self._load_png("sprites", "angler_1.png")
        if ang0 is None: ang0 = pygame.Surface((32, 26), pygame.SRCALPHA)
        if ang1 is None: ang1 = ang0
        jel0 = self._load_png("sprites", "jelly_0.png")
        jel1 = self._load_png("sprites", "jelly_1.png")
        if jel0 is None: jel0 = pygame.Surface((24, 28), pygame.SRCALPHA)
        if jel1 is None: jel1 = jel0
        sh_idle = self._load_png("sprites", "shark_idle.png")
        sh_idle_1 = self._load_png("sprites", "shark_idle_1.png")
        sh_charge = self._load_png("sprites", "shark_charge.png")
        sh_roar = self._load_png("sprites", "shark_roar.png")
        sh_dazed = self._load_png("sprites", "shark_dazed.png")
        sh_enraged = self._load_png("sprites", "shark_enraged.png")

        # 8C. Level 2 Sky Colossus: Tempest Roc Boss ('K')
        def _make_roc_sprite(pose="idle"):
            surf = pygame.Surface((84, 72), pygame.SRCALPHA)
            wing_col = (52, 92, 168) if pose != "enraged" else (115, 65, 195)
            wing_hi = (105, 185, 245) if pose != "enraged" else (255, 225, 95)
            body_col = (44, 68, 126) if pose != "enraged" else (85, 42, 145)
            beak_col = (255, 205, 65)
            crest_col = (255, 235, 110) if pose != "dazed" else (140, 215, 245)

            wing_dy = 0 if pose == "idle" else (-10 if pose == "idle_1" else (8 if pose == "swoop" else -6))
            # Outstretched Left & Right Storm Wings
            left_wing = [(42, 34), (16, 18 + wing_dy), (2, 24 + wing_dy), (10, 40 + wing_dy // 2), (28, 44)]
            right_wing = [(42, 34), (68, 18 + wing_dy), (82, 24 + wing_dy), (74, 40 + wing_dy // 2), (56, 44)]
            pygame.draw.polygon(surf, wing_col, left_wing)
            pygame.draw.polygon(surf, wing_col, right_wing)
            pygame.draw.polygon(surf, wing_hi, left_wing, 2)
            pygame.draw.polygon(surf, wing_hi, right_wing, 2)
            # Wingtip Storm Feathers
            for fx in (6, 12, 18, 66, 72, 78):
                fy = 28 + wing_dy // 2
                pygame.draw.line(surf, (220, 245, 255), (fx, fy), (fx + (-3 if fx < 42 else 3), fy + 10), 2)

            # Tail Plumage & Golden Talons
            pygame.draw.polygon(surf, body_col, [(34, 48), (50, 48), (56, 66), (42, 62), (28, 66)])
            for tx in (34, 48):
                pygame.draw.line(surf, beak_col, (tx, 52), (tx - 3, 62), 2)
                pygame.draw.line(surf, beak_col, (tx, 52), (tx + 3, 62), 2)

            # Armored Raptor Torso & Head
            pygame.draw.ellipse(surf, body_col, (28, 22, 28, 32))
            pygame.draw.ellipse(surf, wing_hi, (30, 24, 24, 26), 1)
            pygame.draw.circle(surf, body_col, (34, 18), 11)
            # Crown Lightning Crest
            pygame.draw.polygon(surf, crest_col, [(34, 10), (42, 2), (40, 12), (48, 6), (44, 16)])
            # Hooked Golden Beak (facing Left by default, flipped when facing_right=True)
            pygame.draw.polygon(surf, beak_col, [(24, 16), (14, 20), (22, 24)])
            # Eye / Dazed Spiral
            if pose == "dazed":
                pygame.draw.circle(surf, (255, 240, 90), (30, 17), 4, 1)
                pygame.draw.circle(surf, (130, 245, 255), (26, 8), 2)
                pygame.draw.circle(surf, (255, 235, 110), (44, 8), 2)
            else:
                eye_c = (255, 75, 95) if pose in ("swoop", "roar", "enraged") else (255, 235, 110)
                pygame.draw.circle(surf, eye_c, (30, 17), 3)
                if pose == "enraged":
                    pygame.draw.line(surf, (110, 245, 255), (16, 12), (68, 12), 1)
            return surf

        roc_anims = {}
        for pose in ("idle", "idle_1", "swoop", "roar", "dazed", "enraged"):
            roc_anims[pose] = self._load_png("sprites", f"roc_{pose}.png") or _make_roc_sprite(pose)

        # 9. Friendly NPC Frogs (Elder Tree Frog & Village Shopkeeper)
        elder_frames = [self._load_png("sprites", f"npc_elder_{i}.png") for i in range(4)]
        shop_frames = [self._load_png("sprites", f"npc_shopkeeper_{i}.png") for i in range(4)]

        return {
            "beetle": {
                "right": [b0, b1],
                "left": [pygame.transform.flip(b0, True, False), pygame.transform.flip(b1, True, False)],
                "stunned": [b_stun, pygame.transform.flip(b_stun, True, False)],
            },
            "fly": {
                "right": [f0, f1],
                "left": [pygame.transform.flip(f0, True, False), pygame.transform.flip(f1, True, False)],
            },
            "ant": {
                "right": [a0, a1],
                "left": [pygame.transform.flip(a0, True, False), pygame.transform.flip(a1, True, False)],
                "charge_right": a_chg,
                "charge_left": pygame.transform.flip(a_chg, True, False),
                "stunned": [a_stun, pygame.transform.flip(a_stun, True, False)],
            },
            "spider": {
                "idle": [sp0, sp1],
                "drop": sp_drop,
                "stunned": [sp_stun],
            },
            "mantis": {
                "armored_right": m_arm_r,
                "armored_left": m_arm_l,
                "armored_1_right": m_arm_1_r,
                "armored_1_left": m_arm_1_l,
                "dive_right": m_dive_r,
                "dive_left": m_dive_l,
                "exposed_right": m_exp_r,
                "exposed_left": m_exp_l,
                "exposed_1_right": m_exp_1_r,
                "exposed_1_left": m_exp_1_l,
                "enraged_right": m_enr_r,
                "enraged_left": m_enr_l,
            },
            "hound": {
                "idle": h_idle,
                "idle_1": h_idle_1 if h_idle_1 is not None else h_idle,
                "lunge": h_lunge,
                "dazed": h_dazed,
                "howl": h_howl,
                "flame": h_flame if h_flame is not None else h_howl,
                "projectile": h_proj,
            },
            "toad": {
                "idle": t_idle,
                "idle_1": t_idle_1 if t_idle_1 is not None else t_idle,
                "walk_0": t_walk_0 if t_walk_0 is not None else t_idle,
                "walk_1": t_walk_1 if t_walk_1 is not None else t_idle,
                "slam": t_slam,
                "punch": t_punch,
                "dazed": t_dazed,
                "enraged": t_enrage,
                "idle_frames": t_idle_frames or ([t_idle, t_idle_1] if t_idle_1 else [t_idle]),
                "walk_frames": t_walk_frames or ([t_walk_0, t_walk_1] if t_walk_0 and t_walk_1 else [t_idle]),
                "slam_frames": t_slam_frames or [t_slam],
                "punch_frames": t_punch_frames or [t_punch],
                "dazed_frames": t_dazed_frames or [t_dazed],
                "enraged_frames": t_enraged_frames or [t_enrage],
            },
            "powerups": {
                "stomping_boots": p_boots,
                "red_boomerang": p_red_boom,
                "muhlaser": p_muhlaser,
                "boomerang_red": boom_red,
            },
            "stink_bug": {
                "right": [sb0, sb1] if sb0 and sb1 else [],
                "left": [pygame.transform.flip(sb0, True, False), pygame.transform.flip(sb1, True, False)] if sb0 and sb1 else [],
            },
            "ice_spider": {
                "camo": sp_camo,
                "stalk_right": sp_stalk,
                "stalk_left": pygame.transform.flip(sp_stalk, True, False) if sp_stalk else None,
                "leap": sp_leap,
                "leap_right": sp_leap,
                "leap_left": pygame.transform.flip(sp_leap, True, False) if sp_leap else None,
            },
            "falo": {
                "idle": f_idle,
                "idle_1": f_idle_1 if f_idle_1 is not None else f_idle,
                "throw": f_throw,
                "throw_1": f_throw_1 if f_throw_1 is not None else f_throw,
                "vulnerable": f_vuln if f_vuln is not None else f_idle,
                "melt": f_melt,
            },
            "piranha": {
                "right": [pir0, pir1],
                "left": [pygame.transform.flip(pir0, True, False), pygame.transform.flip(pir1, True, False)],
            },
            "angler": {
                "right": [ang0, ang1],
                "left": [pygame.transform.flip(ang0, True, False), pygame.transform.flip(ang1, True, False)],
            },
            "jelly": {
                "idle": [jel0, jel1],
            },
            "shark": {
                "idle": sh_idle,
                "idle_1": sh_idle_1 if sh_idle_1 is not None else sh_idle,
                "charge": sh_charge if sh_charge is not None else sh_idle,
                "roar": sh_roar if sh_roar is not None else sh_idle,
                "dazed": sh_dazed if sh_dazed is not None else sh_idle,
                "enraged": sh_enraged if sh_enraged is not None else sh_idle,
            },
            "roc": roc_anims,
            "npc_elder": [s for s in elder_frames if s is not None],
            "npc_shopkeeper": [s for s in shop_frames if s is not None],
        }

