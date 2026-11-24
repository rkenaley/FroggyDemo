"""
Froggy 16-Bit Metroidvania — Async Main Game Loop & State Machine.
"""

from .constants import (
    asyncio, sys, pygame,
    INTERNAL_WIDTH, INTERNAL_HEIGHT, WINDOW_WIDTH, WINDOW_HEIGHT, WINDOW_SCALE,
    TARGET_FPS, PLAYER_MAX_HP, WORLD_BLUEPRINTS, FROGGY_STYLES,
)
from .audio import RetroAudioEngine
from .assets import AssetManager
from .world import BossRushManager, SettingsManager, SaveManager, WorldManager
from .player import SNESController, FroggyPlayer
from .story import StoryCutscene, LoreCodexMenu, _extract_codex_progress
from .ui import (
    SmoothCamera,
    draw_hud_and_minimap,
    draw_title_screen,
    draw_options_screen,
    draw_boss_trial_select_screen,
    draw_controls_explainer_screen,
    draw_pause_screen,
    draw_game_over_screen,
    draw_inventory_screen,
)


async def main():
    pygame.init()
    pygame.display.set_caption(
        "FROGGY - 720p 16-Bit Metroidvania (Lush Canopy, Sunken Grotto, Muhlaser & Demon Shark)"
    )

    window = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    snes_canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
    clock = pygame.time.Clock()

    hud_font = pygame.font.SysFont("monospace", 10, bold=True)
    menu_font = pygame.font.SysFont("monospace", 11, bold=True)
    title_font = pygame.font.SysFont("impact", 32, bold=True)

    # 1. Initialize Audio Engine & Hybrid Asset Pipeline
    audio = RetroAudioEngine()
    assets = AssetManager()
    controller = SNESController()

    selected_froggy_style = SettingsManager.load_style()
    style_animations = {
        meta["id"]: assets.build_froggy_animations(meta["id"])
        for meta in FROGGY_STYLES
    }
    animations = style_animations[selected_froggy_style]
    enemy_anims = assets.build_enemy_animations()

    # 2. Build Connected World starting in Level 1 ("Lush Canopy to Mantis Sanctum")
    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="level_1")
    spawn_x, spawn_y = world.current_room.default_spawn
    player = FroggyPlayer(spawn_x, spawn_y, animations)
    world.current_room.active_player_ref = player
    player.world_manager_ref = world

    camera = SmoothCamera(world.current_room.world_width, world.current_room.world_height)
    camera.snap_to(player)
    boss_rush = BossRushManager()

    game_state = "TITLE"
    game_mode = "ADVENTURE"

    title_selected_index = 0
    boss_trial_selected_index = 0
    options_selected_index = next(
        (idx for idx, s in enumerate(FROGGY_STYLES) if s["id"] == selected_froggy_style),
        0,
    )
    options_toast_timer = 0
    pause_selected_index = 0
    inventory_selected_idx = 0
    active_cutscene = None
    cutscene_return_state = "PLAYING"
    cutscene_finish_room_music = True
    codex_menu = None
    codex_return_state = "TITLE"

    def resume_active_room_music():
        cur_boss = world.current_room.get_active_boss()
        boss_audio = WorldManager._BOSS_ROOM_AUDIO.get(world.current_room.room_id)
        if cur_boss is not None and cur_boss.awakened and not world.current_room.boss_defeated and boss_audio:
            audio.play_music(boss_audio[1])
        else:
            audio.play_room_music(world.current_room)

    def launch_cutscene(cutscene_id, return_state="PLAYING", finish_room_music=True):
        nonlocal active_cutscene, cutscene_return_state, cutscene_finish_room_music, game_state
        active_cutscene = StoryCutscene(
            cutscene_id,
            assets,
            enemy_anims=enemy_anims,
            animations=animations,
            hero_style_id=selected_froggy_style,
        )
        active_cutscene.start_music(audio)
        cutscene_return_state = return_state
        cutscene_finish_room_music = finish_room_music
        game_state = "STORY_CUTSCENE"

    show_hud = True
    pulse_timer = 0
    running = True

    audio.play_music("title")

    while running:
        pulse_timer += 1

        # =====================================================================
        # STATE A: TITLE SCREEN (Supports both Xbox Controller & Keyboard!)
        # =====================================================================
        if game_state == "TITLE":
            open_explainer = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
                    elif event.key in (pygame.K_TAB, pygame.K_i):
                        open_explainer = True

            controller.update()

            has_save = SaveManager.has_save()
            num_options = 8 if has_save else 7
            title_selected_index %= num_options

            if open_explainer or controller.just_pressed["SELECT"]:
                audio.play_sfx("select")
                game_state = "CONTROLS_EXPLAINER"
            elif controller.just_pressed["UP"]:
                title_selected_index = (title_selected_index - 1) % num_options
                audio.play_sfx("cursor")
            elif controller.just_pressed["DOWN"]:
                title_selected_index = (title_selected_index + 1) % num_options
                audio.play_sfx("cursor")
            elif controller.jump_just_pressed or controller.just_pressed["START"]:
                audio.play_sfx("select")
                if has_save and title_selected_index == 0:
                    boss_rush.reset_ui()
                    save_data = SaveManager.load_from_disk()
                    game_mode = "ADVENTURE"
                    world, player = SaveManager.restore_to_game(
                        save_data, WORLD_BLUEPRINTS, assets, enemy_anims, animations, camera, audio=audio
                    )
                    if world.pending_cutscene:
                        cid = world.pending_cutscene
                        world.pending_cutscene = None
                        launch_cutscene(cid, return_state="PLAYING", finish_room_music=True)
                    else:
                        game_state = "PLAYING"
                elif (not has_save and title_selected_index == 0) or (has_save and title_selected_index == 1):
                    boss_rush.reset_ui()
                    game_mode = "ADVENTURE"
                    SaveManager.delete_save()
                    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="level_1", game_mode="ADVENTURE")
                    player = FroggyPlayer(0, 0, animations)
                    world.warp_directly_to_room("level_1", player, camera, audio)
                    player.hp = PLAYER_MAX_HP
                    launch_cutscene("prologue", return_state="PLAYING", finish_room_music=True)
                elif (not has_save and title_selected_index == 1) or (has_save and title_selected_index == 2):
                    game_mode = "BOSS_RUSH"
                    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="boss_sanctum", game_mode="BOSS_RUSH")
                    player = FroggyPlayer(0, 0, animations)
                    boss_rush.start_rush(world, player, camera, audio)
                    game_state = "PLAYING"
                elif (not has_save and title_selected_index == 2) or (has_save and title_selected_index == 3):
                    game_state = "BOSS_TRIAL_SELECT"
                elif (not has_save and title_selected_index == 3) or (has_save and title_selected_index == 4):
                    save_snap = SaveManager.load_from_disk() if has_save else None
                    codex_menu = LoreCodexMenu(
                        assets,
                        enemy_anims=enemy_anims,
                        progress=_extract_codex_progress(save_data=save_snap),
                    )
                    codex_return_state = "TITLE"
                    game_state = "LORE_CODEX"
                elif (not has_save and title_selected_index == 4) or (has_save and title_selected_index == 5):
                    options_selected_index = next(
                        (idx for idx, s in enumerate(FROGGY_STYLES) if s["id"] == selected_froggy_style),
                        0,
                    )
                    options_toast_timer = 0
                    game_state = "OPTIONS"
                elif (not has_save and title_selected_index == 5) or (has_save and title_selected_index == 6):
                    game_state = "CONTROLS_EXPLAINER"
                elif (not has_save and title_selected_index == 6) or (has_save and title_selected_index == 7):
                    boss_rush.reset_ui()
                    game_mode = "BUILDER"
                    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="sandbox_room", game_mode="BUILDER")
                    player = FroggyPlayer(0, 0, animations)
                    world.warp_directly_to_room("sandbox_room", player, camera, audio)
                    player.hp = PLAYER_MAX_HP
                    game_state = "PLAYING"

            idle_frames = animations["right"]["idle"]
            frog_preview = idle_frames[(pulse_timer // 24) % len(idle_frames)]
            draw_title_screen(
                snes_canvas, title_font, menu_font,
                title_selected_index, pulse_timer, frog_preview, assets,
                has_save=has_save, active_style=selected_froggy_style
            )

        # =====================================================================
        # STATE A0: OPTIONS (FROGGY SPRITE STYLE SELECTOR)
        # =====================================================================
        elif game_state == "OPTIONS":
            close_options = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN and event.key in (
                    pygame.K_ESCAPE, pygame.K_BACKSPACE, pygame.K_TAB
                ):
                    close_options = True

            controller.update()
            if options_toast_timer > 0:
                options_toast_timer -= 1

            total_opts = len(FROGGY_STYLES) + 1
            if close_options or controller.just_pressed["SELECT"]:
                audio.play_sfx("cursor")
                game_state = "TITLE"
            elif controller.just_pressed["UP"]:
                options_selected_index = (options_selected_index - 1) % total_opts
                audio.play_sfx("cursor")
            elif controller.just_pressed["DOWN"]:
                options_selected_index = (options_selected_index + 1) % total_opts
                audio.play_sfx("cursor")
            elif controller.just_pressed["LEFT"] or controller.just_pressed["RIGHT"]:
                delta = -1 if controller.just_pressed["LEFT"] else 1
                base_idx = options_selected_index if options_selected_index < len(FROGGY_STYLES) else next(
                    (idx for idx, s in enumerate(FROGGY_STYLES) if s["id"] == selected_froggy_style),
                    0,
                )
                options_selected_index = (base_idx + delta) % len(FROGGY_STYLES)
                selected_froggy_style = FROGGY_STYLES[options_selected_index]["id"]
                SettingsManager.save_style(selected_froggy_style)
                animations = style_animations[selected_froggy_style]
                player.animations = animations
                options_toast_timer = 75
                audio.play_sfx("select")
            elif controller.jump_just_pressed or controller.just_pressed["START"]:
                if options_selected_index >= len(FROGGY_STYLES):
                    audio.play_sfx("select")
                    game_state = "TITLE"
                else:
                    selected_froggy_style = FROGGY_STYLES[options_selected_index]["id"]
                    SettingsManager.save_style(selected_froggy_style)
                    animations = style_animations[selected_froggy_style]
                    player.animations = animations
                    options_toast_timer = 75
                    audio.play_sfx("select")

            draw_options_screen(
                snes_canvas, title_font, menu_font, hud_font,
                options_selected_index, selected_froggy_style, pulse_timer,
                assets, style_animations=style_animations, toast_timer=options_toast_timer
            )

        # =====================================================================
        # STATE A1: INDIVIDUAL BOSS TIME TRIAL SELECTOR
        # =====================================================================
        elif game_state == "BOSS_TRIAL_SELECT":
            close_select = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    close_select = True

            controller.update()
            trial_options = len(BossRushManager.STAGES) + 1
            if close_select or controller.just_pressed["SELECT"]:
                audio.play_sfx("cursor")
                game_state = "TITLE"
            elif controller.just_pressed["UP"]:
                boss_trial_selected_index = (boss_trial_selected_index - 1) % trial_options
                audio.play_sfx("cursor")
            elif controller.just_pressed["DOWN"]:
                boss_trial_selected_index = (boss_trial_selected_index + 1) % trial_options
                audio.play_sfx("cursor")
            elif controller.jump_just_pressed or controller.just_pressed["START"]:
                audio.play_sfx("select")
                if boss_trial_selected_index >= len(BossRushManager.STAGES):
                    game_state = "TITLE"
                else:
                    game_mode = "BOSS_TRIAL"
                    room_id, _ = BossRushManager.STAGES[boss_trial_selected_index]
                    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id=room_id, game_mode="BOSS_TRIAL")
                    player = FroggyPlayer(0, 0, animations)
                    boss_rush.start_individual_trial(boss_trial_selected_index, world, player, camera, audio)
                    game_state = "PLAYING"

            draw_boss_trial_select_screen(
                snes_canvas, title_font, menu_font,
                boss_trial_selected_index, pulse_timer, assets, boss_rush
            )

        # =====================================================================
        # STATE A2: TITLE SCREEN CONTROLS & INVENTORY EXPLAINER
        # =====================================================================
        elif game_state == "CONTROLS_EXPLAINER":
            close_guide = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN and event.key in (
                    pygame.K_ESCAPE, pygame.K_RETURN, pygame.K_SPACE,
                    pygame.K_TAB, pygame.K_i, pygame.K_BACKSPACE, pygame.K_z, pygame.K_x
                ):
                    close_guide = True

            controller.update()
            if (
                close_guide
                or controller.jump_just_pressed
                or controller.just_pressed["START"]
                or controller.just_pressed["SELECT"]
                or controller.just_pressed["B"]
            ):
                audio.play_sfx("select")
                game_state = "TITLE"

            draw_controls_explainer_screen(
                snes_canvas, title_font, menu_font, hud_font, pulse_timer, assets
            )

        # =====================================================================
        # STATE B: PLAYING (METROIDVANIA ADVENTURE / BOSS RUSH / BUILDER)
        # =====================================================================
        elif game_state == "PLAYING":
            is_builder_active = (game_mode == "BUILDER")

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_p and is_builder_active:
                        world.current_room.export_ascii_to_console()
                        audio.play_sfx("select")
                    elif event.key == pygame.K_b and is_builder_active:
                        world.warp_directly_to_room("boss_sanctum", player, camera, audio)
                    elif event.key in (pygame.K_TAB, pygame.K_i):
                        game_state = "INVENTORY"
                        inventory_selected_idx = 0
                        audio.play_sfx("cursor")

            mouse_win_x, mouse_win_y = pygame.mouse.get_pos()
            canvas_mx = mouse_win_x / WINDOW_SCALE
            canvas_my = mouse_win_y / WINDOW_SCALE
            world_mx = canvas_mx + camera.render_x
            world_my = canvas_my + camera.render_y

            if is_builder_active:
                mouse_buttons = pygame.mouse.get_pressed()
                keys = pygame.key.get_pressed()
                if mouse_buttons[0]:
                    if keys[pygame.K_g]: brush_char = 'G'
                    elif keys[pygame.K_e]: brush_char = 'E'
                    elif keys[pygame.K_f]: brush_char = 'F'
                    elif keys[pygame.K_m]: brush_char = 'M'
                    else: brush_char = '#'
                    world.current_room.paint_tile_at_world_pos(world_mx, world_my, brush_char)
                elif mouse_buttons[2]:
                    world.current_room.paint_tile_at_world_pos(world_mx, world_my, '.')

            controller.update()

            # Pause via Xbox START button or Keyboard ESCAPE
            if controller.just_pressed["START"]:
                game_state = "PAUSED"
                pause_selected_index = 0
                audio.play_sfx("cursor")
            # Open Inventory via Xbox BACK/SELECT or Keyboard TAB/I
            elif controller.just_pressed["SELECT"]:
                game_state = "INVENTORY"
                inventory_selected_idx = 0
                audio.play_sfx("cursor")

            # Secondary Item Quick-Slot on Left Trigger / Left Bumper / Key [Q/L] (e.g. Falo's Heart)
            if controller.just_pressed["L"]:
                player.use_secondary_item(world.current_room, audio)

            # Toggle Note & Tactical Hint Overlays via Key [H]
            if controller.just_pressed["H"]:
                world.show_hints = not world.show_hints
                audio.play_sfx("select")
                status = "ON" if world.show_hints else "OFF"
                world.current_room.show_banner(f"HINTS: {status} | BACKEND LEVEL: '{world.current_room.room_id}'")

            # Check if an interactive shop was opened
            if world.active_shop is not None:
                game_state = "SHOP"

            if game_state == "PLAYING":
                if world.is_transitioning:
                    world.update_transition(player, camera, audio)
                else:
                    world.current_room.update_entities(player, audio, pulse_timer)
                    player.update(controller, world.current_room, world, audio)

                    if player.hp <= 0:
                        player.hp = 0
                        if game_mode in ("BOSS_RUSH", "BOSS_TRIAL"):
                            boss_rush.fail_rush()
                        game_state = "GAME_OVER"
                        audio.play_sfx("game_over")
                        audio.stop_music()
                    elif game_mode in ("BOSS_RUSH", "BOSS_TRIAL"):
                        boss_rush.update(world, player, camera, audio)
                        if (
                            game_mode == "BOSS_TRIAL"
                            and boss_rush.completed
                            and boss_rush.completion_age >= 30
                            and controller.just_pressed["R"]
                        ):
                            audio.play_sfx("select")
                            room_id, _ = BossRushManager.STAGES[boss_rush.stage_index]
                            world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id=room_id, game_mode="BOSS_TRIAL")
                            player = FroggyPlayer(0, 0, animations)
                            boss_rush.start_individual_trial(boss_rush.stage_index, world, player, camera, audio)

                    camera.update(player, shake_timer=world.current_room.screen_shake_timer)
                    if world.pending_cutscene and game_mode == "ADVENTURE" and player.hp > 0:
                        cid = world.pending_cutscene
                        world.pending_cutscene = None
                        launch_cutscene(cid, return_state="PLAYING", finish_room_music=True)

            world.current_room.draw(snes_canvas, camera.render_x, camera.render_y, pulse_timer, include_screen_layers=False)
            player.draw(snes_canvas, camera.render_x, camera.render_y, assets)
            world.current_room.draw_screen_layers(snes_canvas, pulse_timer)

            if show_hud:
                draw_hud_and_minimap(
                    snes_canvas, hud_font, player, world, camera,
                    (world_mx, world_my), controller,
                    show_builder=is_builder_active,
                    pulse_timer=pulse_timer,
                    boss_rush=boss_rush,
                )

            world.draw_fade_overlay(snes_canvas)

        # =====================================================================
        # STATE C: IN-GAME PAUSE MENU (Xbox Controller & Keyboard)
        # =====================================================================
        elif game_state == "PAUSED":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)

            controller.update()

            if controller.just_pressed["UP"]:
                pause_selected_index = (pause_selected_index - 1) % 6
                audio.play_sfx("cursor")
            elif controller.just_pressed["DOWN"]:
                pause_selected_index = (pause_selected_index + 1) % 6
                audio.play_sfx("cursor")
            elif controller.just_pressed["START"]:
                audio.play_sfx("cursor")
                game_state = "PLAYING"
            elif controller.jump_just_pressed:
                audio.play_sfx("select")
                if pause_selected_index == 0:
                    game_state = "PLAYING"
                elif pause_selected_index == 1:
                    game_state = "INVENTORY"
                    inventory_selected_idx = 0
                elif pause_selected_index == 2:
                    codex_menu = LoreCodexMenu(
                        assets,
                        enemy_anims=enemy_anims,
                        progress=_extract_codex_progress(world=world, player=player),
                    )
                    codex_return_state = "PAUSED"
                    game_state = "LORE_CODEX"
                elif pause_selected_index == 3:
                    if game_mode == "ADVENTURE":
                        SaveManager.save_to_disk(world.current_room.room_id, player, world.defeated_bosses, world.visited_rooms, world)
                        world.current_room.show_banner("CHECKPOINT SAVED TO DISK")
                    else:
                        world.current_room.show_banner("SAVING DISABLED IN ARCADE / BUILDER MODE")
                        audio.play_sfx("cooldown")
                    game_state = "PLAYING"
                elif pause_selected_index == 4:
                    boss_rush.reset_ui()
                    game_state = "TITLE"
                    audio.play_music("title")
                elif pause_selected_index == 5:
                    running = False

            draw_pause_screen(snes_canvas, title_font, menu_font, pause_selected_index, pulse_timer, game_mode=game_mode)

        # =====================================================================
        # STATE D: GAME OVER SCREEN (Xbox Controller & Keyboard)
        # =====================================================================
        elif game_state == "GAME_OVER":
            return_to_title = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    return_to_title = True

            controller.update()

            has_save = SaveManager.has_save()
            if return_to_title or controller.just_pressed["SELECT"]:
                boss_rush.fail_rush()
                game_state = "TITLE"
                audio.play_music("title")
            elif controller.jump_just_pressed or controller.just_pressed["START"]:
                audio.play_sfx("select")
                if game_mode == "BOSS_TRIAL":
                    room_id, _ = BossRushManager.STAGES[boss_rush.stage_index]
                    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id=room_id, game_mode="BOSS_TRIAL")
                    player = FroggyPlayer(0, 0, animations)
                    boss_rush.start_individual_trial(boss_rush.stage_index, world, player, camera, audio)
                    game_state = "PLAYING"
                elif game_mode == "BOSS_RUSH":
                    # Restart Boss Rush from Stage 1 (never load adventure checkpoint into Boss Rush!)
                    world = WorldManager(WORLD_BLUEPRINTS, assets, enemy_anims, starting_room_id="boss_sanctum", game_mode="BOSS_RUSH")
                    player = FroggyPlayer(0, 0, animations)
                    boss_rush.start_rush(world, player, camera, audio)
                    game_state = "PLAYING"
                elif has_save:
                    save_data = SaveManager.load_from_disk()
                    world, player = SaveManager.restore_to_game(
                        save_data, WORLD_BLUEPRINTS, assets, enemy_anims, animations, camera, audio=audio
                    )
                    game_state = "PLAYING"
                else:
                    player.hp = getattr(player, "max_hp", PLAYER_MAX_HP)
                    player.body_temp = 100.0
                    player.oxygen = 100.0
                    player.drown_timer = 0
                    player.hypothermia_timer = 0
                    player.overheat_timer = 0
                    player.heat_guard_timer = 0
                    player.cold_guard_timer = 0
                    player.falo_heart_cooldown = 0
                    player.laser_charge = 0
                    player.invuln_timer = 0
                    spawn_x, spawn_y = world.current_room.default_spawn
                    world._enter_room(world.current_room.room_id, spawn_x, spawn_y, player=player, camera=camera, audio=audio)
                    game_state = "PLAYING"

            draw_game_over_screen(
                snes_canvas, title_font, menu_font, pulse_timer,
                has_save=has_save, is_boss_rush=(game_mode == "BOSS_RUSH"),
                is_boss_trial=(game_mode == "BOSS_TRIAL"),
            )

        # =====================================================================
        # STATE E: MODULAR INTERACTIVE SHOP EMPORIUM (Requirement 1)
        # =====================================================================
        elif game_state == "SHOP":
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)

            controller.update()
            if world.active_shop:
                is_open = world.active_shop.handle_input(controller, player, world.current_room, audio)
                if not is_open:
                    world.active_shop = None
                    game_state = "PLAYING"
            else:
                game_state = "PLAYING"

            world.current_room.draw(snes_canvas, camera.render_x, camera.render_y, pulse_timer, include_screen_layers=False)
            player.draw(snes_canvas, camera.render_x, camera.render_y, assets)
            world.current_room.draw_screen_layers(snes_canvas, pulse_timer)
            if world.active_shop:
                world.active_shop.draw(snes_canvas, title_font, menu_font, player, assets)

        # =====================================================================
        # STATE F: METROIDVANIA INVENTORY SCREEN (Requirements 1 & 2)
        # =====================================================================
        elif game_state == "INVENTORY":
            closed_via_key = False
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN and event.key in (pygame.K_TAB, pygame.K_i, pygame.K_ESCAPE, pygame.K_BACKSPACE):
                    closed_via_key = True

            controller.update()
            if closed_via_key or controller.just_pressed["SELECT"] or controller.just_pressed["START"]:
                game_state = "PLAYING"
                audio.play_sfx("cursor")
            elif controller.just_pressed["UP"]:
                inventory_selected_idx = (inventory_selected_idx - 1) % 4
                audio.play_sfx("cursor")
            elif controller.just_pressed["DOWN"]:
                inventory_selected_idx = (inventory_selected_idx + 1) % 4
                audio.play_sfx("cursor")
            elif controller.just_pressed["A"] or controller.jump_just_pressed or controller.just_pressed["Y"]:
                c_keys = ["heart_nectar", "chill_draught", "warmth_broth", "oxygen_reed"]
                sel_cid = c_keys[inventory_selected_idx]
                player.use_consumable(sel_cid, room=world.current_room, audio=audio)
            elif controller.just_pressed["L"] or controller.just_pressed["X"]:
                c_keys = ["heart_nectar", "chill_draught", "warmth_broth", "oxygen_reed"]
                sel_cid = c_keys[inventory_selected_idx]
                if controller.just_pressed["L"] and getattr(player, "has_falo_heart", False) and player.equipped_secondary != "falo_heart":
                    player.equipped_secondary = "falo_heart"
                    player.inventory_feedback_msg = "MAPPED FALO'S HEART (SNOWFLAKE) TO [L] TRIGGER QUICK-SLOT!"
                elif player.equipped_secondary == sel_cid:
                    if getattr(player, "has_falo_heart", False):
                        player.equipped_secondary = "falo_heart"
                        player.inventory_feedback_msg = "MAPPED FALO'S HEART TO [L] TRIGGER QUICK-SLOT!"
                    else:
                        player.equipped_secondary = None
                        player.inventory_feedback_msg = "CLEARED SECONDARY QUICK-SLOT [L]!"
                else:
                    player.equipped_secondary = sel_cid
                    player.inventory_feedback_msg = f"EQUIPPED {sel_cid.replace('_', ' ').upper()} TO [L] TRIGGER!"
                player.inventory_feedback_col = (110, 245, 220)
                audio.play_sfx("select")

            world.current_room.draw(snes_canvas, camera.render_x, camera.render_y, pulse_timer, include_screen_layers=False)
            player.draw(snes_canvas, camera.render_x, camera.render_y, assets)
            world.current_room.draw_screen_layers(snes_canvas, pulse_timer)
            draw_inventory_screen(snes_canvas, title_font, menu_font, player, assets, inventory_selected_idx, pulse_timer)

        # =====================================================================
        # STATE G: ILLUSTRATED STORY CUTSCENE (Prologue & Epilogues)
        # =====================================================================
        elif game_state == "STORY_CUTSCENE":
            key_events = []
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN:
                    key_events.append(event)

            controller.update()
            if active_cutscene is None:
                game_state = cutscene_return_state
            else:
                active_cutscene.update()
                res = active_cutscene.handle_input(controller, key_events, audio=audio)
                if res in ("DONE", "SKIP"):
                    if cutscene_finish_room_music:
                        resume_active_room_music()
                    elif cutscene_return_state == "LORE_CODEX":
                        if codex_return_state == "TITLE":
                            audio.play_music("title")
                        else:
                            resume_active_room_music()
                    game_state = cutscene_return_state
                else:
                    active_cutscene.draw(snes_canvas, menu_font, hud_font)

        # =====================================================================
        # STATE H: STORY & LORE CODEX
        # =====================================================================
        elif game_state == "LORE_CODEX":
            key_events = []
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                controller.handle_hotplug_event(event)
                if event.type == pygame.KEYDOWN:
                    key_events.append(event)

            controller.update()
            if codex_menu is None:
                game_state = codex_return_state
            else:
                act, payload = codex_menu.handle_input(controller, key_events, audio=audio)
                if act == "CLOSE":
                    if codex_return_state == "TITLE":
                        audio.play_music("title")
                    elif codex_return_state == "PAUSED":
                        resume_active_room_music()
                    game_state = codex_return_state
                elif act == "REPLAY_CUTSCENE":
                    launch_cutscene(payload, return_state="LORE_CODEX", finish_room_music=False)
                else:
                    codex_menu.draw(snes_canvas, menu_font, hud_font)

        # Integer-scale 640x360 retro canvas by 2x to fill the 1280x720 (720p HD) window
        pygame.transform.scale(snes_canvas, (WINDOW_WIDTH, WINDOW_HEIGHT), window)
        pygame.display.flip()
        clock.tick_busy_loop(TARGET_FPS)
        await asyncio.sleep(0)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    asyncio.run(main())
