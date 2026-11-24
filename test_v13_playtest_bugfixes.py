"""
Comprehensive Regression Test Suite for V13 Gameplay, Physics, UI & Animation Bugfixes.
Verifies every bug discovered and resolved during the full-game 23-zone audit.
"""

import os
import sys

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import froggy_engine as fe
from world_data import WORLD_BLUEPRINTS


class RecordingAudio:
    def __init__(self):
        self.sfx_played = []
        self.music_played = []
        self.room_music_played = []

    def play_sfx(self, name):
        self.sfx_played.append(name)

    def play_music(self, track):
        self.music_played.append(track)

    def play_room_music(self, room):
        self.room_music_played.append(room.room_id)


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


def setup_context():
    pygame.init()
    pygame.display.set_mode((fe.INTERNAL_WIDTH, fe.INTERNAL_HEIGHT))
    assets = fe.AssetManager()
    enemy_anims = assets.build_enemy_animations()
    froggy_anims = assets.build_froggy_animations()
    world = fe.WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="level_1")
    return assets, enemy_anims, froggy_anims, world


def test_01_spore_boomerang_single_hit_and_stinkbug(assets, enemy_anims, froggy_anims, world):
    room = world.rooms["level_1"]
    audio = RecordingAudio()

    beetle = fe.MossBeetle(200, 120, enemy_anims)
    stink = fe.StinkBug(260, 120, enemy_anims)
    room.enemies = [beetle, stink]
    room.poison_clouds = []

    # Boomerang overlapping beetle for multiple frames must only stun/SFX once
    boom = fe.SporeBoomerang(196, 124, 1.0, 0.0)
    boom.vx = 1.0
    boom.vy = 0.0
    for _ in range(6):
        boom.update(room, audio)
    assert beetle.state == "STUNNED", "Boomerang should stun MossBeetle"
    assert audio.sfx_played.count("stun") == 1, f"Expected 1 stun SFX, got {audio.sfx_played.count('stun')}"

    # Boomerang hitting StinkBug must trigger hit_by_spore_boomerang() poison cloud
    boom2 = fe.SporeBoomerang(256, 124, 1.0, 0.0)
    boom2.vx = 2.0
    boom2.vy = 0.0
    for _ in range(8):
        boom2.update(room, audio)
    assert not stink.alive, "StinkBug should burst when hit by SporeBoomerang"
    assert len(room.poison_clouds) >= 1, "StinkBug burst should spawn PoisonGasCloud"
    print("[PASS] test_01_spore_boomerang_single_hit_and_stinkbug")


def test_02_muhlaser_skips_yanked_and_boss_pearl(assets, enemy_anims, froggy_anims, world):
    room = world.rooms["level_1"]
    player = fe.FroggyPlayer(100, 120, froggy_anims)
    audio = RecordingAudio()

    yanked_bug = fe.MossBeetle(150, 120, enemy_anims)
    yanked_bug.state = "YANKED"
    pearl = fe.BossEnergyPearl(180, 124)
    normal_bug = fe.MossBeetle(210, 120, enemy_anims)
    room.enemies = [yanked_bug, pearl, normal_bug]

    beam = fe.MuhlaserBeam(player, player.mouth_x, player.mouth_y, 1.0, 0.0, 120)
    for _ in range(10):
        beam.update(room, audio)

    assert yanked_bug.alive, "Muhlaser must not vaporize YANKED enemy"
    assert pearl.alive, "Muhlaser must not vaporize BossEnergyPearl"
    assert not normal_bug.alive, "Muhlaser should still vaporize normal enemies"
    print("[PASS] test_02_muhlaser_skips_yanked_and_boss_pearl")


def test_03_enemy_spawns_and_render_safety(assets, enemy_anims, froggy_anims, world):
    canvas = pygame.Surface((fe.INTERNAL_WIDTH, fe.INTERNAL_HEIGHT))
    for rid, room in world.rooms.items():
        room.spawn_enemies()
        for enemy in room.enemies:
            if not enemy.is_boss and isinstance(enemy, (fe.SoldierAnt, fe.IceWolfSpider)):
                assert not room.rect_collides_with_solid(enemy.rect), (
                    f"{type(enemy).__name__} spawned inside solid in {rid}: {enemy.rect}"
                )

    # Verify StinkBug, IceWolfSpider, ShadowSpider, VoltJelly draw cleanly when stunned/flashing
    for enemy in (
        fe.StinkBug(100, 100, enemy_anims),
        fe.IceWolfSpider(100, 100, enemy_anims),
        fe.ShadowSpider(100, 100, enemy_anims),
        fe.VoltJelly(100, 100, enemy_anims),
    ):
        enemy.state = "STUNNED"
        enemy.flash_timer = 6
        enemy.draw(canvas, 0, 0, assets)
    print("[PASS] test_03_enemy_spawns_and_render_safety")


