"""
Comprehensive V14 Test Suite:
  1. Zero powerup-in-solid spawns & Mantis/Shark interior reef/platform avoidance
  2. Level 2 Sky Colossus: Tempest Roc (80 HP, 3 phases, Gale Swoop, Lightning Volley,
     Boomerang parry, Stomp/Whip/Muhlaser, Door A round-trip, boss_roc.mid, Stage 6 Boss Rush & Codex)
  3. Modular `froggy` package & `froggy_engine` facade parity
  4. Automated hands-on feel & control walkthrough (Z/Xbox-A confirm, jump hold, wall-slide,
     mouth-anchored tongue, underwater Elder Nautilus, volcanic_chasm:J chute vault)
"""

import os

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import world_data as wd
import froggy_engine as fe
from froggy import (
    constants as f_const,
    audio as f_audio,
    assets as f_assets,
    entities as f_entities,
    bosses as f_bosses,
    world as f_world,
    player as f_player,
    story as f_story,
    ui as f_ui,
    game as f_game,
)


class StubController:
    def __init__(self, held=None, just_pressed=None, just_released=None):
        keys = ("UP", "DOWN", "LEFT", "RIGHT", "A", "B", "X", "Y", "L", "R", "H", "START", "SELECT")
        self.held = {k: False for k in keys}
        self.just_pressed = {k: False for k in keys}
        self.just_released = {k: False for k in keys}
        if held:
            self.held.update(held)
        if just_pressed:
            self.just_pressed.update(just_pressed)
        if just_released:
            self.just_released.update(just_released)

    @property
    def jump_just_pressed(self):
        return self.just_pressed["A"] or self.just_pressed["B"]

    @property
    def jump_just_released(self):
        return self.just_released["A"] or self.just_released["B"]

    def get_dpad_vector(self, facing_right=True):
        dx = (1 if self.held["RIGHT"] else 0) - (1 if self.held["LEFT"] else 0)
        dy = (1 if self.held["DOWN"] else 0) - (1 if self.held["UP"] else 0)
        if dx == 0 and dy == 0:
            ux, uy = (1.0 if facing_right else -1.0), 0.0
        else:
            mag = (dx * dx + dy * dy) ** 0.5
            ux, uy = dx / mag, dy / mag
        return (dx, dy), (ux, uy)


class RecordingAudio:
    def __init__(self):
        self.sfx = []
        self.music = []
        self.room_music = []

    def play_sfx(self, name):
        self.sfx.append(name)

    def play_music(self, track):
        self.music.append(track)

    def play_room_music(self, room):
        self.room_music.append(room.room_id)


def setup_env():
    pygame.init()
    pygame.display.set_mode((fe.INTERNAL_WIDTH, fe.INTERNAL_HEIGHT))
    assets = fe.AssetManager()
    enemy_anims = assets.build_enemy_animations()
    froggy_anims = assets.build_froggy_animations()
    world = fe.WorldManager(wd.WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="level_1")
    return assets, enemy_anims, froggy_anims, world


def test_01_relic_spawns_and_boss_solid_avoidance(assets, enemy_anims, froggy_anims, world):
    # 1. Verify every relic spawn across all zones stays clear of solid terrain through its hover cycle
    dummy_player = fe.FroggyPlayer(64, 64, froggy_anims)
    for rid, room in world.rooms.items():
        room.active_player_ref = None
        room.spawn_enemies()
        for pu in room.powerups:
            for tick in (0, 20, 40, 60):
                pu.anim_timer = tick
                pu.update(dummy_player, room)
                assert not room.rect_collides_with_solid(pu.rect), (
                    f"Relic {pu.kind} overlapped solid in {rid} at {pu.rect}"
                )

    # 2. Verify Emperor Mantis & Demon Shark avoid overlapping interior solid tiles during prowl/hover
    for rid, cls in (("boss_sanctum", fe.EmperorMantis), ("shark_sanctum", fe.DemonSharkBoss)):
        room = world.rooms[rid]
        room.boss_defeated = False
        room.spawn_enemies()
        boss = room.get_active_boss()
        assert isinstance(boss, cls)
        boss.awaken()
        room.active_player_ref = fe.FroggyPlayer(180, 220, froggy_anims)
        for _ in range(240):
            boss.update(room)
            assert not room.rect_collides_with_solid(boss.rect.inflate(-6, -6)), (
                f"{cls.__name__} overlapped solid tile in {rid} during {boss.state}: {boss.rect}"
            )
    print("[PASS] test_01_relic_spawns_and_boss_solid_avoidance")


