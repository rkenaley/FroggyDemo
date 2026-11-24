"""
Froggy 16-Bit Metroidvania — SNES/Xbox Controller & FroggyPlayer Physics/Combat.
"""

from .constants import (
    math, random, pygame,
    TILE_SIZE,
    GRAVITY, MAX_FALL_SPEED, WALL_SLIDE_SPEED, MOVE_ACCEL, AIR_ACCEL,
    GROUND_FRICTION, AIR_DRAG, MAX_RUN_SPEED,
    JUMP_VELOCITY, DOUBLE_JUMP_VELOCITY, VARIABLE_JUMP_CUTOFF,
    WALL_JUMP_X_SPEED, WALL_JUMP_Y_SPEED, WALL_JUMP_LOCK_FRAMES,
    COYOTE_TIME_FRAMES, JUMP_BUFFER_FRAMES,
    TONGUE_EXTEND_SPEED, TONGUE_RETRACT_SPEED, TONGUE_MAX_LENGTH, TONGUE_HOLD_FRAMES,
    SWING_GRAVITY, SWING_DAMPING, SWING_PUMP_FORCE, SWING_REEL_SPEED, SWING_MIN_LENGTH,
    PLAYER_MAX_HP, PLAYER_INVULN_FRAMES, MUHLASER_MAX_CHARGE, DOOR_COOLDOWN_FRAMES,
    COLOR_TONGUE_PINK, COLOR_TONGUE_TIP, COLOR_HEART_RED, COLOR_BOSS_GOLD, COLOR_GRAPPLE_GOLD,
)
from .entities import (
    SporeBoomerang, MuhlaserBeam, BossEnergyPearl, IceWolfSpider, VoltJelly,
)
from .bosses import ShieldSnowflakeProjectile