def test_04_boss_fixes_hound_toad_falo_shark(assets, enemy_anims, froggy_anims, world):
    canvas = pygame.Surface((fe.INTERNAL_WIDTH, fe.INTERNAL_HEIGHT))
    audio = RecordingAudio()

    # 1. DreadHound: bounded spike loop + FLAMETHROWER / HOWL draw stability
    hound_room = world.rooms["hound_sanctum"]
    hound_room.spawn_enemies()
    hound = hound_room.get_active_boss()
    hound.awaken()
    orig_home_x = hound.home_x
    hound.hp = 3  # Phase 3 (5 spikes)
    hound.home_x = 120.0  # Cramped span where 5 spikes 44px apart cannot fit; must terminate cleanly!
    hound._summon_ground_spikes(hound_room)
    hound.home_x = orig_home_x
    for st in ("FLAMETHROWER", "HOWL"):
        hound.state = st
        hound.anim_timer = 15
        hound.draw(canvas, 0, 0, assets)

    # 2. GigaToad: slam_impact_timer, CHARGE_PUNCH_DASH frames, shield tongue whip no duplicate latch
    toad_room = world.rooms["toad_colosseum"]
    toad_room.spawn_enemies()
    toad = toad_room.get_active_boss()
    toad.awaken()
    assert toad.shield_active, "Awakened Giga Toad in BRAWLER_IDLE should have active guard shield"
    player = fe.FroggyPlayer(toad.rect.left - 30, toad.rect.centery - 8, froggy_anims)
    player.facing_right = True
    player.tongue_state = "EXTENDING"
    player.tongue_dir_x = 1.0
    player.tongue_dir_y = 0.0
    player.tongue_length = 26.0
    audio.sfx_played.clear()
    player._update_tongue_strike_and_yank(StubController(), toad_room, audio)
    assert "shield_clang" in audio.sfx_played, "Giga Toad shield should play shield_clang"
    assert "latch" not in audio.sfx_played, "Giga Toad shield should NOT play duplicate latch SFX"
    for st in ("CHARGE_PUNCH_DASH", "PANTING", "BRAWLER_IDLE"):
        toad.state = st
        toad.slam_impact_timer = 10 if st == "PANTING" else 0
        toad.draw(canvas, 0, 0, assets)

    # 3. FaloSnowmanBoss: spore SFX + melted remnant persisted on defeat + ThermalHeatVent orange light
    falo_room = world.rooms["falo_arena"]
    falo_room.boss_defeated = False
    falo_room.spawn_enemies()
    falo = falo_room.get_active_boss()
    falo.awaken()
    assert "orange" in assets.lights
    for hv in falo_room.heat_vents:
        hv.draw(canvas, 0, 0, assets=assets, pulse_timer=10)
    falo.alive = False
    falo.hp = 0
    falo_room.update_entities(player, audio=audio, pulse_timer=10)
    assert any(isinstance(r, fe.FaloSnowmanBoss) for r in falo_room.defeated_boss_remnants), (
        "Defeated FaloSnowmanBoss should be preserved in defeated_boss_remnants"
    )
    falo_room.draw(canvas, 0, 0, 10)

    # 4. DemonSharkBoss: awakening plays boss_shark music (not boss_mantis)
    shark_room = world.rooms["shark_sanctum"]
    shark_room.boss_defeated = False
    shark_room.spawn_enemies()
    shark = shark_room.get_active_boss()
    shark.awakened = False
    shark_player = fe.FroggyPlayer(shark.home_x, shark.home_y, froggy_anims)
    audio.music_played.clear()
    shark_room.update_entities(shark_player, audio=audio, pulse_timer=1)
    assert "boss_shark" in audio.music_played, f"Expected boss_shark music, got {audio.music_played}"
    assert "boss_mantis" not in audio.music_played, "Demon Shark must not fall through to boss_mantis"
    shark.state = "MAELSTROM_BARRAGE"
    shark.draw(canvas, 0, 0, assets)
    print("[PASS] test_04_boss_fixes_hound_toad_falo_shark")