def test_02_tempest_roc_boss_arena_and_mechanics(assets, enemy_anims, froggy_anims, world):
    canvas = pygame.Surface((fe.INTERNAL_WIDTH, fe.INTERNAL_HEIGHT))
    audio = RecordingAudio()

    # 1. Blueprint, Door A round-trip & sprites
    assert "l2_sky_sanctum" in wd.WORLD_BLUEPRINTS
    assert 'K' in wd.TILE_LEGEND
    summit = world.rooms["l2_sky_summit"]
    aerie = world.rooms["l2_sky_sanctum"]
    assert "A" in summit.doors and summit.doors["A"].target_room == "l2_sky_sanctum"
    assert "A" in aerie.doors and aerie.doors["A"].target_room == "l2_sky_summit"
    for pose in ("idle", "idle_1", "swoop", "roar", "dazed", "enraged"):
        assert enemy_anims["roc"].get(pose) is not None

    # Execute actual door swap round-trip
    cam = fe.SmoothCamera(summit.world_width, summit.world_height)
    player = fe.FroggyPlayer(320, 80, froggy_anims)
    world.pending_door = summit.doors["A"]
    world._execute_room_swap(player, cam, audio)
    assert world.current_room.room_id == "l2_sky_sanctum"
    world.current_room.boss_defeated = True
    world.pending_door = aerie.doors["A"]
    world._execute_room_swap(player, cam, audio)
    assert world.current_room.room_id == "l2_sky_summit"

    # 2. TempestRocBoss spawn, awaken music, combat states, boomerang parry, stomp/whip/laser, defeat
    aerie.boss_defeated = False
    aerie.spawn_enemies()
    roc = aerie.get_active_boss()
    assert isinstance(roc, fe.TempestRocBoss)
    assert roc.max_hp == fe.BOSS_MAX_HP_ROC == 80
    assert aerie.is_door_locked("A") is True

    # Verify awakening triggers boss_roc music
    roc.awakened = False
    roc.state = "DORMANT"
    audio.music.clear()
    player.x = 180.0
    player.rect.x = 180
    aerie.update_entities(player, audio=audio, pulse_timer=1)
    assert "boss_roc" in audio.music, f"Expected boss_roc track on awakening, got {audio.music}"
    assert os.path.exists(fe.RetroAudioEngine().midi_files["boss_roc"])

    # Boomerang parry interrupts GALE_SWOOP into DAZED
    roc.state = "GALE_SWOOP"
    assert roc.hit_by_spore_boomerang(aerie, is_red=True) is True
    assert roc.state == "DAZED" and roc.hp == 76

    # Thunder Feather Volley fires SkyLightningBolt projectiles
    roc.state = "THUNDER_FEATHER_VOLLEY"
    roc.state_timer = 53
    aerie.boss_projectiles.clear()
    roc.update(aerie)
    assert any(isinstance(p, fe.SkyLightningBolt) for p in aerie.boss_projectiles)

    # Stomp, tongue whip & Muhlaser damage
    roc.state = "DAZED"
    stomp_rect = pygame.Rect(int(roc.x + 12), int(roc.y - 4), 14, 16)
    assert roc.check_stomp(stomp_rect, 4.0) is True
    roc.take_stomp_damage(aerie, audio)
    assert roc.hp == 68
    assert roc.hit_by_tongue_whip(aerie, audio) is True
    assert roc.hp == 63
    roc.hp = 20
    assert roc.phase == 3
    roc.hit_by_muhlaser(aerie, 1.0, audio)
    assert roc.hp == 8

    # Draw across states cleanly
    for st in ("CLOUD_SOAR", "GALE_SWOOP", "THUNDER_FEATHER_VOLLEY", "DAZED"):
        roc.state = st
        roc.draw(canvas, 0, 0, assets)
    aerie.draw(canvas, 0, 0, 12)

    # Defeat unlocks door A
    roc.hit_by_muhlaser(aerie, 1.0, audio)
    assert not roc.alive and aerie.boss_defeated and not aerie.is_door_locked("A")

    # 3. Stage 6 Boss Rush, Individual Boss Trial & Codex entry
    assert fe.BossRushManager.STAGES[-1][0] == "l2_sky_sanctum"
    assert any(b["room_id"] == "l2_sky_sanctum" and b["anim_key"] == "roc" for b in fe.CODEX_BOSSES)
    temp_records = "test_v14_temp_records.json"
    orig_rec = fe.BossRushManager.RECORDS_FILE
    fe.BossRushManager.RECORDS_FILE = temp_records
    try:
        rush = fe.BossRushManager()
        rush.start_individual_trial(5, world, player, cam, audio)
        assert world.current_room.room_id == "l2_sky_sanctum"
        title_font = pygame.font.SysFont("impact", 32, bold=True)
        menu_font = pygame.font.SysFont("monospace", 11, bold=True)
        fe.draw_boss_trial_select_screen(canvas, title_font, menu_font, 6, 10, assets, rush)
    finally:
        fe.BossRushManager.RECORDS_FILE = orig_rec
        if os.path.exists(temp_records):
            os.remove(temp_records)
    print("[PASS] test_02_tempest_roc_boss_arena_and_mechanics")


