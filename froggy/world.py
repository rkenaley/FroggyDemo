"""
Froggy 16-Bit Metroidvania — Tilemap Room Parser, WorldManager, Save & Boss Rush Systems.
"""

from .constants import (
    json, math, os, random, pygame,
    TILE_SIZE, INTERNAL_WIDTH, INTERNAL_HEIGHT, TARGET_FPS,
    TRANSITION_FADE_SPEED, PLAYER_MAX_HP,
    DEFAULT_FROGGY_STYLE, FROGGY_STYLE_MAP,
    COLOR_DOOR_GLOW, COLOR_BOSS_GOLD,
    _get_overlay_surface, _get_rotated_surface,
)
from .entities import (
    HangingVine, FireflySpore, Particle, CollectiblePowerup,
    MossBeetle, BuzzFly, SoldierAnt, ShadowSpider,
    SteamParticle, PoisonGasCloud, ThermalHeatVent, StinkBug,
    IceWolfSpider, FrostWindLayer, AirBubble,
    RazorPiranha, AbyssalAngler, VoltJelly, FriendlyNPC,
)
from .bosses import (
    EmperorMantis, DreadHoundBoss, GigaToadBoss,
    FaloSnowmanBoss, DemonSharkBoss, TempestRocBoss,
)


class SpeedrunTimer:
    """
    High-precision 60 FPS Speedrun Split Timer with MM:SS.xx formatting,
    stage split tracking, and personal best comparison.
    """
    def __init__(self):
        self.total_frames = 0
        self.stage_frames = 0
        self.running = False
        self.splits = []  # List of (stage_label, stage_frames, cumulative_frames)

    def reset(self):
        self.total_frames = 0
        self.stage_frames = 0
        self.running = False
        self.splits.clear()

    def start(self):
        self.reset()
        self.running = True

    def tick(self):
        if self.running:
            self.total_frames += 1
            self.stage_frames += 1

    def record_split(self, stage_label):
        entry = (stage_label, self.stage_frames, self.total_frames)
        self.splits.append(entry)
        self.stage_frames = 0
        return entry

    @staticmethod
    def format_frames(frames):
        total_seconds = max(0.0, frames / float(TARGET_FPS))
        minutes = int(total_seconds // 60)
        seconds = int(total_seconds % 60)
        hundredths = int(round((total_seconds - int(total_seconds)) * 100)) % 100
        return f"{minutes:02d}:{seconds:02d}.{hundredths:02d}"


class BossRushManager:
    """
    Chapter 7G: Arcade Boss Rush & Speedrun Split Timer!
    A dedicated time-attack mode challenging players to defeat all 5 bosses
    back-to-back with a split timer that flashes after each boss defeat and
    displays total time upon completion (while dying immediately ends the rush):
      Stage 1: Emperor Mantis ('boss_sanctum')
      Stage 2: The Dread Hound ('hound_sanctum')
      Stage 3: Giga Toad ('toad_colosseum')
      Stage 4: Falo the Evil Snowman ('falo_arena')
      Stage 5: Demon Shark ('shark_sanctum')
    """
    RECORDS_FILE = "boss_rush_records.json"
    STAGES = [
        ("boss_sanctum", "1. EMPEROR MANTIS"),
        ("hound_sanctum", "2. DREAD HOUND"),
        ("toad_colosseum", "3. GIGA TOAD"),
        ("falo_arena", "4. FALO SNOWMAN"),
        ("shark_sanctum", "5. DEMON SHARK"),
        ("l2_sky_sanctum", "6. TEMPEST ROC"),
    ]

    def __init__(self):
        self.timer = SpeedrunTimer()
        self.active = False
        self.individual_mode = False
        self.trial_room_id = None
        self.trial_label = ""
        self.completed = False
        self.failed = False
        self.is_new_pb = False
        self.stage_index = 0
        self.stage_clear_Pending = False
        self.advance_timer = 0
        self.split_flash_timer = 0
        self.completion_age = 0
        self.best_total_frames = None
        self.best_splits = {}
        self.best_individual_times = {}
        self.load_records()

    def load_records(self):
        if os.path.exists(self.RECORDS_FILE):
            try:
                with open(self.RECORDS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.best_total_frames = data.get("best_total_frames")
                self.best_splits = data.get("best_splits", {})
                self.best_individual_times = data.get("individual_bosses", {})
            except Exception:
                pass

    def save_records(self):
        data = {
            "best_total_frames": self.best_total_frames,
            "best_splits": self.best_splits,
            "individual_bosses": self.best_individual_times,
        }
        try:
            with open(self.RECORDS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def get_individual_best(self, room_id):
        """Returns recorded best frame count for a single boss arena, or None."""
        val = self.best_individual_times.get(room_id)
        return int(val) if isinstance(val, (int, float)) else None

    @staticmethod
    def _reset_arcade_player(player):
        """Standardizes Froggy's arcade loadout (boots + boomerang, no Muhlaser)."""
        player.max_hp = PLAYER_MAX_HP
        player.hp = PLAYER_MAX_HP
        player.body_temp = 100.0
        player.oxygen = 100.0
        player.hypothermia_timer = 0
        player.overheat_timer = 0
        player.drown_timer = 0
        player.has_stomping_boots = True
        player.has_red_boomerang = True
        player.has_muhlaser = False
        player.has_vitality_heart = False
        player.has_abyssal_pearl = False
        player.laser_charge = 0

    def fail_rush(self):
        """Immediately ends Boss Rush or Boss Time Trial when Froggy dies (never records a win)."""
        self.active = False
        self.failed = True
        self.completed = False
        self.stage_clear_Pending = False
        self.timer.running = False
        self.split_flash_timer = 0
        self.completion_age = 0

    def reset_ui(self):
        """Clears Boss Rush / Time Trial state so completion overlays never leak into Adventure/Builder."""
        self.active = False
        self.completed = False
        self.failed = False
        self.stage_clear_Pending = False
        self.timer.running = False
        self.split_flash_timer = 0
        self.completion_age = 0

    def start_rush(self, world, player, camera, audio=None):
        self.active = True
        self.individual_mode = False
        self.trial_room_id = None
        self.trial_label = ""
        self.completed = False
        self.failed = False
        self.is_new_pb = False
        self.stage_index = 0
        self.stage_clear_Pending = False
        self.advance_timer = 0
        self.split_flash_timer = 0
        self.timer.start()

        # Reset all boss rooms so all 5 bosses are alive and ready
        world.game_mode = "BOSS_RUSH"
        world.defeated_bosses.clear()
        for room_id, _ in self.STAGES:
            if room_id in world.rooms:
                world.rooms[room_id].boss_defeated = False

        self._reset_arcade_player(player)

        first_room_id, first_label = self.STAGES[0]
        world.warp_directly_to_room(first_room_id, player, camera, audio)
        boss = world.current_room.get_active_boss()
        if boss and not boss.awakened:
            boss.awaken()
        world.current_room.show_banner(f"BOSS RUSH STAGE 1/{len(self.STAGES)}: {first_label} - GO!")

    def start_individual_trial(self, stage_idx, world, player, camera, audio=None):
        """Starts an Individual Boss Time Trial in a single chosen boss arena with PB tracking."""
        self.active = True
        self.individual_mode = True
        self.completed = False
        self.failed = False
        self.is_new_pb = False
        self.stage_index = int(stage_idx) % len(self.STAGES)
        room_id, stage_label = self.STAGES[self.stage_index]
        self.trial_room_id = room_id
        self.trial_label = stage_label
        self.stage_clear_Pending = False
        self.advance_timer = 0
        self.split_flash_timer = 0
        self.timer.start()

        world.game_mode = "BOSS_TRIAL"
        world.defeated_bosses.clear()
        if room_id in world.rooms:
            world.rooms[room_id].boss_defeated = False
            world.rooms[room_id].rebuild_geometry(respawn_enemies=True)

        self._reset_arcade_player(player)
        world.warp_directly_to_room(room_id, player, camera, audio)
        boss = world.current_room.get_active_boss()
        if boss and not boss.awakened:
            boss.awaken()
        pb = self.get_individual_best(room_id)
        pb_txt = f" (BEST: {SpeedrunTimer.format_frames(pb)})" if pb is not None else ""
        world.current_room.show_banner(f"TIME TRIAL: {stage_label}{pb_txt} - GO!")

    def update(self, world, player, camera, audio=None):
        if self.completed:
            self.completion_age = getattr(self, "completion_age", 0) + 1
            return
        if not self.active or self.failed:
            return

        # Dying immediately ends Boss Rush / Boss Trial and NEVER counts as defeating the boss!
        if player is None or player.hp <= 0:
            self.fail_rush()
            return

        if self.split_flash_timer > 0:
            self.split_flash_timer -= 1

        room = world.current_room
        expected_room_id, stage_label = self.STAGES[self.stage_index]

        if self.individual_mode:
            if room.room_id != expected_room_id:
                return
            self.timer.tick()
            if room.boss_defeated or room.get_active_boss() is None:
                room.boss_defeated = True
                elapsed = self.timer.total_frames
                self.timer.record_split(stage_label)
                prev_best = self.get_individual_best(expected_room_id)
                self.is_new_pb = (prev_best is None) or (elapsed < prev_best)
                if self.is_new_pb:
                    self.best_individual_times[expected_room_id] = elapsed
                self.save_records()
                self.completed = True
                self.timer.running = False
                self.split_flash_timer = 240
                final_str = SpeedrunTimer.format_frames(elapsed)
                pb_tag = " [NEW RECORD!]" if self.is_new_pb else ""
                room.show_banner(f"{stage_label} DEFEATED! TIME: {final_str}{pb_tag}")
                if audio:
                    audio.play_sfx("powerup")
            return

        if not self.stage_clear_Pending:
            if room.room_id != expected_room_id:
                return
            self.timer.tick()
            # Check if current stage boss is genuinely defeated while player is alive
            if room.boss_defeated or room.get_active_boss() is None:
                room.boss_defeated = True
                _, stage_f, cum_f = self.timer.record_split(stage_label)
                if stage_label not in self.best_splits or stage_f < self.best_splits[stage_label]:
                    self.best_splits[stage_label] = stage_f

                # Flash the split overlay after each boss defeat!
                self.split_flash_timer = 180

                if self.stage_index + 1 >= len(self.STAGES):
                    # All 5 bosses defeated! Display total time!
                    self.completed = True
                    self.timer.running = False
                    is_pb = (self.best_total_frames is None) or (self.timer.total_frames < self.best_total_frames)
                    self.is_new_pb = is_pb
                    if is_pb:
                        self.best_total_frames = self.timer.total_frames
                    self.save_records()
                    final_str = SpeedrunTimer.format_frames(self.timer.total_frames)
                    pb_tag = " [NEW RECORD!]" if is_pb else ""
                    room.show_banner(f"ALL BOSSES DEFEATED! TOTAL TIME: {final_str}{pb_tag}")
                    if audio:
                        audio.play_sfx("powerup")
                else:
                    self.stage_clear_Pending = True
                    self.advance_timer = 110
                    player.hp = min(getattr(player, "max_hp", PLAYER_MAX_HP), player.hp + 2)
                    player.body_temp = 100.0
                    player.oxygen = 100.0
                    split_str = SpeedrunTimer.format_frames(stage_f)
                    tot_str = SpeedrunTimer.format_frames(cum_f)
                    room.show_banner(f"STAGE {self.stage_index + 1}/{len(self.STAGES)} CLEAR! SPLIT: {split_str} (TOTAL: {tot_str})")
        else:
            self.advance_timer -= 1
            if self.advance_timer <= 0:
                self.stage_clear_Pending = False
                self.stage_index += 1
                next_room_id, next_label = self.STAGES[self.stage_index]
                world.warp_directly_to_room(next_room_id, player, camera, audio)
                boss = world.current_room.get_active_boss()
                if boss and not boss.awakened:
                    boss.awaken()
                world.current_room.show_banner(f"BOSS RUSH STAGE {self.stage_index + 1}/{len(self.STAGES)}: {next_label}!")

    def draw_split_hud(self, surface, font):
        """
        Renders the Boss Rush Split Timer panel or Individual Boss Time Trial stopwatch & PB card.
        """
        if (not self.active and not self.completed) or font is None:
            return

        if self.individual_mode:
            total_str = SpeedrunTimer.format_frames(self.timer.total_frames)
            pb_frames = self.get_individual_best(self.trial_room_id)
            pb_str = SpeedrunTimer.format_frames(pb_frames) if pb_frames is not None else "--:--.--"
            if not self.completed:
                pill_w, pill_h = 158, 28
                px = INTERNAL_WIDTH - pill_w - 6
                py = 8
                surface.blit(_get_overlay_surface(pill_w, pill_h, (10, 14, 26, 210)), (px, py))
                pygame.draw.rect(surface, (90, 235, 255), (px, py, pill_w, pill_h), 1, border_radius=4)
                surface.blit(font.render(f"TIME: {total_str}", True, (255, 235, 95)), (px + 8, py + 3))
                surface.blit(font.render(f"BEST: {pb_str}", True, (150, 225, 255)), (px + 8, py + 15))
                return

            panel_w, panel_h = 224, 78
            px = (INTERNAL_WIDTH - panel_w) // 2
            py = 52
            surface.blit(_get_overlay_surface(panel_w, panel_h, (10, 14, 26, 235)), (px, py))
            pygame.draw.rect(surface, (255, 215, 70), (px, py, panel_w, panel_h), 2, border_radius=5)
            pb_note = "  [NEW PB!]" if self.is_new_pb else ""
            surface.blit(font.render(f"TRIAL CLEAR: {self.trial_label}", True, (110, 250, 150)), (px + 10, py + 7))
            surface.blit(font.render(f"FINAL TIME: {total_str}{pb_note}", True, (255, 235, 95)), (px + 10, py + 23))
            surface.blit(font.render(f"BEST TIME:  {pb_str}", True, (255, 195, 80)), (px + 10, py + 38))
            surface.blit(font.render("[R] RETRY   [ESC] PAUSE / MENU", True, (180, 210, 240)), (px + 10, py + 56))
            return

        if not self.completed and self.split_flash_timer <= 0:
            return

        panel_w = 192
        panel_h = 30 + len(self.STAGES) * 12 + (14 if self.best_total_frames is not None else 2)
        px = (INTERNAL_WIDTH - panel_w) // 2 if self.completed else (INTERNAL_WIDTH - panel_w - 6)
        py = 46 if self.completed else 38

        surface.blit(_get_overlay_surface(panel_w, panel_h, (10, 14, 26, 230)), (px, py))
        border_col = (255, 215, 70) if self.completed else (90, 235, 255)
        pygame.draw.rect(surface, border_col, (px, py, panel_w, panel_h), 2 if self.completed else 1, border_radius=5)

        total_str = SpeedrunTimer.format_frames(self.timer.total_frames)
        hdr_prefix = "TOTAL TIME:" if self.completed else "SPLIT TIME:"
        header = font.render(f"{hdr_prefix} {total_str}", True, (255, 235, 95))
        surface.blit(header, (px + 8, py + 5))

        recorded_map = {lbl: (sf, cf) for lbl, sf, cf in self.timer.splits}
        for idx, (_, label) in enumerate(self.STAGES):
            ry = py + 19 + idx * 12
            if label in recorded_map:
                sf, cf = recorded_map[label]
                t_str = SpeedrunTimer.format_frames(sf if not self.completed else cf)
                col = (110, 250, 150)
            else:
                t_str = "--:--.--"
                col = (120, 140, 165)

            row_img = font.render(f"{label[:13]:<13} {t_str}", True, col)
            surface.blit(row_img, (px + 8, ry))

        if self.best_total_frames is not None:
            pb_str = SpeedrunTimer.format_frames(self.best_total_frames)
            pb_img = font.render(f"BEST TOTAL: {pb_str}", True, (255, 195, 80))
            surface.blit(pb_img, (px + 8, py + panel_h - 13))



class SettingsManager:
    """
    Persists user display/character preferences (such as Froggy's active sprite
    style) in 'froggy_settings.json' independently of world checkpoint saves.
    """
    SETTINGS_FILE = "froggy_settings.json"
    DEFAULT_STYLE = DEFAULT_FROGGY_STYLE

    @classmethod
    def load_settings(cls):
        if os.path.exists(cls.SETTINGS_FILE):
            try:
                with open(cls.SETTINGS_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    return data
            except Exception as e:
                print(f"[SettingsManager] Error loading settings: {e}")
        return {"froggy_style": cls.DEFAULT_STYLE}

    @classmethod
    def load_style(cls):
        style_id = cls.load_settings().get("froggy_style", cls.DEFAULT_STYLE)
        return style_id if style_id in FROGGY_STYLE_MAP else cls.DEFAULT_STYLE

    @classmethod
    def save_style(cls, style_id):
        resolved = style_id if style_id in FROGGY_STYLE_MAP else cls.DEFAULT_STYLE
        data = cls.load_settings()
        data["froggy_style"] = resolved
        try:
            with open(cls.SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"[SettingsManager] Error saving settings: {e}")
            return False


class SaveManager:
    """
    Chapter 7E: Checkpoint & Progress Persistence Manager
    Saves Froggy's adventure state to 'save_game.json' when touching Checkpoint
    Totems or saving via the Pause Menu, and restores state upon continue or respawn.
    """
    SAVE_FILE = "save_game.json"

    @classmethod
    def save_to_disk(cls, room_id, player, defeated_bosses=None, visited_rooms=None, world_manager=None):
        data = {
            "version": 1,
            "room_id": room_id,
            "player_x": float(player.x),
            "player_y": float(player.y),
            "hp": int(player.hp),
            "body_temp": float(getattr(player, "body_temp", 100.0)),
            "oxygen": float(getattr(player, "oxygen", 100.0)),
            "heat_guard_timer": int(getattr(player, "heat_guard_timer", 0)),
            "cold_guard_timer": int(getattr(player, "cold_guard_timer", 0)),
            "falo_heart_cooldown": int(getattr(player, "falo_heart_cooldown", 0)),
            "eaten_count": int(player.eaten_count),
            "has_stomping_boots": bool(getattr(player, "has_stomping_boots", False)),
            "has_red_boomerang": bool(getattr(player, "has_red_boomerang", False)),
            "has_muhlaser": bool(getattr(player, "has_muhlaser", False)),
            "has_vitality_heart": bool(getattr(player, "has_vitality_heart", False)),
            "max_hp": int(getattr(player, "max_hp", PLAYER_MAX_HP)),
            "has_falo_heart": bool(getattr(player, "has_falo_heart", False)),
            "has_abyssal_pearl": bool(getattr(player, "has_abyssal_pearl", False)),
            "equipped_secondary": getattr(player, "equipped_secondary", None),
            "key_fragments": list(getattr(player, "key_fragments", set())),
            "has_master_key": bool(getattr(player, "has_master_key", False)),
            "consumables": dict(getattr(player, "consumables", {})),
            "master_door_unlocked": bool(getattr(world_manager, "master_door_unlocked", False)) if world_manager else False,
            "level_2_unlocked": bool(getattr(world_manager, "level_2_unlocked", False)) if world_manager else False,
            "sanctuary_epilogue_seen": bool(getattr(world_manager, "sanctuary_epilogue_seen", False)) if world_manager else False,
            "sky_epilogue_seen": bool(getattr(world_manager, "sky_epilogue_seen", False)) if world_manager else False,
            "defeated_bosses": list(defeated_bosses) if defeated_bosses else [],
            "visited_rooms": list(visited_rooms) if visited_rooms else [room_id],
            "activated_checkpoints": list(getattr(world_manager, "activated_checkpoints", set())) if world_manager else [],
            "destroyed_burrow_rocks": {
                k: [list(rc) for rc in v]
                for k, v in getattr(world_manager, "destroyed_burrow_rocks", {}).items()
            } if world_manager else {},
            "shop_purchased": list(getattr(world_manager, "shop_purchased", set())) if world_manager else [],
        }
        try:
            with open(cls.SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            return True
        except Exception as e:
            print(f"[SaveManager] Error saving game: {e}")
            return False

    @classmethod
    def load_from_disk(cls):
        if not os.path.exists(cls.SAVE_FILE):
            return None
        try:
            with open(cls.SAVE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[SaveManager] Error loading game: {e}")
            return None

    @classmethod
    def has_save(cls):
        return os.path.exists(cls.SAVE_FILE)

    @classmethod
    def delete_save(cls):
        if os.path.exists(cls.SAVE_FILE):
            try:
                os.remove(cls.SAVE_FILE)
            except Exception:
                pass

    @classmethod
    def restore_to_game(cls, save_data, blueprints, assets, enemy_anims, animations, camera, audio=None):
        """Constructs WorldManager and FroggyPlayer from loaded save data safely."""
        saved_room = save_data.get("room_id", "level_1") if save_data else "level_1"
        if saved_room not in blueprints:
            saved_room = "level_1"
        world = WorldManager(blueprints, assets, enemy_anims, starting_room_id=saved_room, game_mode="ADVENTURE")
        if save_data:
            world.visited_rooms = set(save_data.get("visited_rooms", [saved_room]))
            world.defeated_bosses = set(save_data.get("defeated_bosses", []))
            world.activated_checkpoints = set(save_data.get("activated_checkpoints", []))
            world.shop_purchased = set(save_data.get("shop_purchased", []))
            raw_rocks = save_data.get("destroyed_burrow_rocks", {})
            world.destroyed_burrow_rocks = {
                r_id: {tuple(rc) for rc in coords}
                for r_id, coords in raw_rocks.items()
                if r_id in world.rooms
            }
            for r_id in world.defeated_bosses:
                if r_id in world.rooms:
                    world.rooms[r_id].boss_defeated = True
            for r_id in world.activated_checkpoints:
                if r_id in world.rooms:
                    world.rooms[r_id].checkpoint_active = True
            px = float(save_data.get("player_x", 64))
            py = float(save_data.get("player_y", 64))
            from .player import FroggyPlayer
            player = FroggyPlayer(px, py, animations)
            player.hp = int(save_data.get("hp", PLAYER_MAX_HP))
            player.body_temp = float(save_data.get("body_temp", 100.0))
            player.oxygen = float(save_data.get("oxygen", 100.0))
            player.heat_guard_timer = int(save_data.get("heat_guard_timer", 0))
            player.cold_guard_timer = int(save_data.get("cold_guard_timer", 0))
            player.falo_heart_cooldown = int(save_data.get("falo_heart_cooldown", 0))
            player.eaten_count = int(save_data.get("eaten_count", 0))
            player.has_stomping_boots = bool(save_data.get("has_stomping_boots", False))
            player.has_red_boomerang = bool(save_data.get("has_red_boomerang", False))
            player.has_muhlaser = bool(save_data.get("has_muhlaser", False))
            player.has_vitality_heart = bool(save_data.get("has_vitality_heart", False))
            player.max_hp = int(save_data.get("max_hp", 6 if player.has_vitality_heart else PLAYER_MAX_HP))
            player.has_falo_heart = bool(save_data.get("has_falo_heart", False))
            player.has_abyssal_pearl = bool(save_data.get("has_abyssal_pearl", False))
            player.equipped_secondary = save_data.get("equipped_secondary", None)
            player.key_fragments = set(save_data.get("key_fragments", []))
            player.has_master_key = bool(save_data.get("has_master_key", False))
            player.consumables = save_data.get("consumables", {"heart_nectar": 1, "chill_draught": 0, "warmth_broth": 0, "oxygen_reed": 0})
            world.master_door_unlocked = bool(save_data.get("master_door_unlocked", False))
            world.level_2_unlocked = bool(save_data.get("level_2_unlocked", False) or world.master_door_unlocked)
            world.sanctuary_epilogue_seen = bool(save_data.get("sanctuary_epilogue_seen", False))
            world.sky_epilogue_seen = bool(save_data.get("sky_epilogue_seen", False))
            world.key_fragments_cache = set(player.key_fragments)
        else:
            sx, sy = world.current_room.default_spawn
            from .player import FroggyPlayer
            player = FroggyPlayer(sx, sy, animations)

        world._enter_room(saved_room, spawn_x=player.x, spawn_y=player.y, player=player, camera=camera, audio=audio)
        return world, player


# =============================================================================
# CHAPTER 8. ASCII TILEMAP ROOM PARSER, AUTO-TILER & LUSH DECORATOR
# =============================================================================

class DoorPortal:
    def __init__(self, door_id, rect, target_room, target_door, spawn_offset_x, spawn_offset_y, is_master_key_door=False):
        self.door_id = door_id
        self.rect = rect
        self.target_room = target_room
        self.target_door = target_door
        self.spawn_offset_x = spawn_offset_x
        self.spawn_offset_y = spawn_offset_y
        self.is_master_key_door = is_master_key_door


class TileMapRoom:
    def __init__(self, room_id, blueprint, assets, enemy_anims):
        self.room_id = room_id
        self.title = blueprint["title"]
        self.theme = blueprint.get("theme", "canopy")
        self.bg_color = blueprint["bg_color"]
        self.map_coords = blueprint["map_coords"]
        self.map_grid = int(blueprint.get("map_grid", 1))
        self.has_bottomless_pit = bool(blueprint.get("has_bottomless_pit", False))
        self.horizontal_wrap = bool(blueprint.get("horizontal_wrap", False))
        self.frost_wind = FrostWindLayer() if room_id == "falo_arena" else None
        self.boss_trigger_x = blueprint.get("boss_trigger_x", None)
        self.door_configs = blueprint.get("doors", {})
        self.npc_configs = blueprint.get("npcs", [])
        self.assets = assets
        self.enemy_anims = enemy_anims

        raw_lines = blueprint["ascii_grid"]
        self.rows = len(raw_lines)
        self.cols = max(len(line) for line in raw_lines)
        self.grid = [list(line.ljust(self.cols, '.')) for line in raw_lines]

        self.world_width = self.cols * TILE_SIZE
        self.world_height = self.rows * TILE_SIZE

        self.solid_tiles = []
        self.autotiled_bricks = []   # List of (world_x, world_y, tile_surface)
        self.water_hazards = []      # List of pygame.Rect for glowing swamp pits / magma / submarine water
        self.waterfall_mists = []    # List of pygame.Rect for cooling waterfall mist ('c')
        self.bubble_vents = []       # List of pygame.Rect for submarine air bubble refill vents ('o')
        self.air_bubbles = []        # List of rising AirBubble entities
        self.heat_vents = []              # Active random ThermalHeatVent entities ('h')
        self.heat_vent_candidates = []   # Choice candidate coordinates parsed from 'h' tiles
        self.burrow_rocks = []       # List of pygame.Rect for Cracked Burrow Rocks ('r' / 'B')
        self.current_zones = []      # List of (pygame.Rect, dir_x, dir_y) for Underwater Currents ('<' / '>')
        self.grapple_nodes = []
        self.door_tiles = []         # List of (world_x, world_y, is_boss_door)
        self.doors = {}
        self.enemy_spawns = []
        self.npc_spawns = []         # List of (char, world_x, world_y) for 'e' and 'k'
        self.npcs = []               # List of FriendlyNPC instances
        self.powerup_spawns = []     # List of (char, world_x, world_y)
        self.enemies = []
        self.powerups = []           # List of CollectiblePowerup instances
        self.boss_projectiles = []
        self.particles = []
        self.poison_clouds = []
        self.steam_particles = []
        self.abyssal_vortices = []
        self.defeated_boss_remnants = []
        self.water_hazard_cells = set()
        self.checkpoint_pos = None
        self.checkpoint_positions = []
        self.checkpoint_active = False

        # Lush Ambiance Collections (Auto-populated from terrain geometry!)
        self.props_list = []         # List of (kind, world_x, world_y)
        self.hanging_vines = []      # List of HangingVine physics chains
        self.fireflies = []          # List of FireflySpore glowing particles

        self.default_spawn = (64, 64)
        self.active_player_ref = None
        self.boss_defeated = False       # Defeated bosses stay dead; unseals arena doors!
        self.boss_defeated_banner_timer = 0
        self.boss_awakening_banner_timer = 0
        self.custom_banner_text = ""
        self.custom_banner_timer = 0
        self.door_locked_hint_timer = 0  # Timer showing "Gate Sealed" warning prompt
        self.screen_shake_timer = 0
        self.sinister_ambience_active = (self.theme == "sanctum")

        self.rebuild_geometry(respawn_enemies=True)

    def show_banner(self, text):
        """Displays a prominent banner message across the top-center HUD."""
        self.custom_banner_text = text
        self.custom_banner_timer = 220

    def _is_solid_cell(self, r, c):
        """Returns True if (r, c) is a solid '#' tile (or outside map bounds)."""
        if r < 0 or r >= self.rows or c < 0 or c >= self.cols:
            return True
        return self.grid[r][c] == '#'

    def rebuild_geometry(self, respawn_enemies=True):
        self.solid_tiles.clear()
        self.autotiled_bricks.clear()
        self.water_hazards.clear()
        self.water_hazard_cells.clear()
        self.waterfall_mists.clear()
        self.bubble_vents.clear()
        self.air_bubbles.clear()
        self.heat_vents.clear()
        self.heat_vent_candidates.clear()
        self.burrow_rocks.clear()
        self.current_zones.clear()
        self.grapple_nodes.clear()
        self.door_tiles.clear()
        self.doors.clear()
        self.enemy_spawns.clear()
        self.npc_spawns.clear()
        self.powerup_spawns.clear()
        self.powerups.clear()
        self.props_list.clear()
        self.hanging_vines.clear()
        self.defeated_boss_remnants.clear()
        self.checkpoint_pos = None
        self.checkpoint_positions.clear()

        door_bounds = {}
        rng = random.Random(hash(self.room_id) & 0xFFFFFFFF)

        for row in range(self.rows):
            col = 0
            while col < self.cols:
                char = self.grid[row][col]
                world_x = col * TILE_SIZE
                world_y = row * TILE_SIZE

                if char == '#':
                    start_col = col
                    while col < self.cols and self.grid[row][col] == '#':
                        wx = col * TILE_SIZE
                        # Compute 4-Bit Neighbor Bitmask (N=1, E=2, S=4, W=8)
                        mask = 0
                        if self._is_solid_cell(row - 1, col): mask |= 1
                        if self._is_solid_cell(row, col + 1): mask |= 2
                        if self._is_solid_cell(row + 1, col): mask |= 4
                        if self._is_solid_cell(row, col - 1): mask |= 8

                        # Use Sanctum tiles on boss/palace sanctums or the boss side of Level 1
                        is_sanctum_zone = (self.theme in ("sanctum", "hound_palace")) or (
                            self.boss_trigger_x is not None and wx >= self.boss_trigger_x - 64
                        )
                        if self.theme in ("ice", "volcanic", "underwater", "tree_ascent", "sky_clouds"):
                            t_set = self.assets.autotiles[self.theme]
                        elif is_sanctum_zone:
                            t_set = self.assets.autotiles["sanctum"]
                        else:
                            t_set = self.assets.autotiles["jungle"]
                        if mask == 15 and ((row * 7 + col * 13) % 5 == 0):
                            tex = t_set["15_alt"]
                        else:
                            tex = t_set[mask]
                        self.autotiled_bricks.append((wx, world_y, tex))

                        if self.theme not in ("ice", "volcanic", "sky_clouds"):
                            # Auto-Plant Lush Foliage on exposed top mossy surfaces (when North is air)
                            if row > 1 and self.grid[row - 1][col] in ('.', '~'):
                                roll = rng.random()
                                if roll < 0.22:
                                    self.props_list.append(("grass", wx, world_y - 8))
                                elif roll < 0.34:
                                    self.props_list.append(("fern", wx, world_y - 15))
                                elif roll < 0.41:
                                    shroom_kind = rng.choice(["shroom_cyan", "shroom_magenta", "shroom_gold"])
                                    self.props_list.append((shroom_kind, wx, world_y - 16))
                                elif (
                                    roll < 0.44 and not is_sanctum_zone and
                                    col + 1 < self.cols and self.grid[row][col + 1] == '#' and
                                    self.grid[row - 1][col + 1] == '.'
                                ):
                                    self.props_list.append(("frog_statue", wx, world_y - 32))

                            # Auto-Hang Physics Vines from exposed ceiling undersides (when South is air)
                            if row > 0 and row + 2 < self.rows and self.grid[row + 1][col] == '.' and self.grid[row + 2][col] == '.':
                                if rng.random() < 0.14:
                                    segs = rng.randint(5, 9)
                                    self.hanging_vines.append(
                                        HangingVine(wx + 8, world_y + 15, num_segments=segs, sinister=is_sanctum_zone)
                                    )

                        col += 1

                    merged_width = (col - start_col) * TILE_SIZE
                    self.solid_tiles.append(
                        pygame.Rect(start_col * TILE_SIZE, world_y, merged_width, TILE_SIZE)
                    )
                    continue

                elif char in ('~', 'v'):
                    self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                    self.water_hazard_cells.add((row, col))

                elif char == 'c':
                    self.waterfall_mists.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))

                elif char == 'o':
                    vent_rect = pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE)
                    self.bubble_vents.append(vent_rect)
                    if self.theme == "underwater":
                        self.water_hazards.append(vent_rect)
                        self.water_hazard_cells.add((row, col))

                elif char == 'h':
                    self.heat_vent_candidates.append((world_x, world_y))

                elif char in ('e', 'k'):
                    self.npc_spawns.append((char, world_x, world_y))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char == 'G':
                    self.grapple_nodes.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char == 'S':
                    self.default_spawn = (world_x, world_y)
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                # Check configured door portals BEFORE totems/checkpoints/enemies/powerups so doors are never shadowed
                elif char in self.door_configs:
                    tile_rect = pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE)
                    cfg = self.door_configs[char]
                    boss_targets = ("boss_sanctum", "hound_sanctum", "toad_colosseum", "falo_arena", "shark_sanctum", "l2_sky_sanctum")
                    is_boss_d = (cfg.get("target_room") in boss_targets) or (self.theme in ("sanctum", "hound_palace")) or (self.boss_trigger_x is not None)
                    self.door_tiles.append((world_x, world_y, is_boss_d, char))
                    if self.theme == "underwater":
                        self.water_hazards.append(tile_rect)
                        self.water_hazard_cells.add((row, col))
                    if char not in door_bounds:
                        door_bounds[char] = tile_rect
                    else:
                        door_bounds[char] = door_bounds[char].union(tile_rect)

                elif char == 'T':
                    self.props_list.append(("mantis_totem", world_x - 4, world_y - 16))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char == 'X':
                    self.checkpoint_pos = (world_x, world_y - 16)
                    self.checkpoint_positions.append((world_x, world_y - 16))
                    self.props_list.append(("checkpoint_totem", world_x, world_y - 16))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char in ('<', '>'):
                    c_dir_x = -1.0 if char == '<' else 1.0
                    # Current stream zone spans vertically across the lane
                    self.current_zones.append((pygame.Rect(world_x, world_y - TILE_SIZE, TILE_SIZE, TILE_SIZE * 3), c_dir_x, 0.0))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char in ('r', 'B'):
                    rock_rect = pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE)
                    self.burrow_rocks.append(rock_rect)
                    self.solid_tiles.append(rock_rect)

                elif char in ('E', 'F', 'N', 'W', 'M', 'H', 'Q', 'b', 'w', 'O', 'p', 'a', 'j', 's', 'D', 'K'):
                    self.enemy_spawns.append((char, world_x, world_y))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char in ('J', 'R', 'L', 'V'):
                    self.powerup_spawns.append((char, world_x, world_y))
                    if self.theme == "underwater":
                        self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                        self.water_hazard_cells.add((row, col))

                elif char == '.' and self.theme == "underwater":
                    self.water_hazards.append(pygame.Rect(world_x, world_y, TILE_SIZE, TILE_SIZE))
                    self.water_hazard_cells.add((row, col))

                col += 1

        for door_char, union_rect in door_bounds.items():
            cfg = self.door_configs.get(door_char)
            if cfg:
                is_master = bool(cfg.get("is_master_key_door")) or (
                    self.room_id == "toad_colosseum" and cfg.get("target_room") == "victory_chamber"
                )
                self.doors[door_char] = DoorPortal(
                    door_id=door_char,
                    rect=union_rect,
                    target_room=cfg["target_room"],
                    target_door=cfg["target_door"],
                    spawn_offset_x=cfg["spawn_offset_x"],
                    spawn_offset_y=cfg["spawn_offset_y"],
                    is_master_key_door=is_master,
                )

        # Populate floating bioluminescent fireflies / spores across the room
        num_fireflies = max(18, int((self.world_width * self.world_height) / 14000))
        self.fireflies = [
            FireflySpore(self.world_width, self.world_height, sinister=(self.theme in ("sanctum", "hound_palace")))
            for _ in range(num_fireflies)
        ]

        # Spawn initial random geothermal heat vents across curated choice locations ('h')
        self._replenish_heat_vents()

        if respawn_enemies:
            self.spawn_enemies()

    def _replenish_heat_vents(self, target_count=2):
        """Spawns random active ThermalHeatVent entities across curated choice locations ('h')."""
        if not self.heat_vent_candidates:
            return
        want = min(target_count, len(self.heat_vent_candidates))
        active_coords = {(int(hv.x), int(hv.y)) for hv in self.heat_vents if hv.is_active}
        available = [(wx, wy) for (wx, wy) in self.heat_vent_candidates if (int(wx), int(wy)) not in active_coords]
        random.shuffle(available)
        while len(self.heat_vents) < want and available:
            wx, wy = available.pop()
            self.heat_vents.append(ThermalHeatVent(wx, wy, index=len(self.heat_vents)))

    def spawn_enemies(self):
        self.enemies.clear()
        self.npcs.clear()
        self.powerups.clear()
        self.boss_projectiles.clear()
        self.particles.clear()
        self.poison_clouds.clear()
        self.steam_particles.clear()
        self.air_bubbles.clear()
        self.abyssal_vortices.clear()
        self.sinister_ambience_active = (self.theme in ("sanctum", "hound_palace"))

        # Spawn Friendly NPC Frogs (Elders & Shopkeepers) from blueprint configs & ASCII grid ('e', 'k')
        for npc_cfg in self.npc_configs:
            npc = FriendlyNPC(
                x=npc_cfg["x"],
                y=npc_cfg["y"],
                kind=npc_cfg.get("kind", "elder"),
                name=npc_cfg.get("name"),
                dialogue=npc_cfg.get("dialogue"),
                shop_cost=npc_cfg.get("shop_cost", 1),
                shop_item=npc_cfg.get("shop_item"),
                enemy_anims=self.enemy_anims,
            )
            npc.snap_to_ground(self)
            self.npcs.append(npc)
        for char, wx, wy in self.npc_spawns:
            kind = "shopkeeper" if char == 'k' else "elder"
            # Avoid duplicating if a blueprint npc_cfg is already at the same spot
            if not any(math.hypot(n.x - wx, n.y - (wy - 12)) < 48 for n in self.npcs):
                npc = FriendlyNPC(wx, wy - 12, kind=kind, enemy_anims=self.enemy_anims)
                npc.snap_to_ground(self)
                self.npcs.append(npc)

        # Spawn relic pedestals (if not already collected by Froggy), hovering flush above floor tiles
        for char, wx, wy in self.powerup_spawns:
            py = wy - 8
            if char == 'J':
                if not (self.active_player_ref and getattr(self.active_player_ref, "has_stomping_boots", False)):
                    self.powerups.append(CollectiblePowerup(wx, py, "stomping_boots", self.assets))
            elif char == 'R':
                if not (self.active_player_ref and getattr(self.active_player_ref, "has_red_boomerang", False)):
                    self.powerups.append(CollectiblePowerup(wx, py, "red_boomerang", self.assets))
            elif char == 'L':
                if not (self.active_player_ref and getattr(self.active_player_ref, "has_muhlaser", False)):
                    self.powerups.append(CollectiblePowerup(wx, py, "muhlaser", self.assets))
            elif char == 'V':
                if not (self.active_player_ref and getattr(self.active_player_ref, "has_vitality_heart", False)):
                    self.powerups.append(CollectiblePowerup(wx, py, "vitality_heart", self.assets))

        # Spawn troop enemies and colossi
        for char, wx, wy in self.enemy_spawns:
            if char == 'E':
                self.enemies.append(MossBeetle(wx, wy, self.enemy_anims))
            elif char == 'F':
                self.enemies.append(BuzzFly(wx, wy, self.enemy_anims))
            elif char == 'N':
                self.enemies.append(SoldierAnt(wx, wy, self.enemy_anims))
            elif char == 'W':
                self.enemies.append(ShadowSpider(wx, wy, self.enemy_anims))
            elif char == 'b':
                self.enemies.append(StinkBug(wx, wy, self.enemy_anims))
            elif char == 'w':
                self.enemies.append(IceWolfSpider(wx, wy, self.enemy_anims))
            elif char == 'p':
                self.enemies.append(RazorPiranha(wx, wy, self.enemy_anims))
            elif char == 'a':
                self.enemies.append(AbyssalAngler(wx, wy, self.enemy_anims))
            elif char == 'j':
                self.enemies.append(VoltJelly(wx, wy, self.enemy_anims))
            elif char == 'M':
                # Defeated bosses NEVER respawn! Once slain, they remain permanently defeated!
                if not self.boss_defeated:
                    boss = EmperorMantis(wx, wy, self.enemy_anims)
                    if self.theme == "sanctum":
                        boss.awaken()
                    self.enemies.append(boss)
            elif char == 'H':
                if not self.boss_defeated:
                    # Dread Hound is 80x76; align his feet with the bottom of the spawn tile (wy + TILE_SIZE)
                    hound_y = wy + TILE_SIZE - 76
                    boss = DreadHoundBoss(wx, hound_y, self.enemy_anims)
                    if self.theme == "sanctum":
                        boss.awaken()
                    self.enemies.append(boss)
            elif char == 'Q':
                if not self.boss_defeated:
                    # Giga Toad is 64x64; align his feet with the bottom of the spawn tile (wy + TILE_SIZE)
                    toad_y = wy + TILE_SIZE - 64
                    boss = GigaToadBoss(wx, toad_y, self.enemy_anims)
                    if self.theme == "sanctum":
                        boss.awaken()
                    self.enemies.append(boss)
            elif char == 'O':
                if not self.boss_defeated:
                    self.defeated_boss_remnants.clear()
                    boss = FaloSnowmanBoss(wx, wy, self.enemy_anims)
                    self.enemies.append(boss)
                elif not self.defeated_boss_remnants:
                    remnant = FaloSnowmanBoss(wx, wy, self.enemy_anims)
                    remnant.alive = False
                    remnant.hp = 0
                    self.defeated_boss_remnants.append(remnant)
            elif char in ('s', 'D'):
                if not self.boss_defeated:
                    boss = DemonSharkBoss(wx, wy, self.enemy_anims)
                    if self.room_id == "shark_sanctum":
                        boss.awaken()
                    self.enemies.append(boss)
            elif char == 'K':
                if not self.boss_defeated:
                    boss = TempestRocBoss(wx, wy, self.enemy_anims)
                    if self.room_id == "l2_sky_sanctum":
                        boss.awaken()
                    self.enemies.append(boss)

    def get_active_boss(self):
        for enemy in self.enemies:
            if enemy.alive and enemy.is_boss:
                return enemy
        return None

    def on_boss_defeated(self, audio=None, sfx_name="select"):
        """Finalizes boss defeat: marks room/world state, unseals doors, and resumes calm biome music."""
        already_defeated = self.boss_defeated
        self.boss_defeated = True
        self.boss_awakening_banner_timer = 0
        self.boss_defeated_banner_timer = max(self.boss_defeated_banner_timer, 280)
        self.sinister_ambience_active = False
        wm = getattr(self, "world_manager", None)
        if wm is None and getattr(self, "active_player_ref", None) is not None:
            wm = getattr(self.active_player_ref, "world_manager_ref", None)
        if wm is not None:
            wm.defeated_bosses.add(self.room_id)
        if not already_defeated:
            self.screen_shake_timer = max(self.screen_shake_timer, 60)
            for door in self.doors.values():
                self.spawn_particle_burst(door.rect.centerx, door.rect.centery, COLOR_BOSS_GOLD, count=35)
                self.spawn_particle_burst(door.rect.centerx, door.rect.centery, COLOR_DOOR_GLOW, count=30)
        if audio:
            if sfx_name:
                audio.play_sfx(sfx_name)
            audio.play_room_music(self)

    def spawn_particle_burst(self, x, y, color, count=12):
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(1.0, 3.8)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed - 1.0
            self.particles.append(Particle(x, y, vx, vy, color, random.randint(14, 26)))

    def update_entities(self, player, audio=None, pulse_timer=0):
        self.active_player_ref = player
        boss = self.get_active_boss()

        # Check if Froggy just crossed the Boss Awakening threshold!
        if boss is not None and not boss.awakened:
            trigger_x = self.boss_trigger_x if self.boss_trigger_x is not None else (boss.home_x - 220)
            if player.center_x >= trigger_x:
                boss.awaken()
                self.sinister_ambience_active = True
                self.boss_awakening_banner_timer = 190
                self.screen_shake_timer = 45
                if audio:
                    boss_n = getattr(boss, "name", "")
                    if boss_n == "THE DREAD HOUND":
                        audio.play_sfx("hound_roar")
                        audio.play_music("boss_hound")
                    elif boss_n == "GIGA TOAD":
                        audio.play_sfx("toad_grunt")
                        audio.play_music("boss_toad")
                    elif boss_n == "FALO THE EVIL SNOWMAN":
                        audio.play_sfx("boss_roar")
                        audio.play_music("boss_snowman")
                    elif boss_n in ("DEMON SHARK", "ABYSSAL DEMON SHARK"):
                        audio.play_sfx("boss_roar")
                        audio.play_music("boss_shark")
                    elif boss_n == "TEMPEST ROC":
                        audio.play_sfx("boss_roar")
                        audio.play_music("boss_roc")
                    else:
                        audio.play_sfx("boss_roar")
                        audio.play_music("boss_mantis")

        for enemy in self.enemies:
            if enemy.alive:
                enemy.update(self)
        for enemy in self.enemies:
            if not enemy.alive and isinstance(enemy, FaloSnowmanBoss):
                if enemy not in self.defeated_boss_remnants:
                    self.defeated_boss_remnants.append(enemy)
        self.enemies = [e for e in self.enemies if e.alive]

        for npc in self.npcs:
            npc.update(player, self, audio)

        for p in self.powerups:
            p.update(player, self, audio)
        self.powerups = [p for p in self.powerups if not p.collected]

        # Checkpoint Idol interaction & Auto-Save (can only refresh health once, disabled in Boss Rush)
        cp_list = self.checkpoint_positions if self.checkpoint_positions else ([self.checkpoint_pos] if self.checkpoint_pos else [])
        if cp_list and player is not None:
            world_mgr = getattr(player, "world_manager_ref", None)
            game_mode = getattr(world_mgr, "game_mode", "")
            if game_mode not in ("BOSS_RUSH", "BOSS_TRIAL"):
                for cx, cy in cp_list:
                    c_rect = pygame.Rect(cx - 8, cy - 8, 32, 40)
                    if c_rect.colliderect(player.rect):
                        if not self.checkpoint_active:
                            self.checkpoint_active = True
                            self.checkpoint_pos = (cx, cy)
                            if world_mgr is not None:
                                world_mgr.activated_checkpoints.add(self.room_id)
                            player.hp = getattr(player, "max_hp", PLAYER_MAX_HP)
                            player.body_temp = 100.0
                            player.oxygen = 100.0
                            self.show_banner("CHECKPOINT IDOL ENERGIZED! FULL VITALITY RESTORED (ONE-TIME HEAL)")
                            if audio:
                                audio.play_sfx("powerup")
                            self.spawn_particle_burst(cx + 8, cy + 12, (100, 240, 255), count=30)
                            def_bosses = getattr(world_mgr, "defeated_bosses", set()) if world_mgr else set()
                            vis_rooms = getattr(world_mgr, "visited_rooms", set()) if world_mgr else {self.room_id}
                            SaveManager.save_to_disk(self.room_id, player, def_bosses, vis_rooms, world_mgr)
                        break

        # Poison gas clouds update
        for cloud in self.poison_clouds:
            cloud.update()
        self.poison_clouds = [c for c in self.poison_clouds if c.alive]

        # Steam particles update
        for sp in self.steam_particles:
            sp.update()
        self.steam_particles = [sp for sp in self.steam_particles if sp.alive]

        # Submarine air bubbles update & emission from bubble vents ('o')
        for ab in self.air_bubbles:
            ab.update(self)
        self.air_bubbles = [ab for ab in self.air_bubbles if ab.alive]

        if self.bubble_vents and (pulse_timer % 16 == 0):
            for v_rect in self.bubble_vents:
                if random.random() < 0.70:
                    self.air_bubbles.append(AirBubble(v_rect.centerx + random.uniform(-3, 3), v_rect.top))

        # Persistent-until-touched geothermal heat vents ('h' in Falo's Arena)
        spent_any = False
        for hv in self.heat_vents:
            hv.update(self)
            if not hv.is_active:
                spent_any = True
        if spent_any:
            self.heat_vents = [hv for hv in self.heat_vents if hv.is_active]
            self._replenish_heat_vents()

        # Glacial hot springs steam generation
        if self.theme == "ice" and self.water_hazards and (pulse_timer % 3 == 0):
            for w_rect in self.water_hazards:
                if random.random() < 0.28:
                    sx = random.uniform(w_rect.left, w_rect.right)
                    sy = w_rect.top + random.uniform(0, 4)
                    self.steam_particles.append(SteamParticle(sx, sy))

        # Volcanic magma embers & cooling waterfall mist spray
        if self.theme == "volcanic" and (pulse_timer % 4 == 0):
            for w_rect in self.water_hazards:
                if random.random() < 0.22:
                    ex = random.uniform(w_rect.left, w_rect.right)
                    ey = w_rect.top
                    self.particles.append(Particle(ex, ey, random.uniform(-0.4, 0.4), random.uniform(-2.2, -1.0), (255, 165, 40), 22))
            for m_rect in self.waterfall_mists:
                if random.random() < 0.14:
                    mx = random.uniform(m_rect.left, m_rect.right)
                    my = random.uniform(m_rect.top, m_rect.bottom)
                    self.steam_particles.append(SteamParticle(mx, my))

        # If this room contains a boss encounter ('M', 'H', 'Q', 'O', or 's'/'D') and no alive boss remains,
        # trigger the one-shot Boss Defeat sequence, unsealing all locked doors permanently!
        room_has_boss = any(char in ('M', 'H', 'Q', 'O', 's', 'D', 'K') for char, _, _ in self.enemy_spawns)
        if room_has_boss and not self.boss_defeated and self.get_active_boss() is None:
            self.on_boss_defeated(audio=audio, sfx_name="select")

        if self.boss_defeated_banner_timer > 0:
            self.boss_defeated_banner_timer -= 1
        if self.boss_awakening_banner_timer > 0:
            self.boss_awakening_banner_timer -= 1
        if self.custom_banner_timer > 0:
            self.custom_banner_timer -= 1
        if self.door_locked_hint_timer > 0:
            self.door_locked_hint_timer -= 1
        if self.screen_shake_timer > 0:
            self.screen_shake_timer -= 1

        for wave in self.boss_projectiles:
            wave.update(self)
        self.boss_projectiles = [w for w in self.boss_projectiles if w.alive]

        for vortex in self.abyssal_vortices:
            vortex.update(self)
        self.abyssal_vortices = [v for v in self.abyssal_vortices if v.alive]

        for p in self.particles:
            p.update()
        self.particles = [p for p in self.particles if p.age < p.lifetime]

        for vine in self.hanging_vines:
            vine.update(player, pulse_timer)
        for ff in self.fireflies:
            ff.update(pulse_timer)

        if self.frost_wind is not None:
            boss = self.get_active_boss()
            if boss is not None and boss.alive and boss.awakened:
                cam_y_est = max(0.0, min(float(max(0, self.world_height - INTERNAL_HEIGHT)), (player.center_y - INTERNAL_HEIGHT * 0.55) if player else 0.0))
                self.frost_wind.update(player=player, room=self, camera_y=cam_y_est, audio=audio)
            else:
                self.frost_wind.calm()

    def paint_tile_at_world_pos(self, world_x, world_y, new_char):
        col = int(world_x // TILE_SIZE)
        row = int(world_y // TILE_SIZE)
        if 0 <= row < self.rows and 0 <= col < self.cols:
            if self.grid[row][col] in self.door_configs:
                return
            if self.grid[row][col] != new_char:
                self.grid[row][col] = new_char
                self.rebuild_geometry(respawn_enemies=True)

    def export_ascii_to_console(self):
        print("\n" + "=" * 68)
        print(f"EXPORTED ASCII LEVEL FOR ROOM: '{self.room_id}' ({self.title})")
        print("=" * 68)
        print('"ascii_grid": [')
        for row_chars in self.grid:
            print(f'    "{"".join(row_chars)}",')
        print("],")
        print("=" * 68 + "\n")

    def get_grapple_node_at(self, x, y):
        for node in self.grapple_nodes:
            if node.inflate(10, 10).collidepoint(x, y):
                return node
        return None

    def get_grapple_node_along_line(self, x1, y1, x2, y2, threshold=22.0):
        """
        True continuous whip/shaft collision: checks if ANY part of the tongue shaft
        (tip, shaft, or sides) intersects or grazes within threshold distance of a grapple node.
        Matches Super Castlevania IV whip behavior where whipping past or grazing a ring latches on!
        """
        ab_x = x2 - x1
        ab_y = y2 - y1
        len_sq = ab_x * ab_x + ab_y * ab_y

        for node in self.grapple_nodes:
            # 1. Expanded box clip: generous 22px expansion around the 16x16 node
            if node.inflate(22, 22).clipline(x1, y1, x2, y2):
                return node

            # 2. Continuous capsule distance check from node center to tongue segment
            cx, cy = node.centerx, node.centery
            if len_sq < 0.01:
                dist = math.hypot(cx - x1, cy - y1)
            else:
                t = max(0.0, min(1.0, ((cx - x1) * ab_x + (cy - y1) * ab_y) / len_sq))
                close_x = x1 + t * ab_x
                close_y = y1 + t * ab_y
                dist = math.hypot(cx - close_x, cy - close_y)

            if dist <= threshold:
                return node

        return None

    def get_enemy_at_point(self, x, y):
        for enemy in self.enemies:
            if enemy.alive and not enemy.is_boss and enemy.rect.inflate(8, 8).collidepoint(x, y):
                return enemy
        return None

    def is_point_inside_solid(self, x, y):
        for tile in self.solid_tiles:
            if tile.collidepoint(x, y):
                return True
        return False

    def rect_collides_with_solid(self, rect):
        for tile in self.solid_tiles:
            if rect.colliderect(tile):
                return True
        return False

    def destroy_burrow_rock(self, rock_rect, audio=None):
        """Shatters a Cracked Burrow Rock ('r' / 'B') when blasted by a Charged Muhlaser!"""
        if rock_rect in self.burrow_rocks:
            self.burrow_rocks.remove(rock_rect)
        if rock_rect in self.solid_tiles:
            self.solid_tiles.remove(rock_rect)
        col = int(rock_rect.x // TILE_SIZE)
        row = int(rock_rect.y // TILE_SIZE)
        if 0 <= row < self.rows and 0 <= col < self.cols:
            self.grid[row][col] = '~' if self.theme == "underwater" else '.'
            if self.theme == "underwater":
                self.water_hazards.append(pygame.Rect(rock_rect.x, rock_rect.y, TILE_SIZE, TILE_SIZE))
                self.water_hazard_cells.add((row, col))
            wm = getattr(self, "world_manager", None)
            if wm is not None:
                wm.destroyed_burrow_rocks.setdefault(self.room_id, set()).add((row, col))
        self.spawn_particle_burst(rock_rect.centerx, rock_rect.centery, (95, 250, 255), count=14)
        self.spawn_particle_burst(rock_rect.centerx, rock_rect.centery, (235, 95, 215), count=10)
        if audio:
            audio.play_sfx("ice_shatter")

    def try_unlock_master_door(self, player=None, audio=None, require_boss_clear=True):
        """
        Attempts to unlock the Sacred Master Key Door ('L') and Level 2 portal access
        if Froggy holds the Master Key or all 4 fragments (and boss is cleared for walk-through).
        Returns True if the door is now unlocked (or was already unlocked).
        """
        wm = getattr(self, "world_manager", None)
        if wm and getattr(wm, "master_door_unlocked", False):
            wm.level_2_unlocked = True
            return True
        if require_boss_clear and not self.boss_defeated and self.get_active_boss() is not None:
            return False
        frags = getattr(player, "key_fragments", None)
        if frags is None and wm is not None:
            frags = getattr(wm, "key_fragments_cache", set())
        frag_count = len(frags or set())
        has_master = (frag_count >= 4) or (bool(getattr(player, "has_master_key", False)) and frag_count == 0)
        if not has_master:
            return False
        if wm is not None:
            wm.master_door_unlocked = True
            wm.level_2_unlocked = True
        if player is not None:
            player.has_master_key = True
        for door in self.doors.values():
            if getattr(door, "is_master_key_door", False):
                self.spawn_particle_burst(door.rect.centerx, door.rect.centery, COLOR_BOSS_GOLD, count=50)
        self.screen_shake_timer = max(self.screen_shake_timer, 45)
        self.show_banner("★ MASTER KEY AWAKENS! GATE & LEVEL 2 UNLOCKED! ★")
        if audio:
            audio.play_sfx("powerup")
        return True

    def is_door_locked(self, door_id):
        """
        Boss Arena & Master Key Sanctuary Lockdown System:
        Exit doors are sealed shut by ancient crimson force fields during boss battles.
        The Sacred Master Door in the Toad Colosseum requires all 4 Boss Key Fragments to unseal!
        """
        door = self.doors.get(door_id)
        if door and getattr(door, "is_master_key_door", False):
            wm = getattr(self, "world_manager", None)
            if not (wm and getattr(wm, "master_door_unlocked", False)):
                return True
        if self.boss_defeated:
            return False
        # If an active boss is in this room, doors are locked!
        if self.get_active_boss() is not None:
            return True
        for char, _, _ in self.enemy_spawns:
            if char in ('M', 'H', 'Q', 'O', 's', 'D', 'K'):
                return True
        return False

    def get_touched_door(self, player_rect):
        player_ref = getattr(self, "active_player_ref", None)
        wm = getattr(self, "world_manager", None)
        audio = getattr(wm, "audio", None) if wm else None
        for door in self.doors.values():
            if door.rect.colliderect(player_rect) or (
                getattr(door, "is_master_key_door", False) and door.rect.inflate(4, 2).colliderect(player_rect)
            ):
                if getattr(door, "is_master_key_door", False) and self.is_door_locked(door.door_id):
                    if self.try_unlock_master_door(player_ref, audio=audio):
                        return door
                if self.is_door_locked(door.door_id):
                    self.door_locked_hint_timer = 45
                    if getattr(door, "is_master_key_door", False):
                        n_frags = len(getattr(wm, "key_fragments_cache", set())) if wm else 0
                        self.show_banner(f"ANCIENT SANCTUARY SEAL: 4 KEY FRAGMENTS REQUIRED ({n_frags}/4 RESTORED)")
                    return None
                return door
        return None

    def draw(self, surface, camera_x, camera_y, pulse_timer, include_screen_layers=True):
        # 1. MULTI-LAYER PARALLAX BACKGROUND RENDERING
        # Every boss arena preserves its unique high-detail 16-bit backdrop.
        boss_room_bgs = {
            "boss_sanctum": "sanctum",
            "hound_sanctum": "hound_palace",
            "toad_colosseum": "toad_colosseum",
            "falo_arena": "falo_arena",
            "shark_sanctum": "shark_sanctum",
            "l2_sky_sanctum": "sky_clouds",
        }
        active_theme = boss_room_bgs.get(
            self.room_id,
            "sanctum" if self.sinister_ambience_active else self.theme,
        )
        bg_surf = self.assets.backgrounds.get(active_theme)
        if bg_surf is not None:
            # Slow 0.15x horizontal parallax scroll with seamless tiling
            bg_w = bg_surf.get_width()
            bg_offset_x = int(camera_x * 0.15) % bg_w
            surface.blit(bg_surf, (-bg_offset_x, 0))
            if bg_offset_x > 0:
                surface.blit(bg_surf, (bg_w - bg_offset_x, 0))
        else:
            surface.fill(self.bg_color)

        # Midground Silhouette Parallax Layer (0.38x scroll speed)
        mid_surf = self.assets.parallax_mid.get(active_theme)
        if mid_surf is not None:
            mw = mid_surf.get_width()
            mid_offset_x = int(camera_x * 0.38) % mw
            surface.blit(mid_surf, (-mid_offset_x, 0))
            if mid_offset_x > 0:
                surface.blit(mid_surf, (mw - mid_offset_x, 0))

        # 2. HANGING JUNGLE VINES (Behind terrain edges)
        for vine in self.hanging_vines:
            vine.draw(surface, camera_x, camera_y)

        # 3. ENVIRONMENTAL STORYTELLING PROPS & SWAYING FOLIAGE
        fern_frames = self.assets.props["fern"]
        grass_frames = self.assets.props["grass"]
        for kind, px, py in self.props_list:
            sx = int(px - camera_x)
            sy = int(py - camera_y)
            if -32 <= sx <= INTERNAL_WIDTH + 32 and -32 <= sy <= INTERNAL_HEIGHT + 32:
                if kind == "fern":
                    f_idx = ((pulse_timer // 18) + (px // 16)) % 3
                    surface.blit(fern_frames[f_idx], (sx, sy))
                elif kind == "grass":
                    g_idx = (px // 16) % 2
                    surface.blit(grass_frames[g_idx], (sx, sy))
                elif kind.startswith("shroom_"):
                    shroom_tex = self.assets.props.get(kind)
                    if shroom_tex:
                        surface.blit(shroom_tex, (sx, sy))
                        l_col = "cyan" if "cyan" in kind else ("magenta" if "magenta" in kind else "gold")
                        lt = self.assets.lights.get(l_col)
                        if lt:
                            surface.blit(lt, (sx + 8 - lt.get_width() // 2, sy + 8 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
                else:
                    if kind == "checkpoint_totem":
                        is_boss_rush = getattr(getattr(self.active_player_ref, "world_manager_ref", None), "game_mode", "") in ("BOSS_RUSH", "BOSS_TRIAL")
                        if is_boss_rush:
                            continue
                    prop_tex = self.assets.props.get(kind)
                    if prop_tex:
                        surface.blit(prop_tex, (sx, sy))
                        if kind == "mantis_totem":
                            lt = self.assets.lights.get("crimson")
                            if lt:
                                surface.blit(lt, (sx + 12 - lt.get_width() // 2, sy + 8 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
                        elif kind == "checkpoint_totem":
                            if not self.checkpoint_active:
                                lt = self.assets.lights.get("cyan")
                                if lt:
                                    surface.blit(lt, (sx + 8 - lt.get_width() // 2, sy + 12 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        # 4. 4-BIT AUTO-TILED TERRAIN BLOCKS
        for bx, by, tex in self.autotiled_bricks:
            sx = int(bx - camera_x)
            sy = int(by - camera_y)
            if -TILE_SIZE <= sx <= INTERNAL_WIDTH and -TILE_SIZE <= sy <= INTERNAL_HEIGHT:
                surface.blit(tex, (sx, sy))

        # 5. ANIMATED BIOLUMINESCENT SWAMP WATER OR MOLTEN VOLCANIC MAGMA
        is_lava = (self.theme == "volcanic" and "lava" in self.assets.special_tiles)
        if is_lava:
            water_tex = self.assets.special_tiles["lava"][(pulse_timer // 6) % 4]
            deep_fill = _get_overlay_surface(TILE_SIZE, TILE_SIZE, (210, 58, 16, 215))
        else:
            water_tex = self.assets.special_tiles["water"][(pulse_timer // 8) % 4]
            deep_fill = _get_overlay_surface(TILE_SIZE, TILE_SIZE, (14, 78, 108, 128))
        if water_tex is None:
            water_tex = self.assets.special_tiles["water"][0]
        for w_rect in self.water_hazards:
            sx = int(w_rect.x - camera_x)
            sy = int(w_rect.y - camera_y)
            if -TILE_SIZE <= sx <= INTERNAL_WIDTH and -TILE_SIZE <= sy <= INTERNAL_HEIGHT:
                r_cell = w_rect.y // TILE_SIZE
                c_cell = w_rect.x // TILE_SIZE
                above_solid = (
                    0 <= r_cell - 1 < self.rows
                    and 0 <= c_cell < self.cols
                    and self.grid[r_cell - 1][c_cell] in ('#', 'r', 'B')
                )
                if self.theme == "underwater" or (r_cell - 1, c_cell) in self.water_hazard_cells or above_solid:
                    surface.blit(deep_fill, (sx, sy))
                elif water_tex:
                    surface.blit(water_tex, (sx, sy))

        # 5B. CASCADING COLD WATERFALL MIST COLUMNS ('c' in Volcanic Magma Chasm)
        wf_frames = self.assets.special_tiles.get("waterfall", [])
        wf_tex = wf_frames[(pulse_timer // 4) % len(wf_frames)] if wf_frames else None
        for m_rect in self.waterfall_mists:
            sx = int(m_rect.x - camera_x)
            sy = int(m_rect.y - camera_y)
            if -TILE_SIZE <= sx <= INTERNAL_WIDTH and -TILE_SIZE <= sy <= INTERNAL_HEIGHT:
                if wf_tex:
                    surface.blit(wf_tex, (sx, sy))
                else:
                    pygame.draw.rect(surface, (140, 235, 255), (sx, sy, TILE_SIZE, TILE_SIZE))

        # 5C. SUBMARINE OXYGEN BUBBLE VENTS ('o' in Sunken Grotto)
        bv_frames = self.assets.special_tiles.get("bubble_vent", [])
        bv_tex = bv_frames[(pulse_timer // 12) % len(bv_frames)] if bv_frames else None
        cyan_light = self.assets.lights.get("cyan")
        for v_rect in self.bubble_vents:
            sx = int(v_rect.x - camera_x)
            sy = int(v_rect.y - camera_y)
            if -TILE_SIZE <= sx <= INTERNAL_WIDTH and -TILE_SIZE <= sy <= INTERNAL_HEIGHT:
                if cyan_light:
                    surface.blit(cyan_light, (sx + 8 - cyan_light.get_width() // 2, sy + 8 - cyan_light.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
                if bv_tex:
                    surface.blit(bv_tex, (sx, sy))
                else:
                    pygame.draw.circle(surface, (95, 240, 255), (sx + 8, sy + 8), 5, 1)

        # 5C-2. TRANSIENT GEOTHERMAL HEAT VENTS ('h' in Falo's Arena)
        for hv in self.heat_vents:
            hv.draw(surface, camera_x, camera_y, assets=self.assets, pulse_timer=pulse_timer)

        # 5D. CRACKED BURROW ROCKS ('r' / 'B' — Destructible by Charged Muhlaser!)
        br_frames = self.assets.special_tiles.get("burrow_rock", [])
        br_tex = br_frames[(pulse_timer // 16) % len(br_frames)] if br_frames else None
        for r_rect in self.burrow_rocks:
            sx = int(r_rect.x - camera_x)
            sy = int(r_rect.y - camera_y)
            if -TILE_SIZE <= sx <= INTERNAL_WIDTH and -TILE_SIZE <= sy <= INTERNAL_HEIGHT:
                if br_tex:
                    surface.blit(br_tex, (sx, sy))
                else:
                    pygame.draw.rect(surface, (65, 115, 145), (sx, sy, TILE_SIZE, TILE_SIZE))
                    pygame.draw.line(surface, (95, 250, 255), (sx + 2, sy + 3), (sx + 13, sy + 13), 2)

        # 5E. UNDERWATER CURRENTS ('<' / '>' — Hydrodynamic multi-layered fluid streamlines & cavitation micro-bubbles)
        for c_rect, c_dx, _ in self.current_zones:
            sx = int(c_rect.x - camera_x)
            sy = int(c_rect.centery - camera_y)
            if -32 <= sx <= INTERNAL_WIDTH + 32 and -32 <= sy <= INTERNAL_HEIGHT + 32:
                # 1. Multi-band Sinusoidal Wave Ribbons across the current lane
                pts_top = []
                pts_mid = []
                pts_bot = []
                for x_step in range(sx - 2, sx + 19, 3):
                    wave1 = math.sin((x_step * 0.28) + (pulse_timer * 0.22 * c_dx)) * 2.2
                    wave2 = math.sin((x_step * 0.34) + (pulse_timer * 0.28 * c_dx) + 1.2) * 2.8
                    wave3 = math.sin((x_step * 0.25) + (pulse_timer * 0.20 * c_dx) + 2.4) * 2.0
                    pts_top.append((x_step, int(sy - 9 + wave1)))
                    pts_mid.append((x_step, int(sy + wave2)))
                    pts_bot.append((x_step, int(sy + 9 + wave3)))

                if len(pts_top) > 1:
                    pygame.draw.lines(surface, (90, 215, 245), False, pts_top, 1)
                    pygame.draw.lines(surface, (215, 250, 255), False, pts_mid, 1)
                    pygame.draw.lines(surface, (70, 185, 230), False, pts_bot, 1)

                # 2. High-speed Cavitation Micro-Bubbles with trailing wake
                for b_idx in range(3):
                    phase = (pulse_timer * 2.8 * (1 if c_dx > 0 else -1) + b_idx * 14) % 32
                    bx = sx + (phase if c_dx > 0 else (32 - phase)) - 8
                    by = sy - 7 + (b_idx * 7) + int(math.sin(pulse_timer * 0.2 + b_idx) * 2)
                    if 0 <= bx < INTERNAL_WIDTH and 0 <= by < INTERNAL_HEIGHT:
                        surface.set_at((int(bx), int(by)), (245, 255, 255))
                        w_x = int(bx - (1 if c_dx > 0 else -1))
                        if 0 <= w_x < INTERNAL_WIDTH:
                            surface.set_at((w_x, int(by)), (110, 230, 255))

                # 3. Swept hydrodynamic flow fin
                tip_x = sx + 8 + (5 if c_dx > 0 else -5)
                wing_x = sx + 8 + (-4 if c_dx > 0 else 4)
                pygame.draw.lines(surface, (160, 245, 255), False, [(wing_x, sy - 5), (tip_x, sy), (wing_x, sy + 5)], 1)

        # 6. GOLDEN FROG GRAPPLE IDOLS (With Additive Gold Glow)
        grapple_tex = self.assets.special_tiles["grapple"][(pulse_timer // 16) % 2]
        gold_light = self.assets.lights.get("gold")
        for node in self.grapple_nodes:
            sx = int(node.x - camera_x)
            sy = int(node.y - camera_y)
            if -TILE_SIZE <= sx <= INTERNAL_WIDTH and -TILE_SIZE <= sy <= INTERNAL_HEIGHT:
                if gold_light:
                    surface.blit(gold_light, (sx + 8 - gold_light.get_width() // 2, sy + 8 - gold_light.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
                surface.blit(grapple_tex, (sx, sy))

        # 7. ANIMATED RUNE PORTAL DOORS, METROID AIRLOCKS & MASTER KEY GATE
        door_frame = (pulse_timer // 6) % 4
        for dx, dy, is_boss_d, d_char in self.door_tiles:
            sx = int(dx - camera_x)
            sy = int(dy - camera_y)
            d_tex = self.assets.special_tiles["boss_door" if is_boss_d else "door"][door_frame]
            surface.blit(d_tex, (sx, sy))

        glow_radius = int(2 + math.sin(pulse_timer * 0.12) * 2)
        for door_id, door in self.doors.items():
            screen_door = door.rect.move(-int(camera_x), -int(camera_y))
            is_locked = self.is_door_locked(door_id)
            is_master = getattr(door, "is_master_key_door", False)

            if is_master:
                # Colossal 48x64 Master Key Door with 4 glowing runic fragment sockets & amphibian eye
                wm = getattr(self, "world_manager", None)
                is_unlocked = getattr(wm, "master_door_unlocked", False) if wm else False
                frags = getattr(wm, "key_fragments_cache", set()) if wm else set()
                num_frags = 4 if is_unlocked else min(4, len(frags))
                mk_states = self.assets.special_tiles.get("master_key_door_states", [])
                mk_surf = mk_states[num_frags] if num_frags < len(mk_states) else self.assets.special_tiles.get("master_key_door")
                if mk_surf:
                    draw_x = screen_door.centerx - mk_surf.get_width() // 2
                    draw_y = screen_door.bottom - mk_surf.get_height()
                    surface.blit(mk_surf, (draw_x, draw_y))
                    aura_col = COLOR_BOSS_GOLD if is_unlocked else (255, 60, 80)
                    pygame.draw.rect(surface, aura_col, pygame.Rect(draw_x, draw_y, mk_surf.get_width(), mk_surf.get_height()), 2, border_radius=4)
                    # Pulsing runic eye glow
                    eye_y = draw_y + 12
                    eye_pulse = int(2 + math.sin(pulse_timer * 0.18) * 2)
                    eye_col = (255, 235, 120) if is_unlocked else (255, 45, 65)
                    pygame.draw.circle(surface, eye_col, (screen_door.centerx, eye_y), eye_pulse)
            else:
                # Metroid Airlock Doors (Cyan normal / Red boss blast shield)
                m_surf = self.assets.special_tiles.get("metroid_door_red" if is_locked else "metroid_door_cyan")
                if m_surf:
                    if screen_door.width > screen_door.height:
                        rot_surf = _get_rotated_surface(m_surf, 90)
                        mx = screen_door.centerx - rot_surf.get_width() // 2
                        my = screen_door.centery - rot_surf.get_height() // 2
                        surface.blit(rot_surf, (mx, my))
                    else:
                        mx = screen_door.centerx - m_surf.get_width() // 2
                        my = screen_door.bottom - m_surf.get_height()
                        surface.blit(m_surf, (mx, my))

            if is_locked:
                seal_col = (255, 45, 65) if (pulse_timer // 5) % 2 == 0 else (210, 20, 40)
                pygame.draw.rect(surface, seal_col, screen_door.inflate(glow_radius, glow_radius), 2)
                pygame.draw.line(surface, seal_col, screen_door.topleft, screen_door.bottomright, 2)
                pygame.draw.line(surface, seal_col, screen_door.bottomleft, screen_door.topright, 2)
                pygame.draw.circle(surface, (255, 200, 210), screen_door.center, 3)
            else:
                pygame.draw.rect(surface, COLOR_DOOR_GLOW, screen_door.inflate(glow_radius, glow_radius), 1)

        for vortex in self.abyssal_vortices:
            vortex.draw(surface, camera_x, camera_y, self.assets)

        # 8. RELIC POWER-UPS, FRIENDLY NPCS, ENEMIES, BOSS & PROJECTILES
        for npc in self.npcs:
            npc.draw(surface, camera_x, camera_y, self.assets)

        for powerup in self.powerups:
            powerup.draw(surface, camera_x, camera_y)

        for remnant in self.defeated_boss_remnants:
            remnant.draw(surface, camera_x, camera_y, self.assets)

        for enemy in self.enemies:
            if enemy.alive:
                enemy.draw(surface, camera_x, camera_y, self.assets)

        for wave in self.boss_projectiles:
            wave.draw(surface, camera_x, camera_y, self.assets)

        for p in self.particles:
            p.draw(surface, camera_x, camera_y)

        for cloud in self.poison_clouds:
            cloud.draw(surface, camera_x, camera_y)

        for sp in self.steam_particles:
            sp.draw(surface, camera_x, camera_y)

        for ab in self.air_bubbles:
            ab.draw(surface, camera_x, camera_y)

        # 9. FLOATING BIOLUMINESCENT FIREFLIES & SPORES (Foreground Ambiance)
        for ff in self.fireflies:
            ff.draw(surface, camera_x, camera_y, self.assets, pulse_timer)

        if include_screen_layers:
            self.draw_screen_layers(surface, pulse_timer)

    def draw_screen_layers(self, surface, pulse_timer=0):
        """Renders separate full-screen foreground atmospheric layers (e.g. Falo's Frost Wind)."""
        if self.frost_wind is not None:
            boss = self.get_active_boss()
            if (boss is not None and boss.alive and boss.awakened) or self.frost_wind.intensity > 0.02:
                self.frost_wind.draw(surface, pulse_timer=pulse_timer)

    def draw_npc_dialogues(self, surface, font, camera_x, camera_y):
        for npc in self.npcs:
            if npc.player_near:
                npc.draw_dialogue_bubble(surface, font, camera_x, camera_y)


# =============================================================================
# CHAPTER 9. METROIDVANIA WORLD MANAGER
# =============================================================================

class WorldManager:
    _BOSS_ROOM_AUDIO = {
        "boss_sanctum": ("boss_roar", "boss_mantis"),
        "hound_sanctum": ("hound_roar", "boss_hound"),
        "toad_colosseum": ("toad_grunt", "boss_toad"),
        "falo_arena": ("boss_roar", "boss_snowman"),
        "shark_sanctum": ("boss_roar", "boss_shark"),
        "l2_sky_sanctum": ("boss_roar", "boss_roc"),
    }

    def __init__(self, blueprints, assets, enemy_anims, starting_room_id, game_mode="ADVENTURE"):
        self.assets = assets
        self.rooms = {}
        for room_id, bp in blueprints.items():
            r = TileMapRoom(room_id, bp, assets, enemy_anims)
            r.world_manager = self
            self.rooms[room_id] = r
        self.current_room = self.rooms[starting_room_id]
        self.visited_rooms = {starting_room_id}
        self.defeated_bosses = set()
        self.shop_purchased = set()
        self.activated_checkpoints = set()
        self.destroyed_burrow_rocks = {}
        self.game_mode = game_mode
        self.audio = None
        self.transition_state = "NONE"
        self.fade_alpha = 0
        self.pending_door = None
        self.show_hints = False       # Hidden by default; toggled via L Trigger / LB / Q / L / H
        self.master_door_unlocked = False
        self.level_2_unlocked = False
        self.sanctuary_epilogue_seen = False
        self.sky_epilogue_seen = False
        self.pending_cutscene = None
        self.active_shop = None
        self.key_fragments_cache = set()
        self.fade_surface = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.fade_surface.fill((0, 0, 0))

    @property
    def is_transitioning(self):
        return self.transition_state != "NONE"

    def trigger_door_transition(self, door_portal, audio=None):
        if self.transition_state == "NONE":
            self.pending_door = door_portal
            self.transition_state = "FADING_OUT"
            if audio:
                audio.play_sfx("door")

    def _enter_room(self, room_id, spawn_x=None, spawn_y=None, facing_right=True, player=None, camera=None, audio=None):
        """Enters room_id, syncs persistent room state & spawns, moves player/camera, and plays music."""
        if room_id not in self.rooms:
            return
        room = self.rooms[room_id]
        self.current_room = room
        self.visited_rooms.add(room_id)
        if room_id in self.defeated_bosses:
            room.boss_defeated = True
        if room_id in self.activated_checkpoints:
            room.checkpoint_active = True

        # Apply persisted burrow rock destructions before spawning/colliding
        destroyed_cells = self.destroyed_burrow_rocks.get(room_id)
        if destroyed_cells:
            changed = False
            for r, c in destroyed_cells:
                if 0 <= r < room.rows and 0 <= c < room.cols and room.grid[r][c] in ('r', 'B'):
                    room.grid[r][c] = '~' if room.theme == "underwater" else '.'
                    changed = True
            if changed:
                room.rebuild_geometry(respawn_enemies=False)

        if player is not None:
            room.active_player_ref = player
            player.world_manager_ref = self
        room.spawn_enemies()

        if spawn_x is None or spawn_y is None:
            spawn_x, spawn_y = room.default_spawn
        if player is not None:
            player.teleport_to_room(spawn_x, spawn_y, facing_right=facing_right)
        if camera is not None and player is not None:
            camera.set_bounds(room.world_width, room.world_height)
            camera.snap_to(player)

        if audio:
            self.audio = audio
        if getattr(room, "frost_wind", None) is not None:
            room.frost_wind.calm()
        boss_audio = self._BOSS_ROOM_AUDIO.get(room_id)
        if boss_audio and not room.boss_defeated:
            room.boss_awakening_banner_timer = 180
            room.screen_shake_timer = 40
            if audio:
                sfx_name, track_name = boss_audio
                audio.play_sfx(sfx_name)
                audio.play_music(track_name)
        else:
            room.boss_awakening_banner_timer = 0
            room.screen_shake_timer = 0
            if audio:
                audio.play_room_music(room)
            if room_id == "victory_chamber" and self.level_2_unlocked:
                room.show_banner("★ LEVEL 2 UNLOCKED! REACH UPPER PORTAL [7] TO ASCEND THE WORLD TREE! ★")
                if self.game_mode == "ADVENTURE" and not self.sanctuary_epilogue_seen:
                    self.sanctuary_epilogue_seen = True
                    self.pending_cutscene = "sanctuary_unsealed"
            elif room_id == "l2_sky_summit" and self.game_mode == "ADVENTURE" and not self.sky_epilogue_seen:
                self.sky_epilogue_seen = True
                self.pending_cutscene = "sky_epilogue"

    def warp_directly_to_room(self, room_id, player, camera, audio=None):
        self.transition_state = "NONE"
        self.pending_door = None
        self.fade_alpha = 0
        self._enter_room(room_id, player=player, camera=camera, audio=audio)

    def update_transition(self, player, camera, audio=None):
        if self.transition_state == "FADING_OUT":
            self.fade_alpha += TRANSITION_FADE_SPEED
            if self.fade_alpha >= 255:
                self.fade_alpha = 255
                self._execute_room_swap(player, camera, audio)
                self.transition_state = "FADING_IN"
        elif self.transition_state == "FADING_IN":
            self.fade_alpha -= TRANSITION_FADE_SPEED
            if self.fade_alpha <= 0:
                self.fade_alpha = 0
                self.transition_state = "NONE"

    def _execute_room_swap(self, player, camera, audio=None):
        target_room_id = self.pending_door.target_room
        target_door_id = self.pending_door.target_door
        offset_x = self.pending_door.spawn_offset_x
        offset_y = self.pending_door.spawn_offset_y

        dest_room = self.rooms[target_room_id]
        dest_door = dest_room.doors.get(target_door_id)
        is_floor_door = False
        if dest_door is not None:
            is_side_door = (dest_door.rect.left <= 16) or (dest_door.rect.right >= dest_room.world_width - 16)
            is_ceiling_door = (not is_side_door) and (dest_door.rect.top <= 16)
            is_floor_door = (not is_side_door) and (dest_door.rect.bottom >= dest_room.world_height - 16)
            if is_ceiling_door:
                spawn_x = dest_door.rect.centerx - (player.width * 0.5) + offset_x
                spawn_y = dest_door.rect.bottom + 4 + max(0, offset_y)
            elif is_floor_door:
                spawn_x = dest_door.rect.centerx - (player.width * 0.5) + offset_x
                spawn_y = dest_door.rect.top - player.height - 4 + min(0, offset_y)
            else:
                spawn_x = dest_door.rect.centerx + offset_x - (player.width * 0.5)
                spawn_y = dest_door.rect.bottom - player.height + offset_y
        else:
            spawn_x, spawn_y = dest_room.default_spawn

        self._enter_room(
            target_room_id,
            spawn_x=spawn_x,
            spawn_y=spawn_y,
            facing_right=(offset_x >= 0),
            player=player,
            camera=camera,
            audio=audio,
        )
        if is_floor_door and offset_y < 0 and player is not None:
            # Give a crisp upward vault out of floor chutes and extra cooldown to avoid portal ping-pong
            player.vy = -5.6
            player.door_cooldown = max(player.door_cooldown, 48)

    def draw_fade_overlay(self, surface):
        if self.fade_alpha > 0:
            self.fade_surface.set_alpha(self.fade_alpha)
            surface.blit(self.fade_surface, (0, 0))