def test_05_underwater_npc_doors_and_checkpoints(assets, enemy_anims, froggy_anims, world):
    audio = RecordingAudio()

    # 1. Sunken Grotto fills non-solid tiles & Elder Nautilus can be talked to while submerged
    grotto = world.rooms["sunken_grotto"]
    grotto.spawn_enemies()
    assert len(grotto.water_hazard_cells) > 100
    elder = grotto.npcs[0]
    player = fe.FroggyPlayer(elder.x, elder.y, froggy_anims)
    player.in_water = True
    elder.player_near = True
    ctrl_up = StubController(just_pressed={"UP": True})
    before_idx = getattr(elder, "dialogue_index", 0)
    player.update(ctrl_up, grotto, world, audio)
    assert getattr(elder, "dialogue_index", 0) != before_idx or "npc_talk" in audio.sfx_played, (
        "Froggy must be able to talk to Elder Nautilus while swimming underwater"
    )

    # 2. l2_tree_ascent return door '7' is NOT a Master Key Door, and both checkpoints are tracked
    tree = world.rooms["l2_tree_ascent"]
    assert not tree.doors["7"].is_master_key_door, "l2_tree_ascent door '7' must not be locked as Master Key Door"
    assert len(tree.checkpoint_positions) >= 2, f"Expected >=2 checkpoints in l2_tree_ascent, got {tree.checkpoint_positions}"
    tree.checkpoint_active = False
    upper_cp = tree.checkpoint_positions[0]
    p2 = fe.FroggyPlayer(upper_cp[0], upper_cp[1], froggy_anims)
    p2.world_manager_ref = world
    p2.hp = 2
    tree.update_entities(p2, audio=audio, pulse_timer=1)
    assert tree.checkpoint_active and p2.hp == p2.max_hp, "Upper checkpoint in l2_tree_ascent must activate"

    # 3. volcanic_chasm:J -> falo_shrine:J vaults upward cleanly
    v_door = world.rooms["volcanic_chasm"].doors["J"]
    assert v_door.spawn_offset_y < 0, f"Expected negative spawn_offset_y on volcanic_chasm:J, got {v_door.spawn_offset_y}"
    cam = fe.SmoothCamera(640, 360)
    world.pending_door = v_door
    world._execute_room_swap(p2, cam, audio)
    assert world.current_room.room_id == "falo_shrine"
    assert p2.vy <= -5.0 and p2.door_cooldown >= 48
    print("[PASS] test_05_underwater_npc_doors_and_checkpoints")


def test_06_froggy_player_animation_and_damage_polish(assets, enemy_anims, froggy_anims, world):
    room = world.rooms["level_1"]
    audio = RecordingAudio()
    player = fe.FroggyPlayer(100, 100, froggy_anims)

    # 1. Jump animation holds airborne leap frame (frames[-1]) after brief takeoff squat (<4 frames)
    player.on_ground = False
    player.vy = -5.0
    player._update_animation_state()
    assert player.anim_state == "jump"
    takeoff = player.get_current_sprite()
    assert takeoff is froggy_anims["right"]["jump"][0]
    for _ in range(5):
        player._update_animation_state()
    airborne = player.get_current_sprite()
    assert airborne is froggy_anims["right"]["jump"][-1]
    for _ in range(20):
        player._update_animation_state()
        assert player.get_current_sprite() is froggy_anims["right"]["jump"][-1], (
            "Jump sprite must hold airborne frame instead of flickering back to takeoff squat"
        )

    # 2. Wall-slide requires actual is_wall_sliding and faces wall direction
    player.vy = 2.0
    player.touching_wall_dir = -1
    player.is_wall_sliding = False
    player._update_animation_state()
    assert player.anim_state == "fall", "Not holding into wall should show fall, not wall_slide"
    player.is_wall_sliding = True
    player.facing_right = True
    player._update_animation_state()
    assert player.anim_state == "wall_slide" and player.facing_right is False, (
        "Wall slide must face toward touching_wall_dir"
    )

    # 3. _take_damage detaches from grapple swing, releases yanked enemy, and triggers hurt_anim_timer
    bug = fe.MossBeetle(120, 100, enemy_anims)
    bug.state = "YANKED"
    player.tongue_state = "SWINGING"
    player.yanked_enemy = bug
    player._take_damage(150, room, audio)
    assert player.tongue_state == "RETRACTING", "Taking damage while swinging must detach"
    assert player.yanked_enemy is None and bug.state == "STUNNED", "Taking damage must release yanked enemy"
    assert player.hurt_anim_timer == 18

    # 4. Environmental damage (hypothermia) sets hurt_anim_timer and plays hurt anim
    ice_room = world.rooms["frost_ascent"]
    player.hurt_anim_timer = 0
    player.invuln_timer = 0
    player.in_water = False
    player.cold_guard_timer = 0
    player.body_temp = 0.0
    player.hypothermia_timer = 74
    player.update(StubController(), ice_room, world, audio)
    assert player.hurt_anim_timer > 0 and player.anim_state == "hurt", (
        "Environmental hypothermia damage must visibly trigger hurt animation"
    )
    print("[PASS] test_06_froggy_player_animation_and_damage_polish")