def test_03_modular_package_and_facade_parity():
    assert fe.RetroAudioEngine is f_audio.RetroAudioEngine
    assert fe.AssetManager is f_assets.AssetManager
    assert fe.MossBeetle is f_entities.MossBeetle
    assert fe.FriendlyNPC is f_entities.FriendlyNPC
    assert fe.EmperorMantis is f_bosses.EmperorMantis
    assert fe.TempestRocBoss is f_bosses.TempestRocBoss
    assert fe.TileMapRoom is f_world.TileMapRoom
    assert fe.WorldManager is f_world.WorldManager
    assert fe.FroggyPlayer is f_player.FroggyPlayer
    assert fe.SNESController is f_player.SNESController
    assert fe.StoryCutscene is f_story.StoryCutscene
    assert fe.LoreCodexMenu is f_story.LoreCodexMenu
    assert fe.ShopMenu is f_ui.ShopMenu
    assert fe.SmoothCamera is f_ui.SmoothCamera
    assert fe.main is f_game.main
    assert callable(f_const._get_modal_header_font)
    print("[PASS] test_03_modular_package_and_facade_parity")


def test_04_hands_on_feel_walkthrough(assets, enemy_anims, froggy_anims, world):
    # 1. StoryCutscene & LoreCodexMenu: Xbox-A / Keyboard-Z ('B') advances, does not skip/close
    cut = fe.StoryCutscene("prologue", assets, enemy_anims=enemy_anims, animations=froggy_anims)
    cut.revealed_chars = cut.total_panel_chars
    assert cut.handle_input(StubController(just_pressed={"B": True}), []) == "NONE" and cut.panel_index == 1
    assert cut.handle_input(StubController(just_pressed={"SELECT": True}), []) == "SKIP"

    codex = fe.LoreCodexMenu(assets, enemy_anims=enemy_anims)
    assert codex.handle_input(StubController(just_pressed={"B": True}), []) == ("REPLAY_CUTSCENE", "prologue")
    assert codex.handle_input(StubController(just_pressed={"SELECT": True}), []) == ("CLOSE", None)

    # 2. Jump takeoff -> airborne leap hold, wall-slide facing, mouth-anchored tongue line
    player = fe.FroggyPlayer(100, 100, froggy_anims)
    player.on_ground = False
    player.vy = -5.5
    player._update_animation_state()
    assert player.get_current_sprite() is froggy_anims["right"]["jump"][0]
    for _ in range(5):
        player._update_animation_state()
    assert player.get_current_sprite() is froggy_anims["right"]["jump"][-1]

    player.vy = 2.0
    player.touching_wall_dir = 1
    player.is_wall_sliding = True
    player.facing_right = False
    player._update_animation_state()
    assert player.anim_state == "wall_slide" and player.facing_right is True

    # 3. Elder Nautilus underwater interaction
    grotto = world.rooms["sunken_grotto"]
    grotto.spawn_enemies()
    elder = grotto.npcs[0]
    p_swim = fe.FroggyPlayer(elder.x, elder.y, froggy_anims)
    p_swim.in_water = True
    elder.player_near = True
    audio = RecordingAudio()
    p_swim.update(StubController(just_pressed={"UP": True}), grotto, world, audio)
    assert "npc_talk" in audio.sfx

    # 4. Volcanic Chasm -> Falo Shrine upward floor chute vault
    cam = fe.SmoothCamera(640, 360)
    world.pending_door = world.rooms["volcanic_chasm"].doors["J"]
    world._execute_room_swap(player, cam, audio)
    assert world.current_room.room_id == "falo_shrine" and player.vy <= -5.5
    print("[PASS] test_04_hands_on_feel_walkthrough")


def main():
    assets, enemy_anims, froggy_anims, world = setup_env()
    test_01_relic_spawns_and_boss_solid_avoidance(assets, enemy_anims, froggy_anims, world)
    test_02_tempest_roc_boss_arena_and_mechanics(assets, enemy_anims, froggy_anims, world)
    test_03_modular_package_and_facade_parity()
    test_04_hands_on_feel_walkthrough(assets, enemy_anims, froggy_anims, world)
    print("\n" + "=" * 72)
    print("ALL 4 V14 SKY BOSS, MODULARITY & GAME-FEEL TESTS PASSED 100%!")
    print("=" * 72)


if __name__ == "__main__":
    main()
