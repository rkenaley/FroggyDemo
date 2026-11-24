"""
Froggy 16-Bit Metroidvania — Camera, HUD/Minimap, Menus, Shop & Inventory UI.
"""

from .constants import (
    math, random, pygame,
    TILE_SIZE, INTERNAL_WIDTH, INTERNAL_HEIGHT,
    PLAYER_MAX_HP, DEFAULT_FROGGY_STYLE,
    COLOR_TONGUE_PINK, COLOR_HEART_RED, COLOR_HEART_EMPTY, COLOR_BOSS_GOLD, COLOR_HUD_TEXT,
    FROGGY_STYLES, FROGGY_STYLE_MAP,
    _get_overlay_surface, _get_modal_header_font, _get_small_ui_font,
)
from .world import BossRushManager, SpeedrunTimer


class ShopMenu:
    """
    Chapter 7G: Modular Interactive Shopkeeper Emporium
    Provides an interactive menu beyond a single button press. Froggy can browse
    wares, check item prices, inspect descriptions, trade captured bugs, and carry
    items into his inventory pouch. Modularly portable across all future levels.
    """
    def __init__(self, shopkeeper_name="ELDER MOSSMANTLE", catalog=None, world_manager=None):
        self.shopkeeper_name = shopkeeper_name
        self.catalog = catalog or [
            {
                "id": "heart_nectar",
                "name": "Heart Nectar",
                "cost": 3,
                "desc": "Rich floral honeydew. Restores +3 HP instantly when used from inventory.",
                "type": "consumable",
            },
            {
                "id": "chill_draught",
                "name": "Glacial Draught",
                "cost": 4,
                "desc": "Essence of high-altitude frost. Resets body heat to 100% and gives 30s Lava Flame Guard.",
                "type": "consumable",
            },
            {
                "id": "warmth_broth",
                "name": "Pyro Broth",
                "cost": 4,
                "desc": "Spicy volcanic pepper broth. Warms chilled blood to 100% and gives 30s Frost Guard.",
                "type": "consumable",
            },
            {
                "id": "oxygen_reed",
                "name": "Grotto Air Reed",
                "cost": 2,
                "desc": "Hollow aerated marsh stalk. Restores +100% oxygen underwater instantly.",
                "type": "consumable",
            },
            {
                "id": "vitality_heart",
                "name": "Life Talisman",
                "cost": 10,
                "desc": "Ancient carved amphibian talisman. Permanently expands Max HP by +1!",
                "type": "upgrade",
                "stock": 1,
            },
            {
                "id": "map_cartography",
                "name": "Ruins Cartography",
                "cost": 6,
                "desc": "Ancient parchment chart revealing all zones on Froggy's Automap.",
                "type": "upgrade",
                "stock": 1,
            },
        ]
        purchased = getattr(world_manager, "shop_purchased", set()) if world_manager else set()
        for item in self.catalog:
            if item.get("type") == "upgrade" and item["id"] in purchased:
                item["stock"] = 0
        self.selected_index = 0
        self.feedback_msg = "Welcome, traveler! Spend captured bugs to acquire vital remedies."
        self.feedback_color = (245, 235, 180)
        self.feedback_timer = 0
        self.is_open = True

    def handle_input(self, controller, player, room, audio=None):
        if not self.is_open:
            return False

        # Close shop first if [ESC/START] or [TAB/SELECT] is pressed
        if controller.just_pressed["SELECT"] or controller.just_pressed.get("START", False):
            self.is_open = False
            if audio:
                audio.play_sfx("select")
            return False

        if controller.just_pressed["UP"]:
            self.selected_index = (self.selected_index - 1) % len(self.catalog)
            if audio:
                audio.play_sfx("cursor")
        elif controller.just_pressed["DOWN"]:
            self.selected_index = (self.selected_index + 1) % len(self.catalog)
            if audio:
                audio.play_sfx("cursor")

        # Purchase / Trade with [A/ENTER], Jump [SPACE/Z], or Action [X/Y]
        elif controller.just_pressed["A"] or controller.jump_just_pressed or controller.just_pressed["Y"]:
            item = self.catalog[self.selected_index]
            stock = item.get("stock", None)
            if stock is not None and stock <= 0:
                self.feedback_msg = f"{item['name']} is OUT OF STOCK!"
                self.feedback_color = (255, 140, 100)
                if audio:
                    audio.play_sfx("hurt")
            elif player.eaten_count < item["cost"]:
                needed = item["cost"] - player.eaten_count
                self.feedback_msg = f"Need {item['cost']} Bugs! You are short {needed} bug(s)."
                self.feedback_color = (255, 120, 100)
                if audio:
                    audio.play_sfx("hurt")
            else:
                player.eaten_count -= item["cost"]
                if item["type"] == "consumable":
                    if not hasattr(player, "consumables"):
                        player.consumables = {}
                    player.consumables[item["id"]] = player.consumables.get(item["id"], 0) + 1
                    self.feedback_msg = f"Purchased {item['name']}! Added to your Inventory pouch."
                elif item["id"] == "vitality_heart":
                    player.max_hp = getattr(player, "max_hp", PLAYER_MAX_HP) + 1
                    player.hp = player.max_hp
                    player.has_vitality_heart = True
                    item["stock"] = 0
                    wm = (getattr(room, "world_manager", None) if room else None) or getattr(player, "world_manager_ref", None)
                    if wm is not None:
                        wm.shop_purchased.add("vitality_heart")
                    self.feedback_msg = f"Acquired Life Talisman! Max HP expanded to {player.max_hp}!"
                elif item["id"] == "map_cartography":
                    wm = (getattr(room, "world_manager", None) if room else None) or getattr(player, "world_manager_ref", None)
                    if wm is not None:
                        wm.visited_rooms.update(wm.rooms.keys())
                        wm.shop_purchased.add("map_cartography")
                    item["stock"] = 0
                    self.feedback_msg = "Ancient Cartography studied! All zones revealed on Automap!"

                self.feedback_color = (120, 255, 160)
                if audio:
                    audio.play_sfx("shop_buy")
                if room:
                    room.spawn_particle_burst(player.center_x, player.center_y, COLOR_BOSS_GOLD, count=16)

        return True

    def draw(self, surface, title_font, menu_font, player, assets=None):
        surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (8, 14, 24, 215)), (0, 0))

        frame_rect = pygame.Rect(40, 24, 560, 312)
        pygame.draw.rect(surface, (16, 24, 38), frame_rect, border_radius=8)
        pygame.draw.rect(surface, (230, 185, 60), frame_rect, 2, border_radius=8)
        pygame.draw.rect(surface, (60, 95, 135), frame_rect.inflate(-6, -6), 1, border_radius=6)

        header_rect = pygame.Rect(frame_rect.left + 4, frame_rect.top + 4, frame_rect.width - 8, 28)
        pygame.draw.rect(surface, (28, 42, 66), header_rect, border_radius=6)

        short_name = self.shopkeeper_name.split(",")[0].strip()
        hdr_font = _get_modal_header_font(18)
        title_surf = hdr_font.render(f"{short_name}'S EMPORIUM", True, (255, 225, 90))
        surface.blit(title_surf, (frame_rect.left + 14, frame_rect.top + 7))

        pouch_text = f"BUG POUCH: {player.eaten_count} Bugs"
        pouch_surf = menu_font.render(pouch_text, True, (130, 245, 210))
        surface.blit(pouch_surf, (frame_rect.right - pouch_surf.get_width() - 16, frame_rect.top + 10))

        list_x = frame_rect.left + 16
        list_y = frame_rect.top + 40
        for i, item in enumerate(self.catalog):
            is_sel = (i == self.selected_index)
            y_pos = list_y + i * 26
            row_rect = pygame.Rect(list_x, y_pos, 260, 22)

            stock = item.get("stock", None)
            is_sold_out = (stock is not None and stock <= 0)

            if is_sel:
                pygame.draw.rect(surface, (36, 60, 92), row_rect, border_radius=4)
                pygame.draw.rect(surface, (80, 245, 210), row_rect, 1, border_radius=4)
                arrow = "> "
                text_col = (255, 255, 255)
            else:
                arrow = "  "
                text_col = (175, 195, 215) if not is_sold_out else (110, 115, 125)

            if is_sold_out:
                price_str = "SOLD OUT"
                price_col = (255, 100, 100)
            else:
                price_str = f"{item['cost']} Bugs"
                price_col = (255, 215, 80) if player.eaten_count >= item["cost"] else (220, 110, 100)

            label = f"{arrow}{item['name']}"
            surface.blit(menu_font.render(label, True, text_col), (list_x + 6, y_pos + 4))

            p_surf = menu_font.render(price_str, True, price_col)
            surface.blit(p_surf, (list_x + 254 - p_surf.get_width(), y_pos + 4))

        detail_rect = pygame.Rect(frame_rect.left + 290, list_y, 250, 170)
        pygame.draw.rect(surface, (12, 18, 30), detail_rect, border_radius=6)
        pygame.draw.rect(surface, (55, 80, 115), detail_rect, 1, border_radius=6)

        sel_item = self.catalog[self.selected_index]
        item_title = menu_font.render(f"[ {sel_item['name'].upper()} ]", True, (255, 225, 90))
        surface.blit(item_title, (detail_rect.left + 12, detail_rect.top + 10))

        type_str = f"Category: {sel_item['type'].capitalize()}"
        surface.blit(menu_font.render(type_str, True, (135, 175, 205)), (detail_rect.left + 12, detail_rect.top + 28))

        if sel_item["type"] == "consumable":
            owned = player.consumables.get(sel_item["id"], 0) if hasattr(player, "consumables") else 0
            owned_str = f"Carrying: {owned} in Pouch"
        else:
            stock = sel_item.get("stock", None)
            owned_str = "Status: AVAILABLE" if stock is None or stock > 0 else "Status: ACQUIRED"
        surface.blit(menu_font.render(owned_str, True, (120, 245, 175)), (detail_rect.left + 12, detail_rect.top + 44))

        desc_words = sel_item["desc"].split(" ")
        lines = []
        cur_line = ""
        for word in desc_words:
            test_line = f"{cur_line} {word}".strip()
            if menu_font.size(test_line)[0] > 224:
                lines.append(cur_line)
                cur_line = word
            else:
                cur_line = test_line
        if cur_line:
            lines.append(cur_line)

        for li, line in enumerate(lines):
            surface.blit(menu_font.render(line, True, (215, 225, 235)), (detail_rect.left + 12, detail_rect.top + 68 + li * 16))

        fb_rect = pygame.Rect(frame_rect.left + 16, frame_rect.bottom - 68, frame_rect.width - 32, 26)
        pygame.draw.rect(surface, (12, 18, 30), fb_rect, border_radius=4)
        pygame.draw.rect(surface, (45, 68, 98), fb_rect, 1, border_radius=4)
        fb_surf = menu_font.render(self.feedback_msg, True, self.feedback_color)
        surface.blit(fb_surf, (fb_rect.centerx - fb_surf.get_width() // 2, fb_rect.top + 6))

        guide_text = "[UP/DOWN] Select Ware  |  [A / SPACE] Trade Bugs  |  [ESC / TAB] Leave Shop"
        guide_surf = menu_font.render(guide_text, True, (145, 165, 190))
        surface.blit(guide_surf, (frame_rect.centerx - guide_surf.get_width() // 2, frame_rect.bottom - 28))


def draw_inventory_screen(surface, title_font, menu_font, player, assets=None, selected_item_idx=0, pulse_timer=0):
    """
    Chapter 7H: Comprehensive Metroidvania Inventory Screen
    Displays Froggy's physiology stats, thermal gauges, discovered boss key fragments,
    assembled Master Key, mobility relics, and usable consumables pouch.
    """
    surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (6, 12, 20, 225)), (0, 0))

    frame_rect = pygame.Rect(30, 16, 580, 328)
    pygame.draw.rect(surface, (14, 20, 32), frame_rect, border_radius=8)
    pygame.draw.rect(surface, (65, 140, 195), frame_rect, 2, border_radius=8)
    pygame.draw.rect(surface, (30, 60, 90), frame_rect.inflate(-6, -6), 1, border_radius=6)

    header_rect = pygame.Rect(frame_rect.left + 4, frame_rect.top + 4, frame_rect.width - 8, 26)
    pygame.draw.rect(surface, (22, 34, 52), header_rect, border_radius=6)
    inv_hdr_font = _get_modal_header_font(19)
    title_surf = inv_hdr_font.render("FROGGY'S INVENTORY & GEAR", True, (245, 215, 75))
    surface.blit(title_surf, (frame_rect.centerx - title_surf.get_width() // 2, frame_rect.top + 5))

    col_w = 265
    left_x = frame_rect.left + 16
    right_x = frame_rect.left + 295
    cur_y = frame_rect.top + 36

    # 1. Physiology & Vitals
    sec1_rect = pygame.Rect(left_x, cur_y, col_w, 134)
    pygame.draw.rect(surface, (18, 26, 42), sec1_rect, border_radius=6)
    pygame.draw.rect(surface, (45, 75, 110), sec1_rect, 1, border_radius=6)

    surface.blit(menu_font.render("— AMPHIBIAN PHYSIOLOGY —", True, (110, 220, 245)), (sec1_rect.left + 10, sec1_rect.top + 8))

    max_hp = getattr(player, "max_hp", PLAYER_MAX_HP)
    hp_str = f"Health: {player.hp} / {max_hp} HP"
    surface.blit(menu_font.render(hp_str, True, (255, 110, 120)), (sec1_rect.left + 10, sec1_rect.top + 26))
    for hi in range(max_hp):
        hx = sec1_rect.left + 130 + hi * 14
        hy = sec1_rect.top + 28
        h_col = COLOR_HEART_RED if hi < player.hp else COLOR_HEART_EMPTY
        pygame.draw.rect(surface, h_col, (hx, hy, 10, 8), border_radius=2)
        pygame.draw.rect(surface, (255, 255, 255), (hx, hy, 10, 8), 1, border_radius=2)

    b_temp = getattr(player, "body_temp", 100.0)
    if b_temp < 35.0:
        temp_state = "CRITICAL FREEZE!"
        temp_col = (110, 215, 255)
    elif b_temp < 90.0:
        temp_state = "Chilled"
        temp_col = (140, 225, 255)
    elif b_temp > 165.0:
        temp_state = "CRITICAL OVERHEAT!"
        temp_col = (255, 80, 50)
    elif b_temp > 110.0:
        temp_state = "Warm / Heated"
        temp_col = (255, 180, 70)
    else:
        temp_state = "Optimal (Stable)"
        temp_col = (120, 245, 160)
    surface.blit(menu_font.render(f"Body Temp: {b_temp:.1f}% ({temp_state})", True, temp_col), (sec1_rect.left + 10, sec1_rect.top + 46))

    hg = getattr(player, "heat_guard_timer", 0) // 60
    cg = getattr(player, "cold_guard_timer", 0) // 60
    if hg > 0 or cg > 0:
        guard_text = f"Buffs: " + (f"FlameGuard {hg}s " if hg > 0 else "") + (f"FrostGuard {cg}s" if cg > 0 else "")
        surface.blit(menu_font.render(guard_text, True, (255, 220, 110)), (sec1_rect.left + 10, sec1_rect.top + 64))
    else:
        surface.blit(menu_font.render("Buffs: None Active", True, (135, 155, 175)), (sec1_rect.left + 10, sec1_rect.top + 64))

    o2 = getattr(player, "oxygen", 100.0)
    o2_col = (100, 235, 255) if o2 > 35.0 else (255, 100, 110)
    surface.blit(menu_font.render(f"Submarine O2: {o2:.1f}%", True, o2_col), (sec1_rect.left + 10, sec1_rect.top + 82))

    surface.blit(menu_font.render(f"Captured Bugs: {player.eaten_count} Bugs", True, (255, 215, 80)), (sec1_rect.left + 10, sec1_rect.top + 104))

    # 2. Relics & Mobility Gear
    sec2_rect = pygame.Rect(left_x, cur_y + 138, col_w, 108)
    pygame.draw.rect(surface, (18, 26, 42), sec2_rect, border_radius=6)
    pygame.draw.rect(surface, (45, 75, 110), sec2_rect, 1, border_radius=6)

    surface.blit(menu_font.render("— ANCIENT RELICS & GEAR —", True, (110, 220, 245)), (sec2_rect.left + 10, sec2_rect.top + 5))

    eq_sec = getattr(player, "equipped_secondary", None) or ("falo_heart" if getattr(player, "has_falo_heart", False) else "None")
    relics = [
        ("Stomping Boots", getattr(player, "has_stomping_boots", False), "Breaks stone floors & stomps foes"),
        ("Red Boomerang", getattr(player, "has_red_boomerang", False), "Throws 4 high-speed piercing spores"),
        ("Muhlaser Beam", getattr(player, "has_muhlaser", False), "3s charge frogbeam & rock burrower"),
        ("Falo's Heart", getattr(player, "has_falo_heart", False), "Snowflake: 30s Heat Guard & reset temp"),
        ("Heart Container", getattr(player, "has_vitality_heart", False), "Expanded vitality to 6 maximum hearts"),
        ("Abyssal Pearl", getattr(player, "has_abyssal_pearl", False), "Infinite Aqua Lung O2 underwater"),
    ]
    for ri, (r_name, r_active, r_tip) in enumerate(relics):
        ry = sec2_rect.top + 19 + ri * 14
        status_col = (120, 245, 160) if r_active else (100, 115, 130)
        status_tag = "[EQUIPPED]" if r_active else "[LOCKED]"
        if r_name == "Falo's Heart" and r_active and eq_sec == "falo_heart":
            status_tag = "[MAP: LT]"
            status_col = (100, 240, 255)
        surface.blit(menu_font.render(f"{r_name[:15]:<15} {status_tag}", True, status_col), (sec2_rect.left + 10, ry))

    # 3. Ancient Key Fragments & Master Key (Requirement 2)
    sec3_rect = pygame.Rect(right_x, cur_y, col_w, 134)
    pygame.draw.rect(surface, (18, 26, 42), sec3_rect, border_radius=6)
    pygame.draw.rect(surface, (45, 75, 110), sec3_rect, 1, border_radius=6)

    surface.blit(menu_font.render("— ANCIENT MASTER KEYSTONE —", True, (255, 215, 80)), (sec3_rect.left + 10, sec3_rect.top + 8))

    key_frags = getattr(player, "key_fragments", set())
    has_master = getattr(player, "has_master_key", False) or len(key_frags) >= 4

    frag_data = [
        ("mantis", "Mantis Crest", "Mantis", (110, 245, 140)),
        ("hound", "Hound Fang", "Hound", (255, 100, 100)),
        ("toad", "Toad Sigil", "Giga Toad", (255, 215, 80)),
        ("falo", "Frost Shard", "Falo", (110, 225, 255)),
    ]

    for fi, (fid, fname, fboss, fcol) in enumerate(frag_data):
        fy = sec3_rect.top + 26 + fi * 18
        found = (fid in key_frags)
        badge = "[FOUND]" if found else "[MISSING]"
        col = fcol if found else (90, 105, 120)
        surface.blit(menu_font.render(f"{fname:<12} {badge:<9} ({fboss})", True, col), (sec3_rect.left + 10, fy))

    mk_y = sec3_rect.top + 100
    if has_master:
        pulse_col = (255, 235, 90) if (pulse_timer // 8) % 2 == 0 else (255, 195, 45)
        surface.blit(menu_font.render("★ MASTER KEY: FULLY ASSEMBLED! ★", True, pulse_col), (sec3_rect.left + 10, mk_y))
        surface.blit(menu_font.render("Unlocks Toad Colosseum Sacred Gate", True, (160, 240, 200)), (sec3_rect.left + 10, mk_y + 14))
    else:
        surface.blit(menu_font.render(f"Progress: {len(key_frags)}/4 Fragments Restored", True, (190, 205, 225)), (sec3_rect.left + 10, mk_y))
        surface.blit(menu_font.render("Defeat all 4 bosses to forge key!", True, (135, 155, 175)), (sec3_rect.left + 10, mk_y + 14))

    # 4. Consumables Pouch
    sec4_rect = pygame.Rect(right_x, cur_y + 140, col_w, 104)
    pygame.draw.rect(surface, (18, 26, 42), sec4_rect, border_radius=6)
    pygame.draw.rect(surface, (45, 75, 110), sec4_rect, 1, border_radius=6)

    surface.blit(menu_font.render("— CONSUMABLES POUCH (USE ITEM) —", True, (110, 220, 245)), (sec4_rect.left + 10, sec4_rect.top + 6))

    consumables_list = [
        ("heart_nectar", "Heart Nectar", "Restores +3 HP instantly"),
        ("chill_draught", "Glacial Draught", "Cools body heat & 30s FireGuard"),
        ("warmth_broth", "Pyro Broth", "Warms frostbite & 30s FrostGuard"),
        ("oxygen_reed", "Grotto Air Reed", "Refills 100% O2 underwater"),
    ]

    sel_tip = ""
    for ci, (cid, cname, ctip) in enumerate(consumables_list):
        cy = sec4_rect.top + 22 + ci * 16
        is_sel = (ci == selected_item_idx)
        count = player.consumables.get(cid, 0) if hasattr(player, "consumables") else 0

        row_r = pygame.Rect(sec4_rect.left + 6, cy - 1, col_w - 12, 15)
        if is_sel:
            pygame.draw.rect(surface, (36, 60, 92), row_r, border_radius=3)
            pygame.draw.rect(surface, (80, 245, 210), row_r, 1, border_radius=3)
            cursor = "> "
            c_col = (255, 255, 255)
            sel_tip = ctip
        else:
            cursor = "  "
            c_col = (180, 200, 220) if count > 0 else (100, 115, 130)

        use_tag = "[READY]" if count > 0 else "[EMPTY]"
        label = f"{cursor}{cname:<15} x{count:<2} {use_tag}"
        surface.blit(menu_font.render(label, True, c_col), (sec4_rect.left + 10, cy))

    if sel_tip:
        surface.blit(menu_font.render(f"Effect: {sel_tip}", True, (255, 225, 110)), (sec4_rect.left + 10, sec4_rect.bottom - 16))

    # Status / Feedback Banner inside Inventory Modal
    fb_msg = getattr(player, "inventory_feedback_msg", "Select a remedy with [UP/DOWN] and press [SPACE / ENTER / A] to use.")
    fb_col = getattr(player, "inventory_feedback_col", (170, 225, 245))
    fb_rect = pygame.Rect(frame_rect.left + 16, frame_rect.bottom - 44, frame_rect.width - 32, 18)
    pygame.draw.rect(surface, (10, 16, 26), fb_rect, border_radius=4)
    pygame.draw.rect(surface, (55, 95, 135), fb_rect, 1, border_radius=4)
    fb_surf = menu_font.render(fb_msg, True, fb_col)
    surface.blit(fb_surf, (fb_rect.centerx - fb_surf.get_width() // 2, fb_rect.top + 2))

    footer_rect = pygame.Rect(frame_rect.left + 16, frame_rect.bottom - 24, frame_rect.width - 32, 18)
    pygame.draw.rect(surface, (12, 18, 30), footer_rect, border_radius=4)
    pygame.draw.rect(surface, (45, 68, 98), footer_rect, 1, border_radius=4)

    footer_text = "[UP/DOWN] Select | [SPACE/A] Use | [Q/L] Quick-Slot | [TAB/ESC] Close"
    f_surf = menu_font.render(footer_text, True, (160, 225, 245))
    surface.blit(f_surf, (footer_rect.centerx - f_surf.get_width() // 2, footer_rect.top + 2))


class SmoothCamera:
    """
    Smooth platformer camera with dual-axis Hysteresis (Deadzone Window)
    and support for dramatic Boss Awakening camera rumble!
    """
    def __init__(self, world_width, world_height):
        self.x = 0.0
        self.y = 0.0
        self.shake_offset_x = 0
        self.shake_offset_y = 0
        self.set_bounds(world_width, world_height)
        self.deadzone_w = 64.0
        self.deadzone_h = 42.0

    @property
    def render_x(self):
        return self.x + self.shake_offset_x

    @property
    def render_y(self):
        return self.y + self.shake_offset_y

    def set_bounds(self, world_width, world_height):
        self.world_width = world_width
        self.world_height = world_height

    def snap_to(self, player):
        self.x = player.center_x - (INTERNAL_WIDTH * 0.5)
        self.y = player.center_y - (INTERNAL_HEIGHT * 0.55)
        self._clamp()

    def update(self, player, shake_timer=0):
        center_x = self.x + (INTERNAL_WIDTH * 0.5)
        center_y = self.y + (INTERNAL_HEIGHT * 0.55)

        dx = player.center_x - center_x
        half_w = self.deadzone_w * 0.5
        if dx > half_w:
            target_x = self.x + (dx - half_w)
        elif dx < -half_w:
            target_x = self.x + (dx + half_w)
        else:
            target_x = self.x

        dy = player.center_y - center_y
        half_h = self.deadzone_h * 0.5
        if dy > half_h:
            target_y = self.y + (dy - half_h)
        elif dy < -half_h:
            target_y = self.y + (dy + half_h)
        else:
            target_y = self.y

        self.x += (target_x - self.x) * 0.08
        self.y += (target_y - self.y) * 0.08
        self._clamp()

        if shake_timer > 0:
            self.shake_offset_x = random.randint(-3, 3)
            self.shake_offset_y = random.randint(-2, 2)
        else:
            self.shake_offset_x = 0
            self.shake_offset_y = 0

    def _clamp(self):
        max_x = max(0.0, float(self.world_width - INTERNAL_WIDTH))
        max_y = max(0.0, float(self.world_height - INTERNAL_HEIGHT))
        self.x = max(0.0, min(max_x, self.x))
        self.y = max(0.0, min(max_y, self.y))


def draw_hud_and_minimap(surface, font, player, world_manager, camera, mouse_world_pos, controller, show_builder, pulse_timer, boss_rush=None):
    room = world_manager.current_room
    show_hints = getattr(world_manager, "show_hints", False)

    # Render comic-style speech bubbles for any nearby Friendly NPC Frogs!
    if hasattr(room, "draw_npc_dialogues"):
        room.draw_npc_dialogues(surface, font, camera.render_x, camera.render_y)

    # Only draw mouse builder cursor & prompts if in BUILDER mode!
    if show_builder:
        mx_world, my_world = mouse_world_pos
        col = int(mx_world // TILE_SIZE)
        row = int(my_world // TILE_SIZE)
        cursor_sx = int(col * TILE_SIZE - camera.render_x)
        cursor_sy = int(row * TILE_SIZE - camera.render_y)
        pygame.draw.rect(surface, (255, 230, 90), (cursor_sx, cursor_sy, TILE_SIZE, TILE_SIZE), 1)

        if show_hints:
            help_img = font.render(
                "BUILDER: [Click] '#' | [G+Click] Ring | [E+Click] Beetle | [F+Click] Fly | [R-Click] Erase | [P] Export",
                True, (190, 225, 255)
            )
            surface.blit(help_img, (10, 22))

    # Translucent Top HUD Backing Pill
    curr_max_hp = getattr(player, "max_hp", PLAYER_MAX_HP)
    hearts_w = 12 + curr_max_hp * 14 + 4

    score_img = font.render(
        f"EATEN: {player.eaten_count} | {room.title}",
        True, COLOR_HUD_TEXT
    )
    score_start_x = hearts_w + 6
    badge_start_x = score_start_x + score_img.get_width() + 10

    # Calculate badge layout
    badges = []
    if getattr(player, "has_stomping_boots", False):
        badges.append(("[BOOTS]", (255, 220, 80), (45, 35, 12), (255, 200, 60)))
    if getattr(player, "has_muhlaser", False):
        badges.append(("[MUHLASER 3s]", (110, 245, 255), (12, 36, 48), (85, 235, 255)))
    if getattr(player, "has_red_boomerang", False):
        badges.append(("[RED SPORE x4]", (255, 90, 100), (48, 12, 18), (255, 70, 90)))
    else:
        badges.append(("[SPORE]", (80, 245, 210), (14, 32, 38), (80, 245, 210)))

    # Secondary Quick-Slot Badge on [L Trigger]
    eq_sec = getattr(player, "equipped_secondary", None)
    if not eq_sec and getattr(player, "has_falo_heart", False):
        eq_sec = "falo_heart"
    if eq_sec == "falo_heart":
        cd_rem = getattr(player, "falo_heart_cooldown", 0) // 60
        if cd_rem > 0:
            badges.append((f"[LT: FALO ({cd_rem}s)]", (255, 175, 75), (42, 24, 10), (255, 145, 45)))
        else:
            badges.append(("[LT: FALO HEART]", (110, 240, 255), (12, 36, 48), (80, 230, 255)))
    elif eq_sec:
        c_cnt = player.consumables.get(eq_sec, 0) if hasattr(player, "consumables") else 0
        badges.append((f"[LT: {eq_sec[:4].upper()} x{c_cnt}]", (245, 225, 110), (38, 34, 12), (235, 205, 75)))

    # Hint toggle status badge & Exact Backend Room ID (Requirement 7)
    if show_hints:
        badges.append((f"[ZONE: {room.room_id}]", (255, 235, 90), (42, 34, 12), (255, 220, 60)))
        badges.append(("[HINTS ON]", (120, 255, 180), (14, 38, 24), (80, 240, 140)))

    # Compute total width needed
    total_hud_w = badge_start_x
    for b_text, _, _, _ in badges:
        total_hud_w += font.size(b_text)[0] + 10
    total_hud_w = max(330, total_hud_w + 4)

    pygame.draw.rect(surface, (12, 18, 30), (6, 4, total_hud_w, 16), border_radius=4)
    pygame.draw.rect(surface, (55, 85, 120), (6, 4, total_hud_w, 16), 1, border_radius=4)

    # 5/6-Heart SNES Health Bar
    for i in range(curr_max_hp):
        hx = 12 + i * 14
        hy = 8
        color = COLOR_HEART_RED if i < player.hp else COLOR_HEART_EMPTY
        pygame.draw.rect(surface, color, (hx, hy, 10, 8), border_radius=2)
        pygame.draw.rect(surface, (255, 255, 255), (hx, hy, 10, 8), 1, border_radius=2)

    surface.blit(score_img, (score_start_x, 6))

    # Render Equipped Power-Up & Weapon Badges
    cur_bx = badge_start_x
    for b_text, text_col, bg_col, border_col in badges:
        b_surf = font.render(b_text, True, text_col)
        bw, bh = b_surf.get_width() + 6, 12
        pygame.draw.rect(surface, bg_col, (cur_bx, 6, bw, bh), border_radius=2)
        pygame.draw.rect(surface, border_col, (cur_bx, 6, bw, bh), 1, border_radius=2)
        surface.blit(b_surf, (cur_bx + 3, 6))
        cur_bx += bw + 4

        # =========================================================================
    # SIDE HUD VERTICAL BAR GAUGES (Unified Thermometer & Oxygen)
    # =========================================================================
    next_bar_x = 8
    body_temp = getattr(player, "body_temp", 100.0)
    draw_temp_bar = (room.theme in ("ice", "volcanic")) or (abs(body_temp - 100.0) > 1.0)
    if draw_temp_bar:
        tb_x = next_bar_x + 5
        tb_y = 34
        tb_w = 12
        tb_h = 74
        # Bezel frame (unified thermometer silhouette with bottom bulb recess & wide header for "TEMP")
        pygame.draw.rect(surface, (12, 18, 28), (tb_x - 7, tb_y - 12, tb_w + 14, tb_h + 20), border_radius=5)
        pygame.draw.rect(surface, (55, 88, 125), (tb_x - 7, tb_y - 12, tb_w + 14, tb_h + 20), 1, border_radius=5)

        # Unified Thermometer Label (same gauge across cold, normal, and volcanic biomes!)
        lbl_surf = font.render("TEMP", True, (215, 232, 248))
        surface.blit(lbl_surf, (tb_x + tb_w // 2 - lbl_surf.get_width() // 2, tb_y - 11))

        track_x = tb_x + 2
        track_y = tb_y + 4
        track_w = tb_w - 4
        inner_h = tb_h - 10

        # Full 0..200 Thermometer Track with Danger High (175..200), Normal Band (75..125), and Danger Low (0..25)
        pygame.draw.rect(surface, (18, 26, 38), (track_x, track_y, track_w, inner_h), border_radius=3)
        danger_high_h = max(3, int(inner_h * 0.125))
        danger_low_h = max(3, int(inner_h * 0.125))
        norm_top_y = track_y + int(inner_h * (1.0 - 125.0 / 200.0))
        norm_bot_y = track_y + int(inner_h * (1.0 - 75.0 / 200.0))
        norm_mid_y = track_y + inner_h // 2
        pygame.draw.rect(surface, (68, 22, 26), (track_x, track_y, track_w, danger_high_h))
        pygame.draw.rect(surface, (20, 48, 38), (track_x, norm_top_y, track_w, max(4, norm_bot_y - norm_top_y)))
        pygame.draw.rect(surface, (24, 34, 68), (track_x, track_y + inner_h - danger_low_h, track_w, danger_low_h))

        # Unified 0..200 Mercury Color & Height (100.0 sits squarely in center Normal Band!)
        clamped_t = max(0.0, min(200.0, body_temp))
        ratio = clamped_t / 200.0
        fill_h = max(2, int(inner_h * ratio))
        if body_temp <= 25.0:
            bar_col = (255, 65, 95) if (pulse_timer // 6) % 2 == 0 else (110, 220, 255)
        elif body_temp < 75.0:
            bar_col = (95, 210, 255)
        elif body_temp <= 125.0:
            bar_col = (80, 235, 175)
        elif body_temp < 175.0:
            bar_col = (255, 185, 60)
        else:
            bar_col = (255, 55, 55) if (pulse_timer // 6) % 2 == 0 else (255, 210, 80)

        fill_y = track_y + (inner_h - fill_h)
        pygame.draw.rect(surface, bar_col, (track_x + 1, fill_y, max(2, track_w - 2), fill_h), border_radius=2)
        pygame.draw.line(surface, (255, 255, 255), (track_x + 1, fill_y), (track_x + 1, fill_y + fill_h - 1), 1)

        # Calibration marks: Danger High (175), Normal Range (75..125 + 100 center notch), Danger Low (25)
        pygame.draw.line(surface, (255, 95, 80), (track_x - 2, track_y + danger_high_h), (track_x + track_w + 1, track_y + danger_high_h), 1)
        pygame.draw.line(surface, (110, 240, 170), (track_x - 1, norm_top_y), (track_x + track_w, norm_top_y), 1)
        pygame.draw.line(surface, (235, 255, 240), (track_x - 2, norm_mid_y), (track_x + track_w + 1, norm_mid_y), 1)
        pygame.draw.line(surface, (110, 240, 170), (track_x - 1, norm_bot_y), (track_x + track_w, norm_bot_y), 1)
        pygame.draw.line(surface, (115, 220, 255), (track_x - 2, track_y + inner_h - danger_low_h), (track_x + track_w + 1, track_y + inner_h - danger_low_h), 1)

        # Thermometer Bulb at bottom
        bulb_center = (tb_x + tb_w // 2, track_y + inner_h + 2)
        pygame.draw.circle(surface, (35, 50, 70), bulb_center, 6)
        pygame.draw.circle(surface, bar_col, bulb_center, 4)
        pygame.draw.circle(surface, (255, 255, 255), (bulb_center[0] - 1, bulb_center[1] - 1), 1)

        # Buff glow border (FlameGuard or FrostGuard)
        if getattr(player, "heat_guard_timer", 0) > 0 or getattr(player, "cold_guard_timer", 0) > 0:
            glow_c = (120, 240, 255) if getattr(player, "heat_guard_timer", 0) > 0 else (255, 215, 80)
            pygame.draw.rect(surface, glow_c, (tb_x - 2, tb_y + 2, tb_w + 4, inner_h + 8), 1, border_radius=4)

        next_bar_x += 26

    # Submarine Oxygen Vertical Bar Gauge
    oxygen = getattr(player, "oxygen", 100.0)
    draw_ox_bar = (room.theme == "underwater") or (oxygen < 99.0)
    if draw_ox_bar:
        ob_x = next_bar_x
        ob_y = 26
        ob_w = 12
        ob_h = 72
        # Bezel frame
        pygame.draw.rect(surface, (12, 18, 28), (ob_x - 2, ob_y - 10, ob_w + 4, ob_h + 14), border_radius=4)
        pygame.draw.rect(surface, (50, 80, 115), (ob_x - 2, ob_y - 10, ob_w + 4, ob_h + 14), 1, border_radius=4)

        # Label above bar
        lbl_surf = font.render("O2", True, (110, 235, 255))
        surface.blit(lbl_surf, (ob_x + ob_w // 2 - lbl_surf.get_width() // 2, ob_y - 9))

        # Fill background track
        pygame.draw.rect(surface, (18, 26, 38), (ob_x, ob_y + 4, ob_w, ob_h - 4), border_radius=2)

        inner_h = ob_h - 4
        ox_ratio = max(0.0, min(100.0, oxygen)) / 100.0
        fill_h = int(inner_h * ox_ratio)

        if oxygen <= 25.0 and (pulse_timer // 6) % 2 == 0:
            o2_col = (255, 60, 80)  # Flashing critical drowning warning
        else:
            o2_col = (80, 230, 255)

        if fill_h > 0:
            fill_y = (ob_y + 4) + (inner_h - fill_h)
            pygame.draw.rect(surface, o2_col, (ob_x, fill_y, ob_w, fill_h), border_radius=2)
            # Glass highlight sheen
            pygame.draw.line(surface, (255, 255, 255), (ob_x + 1, fill_y), (ob_x + 1, fill_y + fill_h - 1), 1)

        # Oxygen bubbles indicator at bottom
        pygame.draw.circle(surface, (210, 250, 255), (ob_x + ob_w // 2, ob_y + ob_h - 3), 2)

    # Super Metroid Style Multi-Story Automap (Normalized Grid per Map Layer)
    curr_grid = getattr(room, "map_grid", 1)
    grid_rooms = [(rid, r_obj) for rid, r_obj in world_manager.rooms.items() if getattr(r_obj, "map_grid", 1) == curr_grid]
    if not grid_rooms:
        grid_rooms = list(world_manager.rooms.items())
    min_gx = min(r.map_coords[0] for _, r in grid_rooms)
    min_gy = min(r.map_coords[1] for _, r in grid_rooms)
    max_gx = max(r.map_coords[0] for _, r in grid_rooms)
    max_gy = max(r.map_coords[1] for _, r in grid_rooms)
    grid_w_cells = (max_gx - min_gx + 1)
    cell_w, cell_h = 13, 8
    map_total_w = grid_w_cells * (cell_w + 2)
    map_origin_x = INTERNAL_WIDTH - map_total_w - 6
    map_origin_y = 6

    for room_id, r_obj in grid_rooms:
        gx, gy = r_obj.map_coords
        norm_gx = gx - min_gx
        norm_gy = gy - min_gy
        cell_rect = pygame.Rect(
            map_origin_x + norm_gx * (cell_w + 2),
            map_origin_y + norm_gy * (cell_h + 2),
            cell_w, cell_h
        )

        if r_obj is room:
            pygame.draw.rect(surface, (45, 175, 225), cell_rect)
            pygame.draw.rect(surface, (255, 255, 255), cell_rect, 1)

            px_ratio = max(0.0, min(1.0, player.center_x / max(1, r_obj.world_width)))
            py_ratio = max(0.0, min(1.0, player.center_y / max(1, r_obj.world_height)))
            dot_x = cell_rect.x + int(px_ratio * (cell_w - 4)) + 2
            dot_y = cell_rect.y + int(py_ratio * (cell_h - 4)) + 2
            pygame.draw.circle(surface, (255, 235, 80), (dot_x, dot_y), 2)
        elif room_id in world_manager.visited_rooms:
            r_theme = getattr(r_obj, "theme", "")
            if room_id in ("boss_sanctum", "hound_sanctum", "toad_colosseum", "falo_arena", "shark_sanctum", "l2_sky_sanctum"):
                fill_col = (130, 32, 60)
            elif room_id in ("victory_chamber", "l2_sky_summit"):
                fill_col = (30, 115, 80)
            elif r_theme == "ice":
                fill_col = (40, 95, 140)
            elif r_theme == "volcanic":
                fill_col = (145, 55, 28)
            elif r_theme == "underwater":
                fill_col = (24, 115, 138)
            elif r_theme == "tree_ascent":
                fill_col = (42, 125, 64)
            elif r_theme == "sky_clouds":
                fill_col = (70, 155, 220)
            else:
                fill_col = (45, 68, 112)
            pygame.draw.rect(surface, fill_col, cell_rect)
            pygame.draw.rect(surface, (120, 155, 205), cell_rect, 1)
        else:
            pygame.draw.rect(surface, (35, 44, 68), cell_rect, 1)

    if curr_grid >= 2:
        grid_lbl = font.render(f"LVL {curr_grid}", True, (180, 235, 255))
        surface.blit(grid_lbl, (map_origin_x - grid_lbl.get_width() - 4, map_origin_y + 18))

    # 8-Way Aim Compass
    _, (ux, uy) = controller.get_dpad_vector(player.facing_right)
    compass_center = (map_origin_x - 14, map_origin_y + 10)
    pygame.draw.circle(surface, (30, 42, 68), compass_center, 9)
    pygame.draw.circle(surface, (110, 155, 210), compass_center, 9, 1)
    aim_end = (int(compass_center[0] + ux * 7), int(compass_center[1] + uy * 7))
    pygame.draw.line(surface, COLOR_TONGUE_PINK, compass_center, aim_end, 2)
    pygame.draw.circle(surface, COLOR_BOSS_GOLD, aim_end, 2)

    # Arcade Boss Rush & Speedrun Split Timer HUD (Flashes ONLY after each boss defeat or completion!)
    if boss_rush is not None and boss_rush.active:
        boss_rush.draw_split_hud(surface, font)

    # Flashing Hypothermia / Overheat / Drowning Critical Warnings
    if body_temp <= 0.0 and (pulse_timer // 8) % 2 == 0:
        freeze_surf = font.render("!! WARNING: HYPOTHERMIA CRITICAL - WARM UP IN HOT SPRING !!", True, (130, 240, 255))
        fx = (INTERNAL_WIDTH - freeze_surf.get_width()) // 2
        fy = 24
        pygame.draw.rect(surface, (14, 28, 48), (fx - 8, fy - 3, freeze_surf.get_width() + 16, 16), border_radius=4)
        pygame.draw.rect(surface, (130, 240, 255), (fx - 8, fy - 3, freeze_surf.get_width() + 16, 16), 1, border_radius=4)
        surface.blit(freeze_surf, (fx, fy))
    elif body_temp >= 200.0 and (pulse_timer // 8) % 2 == 0:
        heat_surf = font.render("!! WARNING: VOLCANIC OVERHEAT - COOL OFF IN WATERFALL MIST !!", True, (255, 120, 60))
        fx = (INTERNAL_WIDTH - heat_surf.get_width()) // 2
        fy = 24
        pygame.draw.rect(surface, (48, 14, 12), (fx - 8, fy - 3, heat_surf.get_width() + 16, 16), border_radius=4)
        pygame.draw.rect(surface, (255, 120, 60), (fx - 8, fy - 3, heat_surf.get_width() + 16, 16), 1, border_radius=4)
        surface.blit(heat_surf, (fx, fy))
    elif oxygen <= 0.0 and (pulse_timer // 8) % 2 == 0:
        o2_surf = font.render("!! WARNING: OXYGEN DEPLETED - SWIM TO AIR BUBBLE VENT !!", True, (100, 240, 255))
        fx = (INTERNAL_WIDTH - o2_surf.get_width()) // 2
        fy = 24
        pygame.draw.rect(surface, (12, 32, 48), (fx - 8, fy - 3, o2_surf.get_width() + 16, 16), border_radius=4)
        pygame.draw.rect(surface, (100, 240, 255), (fx - 8, fy - 3, o2_surf.get_width() + 16, 16), 1, border_radius=4)
        surface.blit(o2_surf, (fx, fy))

    # Dedicated Boss Health Bar (Shown once Emperor Mantis, Dread Hound, Giga Toad, Falo, or Demon Shark has awakened!)
    active_boss = room.get_active_boss()
    if active_boss is not None and active_boss.alive and active_boss.awakened:
        bar_w = 280
        bar_h = 11
        bar_x = (INTERNAL_WIDTH - bar_w) // 2
        bar_y = INTERNAL_HEIGHT - 22

        pygame.draw.rect(surface, (22, 12, 28), (bar_x - 3, bar_y - 3, bar_w + 6, bar_h + 6), border_radius=4)
        pygame.draw.rect(surface, (255, 205, 70), (bar_x - 3, bar_y - 3, bar_w + 6, bar_h + 6), 1, border_radius=4)

        hp_ratio = max(0.0, min(1.0, active_boss.hp / active_boss.max_hp))
        fill_w = int(bar_w * hp_ratio)
        bar_col = (255, 55, 95) if active_boss.phase == 3 else ((255, 145, 50) if active_boss.phase == 2 else (95, 235, 130))
        if fill_w > 0:
            pygame.draw.rect(surface, bar_col, (bar_x, bar_y, fill_w, bar_h), border_radius=3)

        boss_name = getattr(active_boss, "name", "BOSS")
        if show_hints:
            if boss_name == "THE DREAD HOUND":
                hint_txt = " - JUMP ON HEAD TO STOMP WHEN DAZED! WHIP WITH [Y]!"
            elif boss_name == "GIGA TOAD":
                hint_txt = " - SHIELD BLOCKS FRONT! STOMP, WAIT FOR PANT, OR CHARGED LASER!"
            elif boss_name == "FALO THE EVIL SNOWMAN":
                hint_txt = " - DODGE SNOWBALLS! JUMP ON TOP HAT TO STOMP! MELT WITH [R]!"
            elif boss_name == "DEMON SHARK":
                hint_txt = " - HOLD [R/C] 3s FOR MUHLASER! WEAK TO CHARGED FROGBEAM!"
            elif boss_name == "TEMPEST ROC":
                hint_txt = " - PARRY SWOOP WITH [R] BOOMERANG, GRAPPLE & STOMP CROWN!"
            else:
                hint_txt = " - STUN WITH [R], YANK CORE WITH [Y]!"
        else:
            hint_txt = ""

        boss_label = font.render(
            f"{boss_name}  [PHASE {active_boss.phase}]{hint_txt}",
            True, (255, 230, 240)
        )
        bl_x = (INTERNAL_WIDTH - boss_label.get_width()) // 2
        bl_y = bar_y - 16
        bl_w = boss_label.get_width() + 12
        bl_h = boss_label.get_height() + 3
        surface.blit(_get_overlay_surface(bl_w, bl_h, (12, 16, 28, 210)), (bl_x - 6, bl_y - 1))
        surface.blit(boss_label, (bl_x, bl_y))

    _boss_banner_names = {
        "hound_sanctum": "THE DREAD HOUND",
        "toad_colosseum": "GIGA TOAD",
        "falo_arena": "FALO THE EVIL SNOWMAN",
        "shark_sanctum": "DEMON SHARK",
        "l2_sky_sanctum": "TEMPEST ROC",
    }

    # Dramatic Boss Awakening Warning Banner
    if room.boss_awakening_banner_timer > 0 and (pulse_timer // 4) % 2 == 0:
        boss = room.get_active_boss()
        bname = boss.name if boss else _boss_banner_names.get(room.room_id, "THE EMPEROR MANTIS")
        warn_surf = font.render(f"!! WARNING: {bname} AWAKENS !!", True, (255, 85, 120))
        wx = (INTERNAL_WIDTH - warn_surf.get_width()) // 2
        wy = 48
        pygame.draw.rect(surface, (32, 10, 24), (wx - 10, wy - 4, warn_surf.get_width() + 20, 20), border_radius=4)
        pygame.draw.rect(surface, (255, 85, 120), (wx - 10, wy - 4, warn_surf.get_width() + 20, 20), 1, border_radius=4)
        surface.blit(warn_surf, (wx, wy))

    # Boss Defeated Victory Banner
    if room.boss_defeated_banner_timer > 0:
        bname = _boss_banner_names.get(room.room_id, "EMPEROR MANTIS")
        banner_surf = font.render(f"VICTORY! {bname} DEFEATED! GATE UNLOCKED!", True, COLOR_BOSS_GOLD)
        bx = (INTERNAL_WIDTH - banner_surf.get_width()) // 2
        by = (INTERNAL_HEIGHT // 2) - 20
        pygame.draw.rect(surface, (20, 24, 42), (bx - 10, by - 5, banner_surf.get_width() + 20, 22), border_radius=4)
        pygame.draw.rect(surface, COLOR_BOSS_GOLD, (bx - 10, by - 5, banner_surf.get_width() + 20, 22), 1, border_radius=4)
        surface.blit(banner_surf, (bx, by))

    # Custom Power-Up / Relic Acquisition Banner
    if getattr(room, "custom_banner_timer", 0) > 0:
        c_text = room.custom_banner_text
        c_surf = font.render(c_text, True, (255, 235, 110))
        cx = (INTERNAL_WIDTH - c_surf.get_width()) // 2
        cy = 30
        pygame.draw.rect(surface, (18, 24, 38), (cx - 10, cy - 4, c_surf.get_width() + 20, 20), border_radius=4)
        pygame.draw.rect(surface, (80, 220, 240), (cx - 10, cy - 4, c_surf.get_width() + 20, 20), 1, border_radius=4)
        surface.blit(c_surf, (cx, cy))

    # Gate Sealed Warning Banner (Shown when player bumps into locked boss doors and hints are enabled)
    if show_hints and getattr(room, "door_locked_hint_timer", 0) > 0 and (pulse_timer // 4) % 2 == 0:
        bname = _boss_banner_names.get(room.room_id, "THE EMPEROR MANTIS")
        lock_surf = font.render(f"GATE SEALED! DEFEAT {bname} TO PASS!", True, (255, 75, 95))
        lx = (INTERNAL_WIDTH - lock_surf.get_width()) // 2
        ly = 72
        pygame.draw.rect(surface, (36, 12, 18), (lx - 10, ly - 4, lock_surf.get_width() + 20, 20), border_radius=4)
        pygame.draw.rect(surface, (255, 75, 95), (lx - 10, ly - 4, lock_surf.get_width() + 20, 20), 1, border_radius=4)
        surface.blit(lock_surf, (lx, ly))


def draw_title_screen(
    surface, title_font, menu_font, selected_index, anim_timer,
    frog_idle_surf, assets, has_save=False, active_style=None
):
    # 1. Lush Canopy Pixel-Art Backdrop + Overhauled Mid-Layer Vista
    bg_canopy = assets.backgrounds.get("canopy")
    if bg_canopy:
        surface.blit(bg_canopy, (0, 0))
    else:
        surface.fill((16, 24, 38))
    mid_canopy = assets.parallax_mid.get("canopy")
    if mid_canopy:
        scroll_x = int(anim_timer * 0.25) % INTERNAL_WIDTH
        surface.blit(mid_canopy, (-scroll_x, 0))
        surface.blit(mid_canopy, (INTERNAL_WIDTH - scroll_x, 0))

    # Animated fireflies drifting across the Title Screen
    for i in range(12):
        fx = int((i * 57 + math.sin(anim_timer * 0.03 + i) * 28) % INTERNAL_WIDTH)
        fy = int((i * 31 + math.cos(anim_timer * 0.025 + i * 2) * 18) % INTERNAL_HEIGHT)
        lt = assets.lights.get("cyan" if i % 2 == 0 else "emerald")
        if lt:
            surface.blit(lt, (fx - lt.get_width() // 2, fy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.circle(surface, (180, 255, 220), (fx, fy), 2)

    # Center Translucent Stone Frame Card
    card_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 190, 20, 380, 314)
    surface.blit(_get_overlay_surface(card_rect.width, card_rect.height, (12, 20, 34, 212)), card_rect.topleft)
    pygame.draw.rect(surface, (85, 215, 135), card_rect, 2, border_radius=6)

    title_text = "F R O G G Y"
    shadow_img = title_font.render(title_text, True, (10, 16, 24))
    title_img = title_font.render(title_text, True, (105, 245, 130))
    tx = (INTERNAL_WIDTH - title_img.get_width()) // 2
    ty = 28
    surface.blit(shadow_img, (tx + 2, ty + 2))
    surface.blit(title_img, (tx, ty))

    sub_text = "16-BIT METROIDVANIA  -  720p LUSH EDITION"
    sub_img = menu_font.render(sub_text, True, (255, 215, 75))
    sx = (INTERNAL_WIDTH - sub_img.get_width()) // 2
    surface.blit(sub_img, (sx, ty + 32))

    # Bouncing Hero Froggy Showcase with Golden Glow
    frog_bounce_y = int(math.sin(anim_timer * 0.08) * 3)
    fx_center = INTERNAL_WIDTH // 2
    fy_center = 94 + frog_bounce_y
    if "gold" in assets.lights:
        lt = assets.lights["gold"]
        surface.blit(lt, (fx_center - lt.get_width() // 2, fy_center + 8 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
    scaled_frog = pygame.transform.scale(frog_idle_surf, (36, 36))
    surface.blit(scaled_frog, (fx_center - 18, fy_center - 10))

    resolved_style = active_style if active_style in FROGGY_STYLE_MAP else DEFAULT_FROGGY_STYLE
    style_meta = FROGGY_STYLE_MAP[resolved_style]
    small_font = _get_small_ui_font()
    badge_txt = small_font.render(f"STYLE: {style_meta['name']}", True, (150, 235, 255))
    surface.blit(badge_txt, ((INTERNAL_WIDTH - badge_txt.get_width()) // 2, 126))

    if has_save:
        menu_items = [
            "CONTINUE CHECKPOINT",
            "NEW ADVENTURE (START)",
            "ARCADE BOSS RUSH (5 BOSSES)",
            "INDIVIDUAL BOSS TIME TRIAL",
            "STORY & LORE CODEX",
            "OPTIONS  (FROGGY STYLE)",
            "CONTROLS & INVENTORY GUIDE",
            "CREATE LEVEL (SANDBOX)",
        ]
    else:
        menu_items = [
            "START GAME  (CANOPY TO BOSS)",
            "ARCADE BOSS RUSH (5 BOSSES)",
            "INDIVIDUAL BOSS TIME TRIAL",
            "STORY & LORE CODEX",
            "OPTIONS  (FROGGY STYLE)",
            "CONTROLS & INVENTORY GUIDE",
            "CREATE LEVEL (SANDBOX BUILDER)",
        ]
    menu_start_y = 144 if has_save else 152
    row_step = 21 if has_save else 23

    for i, item in enumerate(menu_items):
        is_selected = (i == selected_index)
        col = (255, 255, 255) if is_selected else (140, 165, 195)
        item_img = menu_font.render(item, True, col)
        ix = (INTERNAL_WIDTH - item_img.get_width()) // 2
        iy = menu_start_y + i * row_step

        if is_selected:
            cursor_col = (255, 215, 70) if (anim_timer // 6) % 2 == 0 else (95, 245, 215)
            pill_rect = pygame.Rect(ix - 14, iy - 3, item_img.get_width() + 28, item_img.get_height() + 6)
            pygame.draw.rect(surface, (32, 54, 82), pill_rect, border_radius=4)
            pygame.draw.rect(surface, cursor_col, pill_rect, 1, border_radius=4)

            arrow_img = menu_font.render(">", True, cursor_col)
            surface.blit(arrow_img, (ix - 24, iy))

        surface.blit(item_img, (ix, iy))

    hint_text = "[WASD/Arrows] Move  [SPACE/Z/K/ENTER] Confirm  [TAB/I] Controls & Aliases"
    hint_img = _get_small_ui_font().render(hint_text, True, (175, 210, 235))
    hx = (INTERNAL_WIDTH - hint_img.get_width()) // 2
    surface.blit(hint_img, (hx, INTERNAL_HEIGHT - 19))


def draw_options_screen(
    surface, title_font, menu_font, hud_font,
    cursor_index, active_style_id, anim_timer, assets,
    style_animations=None, toast_timer=0
):
    """Renders Main Menu Options screen allowing selection across 3 Froggy sprite styles."""
    bg_canopy = assets.backgrounds.get("canopy") or assets.backgrounds.get("sanctum")
    if bg_canopy:
        surface.blit(bg_canopy, (0, 0))
    else:
        surface.fill((14, 22, 36))
    surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (8, 14, 26, 220)), (0, 0))

    outer = pygame.Rect(38, 22, INTERNAL_WIDTH - 76, 298)
    surface.blit(_get_overlay_surface(outer.width, outer.height, (14, 22, 38, 232)), outer.topleft)
    pygame.draw.rect(surface, (95, 235, 195), outer, 2, border_radius=8)

    hdr = menu_font.render("OPTIONS  -  CHOOSE FROGGY HERO SPRITE STYLE", True, (110, 245, 155))
    surface.blit(hdr, ((INTERNAL_WIDTH - hdr.get_width()) // 2, 34))
    sub = hud_font.render("Applies across Adventure, Boss Rush, Boss Time Trials & Level Builder", True, (170, 215, 245))
    surface.blit(sub, ((INTERNAL_WIDTH - sub.get_width()) // 2, 52))
    pygame.draw.line(surface, (60, 100, 145), (outer.left + 18, 69), (outer.right - 18, 69), 1)

    card_w = 166
    card_h = 148
    gap = 12
    start_x = (INTERNAL_WIDTH - (len(FROGGY_STYLES) * card_w + (len(FROGGY_STYLES) - 1) * gap)) // 2
    cards_y = 80
    small_font = _get_small_ui_font()

    for idx, meta in enumerate(FROGGY_STYLES):
        sid = meta["id"]
        is_sel = (cursor_index == idx)
        is_active = (sid == active_style_id)
        cx = start_x + idx * (card_w + gap)
        crect = pygame.Rect(cx, cards_y, card_w, card_h)

        bg_fill = (28, 44, 72) if is_sel else (18, 28, 48)
        border_col = (255, 220, 75) if is_sel else ((95, 235, 165) if is_active else (65, 90, 130))
        border_w = 2 if (is_sel or is_active) else 1
        pygame.draw.rect(surface, bg_fill, crect, border_radius=6)
        pygame.draw.rect(surface, border_col, crect, border_w, border_radius=6)

        # Showcase Backdrop Box inside card
        pedestal_box = pygame.Rect(cx + 12, cards_y + 10, card_w - 24, 74)
        pygame.draw.rect(surface, (12, 18, 32), pedestal_box, border_radius=4)
        pygame.draw.rect(surface, (48, 72, 110), pedestal_box, 1, border_radius=4)
        ground_y = pedestal_box.bottom - 8
        pygame.draw.line(surface, (75, 125, 105), (pedestal_box.left + 18, ground_y), (pedestal_box.right - 18, ground_y), 2)

        # Resolve animated frame (selected card cycles Idle -> Run -> Tongue -> Jump live!)
        anim_dict = None
        if style_animations and sid in style_animations:
            anim_dict = style_animations[sid]
        else:
            anim_dict = assets.build_froggy_animations(sid)

        if is_sel:
            phase = anim_timer % 240
            if phase < 90:
                frames = anim_dict["right"]["idle"]
                f_idx = (anim_timer // 20) % len(frames)
            elif phase < 160:
                frames = anim_dict["right"]["run"]
                f_idx = (anim_timer // 6) % len(frames)
            elif phase < 200:
                frames = anim_dict["right"]["tongue"]
                f_idx = (anim_timer // 8) % len(frames)
            else:
                frames = anim_dict["right"]["jump"]
                f_idx = (anim_timer // 10) % len(frames)
        else:
            frames = anim_dict["right"]["idle"]
            f_idx = (anim_timer // 28) % len(frames)

        frame_surf = frames[f_idx]
        if is_sel and "gold" in assets.lights:
            lt = assets.lights["gold"]
            surface.blit(
                lt,
                (pedestal_box.centerx - lt.get_width() // 2, ground_y - 26 - lt.get_height() // 2),
                special_flags=pygame.BLEND_RGB_ADD,
            )
        preview_2x = pygame.transform.scale(frame_surf, (64, 64))
        surface.blit(preview_2x, (pedestal_box.centerx - 32, ground_y - 64))

        # Palette Swatches row
        sw_start = crect.centerx - (len(meta["swatches"]) * 18 - 4) // 2
        for s_i, sw_col in enumerate(meta["swatches"]):
            sw_r = pygame.Rect(sw_start + s_i * 18, cards_y + 90, 14, 8)
            pygame.draw.rect(surface, sw_col, sw_r, border_radius=2)
            pygame.draw.rect(surface, (230, 240, 255), sw_r, 1, border_radius=2)

        name_col = (255, 255, 255) if is_sel else (200, 220, 245)
        name_img = hud_font.render(meta["name"], True, name_col)
        surface.blit(name_img, (crect.centerx - name_img.get_width() // 2, cards_y + 106))

        if is_active:
            badge_lbl = "* EQUIPPED *"
            badge_col = (105, 250, 155)
        elif is_sel:
            badge_lbl = "[SPACE/A TO EQUIP]"
            badge_col = (255, 225, 95)
        else:
            badge_lbl = "AVAILABLE"
            badge_col = (130, 150, 185)
        b_img = small_font.render(badge_lbl, True, badge_col)
        surface.blit(b_img, (crect.centerx - b_img.get_width() // 2, cards_y + 124))

    # Info banner & confirmation toast
    focused_idx = cursor_index if cursor_index < len(FROGGY_STYLES) else next(
        (i for i, s in enumerate(FROGGY_STYLES) if s["id"] == active_style_id), 0
    )
    focused_meta = FROGGY_STYLES[focused_idx]
    if toast_timer > 0:
        info_txt = f"EQUIPPED & SAVED: {FROGGY_STYLE_MAP[active_style_id]['name']}!"
        info_col = (115, 255, 165)
    else:
        info_txt = f"{focused_meta['name']}: {focused_meta['tagline']}"
        info_col = (210, 235, 255)
    info_img = hud_font.render(info_txt, True, info_col)
    surface.blit(info_img, ((INTERNAL_WIDTH - info_img.get_width()) // 2, 242))

    # Return button row (cursor_index == len(FROGGY_STYLES))
    ret_sel = (cursor_index >= len(FROGGY_STYLES))
    ret_col = (255, 255, 255) if ret_sel else (155, 180, 210)
    ret_img = menu_font.render("RETURN TO TITLE SCREEN", True, ret_col)
    ret_rect = pygame.Rect(
        (INTERNAL_WIDTH - ret_img.get_width()) // 2 - 18, 272,
        ret_img.get_width() + 36, ret_img.get_height() + 10
    )
    if ret_sel:
        cur_col = (255, 215, 70) if (anim_timer // 6) % 2 == 0 else (95, 245, 215)
        pygame.draw.rect(surface, (36, 56, 88), ret_rect, border_radius=4)
        pygame.draw.rect(surface, cur_col, ret_rect, 1, border_radius=4)
        surface.blit(menu_font.render(">", True, cur_col), (ret_rect.left - 14, 277))
    else:
        pygame.draw.rect(surface, (22, 34, 58), ret_rect, border_radius=4)
        pygame.draw.rect(surface, (65, 95, 135), ret_rect, 1, border_radius=4)
    surface.blit(ret_img, ((INTERNAL_WIDTH - ret_img.get_width()) // 2, 277))

    footer = hud_font.render(
        "[LEFT/RIGHT or WASD/Arrows] Browse   [SPACE/Z/K/ENTER/A] Equip   [ESC/TAB] Title",
        True, (175, 210, 235)
    )
    surface.blit(footer, ((INTERNAL_WIDTH - footer.get_width()) // 2, INTERNAL_HEIGHT - 22))


def draw_boss_trial_select_screen(surface, title_font, menu_font, selected_index, anim_timer, assets, boss_rush):
    """Renders the Individual Boss Time Trial selector with Personal Best defeat times."""
    bg_canopy = assets.backgrounds.get("sanctum") or assets.backgrounds.get("canopy")
    if bg_canopy:
        surface.blit(bg_canopy, (0, 0))
    else:
        surface.fill((16, 14, 28))
    surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (8, 12, 24, 215)), (0, 0))

    card_rect = pygame.Rect(INTERNAL_WIDTH // 2 - 205, 36, 410, 268)
    surface.blit(_get_overlay_surface(card_rect.width, card_rect.height, (14, 20, 36, 230)), card_rect.topleft)
    pygame.draw.rect(surface, (255, 200, 75), card_rect, 2, border_radius=6)

    hdr = menu_font.render("INDIVIDUAL BOSS TIME TRIAL  -  SELECT COLOSSUS", True, (255, 215, 75))
    surface.blit(hdr, ((INTERNAL_WIDTH - hdr.get_width()) // 2, 48))
    sub = menu_font.render("DEFEAT ANY BOSS ASAP (NO MUHLASER) - SAVES BEST TIME!", True, (160, 215, 245))
    surface.blit(sub, ((INTERNAL_WIDTH - sub.get_width()) // 2, 66))
    pygame.draw.line(surface, (75, 110, 155), (card_rect.left + 16, 86), (card_rect.right - 16, 86), 1)

    options = []
    for room_id, label in BossRushManager.STAGES:
        pb = boss_rush.get_individual_best(room_id)
        pb_str = SpeedrunTimer.format_frames(pb) if pb is not None else "--:--.--"
        options.append((f"{label:<20}  BEST: {pb_str}", True))
    options.append(("RETURN TO TITLE SCREEN", False))

    for idx, (text, is_boss_row) in enumerate(options):
        is_sel = (idx == selected_index)
        col = (255, 255, 255) if is_sel else ((180, 220, 205) if is_boss_row else (150, 175, 205))
        img = menu_font.render(text, True, col)
        ox = (INTERNAL_WIDTH - img.get_width()) // 2
        oy = 96 + idx * 26

        if is_sel:
            cursor_col = (255, 215, 70) if (anim_timer // 6) % 2 == 0 else (95, 245, 215)
            pill = pygame.Rect(card_rect.left + 28, oy - 4, card_rect.width - 56, img.get_height() + 8)
            pygame.draw.rect(surface, (36, 54, 86), pill, border_radius=4)
            pygame.draw.rect(surface, cursor_col, pill, 1, border_radius=4)
            surface.blit(menu_font.render(">", True, cursor_col), (pill.left + 8, oy))
        surface.blit(img, (ox, oy))

    footer = _get_small_ui_font().render(
        "[W/S/Arrows] Choose Boss   [SPACE/Z/K/ENTER/A] Start Trial   [ESC/BACK] Title",
        True, (175, 210, 235)
    )
    surface.blit(footer, ((INTERNAL_WIDTH - footer.get_width()) // 2, INTERNAL_HEIGHT - 24))


def draw_controls_explainer_screen(surface, title_font, menu_font, hud_font, anim_timer, assets):
    """
    Comprehensive Title Screen Controls & Inventory Explainer covering basic/advanced
    combat, underwater swimming & currents, the 3s Charged Muhlaser, and the Inventory/Apothecary system.
    """
    bg_canopy = assets.backgrounds.get("underwater") or assets.backgrounds.get("canopy")
    if bg_canopy:
        surface.blit(bg_canopy, (0, 0))
    else:
        surface.fill((12, 20, 34))

    surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (8, 14, 26, 228)), (0, 0))

    # Outer Frame
    frame = pygame.Rect(10, 10, INTERNAL_WIDTH - 20, INTERNAL_HEIGHT - 20)
    pygame.draw.rect(surface, (14, 24, 42), frame, border_radius=8)
    pygame.draw.rect(surface, (95, 235, 195), frame, 2, border_radius=8)

    header = menu_font.render(
        "FROGGY CONTROL SCHEME, KEYBOARD ALIASES & INVENTORY GUIDE",
        True, (105, 245, 130)
    )
    surface.blit(header, ((INTERNAL_WIDTH - header.get_width()) // 2, 18))
    pygame.draw.line(surface, (55, 95, 135), (22, 34), (INTERNAL_WIDTH - 22, 34), 1)

    small_font = _get_small_ui_font()

    # Left Column: Basic, Underwater & Special Combat Controls + All Keyboard Aliases
    left_x = 18
    right_x = INTERNAL_WIDTH // 2 + 4
    col_w = (INTERNAL_WIDTH // 2) - 22

    left_box = pygame.Rect(left_x, 40, col_w, 276)
    pygame.draw.rect(surface, (18, 30, 52), left_box, border_radius=6)
    pygame.draw.rect(surface, (70, 145, 210), left_box, 1, border_radius=6)

    l_title = menu_font.render("1. CONTROLS & KEYBOARD ALIASES", True, (255, 215, 75))
    surface.blit(l_title, (left_x + 8, 45))

    left_lines = [
        ("[WASD / Arrows / D-Pad]", "Move, Swim & 8-Way Aim", (120, 235, 255)),
        ("[SPACE / Z / K / ENTER]", "Jump, Double & WallJump (A,B)", (215, 230, 245)),
        ("  + Underwater:", "Unlimited Swim-Kicks vs Currents", (155, 220, 255)),
        ("[X / J / Xbox X,Y]", "8-Way Tongue Whip & Eat Bugs", (255, 145, 190)),
        ("  + Gold Rings ('G'):", "Latch & Pendulum Grapple Swing", (255, 215, 110)),
        ("[C/R/U/SHIFT Tap]", "Throw Spore Boomerang (RB)", (110, 245, 200)),
        ("[C/R/U/SHIFT Hold]", "Charge Muhlaser 3s Beam (RT)", (100, 245, 255)),
        ("  + Full 3s Charge:", "Massive Beam & Burrow Rocks ('r')", (255, 230, 100)),
        ("[Q / L / LB / LT]", "Quick-Slot Relic / Item", (100, 240, 255)),
        ("[S / DOWN (Mid-Air)]", "Stomping Boots Dive (Crush)", (255, 215, 80)),
        ("[W / UP / Idol ('X')]", "Checkpoint Idol (Heal & Save)", (180, 245, 160)),
        ("[H] Hints  [ESC] Pause", "Room Hints / Pause (START)", (190, 205, 230)),
    ]

    ly = 65
    for key_lbl, desc_lbl, col in left_lines:
        if key_lbl.startswith("  +"):
            txt = small_font.render(f"{key_lbl} {desc_lbl}", True, col)
            surface.blit(txt, (left_x + 8, ly))
            ly += 17
        else:
            k_surf = small_font.render(key_lbl, True, col)
            d_surf = small_font.render(desc_lbl, True, (230, 240, 255))
            surface.blit(k_surf, (left_x + 8, ly))
            surface.blit(d_surf, (left_x + 140, ly))
            ly += 21

    # Right Column: Inventory, Apothecary Remedies & Progression System
    right_box = pygame.Rect(right_x, 40, col_w, 276)
    pygame.draw.rect(surface, (18, 30, 52), right_box, border_radius=6)
    pygame.draw.rect(surface, (95, 215, 145), right_box, 1, border_radius=6)

    r_title = menu_font.render("2. INVENTORY & MENU ALIASES", True, (110, 245, 155))
    surface.blit(r_title, (right_x + 8, 45))

    right_lines = [
        ("[TAB / I / Xbox BACK]", "Open / Close Inventory", (255, 225, 90)),
        ("[W/S/Arw+SPC/Z/K/ENT]", "Select & Drink Remedy", (130, 245, 195)),
        ("[E / Q / L / Xbox X]", "Bind Item to [L] QuickSlot", (130, 245, 255)),
        ("BUG CURRENCY ('EATEN'):", "Whip & eat stunned beetles", (255, 165, 195)),
        ("  -> Trade Bugs at:", "Mossmantle's Apothecary Shop", (215, 230, 245)),
        ("APOTHECARY REMEDIES:", "(Stored in Inventory Bag)", (110, 235, 255)),
        ("  * Heart Nectar:", "Instantly restores +3 Hearts", (255, 115, 135)),
        ("  * Glacial Draught:", "100% Temp + 30s FireGuard", (120, 235, 255)),
        ("  * Pyro Broth:", "100% Temp + 30s FrostGuard", (255, 165, 80)),
        ("  * Grotto Air Reed:", "100% O2 Refill Underwater", (110, 255, 220)),
        ("RELICS & SANDBOX:", "Quick-Slot / Trial [R] Retry", (255, 215, 95)),
        ("  * Falo's Heart:", "Heat Reset + 30s Heat Guard", (120, 240, 255)),
        ("  * Builder Keys:", "[G/E/F/M] Brush  [P] Export  [B] Boss", (255, 190, 140)),
    ]

    ry = 65
    for key_lbl, desc_lbl, col in right_lines:
        if key_lbl.startswith("  "):
            txt = small_font.render(f"{key_lbl} {desc_lbl}", True, col)
            surface.blit(txt, (right_x + 8, ry))
            ry += 17
        else:
            k_surf = small_font.render(key_lbl, True, col)
            d_surf = small_font.render(desc_lbl, True, (230, 240, 255))
            surface.blit(k_surf, (right_x + 8, ry))
            surface.blit(d_surf, (right_x + 138, ry))
            ry += 20

    footer_col = (255, 225, 85) if (anim_timer // 10) % 2 == 0 else (120, 245, 215)
    footer = menu_font.render(
        "PRESS [SPACE / ENTER / Z / ESC / BACKSPACE / TAB / I / A / B] TO RETURN",
        True, footer_col
    )
    surface.blit(footer, ((INTERNAL_WIDTH - footer.get_width()) // 2, INTERNAL_HEIGHT - 30))


def draw_game_over_screen(surface, title_font, menu_font, anim_timer, has_save=False, is_boss_rush=False, is_boss_trial=False):
    surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (40, 10, 22, 210)), (0, 0))

    go_text = "TIME TRIAL ENDED" if is_boss_trial else ("BOSS RUSH ENDED" if is_boss_rush else "GAME OVER")
    shadow_img = title_font.render(go_text, True, (10, 5, 10))
    go_img = title_font.render(go_text, True, (245, 65, 90))
    gx = (INTERNAL_WIDTH - go_img.get_width()) // 2
    gy = 90
    surface.blit(shadow_img, (gx + 2, gy + 2))
    surface.blit(go_img, (gx, gy))

    if is_boss_trial:
        info_lines = [
            "YOU FELL DURING THE INDIVIDUAL BOSS TRIAL!",
            "(Defeating the boss cleanly saves your best time.)",
            "",
            "[SPACE / A / B]  RETRY THIS BOSS TRIAL",
            "[ESCAPE / BACK]  RETURN TO TITLE SCREEN",
        ]
    elif is_boss_rush:
        info_lines = [
            "YOU FELL IN THE BOSS RUSH GAUNTLET!",
            "(Dying ends the Boss Rush run - no split recorded.)",
            "",
            "[SPACE / A / B]  RESTART BOSS RUSH (STAGE 1)",
            "[ESCAPE / BACK]  RETURN TO TITLE SCREEN",
        ]
    else:
        respawn_label = "[SPACE / A / B]  CONTINUE FROM CHECKPOINT" if has_save else "[SPACE / A / B]  RESPAWN AT ROOM ENTRANCE"
        info_lines = [
            "FROGGY RAN OUT OF HEARTS!",
            "(Tip: Stun beetles with [R] and eat bugs with [Y] to heal +1 Heart!)",
            "",
            respawn_label,
            "[ESCAPE]         RETURN TO TITLE SCREEN",
        ]

    for i, line in enumerate(info_lines):
        col = (255, 230, 90) if ("CONTINUE" in line or "RESPAWN" in line or "RESTART" in line) else ((215, 225, 240) if i < 2 else (175, 195, 225))
        img = menu_font.render(line, True, col)
        lx = (INTERNAL_WIDTH - img.get_width()) // 2
        surface.blit(img, (lx, 150 + i * 20))


def draw_pause_screen(surface, title_font, menu_font, selected_index, anim_timer, game_mode="ADVENTURE"):
    surface.blit(_get_overlay_surface(INTERNAL_WIDTH, INTERNAL_HEIGHT, (10, 16, 28, 195)), (0, 0))

    pause_img = title_font.render("PAUSED", True, (245, 205, 70))
    px = (INTERNAL_WIDTH - pause_img.get_width()) // 2
    surface.blit(pause_img, (px, 64))

    save_label = "SAVE TO DISK" if game_mode == "ADVENTURE" else "SAVE (ADVENTURE ONLY)"
    options = [
        "RESUME ADVENTURE",
        "VIEW INVENTORY",
        "STORY & LORE CODEX",
        save_label,
        "RETURN TO TITLE",
        "QUIT GAME",
    ]
    for i, opt in enumerate(options):
        is_sel = (i == selected_index)
        if i == 3 and game_mode != "ADVENTURE":
            col = (150, 130, 130) if not is_sel else (255, 180, 140)
        else:
            col = (255, 255, 255) if is_sel else (135, 155, 185)
        img = menu_font.render(opt, True, col)
        ox = (INTERNAL_WIDTH - img.get_width()) // 2
        oy = 122 + i * 24

        if is_sel:
            cursor_col = (80, 245, 210)
            pill_rect = pygame.Rect(ox - 10, oy - 3, img.get_width() + 20, img.get_height() + 6)
            pygame.draw.rect(surface, (35, 52, 82), pill_rect, border_radius=4)
            pygame.draw.rect(surface, cursor_col, pill_rect, 1, border_radius=4)

        surface.blit(img, (ox, oy))