def test_07_menus_cutscenes_codex_boss_rush(assets, enemy_anims, froggy_anims, world):
    canvas = pygame.Surface((fe.INTERNAL_WIDTH, fe.INTERNAL_HEIGHT))
    title_font = pygame.font.SysFont("impact", 32, bold=True)
    menu_font = pygame.font.SysFont("monospace", 11, bold=True)
    hud_font = pygame.font.SysFont("monospace", 10, bold=True)

    # 1. StoryCutscene: B/Xbox-A advances (NOT skips), SELECT skips, jump diorama holds frames[-1]
    cut = fe.StoryCutscene("prologue", assets, enemy_anims=enemy_anims, animations=froggy_anims)
    cut.revealed_chars = cut.total_panel_chars
    res_b = cut.handle_input(StubController(just_pressed={"B": True}), [])
    assert res_b == "NONE" and cut.panel_index == 1, f"B button must advance cutscene, got res={res_b}, idx={cut.panel_index}"
    res_sel = cut.handle_input(StubController(just_pressed={"SELECT": True}), [])
    assert res_sel == "SKIP", "SELECT should skip cutscene"
    assert cut._get_hero_frame("jump") is froggy_anims["right"]["jump"][-1]

    # 2. LoreCodexMenu: partial progress safe, B does NOT close
    codex = fe.LoreCodexMenu(
        assets, enemy_anims=enemy_anims, progress={"defeated_bosses": {"boss_sanctum"}}
    )
    codex.draw(canvas, menu_font, hud_font)
    act_b, _ = codex.handle_input(StubController(just_pressed={"B": True}), [])
    assert act_b != "CLOSE", f"B button must not close LoreCodexMenu, got {act_b}"
    act_sel, _ = codex.handle_input(StubController(just_pressed={"SELECT": True}), [])
    assert act_sel == "CLOSE", "SELECT should close LoreCodexMenu"

    # 3. BossRushManager.reset_ui() clears overlays & completion_age
    br = fe.BossRushManager()
    br.active = True
    br.completed = True
    br.completion_age = 45
    br.timer.running = True
    br.reset_ui()
    assert not br.active and not br.completed and not br.failed and not br.timer.running and br.completion_age == 0

    # 4. Cached modal header font & Shop/Inventory render cleanly
    f1 = fe._get_modal_header_font(18)
    f2 = fe._get_modal_header_font(18)
    assert f1 is f2, "_get_modal_header_font must cache font objects"
    player = fe.FroggyPlayer(100, 100, froggy_anims)
    fe.draw_inventory_screen(canvas, title_font, menu_font, player, assets)
    shop = fe.ShopMenu("BARNABY, THE SWAMP TRADER", world_manager=world)
    shop.draw(canvas, title_font, menu_font, player, assets)
    print("[PASS] test_07_menus_cutscenes_codex_boss_rush")


def main():
    assets, enemy_anims, froggy_anims, world = setup_context()
    test_01_spore_boomerang_single_hit_and_stinkbug(assets, enemy_anims, froggy_anims, world)
    test_02_muhlaser_skips_yanked_and_boss_pearl(assets, enemy_anims, froggy_anims, world)
    test_03_enemy_spawns_and_render_safety(assets, enemy_anims, froggy_anims, world)
    test_04_boss_fixes_hound_toad_falo_shark(assets, enemy_anims, froggy_anims, world)
    test_05_underwater_npc_doors_and_checkpoints(assets, enemy_anims, froggy_anims, world)
    test_06_froggy_player_animation_and_damage_polish(assets, enemy_anims, froggy_anims, world)
    test_07_menus_cutscenes_codex_boss_rush(assets, enemy_anims, froggy_anims, world)
    print("\n" + "=" * 72)
    print("ALL 7 V13 PLAYTEST & ANIMATION REGRESSION TESTS PASSED 100%!")
    print("=" * 72)


if __name__ == "__main__":
    main()