class SNESController:
    def __init__(self):
        pygame.joystick.init()
        self.joystick = None
        self._connect_first_gamepad()

        self.held = {
            "UP": False, "DOWN": False, "LEFT": False, "RIGHT": False,
            "A": False, "B": False, "X": False, "Y": False,
            "L": False, "R": False, "H": False, "START": False, "SELECT": False
        }
        self.prev_held = self.held.copy()
        self.just_pressed = {k: False for k in self.held}
        self.just_released = {k: False for k in self.held}

    def _connect_first_gamepad(self):
        if pygame.joystick.get_count() > 0:
            self.joystick = pygame.joystick.Joystick(0)
            print(
                f"[Controller] Connected USB Gamepad: {self.joystick.get_name()} "
                f"({self.joystick.get_numbuttons()} buttons, {self.joystick.get_numaxes()} axes, "
                f"{self.joystick.get_numhats()} D-pad hat)"
            )
        else:
            self.joystick = None
            print("[Controller] No Gamepad detected. Using Keyboard SNES fallback mapping.")

    def handle_hotplug_event(self, event):
        """Automatically reconnects if the USB Xbox controller is plugged/unplugged."""
        if event.type in (pygame.JOYDEVICEADDED, pygame.JOYDEVICEREMOVED):
            self._connect_first_gamepad()

    def update(self):
        self.prev_held = self.held.copy()
        keys = pygame.key.get_pressed()

        # 1. Keyboard Fallback Mapping
        self.held["LEFT"] = bool(keys[pygame.K_LEFT] or keys[pygame.K_a])
        self.held["RIGHT"] = bool(keys[pygame.K_RIGHT] or keys[pygame.K_d])
        self.held["UP"] = bool(keys[pygame.K_UP] or keys[pygame.K_w])
        self.held["DOWN"] = bool(keys[pygame.K_DOWN] or keys[pygame.K_s])

        self.held["A"] = bool(keys[pygame.K_SPACE] or keys[pygame.K_k] or keys[pygame.K_RETURN])
        self.held["B"] = bool(keys[pygame.K_z])
        self.held["X"] = bool(keys[pygame.K_e])
        self.held["Y"] = bool(keys[pygame.K_x] or keys[pygame.K_j])
        self.held["L"] = bool(keys[pygame.K_q] or keys[pygame.K_l])
        self.held["R"] = bool(keys[pygame.K_c] or keys[pygame.K_r] or keys[pygame.K_u] or keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
        self.held["H"] = bool(keys[pygame.K_h])
        self.held["START"] = bool(keys[pygame.K_ESCAPE])
        self.held["SELECT"] = bool(keys[pygame.K_TAB])

        # 2. USB Xbox / XInput Gamepad Mapping
        if self.joystick:
            try:
                num_axes = self.joystick.get_numaxes()
                # Left Analog Stick (Axis 0 = Horizontal, Axis 1 = Vertical)
                if num_axes >= 2:
                    axis_x = self.joystick.get_axis(0)
                    axis_y = self.joystick.get_axis(1)
                    # Radial deadzone of 0.28 for clean 8-directional aiming
                    if math.hypot(axis_x, axis_y) > 0.28:
                        if axis_x < -0.28: self.held["LEFT"] = True
                        if axis_x > 0.28:  self.held["RIGHT"] = True
                        if axis_y < -0.28: self.held["UP"] = True
                        if axis_y > 0.28:  self.held["DOWN"] = True

                # Left Trigger (Axis 4) -> L (Toggle Hints)
                # Right Trigger (Axis 5) -> R (Spore Boomerang Special Weapon)
                # Note: On Windows SDL2 XInput, triggers rest at -1.0 and go to +1.0 when pulled!
                if num_axes >= 5 and self.joystick.get_axis(4) > 0.15:
                    self.held["L"] = True
                if num_axes >= 6 and self.joystick.get_axis(5) > 0.15:
                    self.held["R"] = True

                # Physical D-Pad (Hat 0)
                if self.joystick.get_numhats() > 0:
                    hat_x, hat_y = self.joystick.get_hat(0)
                    if hat_x < 0: self.held["LEFT"] = True
                    if hat_x > 0: self.held["RIGHT"] = True
                    if hat_y > 0: self.held["UP"] = True
                    if hat_y < 0: self.held["DOWN"] = True

                # Face, Bumper & Menu Buttons (Xbox 360 / Series XInput layout)
                num_btns = self.joystick.get_numbuttons()
                # Button 0 (Xbox A - bottom) & Button 1 (Xbox B - right) -> Jump!
                if num_btns > 0 and self.joystick.get_button(0): self.held["B"] = True
                if num_btns > 1 and self.joystick.get_button(1): self.held["A"] = True
                # Button 2 (Xbox X - left, SNES Y position) & Button 3 (Xbox Y - top, "Y" label) -> Tongue!
                if num_btns > 2 and self.joystick.get_button(2): self.held["Y"] = True
                if num_btns > 3 and self.joystick.get_button(3): self.held["Y"] = True
                # Button 4 (LB) -> L (Toggle Tactical Hints)
                # Button 5 (RB) -> R (Spore Boomerang Special Weapon)
                if num_btns > 4 and self.joystick.get_button(4):
                    self.held["L"] = True
                if num_btns > 5 and self.joystick.get_button(5):
                    self.held["R"] = True
                # Button 6 (Back / View) -> SELECT (HUD Toggle)
                if num_btns > 6 and self.joystick.get_button(6):
                    self.held["SELECT"] = True
                # Button 7 (Start / Menu) -> START (Pause / Confirm)
                if num_btns > 7 and self.joystick.get_button(7):
                    self.held["START"] = True
            except pygame.error:
                self.joystick = None

        # 3. Compute Single-Frame Edge Triggers (just_pressed & just_released)
        for btn in self.held:
            self.just_pressed[btn] = self.held[btn] and not self.prev_held[btn]
            self.just_released[btn] = not self.held[btn] and self.prev_held[btn]

    @property
    def jump_held(self):
        return self.held["A"] or self.held["B"]

    @property
    def jump_just_pressed(self):
        return self.just_pressed["A"] or self.just_pressed["B"]

    @property
    def jump_just_released(self):
        return (self.just_released["A"] or self.just_released["B"]) and not self.jump_held

    def get_dpad_vector(self, default_facing_right=True):
        dx = (1 if self.held["RIGHT"] else 0) - (1 if self.held["LEFT"] else 0)
        dy = (1 if self.held["DOWN"] else 0) - (1 if self.held["UP"] else 0)
        if dx == 0 and dy == 0:
            ux = 1.0 if default_facing_right else -1.0
            uy = 0.0
        else:
            length = math.hypot(dx, dy)
            ux = dx / length
            uy = dy / length
        return (dx, dy), (ux, uy)


# =============================================================================
# CHAPTER 11. FROGGY PLAYER ENTITY (AABB PHYSICS & PENDULUM GRAPPLE)
# =============================================================================

class FroggyPlayer:
    def __init__(self, spawn_x, spawn_y, animations):
        self.x = float(spawn_x)
        self.y = float(spawn_y)
        self.width = 14
        self.height = 16
        self.rect = pygame.Rect(int(self.x), int(self.y), self.width, self.height)

        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = True

        self.hp = PLAYER_MAX_HP
        self.max_hp = PLAYER_MAX_HP
        self.invuln_timer = 0
        self.eaten_count = 0

        # Metroidvania Power-ups & Relics
        self.has_stomping_boots = False
        self.has_red_boomerang = False
        self.has_muhlaser = False
        self.has_vitality_heart = False
        self.has_falo_heart = False
        self.has_abyssal_pearl = False
        self.equipped_secondary = None
        self.falo_heart_cooldown = 0
        self.low_hp_chime_timer = 0
        self.hazard_warning_timer = 0
        self.laser_charge = 0
        self.active_lasers = []
        self.key_fragments = set()
        self.has_master_key = False
        self.consumables = {
            "heart_nectar": 1,
            "chill_draught": 0,
            "warmth_broth": 0,
            "oxygen_reed": 0,
        }
        self.heat_guard_timer = 0
        self.cold_guard_timer = 0
        self.in_water = False
        self.prev_in_water = False
        self.in_waterfall_mist = False
        self.prev_in_waterfall_mist = False
        self.in_bubble_vent = False
        self.body_temp = 100.0
        self.hypothermia_timer = 0
        self.overheat_timer = 0
        self.oxygen = 100.0
        self.drown_timer = 0
        self.world_manager_ref = None

        self.on_ground = False
        self.touching_wall_dir = 0
        self.is_wall_sliding = False
        self.coyote_timer = 0
        self.jump_buffer_timer = 0
        self.wall_jump_lock_timer = 0
        self.double_jump_available = True
        self.door_cooldown = 0
        self.active_room_wrap_width = 0
        self.last_safe_pos = (float(spawn_x), float(spawn_y))

        self.tongue_state = "INACTIVE"
        self.tongue_dir_x = 1.0
        self.tongue_dir_y = 0.0
        self.tongue_length = 0.0
        self.tongue_hold_timer = 0
        self.grapple_anchor = pygame.Vector2(0, 0)
        self.yanked_enemy = None
        self.retract_can_grapple = False

        self.inventory_feedback_msg = "Select a remedy with [UP/DOWN] and press [SPACE / ENTER / A] to use."
        self.inventory_feedback_col = (170, 225, 245)

        self.swing_angle = 0.0
        self.swing_angular_vel = 0.0
        self.swing_rope_length = 60.0

        self.projectiles = []
        self.animations = animations
        self.anim_state = "idle"
        self.prev_anim_state = "idle"
        self.anim_timer = 0
        self.state_anim_timer = 0
        self.hurt_anim_timer = 0

    @property
    def center_x(self):
        return self.x + self.width * 0.5

    @property
    def center_y(self):
        return self.y + self.height * 0.5

    @property
    def mouth_x(self):
        return self.center_x + (7.0 if self.facing_right else -7.0)

    @property
    def mouth_y(self):
        return self.center_y - 2.0

    def fire_muhlaser(self, room, audio=None, charge_frames=None, aim_x=None, aim_y=None):
        """Unleashes the mouth-based Muhlaser frogbeam with up to 3.0s (180 frames) of charge!"""
        c_frames = self.laser_charge if charge_frames is None else int(charge_frames)
        c_frames = max(1, min(MUHLASER_MAX_CHARGE, c_frames))
        if aim_x is None or aim_y is None:
            aim_x = 1.0 if self.facing_right else -1.0
            aim_y = 0.0
        beam = MuhlaserBeam(self, self.mouth_x, self.mouth_y, aim_x, aim_y, c_frames)
        self.active_lasers.append(beam)
        self.laser_charge = 0
        if c_frames >= 60:
            room.screen_shake_timer = max(room.screen_shake_timer, int(12 + 18 * (c_frames / float(MUHLASER_MAX_CHARGE))))
        room.spawn_particle_burst(self.mouth_x, self.mouth_y, (95, 250, 255), count=14)
        if audio:
            audio.play_sfx("laser_beam")
        return beam

    def teleport_to_room(self, spawn_x, spawn_y, facing_right=True):
        self.x = float(spawn_x)
        self.y = float(spawn_y)
        self.rect.topleft = (int(self.x), int(self.y))
        self.vx = 0.0
        self.vy = 0.0
        self.facing_right = facing_right
        self.tongue_state = "INACTIVE"
        self.tongue_length = 0.0
        self.yanked_enemy = None
        self.retract_can_grapple = False
        self.projectiles.clear()
        self.active_lasers.clear()
        self.laser_charge = 0
        self.double_jump_available = True
        self.is_wall_sliding = False
        self.hurt_anim_timer = 0
        self.door_cooldown = DOOR_COOLDOWN_FRAMES
        self.last_safe_pos = (float(spawn_x), float(spawn_y))

    def use_consumable(self, item_id, room=None, audio=None):
        """Uses a consumable remedy from Froggy's inventory pouch."""
        item_label = item_id.replace("_", " ").upper()
        count = self.consumables.get(item_id, 0)
        if count <= 0:
            self.inventory_feedback_msg = f"POUCH EMPTY: No {item_label} remaining! Trade bugs at the Shopkeeper."
            self.inventory_feedback_col = (255, 120, 110)
            if room:
                room.show_banner(f"NO {item_label} IN POUCH!")
            if audio:
                audio.play_sfx("hurt")
            return False

        self.consumables[item_id] -= 1
        max_h = getattr(self, "max_hp", PLAYER_MAX_HP)
        if item_id == "heart_nectar":
            old_hp = self.hp
            self.hp = min(max_h, self.hp + 3)
            healed = self.hp - old_hp
            self.inventory_feedback_msg = f"USED HEART NECTAR! Restored +{healed} HP (Health: {self.hp}/{max_h})."
            self.inventory_feedback_col = (120, 255, 160)
            if room:
                room.show_banner(f"USED HEART NECTAR! (+{healed} HP)")
                room.spawn_particle_burst(self.center_x, self.center_y, (120, 255, 140), count=20)
        elif item_id == "chill_draught":
            self.body_temp = 100.0
            self.heat_guard_timer = 60 * 30
            self.inventory_feedback_msg = "USED GLACIAL DRAUGHT! Body cooled to 100% + 30s Lava Flame Guard!"
            self.inventory_feedback_col = (110, 235, 255)
            if room:
                room.show_banner("USED GLACIAL DRAUGHT! (COOLED & 30s FIRE GUARD)")
                room.spawn_particle_burst(self.center_x, self.center_y, (110, 230, 255), count=20)
        elif item_id == "warmth_broth":
            self.body_temp = 100.0
            self.cold_guard_timer = 60 * 30
            self.inventory_feedback_msg = "USED PYRO BROTH! Blood warmed to 100% + 30s Glacial Frost Guard!"
            self.inventory_feedback_col = (255, 185, 95)
            if room:
                room.show_banner("USED PYRO BROTH! (WARMED & 30s FROST GUARD)")
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 140, 60), count=20)
        elif item_id == "oxygen_reed":
            self.oxygen = 100.0
            self.inventory_feedback_msg = "USED GROTTO AIR REED! Submarine Oxygen restored to 100%!"
            self.inventory_feedback_col = (120, 245, 255)
            if room:
                room.show_banner("USED GROTTO AIR REED! (+100% OXYGEN RESTORED)")
                room.spawn_particle_burst(self.center_x, self.center_y, (120, 245, 255), count=16)

        if audio:
            audio.play_sfx("select")
        return True

    def use_secondary_item(self, room=None, audio=None):
        """Activates the equipped secondary item mapped to the [L] trigger (e.g. Falo's Heart)."""
        sec_item = self.equipped_secondary
        if not sec_item:
            if self.has_falo_heart:
                sec_item = "falo_heart"
                self.equipped_secondary = "falo_heart"
            else:
                if room:
                    room.show_banner("NO SECONDARY ITEM EQUIPPED! PRESS [I] FOR INVENTORY.")
                if audio:
                    audio.play_sfx("cooldown")
                return False

        if sec_item == "falo_heart":
            if self.falo_heart_cooldown > 0:
                sec_left = int(math.ceil(self.falo_heart_cooldown / 60.0))
                if room:
                    room.show_banner(f"FALO'S HEART RECHARGING... ({sec_left}s REMAINING)")
                if audio:
                    audio.play_sfx("cooldown")
                return False
            # Falo's Heart: 30s Heat Guard, resets temperature to 100%, 30s cooldown, never consumed!
            self.body_temp = 100.0
            self.heat_guard_timer = 30 * 60  # 1800 frames = 30 seconds
            self.falo_heart_cooldown = 30 * 60 # 1800 frames = 30 seconds
            if room:
                room.spawn_particle_burst(self.center_x, self.center_y, (120, 235, 255), count=35)
                room.show_banner("FALO'S HEART ACTIVATED! 30s HEAT GUARD & BODY TEMPERATURE RESTORED!")
            if audio:
                audio.play_sfx("falo_heart")
            return True
        elif sec_item in self.consumables:
            count = self.consumables.get(sec_item, 0)
            if count <= 0:
                if room:
                    room.show_banner(f"NO {sec_item.replace('_', ' ').upper()} REMAINING IN POUCH!")
                if audio:
                    audio.play_sfx("cooldown")
                return False
            else:
                return self.use_consumable(sec_item, room, audio)
        return False

    def update(self, controller, room, world_manager, audio=None):
        self.world_manager_ref = world_manager
        self.active_room_wrap_width = room.world_width if getattr(room, "horizontal_wrap", False) else 0
        if world_manager:
            world_manager.key_fragments_cache = self.key_fragments

        if self.door_cooldown > 0:
            self.door_cooldown -= 1
        if self.invuln_timer > 0:
            self.invuln_timer -= 1
        if self.hurt_anim_timer > 0:
            self.hurt_anim_timer -= 1

        # Check water hazard immersion (Swimming Physics)
        splash_col = (255, 135, 40) if room.theme == "volcanic" else (180, 235, 255)
        self.in_water = any(self.rect.colliderect(w) for w in room.water_hazards)
        if self.in_water and not self.prev_in_water:
            if audio:
                audio.play_sfx("splash")
            room.spawn_particle_burst(self.center_x, self.rect.bottom, splash_col, count=14)
            self.vy *= 0.35
        elif not self.in_water and self.prev_in_water and self.vy < 0:
            # Water surface breach jump
            self.vy = min(self.vy, -5.2)
            if audio:
                audio.play_sfx("splash")
            room.spawn_particle_burst(self.center_x, self.rect.bottom, splash_col, count=14)
        self.prev_in_water = self.in_water

        # Check Cold Waterfall Mist immersion ('c' in Volcanic Magma Chasm)
        self.in_waterfall_mist = any(self.rect.colliderect(m) for m in getattr(room, "waterfall_mists", []))
        if self.in_waterfall_mist and not self.prev_in_waterfall_mist:
            if audio:
                audio.play_sfx("sizzle_mist")
            room.spawn_particle_burst(self.center_x, self.center_y, (140, 240, 255), count=14)
        self.prev_in_waterfall_mist = self.in_waterfall_mist

        # Buff & Cooldown Timers
        if self.heat_guard_timer > 0:
            self.heat_guard_timer -= 1
        if self.cold_guard_timer > 0:
            self.cold_guard_timer -= 1
        if self.falo_heart_cooldown > 0:
            self.falo_heart_cooldown -= 1

        # Thermoregulation (Amphibian Thermometer in Glacial & Volcanic Biomes)
        if room.theme == "ice":
            self.overheat_timer = 0
            active_vent = next(
                (hv for hv in getattr(room, "heat_vents", []) if hv.is_active and self.rect.colliderect(hv.warm_zone)),
                None,
            )
            in_heat_vent = active_vent is not None
            if in_heat_vent:
                active_vent.touch_and_warm()
            if self.in_water or self.cold_guard_timer > 0 or in_heat_vent:
                # Active heat vents ('h') normalize & safely overshoot Froggy's temperature (~126),
                # giving extra thermal buffer without crossing into overheat danger (>= 175).
                target_temp = 126.0 if in_heat_vent else 100.0
                warm_rate = 1.65 if (in_heat_vent and self.body_temp < 100.0) else 0.85
                if self.body_temp < target_temp:
                    self.body_temp = min(target_temp, self.body_temp + warm_rate)
                self.hypothermia_timer = 0
                if in_heat_vent and (self.anim_timer % 8 == 0):
                    room.spawn_particle_burst(self.center_x, self.center_y, (255, 175, 65), count=3)
            else:
                # Freezing glacial air gradually chills cold-blooded amphibian
                self.body_temp = max(0.0, self.body_temp - 0.12)
                if self.body_temp <= 0.0:
                    self.hypothermia_timer += 1
                    # Rapid hypothermia frost damage every 75 frames (1.25s)
                    if self.hypothermia_timer >= 75:
                        self.hypothermia_timer = 0
                        self.hp -= 1
                        self.invuln_timer = PLAYER_INVULN_FRAMES // 2
                        self.hurt_anim_timer = 18
                        room.spawn_particle_burst(self.center_x, self.center_y, (140, 220, 255), count=14)
                        if audio:
                            audio.play_sfx("env_damage")
                            audio.play_sfx("hurt")
        elif room.theme == "volcanic":
            self.hypothermia_timer = 0
            if self.in_waterfall_mist or self.heat_guard_timer > 0:
                # Cold waterfall mist or Flame Guard rapidly cools Froggy back down toward 100.0!
                if self.body_temp > 100.0:
                    self.body_temp = max(100.0, self.body_temp - 1.25)
                else:
                    self.body_temp = min(100.0, self.body_temp + 0.65)
                self.overheat_timer = 0
            else:
                # Volcanic heat (and magma pools) drive body_temp UP above 100% toward 200%!
                heat_rate = 0.65 if self.in_water else 0.16
                self.body_temp = min(200.0, self.body_temp + heat_rate)
                if self.body_temp >= 200.0:
                    self.overheat_timer += 1
                    if self.overheat_timer >= 75:
                        self.overheat_timer = 0
                        self.hp -= 1
                        self.invuln_timer = PLAYER_INVULN_FRAMES // 2
                        self.hurt_anim_timer = 18
                        room.spawn_particle_burst(self.center_x, self.center_y, (255, 95, 35), count=16)
                        if audio:
                            audio.play_sfx("env_damage")
                            audio.play_sfx("hurt")
        else:
            # Standard tropical/sanctum biomes naturally restore ambient body temperature (100.0)
            if self.body_temp < 100.0:
                self.body_temp = min(100.0, self.body_temp + 0.4)
            elif self.body_temp > 100.0:
                self.body_temp = max(100.0, self.body_temp - 0.6)
            self.hypothermia_timer = 0
            self.overheat_timer = 0

        # Submarine Oxygen & Air Bubble Refill Spots ('o' in Sunken Grotto)
        self.in_bubble_vent = any(self.rect.colliderect(v.inflate(8, 8)) for v in getattr(room, "bubble_vents", []))
        touched_bubble = None
        for ab in getattr(room, "air_bubbles", []):
            if ab.alive and self.rect.colliderect(ab.rect.inflate(8, 8)):
                touched_bubble = ab
                break

        if getattr(self, "has_abyssal_pearl", False):
            self.oxygen = 100.0
            self.drown_timer = 0
        elif self.in_bubble_vent or touched_bubble is not None:
            if touched_bubble is not None:
                touched_bubble.alive = False
            if self.oxygen < 98.5 and audio:
                audio.play_sfx("bubble_pop")
            self.oxygen = 100.0
            self.drown_timer = 0
            if random.random() < 0.25:
                room.spawn_particle_burst(self.center_x, self.rect.top, (110, 245, 255), count=4)
        elif room.theme == "underwater" and self.in_water:
            self.oxygen = max(0.0, self.oxygen - 0.15)
            if self.oxygen <= 0.0:
                self.drown_timer += 1
                if self.drown_timer >= 75:
                    self.drown_timer = 0
                    self.hp -= 1
                    self.invuln_timer = PLAYER_INVULN_FRAMES // 2
                    self.hurt_anim_timer = 18
                    room.spawn_particle_burst(self.center_x, self.center_y, (80, 200, 255), count=14)
                    if audio:
                        audio.play_sfx("env_damage")
                        audio.play_sfx("hurt")
        else:
            self.oxygen = min(100.0, self.oxygen + 1.2)
            self.drown_timer = 0

        # Low HP 1-Heart warning chime (Breath of the Wild style)
        if self.hp == 1 and self.hp > 0:
            self.low_hp_chime_timer += 1
            if self.low_hp_chime_timer % 180 == 1 and audio:
                audio.play_sfx("low_hp_chime")
        else:
            self.low_hp_chime_timer = 0

        # Environmental Hazard warning chimes (freezing, overheating, drowning)
        hazard_active = False
        if room.theme == "ice" and self.body_temp <= 25.0:
            hazard_active = True
            self.hazard_warning_timer += 1
            if self.hazard_warning_timer % 150 == 1 and audio:
                audio.play_sfx("cold_warning")
        elif room.theme == "volcanic" and self.body_temp >= 175.0:
            hazard_active = True
            self.hazard_warning_timer += 1
            if self.hazard_warning_timer % 150 == 1 and audio:
                audio.play_sfx("heat_warning")
        elif room.theme == "underwater" and self.in_water and self.oxygen <= 25.0:
            hazard_active = True
            self.hazard_warning_timer += 1
            if self.hazard_warning_timer % 150 == 1 and audio:
                audio.play_sfx("oxygen_warning")

        if not hazard_active:
            self.hazard_warning_timer = 0

        # Friendly NPC & Master Key Door Interaction ([UP] button — works both on land and underwater!)
        if controller.just_pressed["UP"]:
            # 1. Master Key Door unseal interaction check
            interacted_door = False
            for door in getattr(room, "doors", {}).values():
                if getattr(door, "is_master_key_door", False):
                    if abs(self.center_x - door.rect.centerx) < 48 and abs(self.center_y - door.rect.centery) < 48:
                        interacted_door = True
                        if not getattr(world_manager, "master_door_unlocked", False):
                            if not room.try_unlock_master_door(self, audio=audio, require_boss_clear=False):
                                room.show_banner(f"ANCIENT SANCTUARY SEAL: 4 KEY FRAGMENTS REQUIRED ({len(self.key_fragments)}/4 RESTORED)")
                                room.screen_shake_timer = 20
                                if audio:
                                    audio.play_sfx("boss_hit")
                            break
            # 2. Friendly NPCs
            if not interacted_door:
                for npc in getattr(room, "npcs", []):
                    if npc.player_near:
                        npc.interact(self, room, audio)
                        break

        # Special Weapon (R Button):
        # - Quick Tap [R]: Throws Spore Boomerang (up to 4 if upgraded with Red Boomerang).
        # - Hold [R] (with Muhlaser Relic): Charges mouth-based Muhlaser Frogbeam up to
        #   3.0 seconds (180 frames) for massive damage and rock-burrowing power!
        max_spores = 4 if self.has_red_boomerang else 2
        if self.has_muhlaser:
            if controller.held["R"]:
                self.laser_charge = min(MUHLASER_MAX_CHARGE, self.laser_charge + 1)
                if self.laser_charge == 1 and len(self.projectiles) < max_spores:
                    _, (ux, uy) = controller.get_dpad_vector(self.facing_right)
                    self.projectiles.append(SporeBoomerang(self.center_x, self.center_y, ux, uy, is_red=self.has_red_boomerang))
                    if audio:
                        audio.play_sfx("spore")
                elif self.laser_charge % 12 == 0:
                    c_col = (255, 85, 215) if self.laser_charge >= MUHLASER_MAX_CHARGE else (95, 250, 255)
                    room.spawn_particle_burst(self.mouth_x, self.mouth_y, c_col, count=3)
            elif self.laser_charge > 0:
                if self.laser_charge >= 18:
                    _, (ux, uy) = controller.get_dpad_vector(self.facing_right)
                    self.fire_muhlaser(room, audio=audio, charge_frames=self.laser_charge, aim_x=ux, aim_y=uy)
                else:
                    self.laser_charge = 0
        else:
            if controller.just_pressed["R"] and len(self.projectiles) < max_spores:
                _, (ux, uy) = controller.get_dpad_vector(self.facing_right)
                self.projectiles.append(SporeBoomerang(self.center_x, self.center_y, ux, uy, is_red=self.has_red_boomerang))
                if audio:
                    audio.play_sfx("spore")

        for proj in self.projectiles:
            proj.update(room, audio)
        self.projectiles = [p for p in self.projectiles if p.alive]

        for beam in self.active_lasers:
            beam.update(room, audio)
        self.active_lasers = [b for b in self.active_lasers if b.alive]

        if self.tongue_state == "SWINGING":
            self._update_pendulum_swing(controller, room, audio)
        else:
            self._update_tongue_strike_and_yank(controller, room, audio)
            self._update_standard_physics(controller, room, audio)

        # Record safe respawn ledge in normal/sky rooms + recover safely from bottomless sky pits!
        if self.on_ground and not self.in_water and 16 <= self.x <= room.world_width - self.width - 16:
            if not any(d.rect.colliderect(self.rect) for d in getattr(room, "doors", {}).values()):
                self.last_safe_pos = (float(self.x), float(self.y))

        if getattr(room, "has_bottomless_pit", False) and self.rect.top > room.world_height + 8:
            self.hp -= 1
            self.invuln_timer = PLAYER_INVULN_FRAMES
            self.hurt_anim_timer = 18
            self.tongue_state = "INACTIVE"
            self.tongue_length = 0.0
            self.laser_charge = 0
            if self.yanked_enemy is not None:
                self.yanked_enemy.state = "STUNNED"
                self.yanked_enemy = None
            self.vx = 0.0
            self.vy = 0.0
            if audio:
                audio.play_sfx("hurt")
            if self.hp > 0:
                if getattr(room, "checkpoint_active", False) and room.checkpoint_pos:
                    rx, ry = room.checkpoint_pos
                else:
                    rx, ry = getattr(self, "last_safe_pos", room.default_spawn)
                self.x = float(rx)
                self.y = float(ry)
                self.rect.topleft = (int(self.x), int(self.y))
                self.double_jump_available = True
                room.show_banner("SKYFROG FELL INTO THE CLOUDS! (-1 HEART)")
                room.spawn_particle_burst(self.center_x, self.center_y, (190, 235, 255), count=20)

        self._check_damage_collisions(room, audio)
        self._update_animation_state()

        if self.door_cooldown == 0:
            touched_door = room.get_touched_door(self.rect)
            if touched_door is not None:
                world_manager.trigger_door_transition(touched_door, audio)

    def _update_tongue_strike_and_yank(self, controller, room, audio=None):
        if controller.just_pressed["Y"] and self.tongue_state == "INACTIVE":
            (dx, _), (ux, uy) = controller.get_dpad_vector(self.facing_right)
            if dx != 0:
                self.facing_right = (dx > 0)
            self.tongue_dir_x = ux
            self.tongue_dir_y = uy
            self.tongue_length = 4.0
            self.yanked_enemy = None
            self.retract_can_grapple = True
            self.tongue_state = "EXTENDING"
            if audio:
                audio.play_sfx("tongue")

        if self.tongue_state == "EXTENDING":
            self.tongue_length += TONGUE_EXTEND_SPEED
            tip_x = self.center_x + self.tongue_dir_x * self.tongue_length
            tip_y = self.center_y + self.tongue_dir_y * self.tongue_length

            boss = room.get_active_boss()
            if boss and boss.alive and boss.awakened and boss.rect.inflate(10, 10).collidepoint(tip_x, tip_y):
                if boss.state == "WEAK_EXPOSED" and hasattr(boss, "yank_exposed_weak_point"):
                    pearl = boss.yank_exposed_weak_point(room)
                    self.yanked_enemy = pearl
                    self.tongue_state = "RETRACTING"
                    if audio:
                        audio.play_sfx("boss_hit")
                    return
                elif hasattr(boss, "hit_by_tongue_whip") and boss.hit_by_tongue_whip(room, audio):
                    self.tongue_state = "RETRACTING"
                    return
                else:
                    if not getattr(boss, "shield_active", False):
                        room.spawn_particle_burst(tip_x, tip_y, (220, 220, 240), count=8)
                        if audio:
                            audio.play_sfx("latch")
                    self.tongue_state = "HOLDING"
                    self.tongue_hold_timer = 4
                    return

            hit_enemy = room.get_enemy_at_point(tip_x, tip_y)
            if hit_enemy is not None:
                if hit_enemy.can_yank_immediately or hit_enemy.state == "STUNNED":
                    hit_enemy.state = "YANKED"
                    self.yanked_enemy = hit_enemy
                    self.tongue_state = "RETRACTING"
                    room.spawn_particle_burst(tip_x, tip_y, COLOR_TONGUE_TIP, count=8)
                    if audio:
                        audio.play_sfx("latch")
                else:
                    hit_enemy.stun(knockback_dir_x=self.tongue_dir_x)
                    self.tongue_state = "RETRACTING"
                    room.spawn_particle_burst(tip_x, tip_y, (255, 230, 90), count=12)
                    if audio:
                        audio.play_sfx("stun")
                return

            # Raycast grappling check: allows latching if ANY point along the tongue shaft touches an idol!
            hit_anchor = room.get_grapple_node_along_line(self.center_x, self.center_y, tip_x, tip_y)
            if hit_anchor is not None:
                # The tongue is only grabby while holding the button (Y on SNES, X/Y on Xbox, X/J on keyboard)!
                # If the player released the button before contact, it creates sparks and retracts.
                if controller.held["Y"]:
                    self._attach_to_grapple(hit_anchor)
                    if audio:
                        audio.play_sfx("latch")
                else:
                    room.spawn_particle_burst(tip_x, tip_y, COLOR_GRAPPLE_GOLD, count=8)
                    self.tongue_state = "RETRACTING"
                return

            if room.is_point_inside_solid(tip_x, tip_y):
                self.tongue_state = "HOLDING"
                self.tongue_hold_timer = TONGUE_HOLD_FRAMES // 2
                return

            if self.tongue_length >= TONGUE_MAX_LENGTH:
                self.tongue_length = TONGUE_MAX_LENGTH
                self.tongue_state = "HOLDING"
                self.tongue_hold_timer = TONGUE_HOLD_FRAMES

        elif self.tongue_state == "HOLDING":
            tip_x = self.center_x + self.tongue_dir_x * self.tongue_length
            tip_y = self.center_y + self.tongue_dir_y * self.tongue_length

            # Continuous whip grapple check during hold
            if controller.held["Y"]:
                hit_anchor = room.get_grapple_node_along_line(self.center_x, self.center_y, tip_x, tip_y)
                if hit_anchor is not None:
                    self._attach_to_grapple(hit_anchor)
                    if audio:
                        audio.play_sfx("latch")
                    return

            self.tongue_hold_timer -= 1
            if self.tongue_hold_timer <= 0:
                self.tongue_state = "RETRACTING"

        elif self.tongue_state == "RETRACTING":
            self.tongue_length -= TONGUE_RETRACT_SPEED
            tip_x = self.center_x + self.tongue_dir_x * max(0.0, self.tongue_length)
            tip_y = self.center_y + self.tongue_dir_y * max(0.0, self.tongue_length)

            # Continuous whip grapple check during retract (only if we didn't just jump-detach from a swing!)
            if controller.held["Y"] and self.retract_can_grapple and self.yanked_enemy is None and self.tongue_length > 8.0:
                hit_anchor = room.get_grapple_node_along_line(self.center_x, self.center_y, tip_x, tip_y)
                if hit_anchor is not None:
                    self._attach_to_grapple(hit_anchor)
                    if audio:
                        audio.play_sfx("latch")
                    return

            if self.yanked_enemy is not None and self.yanked_enemy.alive:
                self.yanked_enemy.set_center(tip_x, tip_y)

            if self.tongue_length <= 14.0:
                self._swallow_yanked_enemy(room, audio)

            if self.tongue_length <= 0.0:
                self.tongue_length = 0.0
                self.yanked_enemy = None
                self.retract_can_grapple = False
                self.tongue_state = "INACTIVE"

    def _swallow_yanked_enemy(self, room, audio=None):
        if self.yanked_enemy is not None:
            is_boss_core = isinstance(self.yanked_enemy, BossEnergyPearl)
            self.yanked_enemy.alive = False
            self.yanked_enemy = None
            if not is_boss_core:
                self.eaten_count += 1
                max_h = getattr(self, "max_hp", PLAYER_MAX_HP)
                self.hp = min(max_h, self.hp + 1)
            self.double_jump_available = True
            if not self.on_ground and self.vy > -2.5:
                self.vy = -3.6
            p_col = (255, 120, 180) if is_boss_core else (130, 255, 120)
            room.spawn_particle_burst(self.center_x, self.center_y, p_col, count=16)
            if audio:
                audio.play_sfx("boss_hit" if is_boss_core else "eat")

    def _check_damage_collisions(self, room, audio=None):
        # 1. Mario-Style Stomp with Stomping Boots
        # When Froggy has Stomping Boots and is falling (vy > 0), landing on an enemy's head
        # crushes/damages them and grants a high Mario-style bounce rebound!
        if self.has_stomping_boots and self.vy > 0:
            for enemy in room.enemies:
                if enemy.alive and not enemy.is_boss and enemy.state != "YANKED":
                    # Check if Froggy's feet intersect the top 12 pixels of the enemy
                    if (self.rect.bottom >= enemy.rect.top - 3 and
                        self.rect.bottom <= enemy.rect.top + 12 and
                        self.rect.right > enemy.rect.left + 2 and
                        self.rect.left < enemy.rect.right - 2):
                        enemy.stomp_kill(room)
                        self.vy = -6.4  # High Mario-style rebound jump!
                        self.double_jump_available = True
                        room.spawn_particle_burst(self.center_x, enemy.rect.top, (255, 230, 90), count=16)
                        if audio:
                            audio.play_sfx("ice_shatter" if isinstance(enemy, IceWolfSpider) else "stomp")
                        return

            # Check Stomping on Colossus Bosses!
            boss = room.get_active_boss()
            if boss and boss.alive and boss.awakened:
                if hasattr(boss, "check_stomp") and boss.check_stomp(self.rect, self.vy):
                    boss.take_stomp_damage(room, audio)
                    self.vy = -7.0  # High rebound jump!
                    self.double_jump_available = True
                    room.spawn_particle_burst(self.center_x, self.rect.bottom, COLOR_BOSS_GOLD, count=25)
                    if audio:
                        audio.play_sfx("stomp")
                    return

        # 2. Invulnerability Frame Gate
        if self.invuln_timer > 0:
            return

        # 3. Enemy Contact Damage (including VoltJelly electric shock aura!)
        for enemy in room.enemies:
            if not enemy.is_boss and enemy.alive:
                if isinstance(enemy, VoltJelly) and enemy.shock_active and self.rect.colliderect(enemy.rect.inflate(14, 14)):
                    self._take_damage(push_from_x=enemy.center_x, room=room, audio=audio)
                    return
                if enemy.state in ("PATROL", "WINDUP", "CHARGING", "DROP", "HANG", "ASCEND", "STALKING", "AMBUSH_LEAP") and self.rect.colliderect(enemy.rect):
                    self._take_damage(push_from_x=enemy.center_x, room=room, audio=audio)
                    return

        # 4. Boss Contact Damage
        boss = room.get_active_boss()
        if (
            boss and boss.alive and boss.awakened and
            boss.state not in ("WEAK_EXPOSED", "DAZED", "PANTING", "HURT", "VULNERABLE", "DORMANT", "INTRO_DESCENT") and
            self.rect.colliderect(boss.rect)
        ):
            self._take_damage(push_from_x=boss.center_x, room=room, audio=audio)
            return

        # 5. Boss Projectile Contact Damage
        for wave in room.boss_projectiles:
            if wave.alive and getattr(wave, "is_damaging", True) and self.rect.colliderect(wave.rect):
                if getattr(wave, "destroy_on_hit", True):
                    wave.alive = False
                self._take_damage(push_from_x=wave.x, room=room, audio=audio)
                if isinstance(wave, ShieldSnowflakeProjectile):
                    if getattr(self, "cold_guard_timer", 0) <= 0 and not getattr(self, "has_falo_heart", False):
                        self.body_temp = max(0.0, self.body_temp - wave.chill_amount)
                        room.spawn_particle_burst(self.center_x, self.center_y, (145, 232, 255), count=14)
                        if self.body_temp <= 0.0:
                            # 2 hits in a row (or already frozen) drives hypothermia shock for +1 extra frostbite damage!
                            self.hypothermia_timer = 0
                            self.hp -= 1
                            room.spawn_particle_burst(self.center_x, self.center_y, (195, 248, 255), count=18)
                            if audio:
                                audio.play_sfx("env_damage")
                            if room.custom_banner_timer <= 0:
                                room.show_banner("HYPOTHERMIA FROSTBITE! SEEK A HEAT VENT TO WARM UP!")
                return

        # 6. Poison Gas Cloud Contact Damage
        for cloud in getattr(room, "poison_clouds", []):
            if cloud.alive and cloud.check_player_contact(self.rect):
                self._take_damage(push_from_x=cloud.x, room=room, audio=audio)
                return

    def _take_damage(self, push_from_x, room, audio=None):
        self.hp -= 1
        self.invuln_timer = PLAYER_INVULN_FRAMES
        self.hurt_anim_timer = 18
        if self.tongue_state == "SWINGING":
            self.tongue_state = "RETRACTING"
            self.retract_can_grapple = False
            self.grapple_anchor = pygame.Vector2(0, 0)
        if self.yanked_enemy is not None:
            self.yanked_enemy.state = "STUNNED"
            self.yanked_enemy = None
        push_dir = -1.0 if self.center_x < push_from_x else 1.0
        self.vx = push_dir * 3.8
        self.vy = -4.8
        self.wall_jump_lock_timer = 10
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_HEART_RED, count=12)
        if audio:
            audio.play_sfx("hurt")

    def _attach_to_grapple(self, anchor_rect):
        self.grapple_anchor = pygame.Vector2(anchor_rect.centerx, anchor_rect.centery)
        rel_x = self.center_x - self.grapple_anchor.x
        rel_y = self.center_y - self.grapple_anchor.y
        self.swing_rope_length = max(SWING_MIN_LENGTH, math.hypot(rel_x, rel_y))
        self.swing_angle = math.atan2(rel_x, rel_y)

        tangent_x = math.cos(self.swing_angle)
        tangent_y = -math.sin(self.swing_angle)
        tangential_speed = self.vx * tangent_x + self.vy * tangent_y
        self.swing_angular_vel = tangential_speed / self.swing_rope_length

        self.double_jump_available = True
        self.on_ground = False
        self.tongue_state = "SWINGING"

    def _update_pendulum_swing(self, controller, room, audio=None):
        (dx, dy), _ = controller.get_dpad_vector(self.facing_right)

        if dy != 0:
            self.swing_rope_length += dy * SWING_REEL_SPEED
            self.swing_rope_length = max(SWING_MIN_LENGTH, min(TONGUE_MAX_LENGTH, self.swing_rope_length))

        gravity_torque = -SWING_GRAVITY * math.sin(self.swing_angle)
        player_pump = dx * SWING_PUMP_FORCE
        self.swing_angular_vel += (gravity_torque + player_pump)
        self.swing_angular_vel *= SWING_DAMPING

        next_angle = self.swing_angle + self.swing_angular_vel
        target_cx = self.grapple_anchor.x + math.sin(next_angle) * self.swing_rope_length
        target_cy = self.grapple_anchor.y + math.cos(next_angle) * self.swing_rope_length

        test_rect = pygame.Rect(
            int(target_cx - self.width * 0.5),
            int(target_cy - self.height * 0.5),
            self.width, self.height
        )

        hit_locked_swing = any(
            room.is_door_locked(d_id) and test_rect.colliderect(door.rect)
            for d_id, door in room.doors.items()
        )
        is_wrap = bool(getattr(room, "horizontal_wrap", False))
        out_of_bounds_swing = (
            (not is_wrap and (test_rect.left < 0 or test_rect.right > room.world_width))
            or test_rect.top < 0
            or (not getattr(room, "has_bottomless_pit", False) and test_rect.bottom > room.world_height)
        )
        solid_check_rect = test_rect
        if is_wrap and room.world_width > 0:
            solid_check_rect = test_rect.copy()
            solid_check_rect.centerx = test_rect.centerx % room.world_width
        if room.rect_collides_with_solid(solid_check_rect) or hit_locked_swing or out_of_bounds_swing:
            self.swing_angular_vel *= -0.35
        else:
            self.swing_angle = next_angle
            self.x = target_cx - self.width * 0.5
            self.y = target_cy - self.height * 0.5
            self.rect.topleft = (int(self.x), int(self.y))

        tangent_x = math.cos(self.swing_angle)
        tangent_y = -math.sin(self.swing_angle)
        linear_speed = self.swing_angular_vel * self.swing_rope_length
        self.vx = linear_speed * tangent_x
        self.vy = linear_speed * tangent_y

        if dx != 0:
            self.facing_right = (dx > 0)
        elif abs(self.swing_angular_vel) > 0.01:
            self.facing_right = (self.swing_angular_vel >= 0)

        if controller.jump_just_pressed:
            # Jumping off the rope releases the grapple with a strong upward & forward boost!
            rel_x = self.grapple_anchor.x - self.center_x
            rel_y = self.grapple_anchor.y - self.center_y
            dist = max(1.0, math.hypot(rel_x, rel_y))
            self.tongue_dir_x = rel_x / dist
            self.tongue_dir_y = rel_y / dist
            self.tongue_length = dist
            self.retract_can_grapple = False
            self.tongue_state = "RETRACTING"
            self.vy = min(self.vy - 3.8, JUMP_VELOCITY * 1.08)
            self.vx = self.vx * 1.35 + dx * 1.4
            self.double_jump_available = True
            self.jump_buffer_timer = 0
            room.spawn_particle_burst(self.center_x, self.rect.bottom, COLOR_GRAPPLE_GOLD, count=14)
            if audio:
                audio.play_sfx("jump")
        elif not controller.held["Y"]:
            # Hold-to-Grapple Mechanic:
            # As soon as the player releases the tongue button (Y on SNES, X/Y on Xbox),
            # Froggy immediately releases his grip, flinging along the swing tangent with full momentum!
            rel_x = self.grapple_anchor.x - self.center_x
            rel_y = self.grapple_anchor.y - self.center_y
            dist = max(1.0, math.hypot(rel_x, rel_y))
            self.tongue_dir_x = rel_x / dist
            self.tongue_dir_y = rel_y / dist
            self.tongue_length = dist
            self.retract_can_grapple = False
            self.tongue_state = "RETRACTING"

    def _update_standard_physics(self, controller, room, audio=None):
        # ---------------------------------------------------------------------
        # WATER SWIMMING FLUID DYNAMICS (Zero Damage, 4-Way Swimming & Swim Kick)
        # ---------------------------------------------------------------------
        if self.in_water:
            self.is_wall_sliding = False
            (dx, dy), _ = controller.get_dpad_vector(self.facing_right)
            # Buoyant gentle sinking (low terminal velocity in water)
            self.vy = min(self.vy + 0.08, 1.8)
            # Fluid drag damping
            self.vx *= 0.88
            self.vy *= 0.90

            # 4-Way Swimming Authority
            if dx != 0:
                self.vx += dx * 0.42
                self.vx = max(-2.4, min(2.4, self.vx))
                self.facing_right = (dx > 0)
            if dy < 0:
                self.vy -= 0.45
                self.vy = max(-2.8, self.vy)
            elif dy > 0:
                self.vy += 0.35
                self.vy = min(2.2, self.vy)

            # Frog Stroke Swim Kick on Jump Press!
            if controller.jump_just_pressed:
                self.vy = -3.8 if dy >= 0 else -4.6
                self.vx += (1.2 if self.facing_right else -1.2)
                self.double_jump_available = True
                kick_col = (255, 135, 40) if room.theme == "volcanic" else (180, 235, 255)
                room.spawn_particle_burst(self.center_x, self.rect.bottom, kick_col, count=8)
                if audio:
                    audio.play_sfx("splash")

            # Underwater Currents ('<' and '>') & Demon Shark Maelstrom Surges sweep Froggy's velocity!
            for c_rect, c_dx, c_dy in getattr(room, "current_zones", []):
                if self.rect.colliderect(c_rect):
                    self.vx = max(-4.8, min(4.8, self.vx + c_dx * 0.45))
                    self.vy = max(-3.8, min(3.8, self.vy + c_dy * 0.35))
                    break

            boss = room.get_active_boss()
            if boss and getattr(boss, "current_surge_dir", 0.0) != 0.0:
                self.vx = max(-4.8, min(4.8, self.vx + boss.current_surge_dir * 0.32))

            for vortex in getattr(room, "abyssal_vortices", []):
                vortex.apply_to_player(self)

            self.coyote_timer = COYOTE_TIME_FRAMES
            self.double_jump_available = True
            self._move_and_collide(room)
            return

        # ---------------------------------------------------------------------
        # STANDARD 2D PLATFORMER MOVEMENT & COLLISION
        # ---------------------------------------------------------------------
        (dx, _), _ = controller.get_dpad_vector(self.facing_right)

        if self.coyote_timer > 0: self.coyote_timer -= 1
        if self.jump_buffer_timer > 0: self.jump_buffer_timer -= 1
        if self.wall_jump_lock_timer > 0: self.wall_jump_lock_timer -= 1

        if controller.jump_just_pressed:
            self.jump_buffer_timer = JUMP_BUFFER_FRAMES

        if self.wall_jump_lock_timer == 0:
            if dx != 0:
                accel = MOVE_ACCEL if self.on_ground else AIR_ACCEL
                # Active Turn-Around Damping: crisply brakes momentum when reversing direction
                if (dx > 0 and self.vx < -0.2) or (dx < 0 and self.vx > 0.2):
                    self.vx *= 0.66
                self.vx += dx * accel
                self.vx = max(-MAX_RUN_SPEED, min(MAX_RUN_SPEED, self.vx))
                if self.tongue_state == "INACTIVE":
                    self.facing_right = (dx > 0)
            else:
                friction = GROUND_FRICTION if self.on_ground else AIR_DRAG
                self.vx *= friction
                if abs(self.vx) < 0.08:
                    self.vx = 0.0

        self.vy += GRAVITY
        self.is_wall_sliding = (
            not self.on_ground and
            self.touching_wall_dir != 0 and
            dx == self.touching_wall_dir and
            self.vy > 0
        )
        if self.is_wall_sliding:
            self.vy = min(self.vy, WALL_SLIDE_SPEED)
        else:
            self.vy = min(self.vy, MAX_FALL_SPEED)

        if self.jump_buffer_timer > 0:
            if self.coyote_timer > 0:
                self.vy = JUMP_VELOCITY
                self.on_ground = False
                self.coyote_timer = 0
                self.jump_buffer_timer = 0
                if audio:
                    audio.play_sfx("jump")
            elif self.touching_wall_dir != 0:
                self.vx = -self.touching_wall_dir * WALL_JUMP_X_SPEED
                self.vy = WALL_JUMP_Y_SPEED
                self.facing_right = (self.vx > 0)
                self.wall_jump_lock_timer = WALL_JUMP_LOCK_FRAMES
                self.jump_buffer_timer = 0
                self.double_jump_available = True
                if audio:
                    audio.play_sfx("wall_jump")
            elif self.double_jump_available:
                self.vy = DOUBLE_JUMP_VELOCITY
                self.double_jump_available = False
                self.jump_buffer_timer = 0
                if dx != 0:
                    self.vx = dx * MAX_RUN_SPEED * 0.9
                if audio:
                    audio.play_sfx("double_jump")

        if controller.jump_just_released and self.vy < 0:
            self.vy *= VARIABLE_JUMP_CUTOFF

        self._move_and_collide(room)

    def _move_and_collide(self, room):
        self.x += self.vx
        self.rect.x = int(round(self.x))
        self.touching_wall_dir = 0
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                    self.touching_wall_dir = 1
                elif self.vx < 0:
                    self.rect.left = tile.right
                    self.touching_wall_dir = -1
                self.x = float(self.rect.x)
                self.vx = 0.0

        # Physical force field barrier collision against sealed boss arena / Master Key doors (X-axis)
        wm = getattr(room, "world_manager", None)
        audio = getattr(wm, "audio", None) if wm else None
        for door_id, door in room.doors.items():
            if room.is_door_locked(door_id) and self.rect.colliderect(door.rect):
                if getattr(door, "is_master_key_door", False) and hasattr(room, "try_unlock_master_door"):
                    if room.try_unlock_master_door(self, audio=audio):
                        continue
                if self.vx > 0:
                    self.rect.right = door.rect.left
                    self.touching_wall_dir = 1
                elif self.vx < 0:
                    self.rect.left = door.rect.right
                    self.touching_wall_dir = -1
                else:
                    # Stationary overlap with locked door: push toward room interior safely
                    if door.rect.centerx >= room.world_width * 0.5:
                        self.rect.right = door.rect.left
                    else:
                        self.rect.left = door.rect.right
                self.x = float(self.rect.x)
                self.vx = 0.0
                room.door_locked_hint_timer = 45
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 60, 80), count=4)

        # Horizontal Boundary: either seamless loop wrap-around or Strict Perimeter Seal
        if getattr(room, "horizontal_wrap", False) and room.world_width > 0:
            center_x = self.x + self.width * 0.5
            if center_x < 0.0:
                self.x += room.world_width
                self.rect.x = int(round(self.x))
            elif center_x >= room.world_width:
                self.x -= room.world_width
                self.rect.x = int(round(self.x))
        else:
            # Strict Horizontal Perimeter Seal (prevents ever walking out of room bounds via open doorways during cooldown)
            max_x = float(max(0, room.world_width - self.width))
            if self.x < 0.0:
                self.x = 0.0
                self.rect.x = 0
                self.vx = 0.0
                self.touching_wall_dir = -1
            elif self.x > max_x:
                self.x = max_x
                self.rect.x = int(max_x)
                self.vx = 0.0
                self.touching_wall_dir = 1

        if self.touching_wall_dir == 0 and not self.on_ground:
            if room.rect_collides_with_solid(self.rect.move(-1, 0)):
                self.touching_wall_dir = -1
            elif room.rect_collides_with_solid(self.rect.move(1, 0)):
                self.touching_wall_dir = 1

        # Level 2 side walls are unjumpable so Froggy cannot scale outer room boundaries indefinitely
        if getattr(room, "map_grid", 1) == 2 and room.world_width > TILE_SIZE * 2:
            if self.rect.left <= TILE_SIZE or self.rect.right >= room.world_width - TILE_SIZE:
                self.touching_wall_dir = 0

        self.y += self.vy
        self.rect.y = int(round(self.y))
        self.on_ground = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vy > 0:
                    self.rect.bottom = tile.top
                    self.on_ground = True
                    self.coyote_timer = COYOTE_TIME_FRAMES
                    self.double_jump_available = True
                elif self.vy < 0:
                    self.rect.top = tile.bottom
                self.y = float(self.rect.y)
                self.vy = 0.0

        # Physical force field barrier collision against sealed doors (Y-axis)
        for door_id, door in room.doors.items():
            if room.is_door_locked(door_id) and self.rect.colliderect(door.rect):
                if getattr(door, "is_master_key_door", False) and hasattr(room, "try_unlock_master_door"):
                    if room.try_unlock_master_door(self, audio=audio):
                        continue
                if self.vy > 0:
                    self.rect.bottom = door.rect.top
                    self.on_ground = True
                    self.coyote_timer = COYOTE_TIME_FRAMES
                    self.double_jump_available = True
                elif self.vy < 0:
                    self.rect.top = door.rect.bottom
                else:
                    if door.rect.centery >= room.world_height * 0.5:
                        self.rect.bottom = door.rect.top
                    else:
                        self.rect.top = door.rect.bottom
                self.y = float(self.rect.y)
                self.vy = 0.0
                room.door_locked_hint_timer = 45

        # Strict Vertical Perimeter Seal for enclosed rooms (non-bottomless-pit rooms never fall off to infinity)
        if self.y < 0.0:
            self.y = 0.0
            self.rect.y = 0
            self.vy = 0.0
        elif not getattr(room, "has_bottomless_pit", False):
            max_y = float(max(0, room.world_height - self.height))
            if self.y > max_y:
                self.y = max_y
                self.rect.y = int(max_y)
                self.vy = 0.0
                self.on_ground = True
                self.coyote_timer = COYOTE_TIME_FRAMES
                self.double_jump_available = True

    def _update_animation_state(self):
        self.anim_timer += 1
        if self.hurt_anim_timer > 0 or self.invuln_timer > PLAYER_INVULN_FRAMES - 18:
            self.anim_state = "hurt"
        elif self.tongue_state == "SWINGING":
            self.anim_state = "swing"
        elif self.in_water:
            self.anim_state = "swim"
        elif self.tongue_state != "INACTIVE":
            self.anim_state = "tongue"
        elif not self.on_ground:
            if self.is_wall_sliding and self.touching_wall_dir != 0:
                self.anim_state = "wall_slide"
                self.facing_right = (self.touching_wall_dir > 0)
            elif self.vy < 0:
                self.anim_state = "jump"
            else:
                self.anim_state = "fall"
        elif abs(self.vx) > 0.25:
            self.anim_state = "run"
        else:
            self.anim_state = "idle"

        if self.anim_state != self.prev_anim_state:
            self.state_anim_timer = 0
            self.prev_anim_state = self.anim_state
        else:
            self.state_anim_timer += 1

    def get_current_sprite(self):
        facing_key = "right" if self.facing_right else "left"
        state = self.anim_state
        if state not in self.animations[facing_key]:
            state = "idle"
        frames = self.animations[facing_key][state]
        if state == "idle":
            cycle = self.anim_timer % 120
            if cycle < 60:
                frame_index = 0                         # Calm resting pose (1.0s)
            elif cycle < 85:
                frame_index = min(1, len(frames) - 1)   # Gentle chest expansion (0.42s)
            elif cycle < 96:
                frame_index = min(2, len(frames) - 1)   # Quick natural blink (0.18s)
            else:
                frame_index = min(3, len(frames) - 1)   # Headband breeze flutter (0.40s)
        elif state == "jump":
            frame_index = 0 if (self.state_anim_timer < 4 and len(frames) > 1) else (len(frames) - 1)
        elif state == "swim":
            frame_index = (self.anim_timer // 14) % len(frames)
        elif state == "swing":
            frame_index = 0 if abs(self.swing_angular_vel) < 0.02 else 1
            frame_index = min(frame_index, len(frames) - 1)
        else:
            frame_index = (self.anim_timer // 6) % len(frames)
        return frames[frame_index]

    def draw(self, surface, camera_x, camera_y, assets=None):
        # Soft radial player lantern aura so Froggy pops against lush dark backgrounds
        if assets and "player" in assets.lights:
            lt = assets.lights["player"]
            sx_c = int(self.center_x - camera_x)
            sy_c = int(self.center_y - camera_y)
            surface.blit(lt, (sx_c - lt.get_width() // 2, sy_c - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        for proj in self.projectiles:
            proj.draw(surface, camera_x, camera_y, assets)

        for beam in self.active_lasers:
            beam.draw(surface, camera_x, camera_y, assets)

        # Render Muhlaser Mouth Charge Sphere & 3-Second Charge Gauge when charging!
        if self.laser_charge > 0:
            ratio = min(1.0, self.laser_charge / float(MUHLASER_MAX_CHARGE))
            mx = int(self.mouth_x - camera_x)
            my = int(self.mouth_y - camera_y)
            orb_r = max(2, int(2 + 6 * ratio + math.sin(self.anim_timer * 0.6) * 1.5))
            orb_col = (255, 75, 215) if ratio >= 1.0 else (75, 245, 255)
            pygame.draw.circle(surface, orb_col, (mx, my), orb_r)
            pygame.draw.circle(surface, (255, 255, 255), (mx, my), max(1, orb_r // 2))
            # Compact charge bar above Froggy's head
            bar_w = 22
            bar_x = int(self.center_x - camera_x) - bar_w // 2
            bar_y = int(self.rect.top - camera_y) - 10
            pygame.draw.rect(surface, (14, 22, 36), (bar_x - 1, bar_y - 1, bar_w + 2, 5))
            pygame.draw.rect(surface, orb_col, (bar_x, bar_y, int(bar_w * ratio), 3))

        if self.tongue_state != "INACTIVE":
            if self.tongue_state == "SWINGING":
                start_pos = (int(self.center_x - camera_x), int(self.center_y - camera_y))
                end_pos = (
                    int(self.grapple_anchor.x - camera_x),
                    int(self.grapple_anchor.y - camera_y)
                )
            else:
                start_pos = (int(self.mouth_x - camera_x), int(self.mouth_y - camera_y))
                tip_x = self.center_x + self.tongue_dir_x * self.tongue_length
                tip_y = self.center_y + self.tongue_dir_y * self.tongue_length
                end_pos = (int(tip_x - camera_x), int(tip_y - camera_y))

            pygame.draw.line(surface, COLOR_TONGUE_PINK, start_pos, end_pos, 3)
            pygame.draw.circle(surface, COLOR_TONGUE_TIP, end_pos, 4)

        if self.invuln_timer > 0 and (self.invuln_timer // 3) % 2 == 1:
            return

        sprite = self.get_current_sprite()
        draw_x = int(self.center_x - sprite.get_width() * 0.5 - camera_x)
        draw_y = int(self.rect.bottom - sprite.get_height() - camera_y)
        if self.anim_state == "swim":
            draw_y += 4
        surface.blit(sprite, (draw_x, draw_y))
        wrap_w = getattr(self, "active_room_wrap_width", 0)
        if wrap_w > 0:
            if draw_x < 0:
                surface.blit(sprite, (draw_x + wrap_w, draw_y))
            elif draw_x + sprite.get_width() > wrap_w:
                surface.blit(sprite, (draw_x - wrap_w, draw_y))

