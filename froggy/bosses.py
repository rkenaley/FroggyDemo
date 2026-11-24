"""
Froggy 16-Bit Metroidvania — Colossus Bosses & Signature Boss Projectiles.
"""

from .constants import (
    math, random, pygame,
    TILE_SIZE, GRAVITY,
    BOSS_MAX_HP, BOSS_MAX_HP_HOUND, BOSS_MAX_HP_TOAD,
    BOSS_MAX_HP_FALO, BOSS_MAX_HP_SHARK, BOSS_MAX_HP_ROC,
    BOSS_WEAK_EXPOSED_FRAMES,
    COLOR_SPORE_CYAN, COLOR_BOOMERANG_RED, COLOR_TONGUE_PINK, COLOR_BOSS_CORE, COLOR_BOSS_GOLD,
    draw_sprite_with_flash,
)
from .entities import (
    BaseEnemy, BossEnergyPearl, BuzzFly, CollectiblePowerup, PoisonGasCloud, Particle,
)


class HoundFireball:
    """Cursed fireball or roaring Phase-3 flamethrower globule launched by The Dread Hound Colossus."""
    def __init__(self, x, y, vx, vy, is_flame=False, is_flamethrower=False):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.is_flame = is_flame
        self.is_flamethrower = is_flamethrower
        self.radius = 7 if is_flamethrower else 7
        self.age = 0
        # Full-screen Phase 3 inferno range (>950px at 7.8 px/frame so it crosses the entire arena to the far wall)
        self.max_age = 135 if is_flamethrower else 180
        self.alive = True

    @property
    def rect(self):
        r = min(11, self.radius + (self.age // 18)) if self.is_flamethrower else 6
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def update(self, room):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        if self.is_flamethrower:
            self.y += math.sin(self.age * 0.24) * 0.42
            if self.age % 5 == 0:
                room.spawn_particle_burst(self.x, self.y, (255, 165, 50), count=1)
        elif self.is_flame:
            self.y += math.sin(self.age * 0.14) * 0.9
        if self.age >= self.max_age or room.is_point_inside_solid(self.x, self.y):
            self.alive = False
            burst_col = (255, 145, 45) if self.is_flamethrower else (255, 90, 50)
            room.spawn_particle_burst(self.x, self.y, burst_col, count=5 if self.is_flamethrower else 6)

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        if self.is_flamethrower:
            r = min(11, self.radius + (self.age // 18))
            if assets and "crimson" in assets.lights:
                lt = assets.lights["crimson"]
                surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surface, (255, 75, 25), (sx, sy), r)
            pygame.draw.circle(surface, (255, 180, 45), (sx, sy), max(2, r - 2))
            pygame.draw.circle(surface, (255, 248, 195), (sx, sy), max(1, r - 4))
            return
        if assets and "crimson" in assets.lights:
            lt = assets.lights["crimson"]
            surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        sp = None
        if assets and hasattr(assets, "enemy_anims") and "hound" in assets.enemy_anims:
            sp = assets.enemy_anims["hound"].get("projectile")
        elif assets:
            sp = getattr(assets, "hound_projectile_cache", None)
            if sp is None:
                sp = assets._load_png("sprites", "hound_projectile.png")
                assets.hound_projectile_cache = sp
        if sp:
            surface.blit(sp, (sx - sp.get_width() // 2, sy - sp.get_height() // 2))
        else:
            pygame.draw.circle(surface, (255, 55, 45), (sx, sy), self.radius)
            pygame.draw.circle(surface, (255, 235, 90), (sx, sy), 3)


class HoundGroundSpike:
    """Telegraphed subterranean magma floor spike summoned by Dread Hound's howl.
    Encourages aerial play, wall-jumping, and high grapple swinging during the fight."""
    def __init__(self, x, floor_y, telegraph_frames=32, active_frames=68, spike_height=58):
        self.x = float(x)
        self.floor_y = float(floor_y)
        self.telegraph_frames = int(telegraph_frames)
        self.active_frames = int(active_frames)
        self.max_height = int(spike_height)
        self.width = 24
        self.age = 0
        self.alive = True
        self.destroy_on_hit = False

    @property
    def is_damaging(self):
        return self.telegraph_frames <= self.age < (self.telegraph_frames + self.active_frames - 6)

    @property
    def current_height(self):
        if self.age < self.telegraph_frames:
            return 0
        e = self.age - self.telegraph_frames
        if e < 8:
            return int(self.max_height * ((e + 1) / 8.0))
        rem = self.active_frames - e
        if rem < 10:
            return max(0, int(self.max_height * (rem / 10.0)))
        return self.max_height

    @property
    def rect(self):
        h = max(4, self.current_height)
        return pygame.Rect(int(self.x - self.width // 2), int(self.floor_y - h), self.width, h)

    def update(self, room):
        self.age += 1
        if self.age == 1 or (self.age < self.telegraph_frames and self.age % 6 == 0):
            room.spawn_particle_burst(self.x, self.floor_y - 2, (255, 110, 45), count=3)
        if self.age == self.telegraph_frames:
            room.spawn_particle_burst(self.x, self.floor_y - 6, (255, 195, 75), count=14)
            room.screen_shake_timer = max(room.screen_shake_timer, 8)
            audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
            if audio:
                audio.play_sfx("toad_wall_crash" if "toad_wall_crash" in audio.sfx else "stun")
        if self.age >= self.telegraph_frames + self.active_frames:
            self.alive = False

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.x - camera_x)
        sy = int(self.floor_y - camera_y)
        if self.age < self.telegraph_frames:
            pulse = 1.0 if (self.age // 4) % 2 == 0 else 0.55
            w_col = (255, int(110 * pulse), 40)
            pygame.draw.line(surface, (255, 220, 90), (sx - 12, sy - 1), (sx + 12, sy - 1), 3)
            pygame.draw.line(surface, w_col, (sx, sy - 4), (sx, sy - self.max_height), 1)
            pygame.draw.circle(surface, (255, 80, 40), (sx, sy - 3), 4 + (self.age // 6) % 3, 1)
            return

        h = self.current_height
        if h <= 2:
            return
        if assets and "crimson" in assets.lights:
            lt = assets.lights["crimson"]
            surface.blit(lt, (sx - lt.get_width() // 2, sy - h // 2 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        hw = self.width // 2
        outer_pts = [(sx - hw, sy), (sx - 3, sy - int(h * 0.72)), (sx, sy - h), (sx + 3, sy - int(h * 0.72)), (sx + hw, sy)]
        inner_pts = [(sx - hw + 5, sy), (sx, sy - max(4, int(h * 0.86))), (sx + hw - 5, sy)]
        pygame.draw.polygon(surface, (75, 25, 35), outer_pts)
        pygame.draw.polygon(surface, (255, 95, 35), outer_pts, 2)
        pygame.draw.polygon(surface, (255, 210, 85), inner_pts)


class BossScytheWave:
    """Crescent energy wave fired by the Emperor Mantis."""
    def __init__(self, x, y, vx, vy, enraged=False):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.enraged = enraged
        self.radius = 8
        self.age = 0
        self.max_age = 165
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 5), int(self.y - 5), 10, 10)

    def update(self, room):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        if self.age >= self.max_age or room.is_point_inside_solid(self.x, self.y):
            self.alive = False

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        if assets:
            lt = assets.lights["crimson" if self.enraged else "emerald"]
            surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        outer_col = (255, 80, 115) if self.enraged else (130, 255, 125)
        pygame.draw.circle(surface, outer_col, (sx, sy), self.radius, 2)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), 3)


class EmperorMantis(BaseEnemy):
    """
    3-Phase Boss Entity: THE EMPEROR MANTIS!
    - Starts in a dormant state high in the sanctum shadows until Froggy crosses
      the Sanctum threshold (`awakened == True`), triggering a dramatic descent,
      roar SFX, screen tremor, and sinister boss music!
    - Combat Puzzle:
      1. Dodge his figure-8 hover scythe waves and high-speed diagonal dives.
      2. Strike him with the Spore Boomerang (R) to crack open his golden
         thoracic armor (`WEAK_EXPOSED`).
      3. Whip your Tongue (Y) into his glowing magenta core to yank out an
         Energy Pearl (-1 Boss HP, +1 Froggy Heart!) OR jump on top and
         stomp his core with the Stomping Boots (-2 Boss HP!).
      4. Defeating the Mantis permanently drops the RED SPORE BOOMERANG Relic!
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y - 80, width=32, height=34)
        self.anims = enemy_anims["mantis"]
        self.is_boss = True
        self.name = "EMPEROR MANTIS"
        self.max_hp = BOSS_MAX_HP
        self.hp = BOSS_MAX_HP
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.flight_timer = 0.0
        self.attack_cooldown = 78

        self.awakened = False
        self.intro_timer = 0
        self.state = "DORMANT"
        self.state_timer = 0
        self.dive_vx = 0.0
        self.dive_vy = 0.0
        self.flash_timer = 0

    def awaken(self):
        """Triggers the dramatic boss entrance from the ceiling shadows."""
        if not self.awakened:
            self.awakened = True
            self.state = "INTRO_DESCENT"
            self.intro_timer = 65

    @property
    def phase(self):
        # 7 Total HP: P1 (7-6), P2 (5-4), P3 (<=3 HP -> +50% P3 HP over old 2 HP!)
        if self.hp >= 6:
            return 1
        elif self.hp >= 4:
            return 2
        return 3

    def hit_by_spore_boomerang(self, room, is_red=False):
        if self.state in ("HOVER", "DIVE_TELEGRAPH", "DIVE_ATTACK"):
            self.state = "WEAK_EXPOSED"
            self.stun_timer = BOSS_WEAK_EXPOSED_FRAMES
            self.vx = 0.0
            self.vy = 1.2
            self.flash_timer = 12
            room.spawn_particle_burst(self.center_x, self.center_y, COLOR_SPORE_CYAN, count=20)
            if is_red:
                self.hp -= 1
                if self.hp <= 0:
                    self._die(room)
            return True
        return False

    def check_stomp(self, player_rect, player_vy):
        """Allows Mario-style stomping when weak core is exposed!"""
        if self.state == "WEAK_EXPOSED" and player_vy > 0:
            stomp_rect = pygame.Rect(self.x + 4, self.y - 6, self.width - 8, 16)
            return player_rect.colliderect(stomp_rect)
        return False

    def take_stomp_damage(self, room, audio=None):
        self.hp -= 2
        self.flash_timer = 25
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_CORE, count=35)
        if self.hp <= 0:
            self._die(room, audio)
        else:
            self.state = "RECOVERING"
            self.state_timer = 40

    def hit_by_tongue_whip(self, room, audio=None):
        """Tongue whip does ZERO damage to Emperor Mantis unless his weak core is exposed!"""
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        if self.state == "WEAK_EXPOSED":
            self.hp -= 1
            self.flash_timer = 20
            room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_CORE, count=24)
            if self.hp <= 0:
                self._die(room, audio)
            else:
                self.state = "RECOVERING"
                self.state_timer = 40
            if audio:
                audio.play_sfx("boss_hit")
            return True
        return False

    def hit_by_muhlaser(self, room, charge_ratio, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        dmg = max(1, int(round(1 + 2 * charge_ratio)))
        self.hp -= dmg
        self.flash_timer = 20
        room.spawn_particle_burst(self.center_x, self.center_y, (95, 250, 255), count=22)
        if charge_ratio >= 0.40 and self.state not in ("WEAK_EXPOSED", "RECOVERING"):
            self.state = "WEAK_EXPOSED"
            self.stun_timer = 90
            self.vx = 0.0
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")
        return True

    def yank_exposed_weak_point(self, room):
        self.hp -= 1
        self.flash_timer = 20
        pearl = BossEnergyPearl(self.center_x, self.center_y)
        room.enemies.append(pearl)
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_CORE, count=26)

        if self.hp <= 0:
            self._die(room)
        else:
            self.state = "RECOVERING"
            self.state_timer = 35
            fly_count = sum(1 for e in room.enemies if isinstance(e, BuzzFly) and e.alive)
            if self.phase >= 2 and fly_count < 1:
                room.enemies.append(BuzzFly(self.home_x - 90, self.home_y - 20, room.enemy_anims))

        return pearl

    def _die(self, room, audio=None):
        self.alive = False
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=55)
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_CORE, count=45)
        # Slaying the Emperor Mantis yields Red Spore Boomerang Relic AND Mantis Jade Crest!
        room.powerups.append(CollectiblePowerup(self.center_x - 12, self.center_y, "red_boomerang", room.assets))
        room.powerups.append(CollectiblePowerup(self.center_x + 12, self.center_y, "KEY_MANTIS", room.assets))
        room.on_boss_defeated(audio=audio, sfx_name="boss_hit")

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1

        if not self.awakened or self.state == "DORMANT":
            return

        player = room.active_player_ref
        if player is not None:
            self.dir_x = 1 if player.center_x >= self.center_x else -1

        if self.state == "INTRO_DESCENT":
            self.intro_timer -= 1
            self.x += (self.home_x - self.x) * 0.104
            self.y += (self.home_y - self.y) * 0.104
            self.rect.topleft = (int(round(self.x)), int(round(self.y)))
            if self.intro_timer % 6 == 0:
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 70, 120), count=6)
            if self.intro_timer <= 0:
                self.state = "HOVER"
            return

        if self.state == "WEAK_EXPOSED":
            self.stun_timer -= 1
            self.vy = min(self.vy + GRAVITY * 0.65, 4.5)
            self.y += self.vy
            self.rect.y = int(round(self.y))
            for tile in room.solid_tiles:
                if self.rect.colliderect(tile):
                    if self.vy > 0:
                        self.rect.bottom = tile.top
                    self.y = float(self.rect.y)
                    self.vy = 0.0

            if self.stun_timer <= 0:
                self.state = "RECOVERING"
                self.state_timer = 30
            return

        if self.state == "RECOVERING":
            self.state_timer -= 1
            next_x = self.x + (self.home_x - self.x) * 0.092
            next_y = self.y + (self.home_y - self.y) * 0.092
            probe_x = pygame.Rect(int(round(next_x)), int(round(self.y)), self.width, self.height)
            if not room.rect_collides_with_solid(probe_x.inflate(-4, -4)):
                self.x = next_x
            probe_y = pygame.Rect(int(round(self.x)), int(round(next_y)), self.width, self.height)
            if not room.rect_collides_with_solid(probe_y.inflate(-4, -4)):
                self.y = next_y
            self.rect.topleft = (int(round(self.x)), int(round(self.y)))
            if self.state_timer <= 0:
                self.state = "HOVER"
                self.attack_cooldown = 48
            return

        if self.state == "DIVE_TELEGRAPH":
            self.state_timer -= 1
            self.rect.x = int(round(self.x)) + random.randint(-2, 2)
            if self.state_timer <= 0 and player is not None:
                dx = player.center_x - self.center_x
                dy = player.center_y - self.center_y
                dist = max(1.0, math.hypot(dx, dy))
                dive_speed = (6.2 if self.phase == 2 else 10.0) * 1.15  # +15% faster in all stages
                self.dive_vx = (dx / dist) * dive_speed
                self.dive_vy = (dy / dist) * dive_speed
                self.state = "DIVE_ATTACK"
                self.state_timer = 36 if self.phase < 3 else 31
            return

        if self.state == "DIVE_ATTACK":
            self.state_timer -= 1
            self.x += self.dive_vx
            self.y += self.dive_vy
            self.rect.topleft = (int(round(self.x)), int(round(self.y)))
            if room.rect_collides_with_solid(self.rect) or self.state_timer <= 0:
                if room.rect_collides_with_solid(self.rect):
                    self.x -= self.dive_vx
                    self.y -= self.dive_vy
                    self.rect.topleft = (int(round(self.x)), int(round(self.y)))
                room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=12)
                self.state = "RECOVERING"
                self.state_timer = 35 if self.phase < 3 else 24
            return

        # Figure-8 Hover Pattern (+15% speed across ALL stages P1/P2/P3!)
        speed_mult = 1.15 * (1.0 if self.phase == 1 else (1.38 if self.phase == 2 else 2.35))
        self.flight_timer += 0.032 * speed_mult
        target_x = self.home_x + math.sin(self.flight_timer) * 135.0
        target_y = self.home_y + math.sin(self.flight_timer * 2.0) * 38.0
        step = 0.161 if self.phase == 3 else 0.115
        min_x = 24.0
        max_x = float(max(120, room.world_width - self.width - 24))
        min_y = 24.0
        max_y = float(max(120, room.world_height - self.height - 24))
        next_x = max(min_x, min(max_x, self.x + (target_x - self.x) * step))
        next_y = max(min_y, min(max_y, self.y + (target_y - self.y) * step))
        probe_x = pygame.Rect(int(round(next_x)), int(round(self.y)), self.width, self.height)
        if not room.rect_collides_with_solid(probe_x.inflate(-4, -4)):
            self.x = next_x
        probe_y = pygame.Rect(int(round(self.x)), int(round(next_y)), self.width, self.height)
        if not room.rect_collides_with_solid(probe_y.inflate(-4, -4)):
            self.y = next_y
        else:
            steer_up = max(min_y, self.y - 1.5)
            up_probe = pygame.Rect(int(round(self.x)), int(round(steer_up)), self.width, self.height)
            if not room.rect_collides_with_solid(up_probe.inflate(-4, -4)):
                self.y = steer_up
        self.rect.topleft = (int(round(self.x)), int(round(self.y)))

        self.attack_cooldown -= 1
        if self.attack_cooldown <= 0 and player is not None:
            self._fire_scythe_attack(room, player)
            if self.phase >= 2 and random.random() < (0.68 if self.phase == 3 else 0.55):
                self.state = "DIVE_TELEGRAPH"
                self.state_timer = 21 if self.phase == 3 else 28
            self.attack_cooldown = 24 if self.phase == 3 else max(36, 82 - (self.phase - 1) * 19)

    def _fire_scythe_attack(self, room, player):
        dx = player.center_x - self.center_x
        dy = player.center_y - self.center_y
        base_angle = math.atan2(dy, dx)
        wave_speed = (3.6 if self.phase < 3 else 5.2) * 1.15
        if self.phase == 1:
            angles = [base_angle]
        elif self.phase == 2:
            angles = [base_angle - 0.18, base_angle + 0.18]
        else:
            angles = [
                base_angle - 0.46,
                base_angle - 0.23,
                base_angle,
                base_angle + 0.23,
                base_angle + 0.46,
            ]
        for ang in angles:
            vx = math.cos(ang) * wave_speed
            vy = math.sin(ang) * wave_speed
            room.boss_projectiles.append(
                BossScytheWave(self.center_x, self.center_y, vx, vy, enraged=(self.phase == 3))
            )

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.awakened:
            return

        cx_screen = int(self.center_x - camera_x)
        cy_screen = int(self.center_y - camera_y)

        # Dynamic additive boss aura glow
        if assets:
            l_key = "magenta" if self.state == "WEAK_EXPOSED" else ("crimson" if self.phase >= 2 else "gold")
            lt = assets.lights.get(l_key)
            if lt:
                surface.blit(lt, (cx_screen - lt.get_width() // 2, cy_screen - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        side = "right" if self.dir_x > 0 else "left"
        if self.state == "WEAK_EXPOSED":
            prefix = "exposed_1" if ((self.anim_timer // 10) % 2 == 1 and f"exposed_1_{side}" in self.anims) else "exposed"
        elif self.state in ("DIVE_TELEGRAPH", "DIVE_ATTACK") and f"dive_{side}" in self.anims:
            prefix = "dive"
        elif self.phase == 3 and (self.anim_timer // 9) % 2 == 0 and f"enraged_{side}" in self.anims:
            prefix = "enraged"
        else:
            prefix = "armored_1" if ((self.anim_timer // 8) % 2 == 1 and f"armored_1_{side}" in self.anims) else "armored"
        key = f"{prefix}_{side}"
        sprite = self.anims.get(key) or self.anims[f"armored_{side}"]
        sx = cx_screen - sprite.get_width() // 2
        sy = cy_screen - sprite.get_height() // 2

        if self.phase == 3 or self.state in ("DIVE_TELEGRAPH", "INTRO_DESCENT"):
            aura_col = (255, 60, 90) if (self.anim_timer // 3) % 2 == 0 else COLOR_BOSS_GOLD
            pygame.draw.circle(surface, aura_col, (cx_screen, cy_screen), 28, 1)

        draw_sprite_with_flash(surface, sprite, sx, sy, getattr(self, "flash_timer", 0))

        if self.state == "WEAK_EXPOSED":
            pulse_r = 6 + int(math.sin(self.anim_timer * 0.35) * 2)
            pygame.draw.circle(surface, COLOR_BOSS_CORE, (cx_screen, cy_screen - 2), pulse_r, 1)
            for i in range(3):
                ang = self.anim_timer * 0.16 + i * (math.tau / 3.0)
                star_x = cx_screen + int(math.cos(ang) * 14)
                star_y = int(self.rect.top - 5 - camera_y + math.sin(ang) * 3)
                pygame.draw.circle(surface, COLOR_BOSS_GOLD, (star_x, star_y), 2)


class DreadHoundBoss(BaseEnemy):
    """
    Chapter 8: 16-Bit Colossus Side-of-Screen Boss: THE DREAD HOUND!
    A massive 72x72 mechanical/beast hound head anchored to the right wall.
    
    Phases & Attack Patterns:
      1. WALL_IDLE: Prowls along the right wall, bobbing menacingly with crimson eyes.
      2. LUNGE: Massive horizontal snapping jaw bite charging across the cavern!
      3. DAZED: Upon hitting the far wall, gets stunned & lodged for ~180 frames!
         Froggy can jump on top and STOMP its glowing forehead crest (with Stomping Boots)
         for 2 damage, or whip it with the tongue / shoot it with the Red Boomerang!
      4. HOWL: Howls sonic shockwaves and cursed fireballs sweeping across the arena!
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=80, height=76)
        self.anims = enemy_anims.get("hound", {})
        self.is_boss = True
        self.name = "THE DREAD HOUND"
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.max_hp = BOSS_MAX_HP_HOUND
        self.hp = BOSS_MAX_HP_HOUND
        self.awakened = False
        self.state = "DORMANT"
        self.state_timer = 0
        self.anim_timer = 0
        self.flash_timer = 0
        self.attack_counter = 0
        self.consecutive_feints = 0
        self.facing_right = False

    def awaken(self):
        if not self.awakened:
            self.awakened = True
            self.state = "WALL_IDLE"
            self.state_timer = 65
            self.facing_right = False

    def _compute_rush_probability(self, player):
        """Returns 50/50 baseline probability biased by distance so closer targets invite feints and farther ones invite full rushes (1.0 after 2 consecutive feints)."""
        if self.consecutive_feints >= 2:
            return 1.0
        dist = abs(player.center_x - self.center_x) if player is not None else 240.0
        # Centered at 0.50 around 240px distance; +0.20 further out, -0.20 point-blank
        return max(0.30, min(0.75, 0.50 + (dist - 240.0) / 500.0))

    def _begin_flamethrower(self, room):
        """Phase 3 full-screen inferno breath sweep replacing predictable fireballs."""
        self.state = "FLAMETHROWER"
        self.state_timer = 90
        self.facing_right = False
        room.screen_shake_timer = 18
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
        if audio:
            audio.play_sfx("hound_roar")

    @property
    def phase(self):
        # 16 Total HP weighted toward later phases (P1: 16..14 [3 HP], P2: 13..8 [6 HP], P3: 7..1 [7 HP])
        if self.hp <= 7:
            return 3
        elif self.hp <= 13:
            return 2
        return 1

    def check_stomp(self, player_rect, player_vy):
        """Allows Mario-style stomping when dazed!"""
        if self.state == "DAZED" and player_vy > 0:
            stomp_rect = pygame.Rect(int(self.x + 4), int(self.y - 16), self.width - 8, 32)
            return player_rect.colliderect(stomp_rect)
        return False

    def take_stomp_damage(self, room, audio=None):
        self.hp -= 2
        self.flash_timer = 25
        room.spawn_particle_burst(self.center_x, self.y + 8, COLOR_BOSS_GOLD, count=30)
        self.state = "RETRACT"
        self.facing_right = False
        self.vx = 5.2
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")

    def hit_by_spore_boomerang(self, room, is_red=False):
        if self.state == "DAZED":
            dmg = 2 if is_red else 1
            self.hp -= dmg
            self.flash_timer = 20
            p_col = COLOR_BOOMERANG_RED if is_red else COLOR_SPORE_CYAN
            room.spawn_particle_burst(self.center_x, self.center_y, p_col, count=20)
            if self.hp <= 0:
                self._die(room)
            else:
                self.state = "RETRACT"
                self.facing_right = False
                self.vx = 5.2
            return True
        return False

    def hit_by_tongue_whip(self, room, audio=None):
        if self.state == "DAZED":
            self.hp -= 1
            self.flash_timer = 20
            room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=20)
            if self.hp <= 0:
                self._die(room, audio)
            else:
                self.state = "RETRACT"
                self.facing_right = False
                self.vx = 5.2
            if audio:
                audio.play_sfx("boss_hit")
            return True
        return False

    def hit_by_muhlaser(self, room, charge_ratio, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        dmg = max(2, int(round(2 + 4 * charge_ratio)))
        self.hp -= dmg
        self.flash_timer = 22
        room.spawn_particle_burst(self.center_x, self.center_y, (95, 250, 255), count=26)
        if charge_ratio >= 0.35 and self.state in ("WALL_IDLE", "HOWL"):
            self.state = "DAZED"
            self.state_timer = 85
            self.vx = 0.0
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")
        return True

    def _die(self, room, audio=None):
        self.alive = False
        # Drops the Hound Obsidian Fang key fragment!
        room.powerups.append(CollectiblePowerup(self.center_x - 12, self.center_y - 12, "KEY_HOUND", room.assets))
        for _ in range(6):
            rx = self.center_x + random.randint(-24, 24)
            ry = self.center_y + random.randint(-24, 24)
            room.spawn_particle_burst(rx, ry, (255, 60, 40), count=25)
            room.spawn_particle_burst(rx, ry, COLOR_BOSS_GOLD, count=25)
        room.on_boss_defeated(audio=audio, sfx_name="hound_roar")

    def update(self, room):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return
        self.anim_timer += 1
        self.state_timer -= 1
        if self.flash_timer > 0:
            self.flash_timer -= 1

        player = getattr(room, "active_player_ref", None)

        if self.state == "WALL_IDLE":
            self.facing_right = (player.center_x > self.center_x) if player is not None else False
            self.y = self.home_y
            self.x = self.home_x
            if self.state_timer <= 0:
                self.attack_counter += 1
                audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
                if self.attack_counter % 2 == 1:
                    rush_prob = self._compute_rush_probability(player)
                    if random.random() < rush_prob:
                        # Full Snapping Jaw Lunge across the arena! Guaranteed stun opening at wall.
                        self.consecutive_feints = 0
                        self.state = "LUNGE"
                        speed = -6.8 if self.phase == 1 else (-8.4 if self.phase == 2 else -9.8)
                        self.vx = speed
                        self.state_timer = 135
                        self.facing_right = False
                        room.spawn_particle_burst(self.center_x, self.rect.bottom - 6, (255, 65, 45), count=12)
                        if audio:
                            audio.play_sfx("hound_roar")
                    else:
                        # Proximity-biased Fake-Out Feint! Stops short, then unleashes ranged attack.
                        self.consecutive_feints += 1
                        self.state = "FAKEOUT_FEINT"
                        feint_spd = -6.2 if self.phase == 1 else (-7.4 if self.phase == 2 else -8.4)
                        self.vx = feint_spd
                        self.state_timer = random.randint(14, 22)
                        self.facing_right = False
                        if audio:
                            audio.play_sfx("hound_bark")
                elif self.phase == 3:
                    # Phase 3 mixes sweeping full-screen Flamethrower (even turn 2) with Ground-Spike Howls (even turn 4)!
                    if (self.attack_counter // 2) % 2 == 1:
                        self._begin_flamethrower(room)
                    else:
                        self.state = "HOWL"
                        self.state_timer = 50
                        self.facing_right = False
                        self._fire_howl_barrage(room)
                else:
                    # Direct Howl fireball + ground-spike barrage in Phases 1-2
                    self.state = "HOWL"
                    self.state_timer = 60 if self.phase == 1 else 52
                    self.facing_right = False
                    self._fire_howl_barrage(room)

        elif self.state == "FAKEOUT_FEINT":
            # Fake-Out Feint: surges forward briefly with paw sparks, brakes short, and unleashes Flamethrower or Spike Howl!
            self.facing_right = False
            self.x = max(140.0, self.x + self.vx)
            self.vx *= 0.94
            if self.anim_timer % 3 == 0:
                room.spawn_particle_burst(self.x + 12, self.rect.bottom - 6, (255, 190, 65), count=3)
            if self.state_timer <= 0:
                self.vx = 0.0
                room.spawn_particle_burst(self.x + 10, self.center_y, (255, 80, 40), count=16)
                if self.phase == 3 and (self.consecutive_feints % 2 == 1):
                    self._begin_flamethrower(room)
                else:
                    self.state = "HOWL"
                    self.state_timer = 52
                    self._fire_howl_barrage(room)

        elif self.state == "LUNGE":
            self.facing_right = (self.vx > 0)
            self.x += self.vx
            if self.anim_timer % 2 == 0:
                room.spawn_particle_burst(self.rect.right - 8, self.rect.bottom - 8, (255, 80, 40), count=2)
            if self.x <= 48 or self.state_timer <= 0:
                self.x = max(48.0, self.x)
                self.vx = 0.0
                self.state = "DAZED"
                self.state_timer = 180 if self.phase == 1 else (160 if self.phase == 2 else 140)
                room.screen_shake_timer = 25
                room.spawn_particle_burst(self.x + 10, self.center_y, (255, 200, 70), count=25)
                if hasattr(room, "world_manager") and hasattr(room.world_manager, "audio") and room.world_manager.audio:
                    room.world_manager.audio.play_sfx("stun")

        elif self.state == "DAZED":
            self.facing_right = False
            if self.anim_timer % 12 == 0:
                room.spawn_particle_burst(self.center_x, self.y - 4, (255, 235, 90), count=4)
            if self.state_timer <= 0:
                self.state = "RETRACT"
                self.facing_right = False
                self.vx = 5.4 if self.phase < 3 else 6.4

        elif self.state == "RETRACT":
            # Backs up toward his right-wall post while keeping jaws aimed left at Froggy!
            self.facing_right = False
            self.x += self.vx
            if self.x >= self.home_x:
                self.x = self.home_x
                self.vx = 0.0
                self.facing_right = False
                self.state = "WALL_IDLE"
                self.state_timer = 55 if self.phase == 1 else (42 if self.phase == 2 else 30)

        elif self.state == "HOWL":
            self.facing_right = False
            if self.anim_timer % 12 == 0:
                room.spawn_particle_burst(self.x + 8, self.center_y + 12, (255, 60, 40), count=6)
            if self.state_timer <= 0:
                if self.x < self.home_x - 8:
                    self.state = "RETRACT"
                    self.vx = 5.6
                else:
                    self.state = "WALL_IDLE"
                    self.state_timer = 48 if self.phase == 1 else (36 if self.phase == 2 else 26)

        elif self.state == "FLAMETHROWER":
            self.facing_right = False
            # Sweeping continuous stream of roaring flame jets that reach ALL THE WAY across the arena
            if self.state_timer % 3 == 0 and self.state_timer > 6:
                sweep_progress = (90 - self.state_timer) / 84.0
                # Sweep smoothly from ground-skim up to mid-air and back, forcing wall-jumps or high grapple swings
                pitch = 0.02 - 0.22 * (0.5 - 0.5 * math.cos(sweep_progress * math.pi * 2.0))
                jet_spd = 7.8
                vx = -jet_spd * math.cos(pitch)
                vy = jet_spd * math.sin(pitch)
                room.boss_projectiles.append(
                    HoundFireball(self.x + 6, self.center_y + 8, vx, vy, is_flame=True, is_flamethrower=True)
                )
            if self.state_timer <= 0:
                if self.x < self.home_x - 8:
                    self.state = "RETRACT"
                    self.vx = 6.2
                else:
                    self.state = "WALL_IDLE"
                    self.state_timer = 28

        self.rect.topleft = (int(round(self.x)), int(round(self.y)))

    def _summon_ground_spikes(self, room, player=None):
        """Erupts telegraphed subterranean lava spikes across the arena floor during Dread Hound's Howl."""
        floor_y = float(self.rect.bottom)
        below = [t.top for t in getattr(room, "solid_tiles", []) if t.top >= self.rect.bottom - 6 and 64 <= t.centerx <= room.world_width - 64]
        if below:
            floor_y = float(min(below))
        elif getattr(room, "world_height", 0) > TILE_SIZE:
            floor_y = float(room.world_height - TILE_SIZE)

        count = 3 if self.phase == 1 else (4 if self.phase == 2 else 5)
        min_x = 68.0
        max_x = max(min_x + 120.0, min(self.home_x - 36.0, room.world_width - 96.0))
        positions = []
        if player is not None:
            px = max(min_x, min(max_x, float(player.center_x)))
            positions.append(px)
        step = (max_x - min_x) / float(max(1, count - 1))
        for idx in range(count):
            if len(positions) >= count:
                break
            cand = min_x + idx * step + random.uniform(-16.0, 16.0)
            cand = max(min_x, min(max_x, cand))
            if all(abs(cand - p) >= 62.0 for p in positions):
                positions.append(cand)
        attempts = 0
        while len(positions) < count and attempts < 60:
            attempts += 1
            cand = random.uniform(min_x, max_x)
            if all(abs(cand - p) >= 44.0 for p in positions):
                positions.append(cand)
        while len(positions) < count:
            positions.append(random.uniform(min_x, max_x))

        positions.sort()
        for i, sx in enumerate(positions):
            room.boss_projectiles.append(
                HoundGroundSpike(sx, floor_y, telegraph_frames=30 + i * 4, active_frames=68, spike_height=58)
            )

    def _fire_howl_barrage(self, room):
        room.screen_shake_timer = 20
        if hasattr(room, "world_manager") and hasattr(room.world_manager, "audio") and room.world_manager.audio:
            room.world_manager.audio.play_sfx("hound_roar")
        player = getattr(room, "active_player_ref", None)
        self._summon_ground_spikes(room, player=player)
        count = 2 if self.phase == 1 else (3 if self.phase == 2 else 5)
        angles = [-0.36, -0.18, 0.0, 0.18, 0.36]
        chosen = angles[1:3] if count == 2 else (angles[1:4] if count == 3 else angles)
        spd = 4.5 if self.phase == 1 else (5.0 if self.phase == 2 else 5.6)
        for a in chosen:
            vx = -spd * math.cos(a)
            vy = spd * math.sin(a)
            room.boss_projectiles.append(HoundFireball(self.x + 10, self.center_y + 8, vx, vy, is_flame=True))

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)

        if assets and "crimson" in assets.lights:
            lt = assets.lights["crimson"]
            surface.blit(lt, (sx + self.width // 2 - lt.get_width() // 2, sy + self.height // 2 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        if self.state in ("LUNGE", "FAKEOUT_FEINT"):
            sprite_key = "lunge"
        elif self.state == "DAZED":
            sprite_key = "dazed"
        elif self.state == "FLAMETHROWER":
            sprite_key = "flame" if "flame" in self.anims else "howl"
        elif self.state == "HOWL":
            sprite_key = "howl"
        else:
            sprite_key = "idle_1" if ((self.anim_timer // 16) % 2 == 1 and "idle_1" in self.anims) else "idle"

        sprite = self.anims.get(sprite_key) or self.anims.get("idle")
        if sprite:
            draw_x = sx + (self.width - sprite.get_width()) // 2
            draw_y = sy + self.height - sprite.get_height() + 5
            if self.state == "FLAMETHROWER":
                draw_x += (1 if (self.anim_timer // 3) % 2 == 0 else -1)
            draw_sp = pygame.transform.flip(sprite, True, False) if self.facing_right else sprite
            draw_sprite_with_flash(surface, draw_sp, draw_x, draw_y, self.flash_timer)
        else:
            col = (180, 40, 40) if self.state == "DAZED" else (120, 30, 30)
            pygame.draw.rect(surface, col, (sx, sy, self.width, self.height), border_radius=6)


class GigaShockwave:
    """
    Fearsome double-crested seismic shockwave launched by Giga Toad's meteor stomp.
    Ripples rapidly across the arena floor to force Froggy to jump or grapple.
    """
    def __init__(self, x, y, dir_x, speed=3.6):
        self.x = float(x)
        self.y = float(y)
        self.dir_x = 1 if dir_x >= 0 else -1
        self.vx = float(dir_x * speed)
        self.width = 24
        self.height = 22
        self.rect = pygame.Rect(int(self.x), int(self.y), self.width, self.height)
        self.lifetime = 125
        self.alive = True
        self.anim_timer = 0

    def update(self, room):
        self.lifetime -= 1
        self.anim_timer += 1
        if self.lifetime <= 0:
            self.alive = False
            return
        self.x += self.vx
        self.rect.x = int(round(self.x))
        # Dissolve with a rocky explosion if colliding with solid walls
        if room.rect_collides_with_solid(self.rect):
            self.alive = False
            room.spawn_particle_burst(self.rect.centerx, self.rect.centery, (255, 165, 55), count=10)
            return
        # Molten dust & shattered stone chip trail
        if self.anim_timer % 2 == 0:
            room.particles.append(
                Particle(self.rect.centerx, self.rect.bottom - 2,
                         random.uniform(-1.1, 1.1), random.uniform(-2.6, -0.6),
                         (245, 180, 75), 18, 3.0)
            )
        if self.anim_timer % 4 == 0:
            room.particles.append(
                Particle(self.rect.centerx - self.dir_x * 6, self.rect.bottom - 3,
                         -self.dir_x * random.uniform(0.6, 1.6), random.uniform(-2.2, -0.8),
                         (135, 110, 90), 20, 2.5)
            )

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.rect.x - camera_x)
        sy = int(self.rect.y - camera_y)
        # Fierce additive fiery-gold glow
        if assets and "crimson" in assets.lights:
            lt = assets.lights["crimson"]
            surface.blit(lt, (sx + self.width // 2 - lt.get_width() // 2, sy + self.height // 2 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        elif assets and "gold" in assets.lights:
            lt = assets.lights["gold"]
            surface.blit(lt, (sx + self.width // 2 - lt.get_width() // 2, sy + self.height // 2 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        # Towering double-crested magma/gold seismic energy wave
        pulse = 1.0 + 0.22 * math.sin(self.anim_timer * 0.55)
        h = int(self.height * pulse)
        base_y = sy + self.height
        outer_pts = [
            (sx - 2, base_y),
            (sx + int(self.width * 0.28), base_y - int(h * 0.68)),
            (sx + int(self.width * 0.50), base_y - h),
            (sx + int(self.width * 0.78), base_y - int(h * 0.58)),
            (sx + self.width + 2, base_y),
        ]
        inner_pts = [
            (sx + 4, base_y),
            (sx + int(self.width * 0.50), base_y - int(h * 0.72)),
            (sx + self.width - 4, base_y),
        ]
        pygame.draw.polygon(surface, (255, 115, 30), outer_pts)
        pygame.draw.polygon(surface, (255, 240, 120), inner_pts)
        pygame.draw.polygon(surface, (255, 255, 220), outer_pts, 1)


class GigaToadBoss(BaseEnemy):
    """
    Chapter 8B: Heavyweight Melee Brawler Boss: GIGA TOAD!
    A massive muscular heavyweight brawler bullfrog built for brutal physical combat.

    Phases & Combat Loop:
      - Phase 1 (10..7 HP): Heavy ground pounds and charge haymaker dash punches.
      - Phase 2 (6..4 HP): High belly flop leaps and rapid alternating slam combos.
      - Phase 3 (<= 3 HP): ENRAGED! Crimson battle aura, high velocity, accelerated attacks!

    Combat Puzzle:
      1. Dodge his high jump slam to avoid direct impact.
      2. When he lands with a seismic tremor, jump or grapple over the bilateral shockwaves!
      3. Dodge his charge punch by jumping onto an elevated ledge or grappling. If he hits a
         wall or finishes his combo, he enters PANTING / DAZED state from exhaustion.
      4. While PANTING:
         - Froggy can jump on his back/head to STOMP him with Stomping Boots for 2 damage!
         - Froggy can whip him with the Tongue for 1 damage!
         - Froggy can shoot him with the Spore Boomerang (Red = 2 dmg, Cyan = 1 dmg)!
      5. Defeating Giga Toad unseals the ancient gate to the Sacred Sanctuary!
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=64, height=64)
        self.anims = enemy_anims.get("toad", {})
        self.is_boss = True
        self.name = "GIGA TOAD"
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.x = float(spawn_x)
        self.y = float(spawn_y)
        self.max_hp = BOSS_MAX_HP_TOAD
        self.hp = BOSS_MAX_HP_TOAD
        self.awakened = False
        self.state = "DORMANT"
        self.state_timer = 0
        self.anim_timer = 0
        self.flash_timer = 0
        self.facing_right = False
        self.on_ground = True
        self.vx = 0.0
        self.vy = 0.0
        self.attack_counter = 0
        self.shield_flash_timer = 0
        self.slam_impact_timer = 0

    @property
    def shield_active(self):
        """Giga Toad raises his Championship Brawler Shield whenever he is not panting or dazed (including HURT recoil to prevent multi-hit spam!)."""
        return self.awakened and self.state not in ("PANTING", "DAZED", "DORMANT")

    def awaken(self):
        if not self.awakened:
            self.awakened = True
            self.state = "BRAWLER_IDLE"
            self.state_timer = 50

    @property
    def phase(self):
        if self.hp <= self.max_hp * 0.30:
            return 3
        elif self.hp <= self.max_hp * 0.65:
            return 2
        return 1

    @property
    def missing_hp_ratio(self):
        """Continuous 0.0 (full HP) -> 1.0 (near death) rage factor for smooth speed escalation."""
        return max(0.0, min(1.0, (self.max_hp - self.hp) / float(max(1, self.max_hp))))

    @property
    def current_walk_speed(self):
        return 1.67 + 2.30 * self.missing_hp_ratio

    @property
    def current_dash_speed(self):
        return 7.36 + 7.30 * self.missing_hp_ratio

    @property
    def current_shockwave_speed(self):
        return 3.68 + 3.57 * self.missing_hp_ratio

    @property
    def rage_speed_mult(self):
        """Speed multiplier relative to boosted baseline walk speed."""
        return self.current_walk_speed / 1.67

    def check_stomp(self, player_rect, player_vy):
        """Allows Mario-style stomping from above ONLY when truly vulnerable (PANTING or DAZED), preventing consecutive head-pogo cheese."""
        if self.state in ("PANTING", "DAZED") and player_vy > 0:
            stomp_rect = pygame.Rect(int(self.x - 4), int(self.y - 16), self.width + 8, 34)
            return player_rect.colliderect(stomp_rect)
        return False

    def take_stomp_damage(self, room, audio=None):
        dmg = 8 if self.state in ("PANTING", "DAZED") else 5
        self.hp -= dmg
        self.flash_timer = 25
        room.spawn_particle_burst(self.center_x, self.y + 4, COLOR_BOSS_GOLD, count=30)
        if self.hp <= 0:
            self._die(room, audio)
        else:
            self.state = "HURT"
            self.state_timer = 25
            self.vx = 2.5 if not self.facing_right else -2.5
            if audio:
                audio.play_sfx("toad_stomp_impact")
                audio.play_sfx("boss_hit")

    def hit_by_spore_boomerang(self, room, is_red=False):
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
        if self.state in ("PANTING", "DAZED"):
            dmg = 6 if is_red else 4
            self.hp -= dmg
            self.flash_timer = 20
            p_col = COLOR_BOOMERANG_RED if is_red else COLOR_SPORE_CYAN
            room.spawn_particle_burst(self.center_x, self.center_y, p_col, count=25)
            if self.hp <= 0:
                self._die(room, audio)
            else:
                self.state = "HURT"
                self.state_timer = 22
                self.vx = 2.0 if not self.facing_right else -2.0
            return True
        elif self.shield_active:
            # Deflected by Giga Toad's Championship Brawler Shield!
            self.shield_flash_timer = 14
            room.spawn_particle_burst(
                self.center_x + (24 if self.facing_right else -24),
                self.center_y,
                (255, 235, 95),
                count=14,
            )
            if audio:
                audio.play_sfx("shield_clang")
            return True
        return False

    def hit_by_tongue_whip(self, room, audio=None):
        if self.state in ("PANTING", "DAZED"):
            self.hp -= 5
            self.flash_timer = 20
            room.spawn_particle_burst(self.center_x, self.center_y, (255, 230, 90), count=25)
            if self.hp <= 0:
                self._die(room, audio)
            else:
                self.state = "HURT"
                self.state_timer = 22
                self.vx = 2.5 if not self.facing_right else -2.5
            if audio:
                audio.play_sfx("boss_hit")
            return True
        elif self.shield_active:
            # Deflected by Giga Toad's Brawler Shield!
            self.shield_flash_timer = 14
            room.spawn_particle_burst(
                self.center_x + (24 if self.facing_right else -24),
                self.center_y,
                (255, 235, 95),
                count=12,
            )
            if audio:
                audio.play_sfx("shield_clang")
            return False
        return False

    def hit_by_muhlaser(self, room, charge_ratio, audio=None):
        """Charged Muhlaser shatters Giga Toad's Brawler Shield and deals balanced damage & stun!"""
        dmg = max(2, int(round(2 + 6 * charge_ratio)))
        self.hp -= dmg
        self.flash_timer = 24
        room.spawn_particle_burst(self.center_x, self.center_y, (95, 250, 255), count=28)
        if self.hp <= 0:
            self._die(room, audio)
        else:
            if charge_ratio >= 0.35:
                self.state = "DAZED"
                self.state_timer = 70
                self.vx = 0.0
            if audio:
                audio.play_sfx("boss_hit")
        return True

    def _die(self, room, audio=None):
        self.alive = False
        # Drops the Toad Ruby Sigil key fragment!
        room.powerups.append(CollectiblePowerup(self.center_x - 12, self.center_y - 12, "KEY_TOAD", room.assets))
        for _ in range(8):
            rx = self.center_x + random.randint(-28, 28)
            ry = self.center_y + random.randint(-28, 28)
            room.spawn_particle_burst(rx, ry, (255, 140, 30), count=25)
            room.spawn_particle_burst(rx, ry, COLOR_BOSS_GOLD, count=25)
        room.on_boss_defeated(audio=audio, sfx_name="toad_grunt")

    def _apply_physics(self, room):
        # Horizontal movement and solid tile collision
        self.x += self.vx
        self.rect.x = int(round(self.x))
        hit_wall = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                    hit_wall = True
                elif self.vx < 0:
                    self.rect.left = tile.right
                    hit_wall = True
                self.x = float(self.rect.x)
                self.vx = 0.0

        # Keep inside colosseum arena bounds (away from sealed side doors)
        min_x = 36.0
        max_x = float(max(200, room.world_width - self.width - 36))
        if self.x < min_x:
            self.x = min_x
            self.rect.x = int(round(self.x))
            self.vx = 0.0
            hit_wall = True
        elif self.x > max_x:
            self.x = max_x
            self.rect.x = int(round(self.x))
            self.vx = 0.0
            hit_wall = True

        # Vertical movement and gravity
        self.vy = min(self.vy + 0.35, 9.5)
        self.y += self.vy
        self.rect.y = int(round(self.y))
        self.on_ground = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vy > 0:
                    self.rect.bottom = tile.top
                    self.on_ground = True
                elif self.vy < 0:
                    self.rect.top = tile.bottom
                self.y = float(self.rect.y)
                self.vy = 0.0

        return hit_wall

    def update(self, room):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return

        self.anim_timer += 1
        self.state_timer -= 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.shield_flash_timer > 0:
            self.shield_flash_timer -= 1
        if self.slam_impact_timer > 0:
            self.slam_impact_timer -= 1

        player = room.active_player_ref
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None

        r = self.missing_hp_ratio
        if self.state == "BRAWLER_IDLE":
            if player is not None:
                dx = player.center_x - self.center_x
                self.facing_right = (dx > 0)
                walk_spd = self.current_walk_speed
                if abs(dx) > 42.0:
                    self.vx = walk_spd if dx > 0 else -walk_spd
                else:
                    self.vx *= 0.8
            else:
                self.vx *= 0.8
            self._apply_physics(room)

            if self.state_timer <= 0:
                self.attack_counter += 1
                chosen = "SLAM" if (self.attack_counter % 2 == 1) else "PUNCH"

                if chosen == "SLAM":
                    self.state = "JUMP_SLAM_WINDUP"
                    self.state_timer = max(12, int(round(30 - 16 * r)))
                    if audio:
                        audio.play_sfx("toad_grunt")
                else:
                    self.state = "CHARGE_PUNCH_WINDUP"
                    self.state_timer = max(12, int(round(32 - 18 * r)))
                    if audio:
                        audio.play_sfx("toad_grunt")

        elif self.state == "JUMP_SLAM_WINDUP":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            self.vx *= 0.7
            self._apply_physics(room)
            if self.anim_timer % 3 == 0:
                room.spawn_particle_burst(self.center_x, self.rect.bottom, (235, 195, 130), count=4)
            if self.state_timer <= 0:
                self.state = "JUMP_SLAM_AIR"
                self.vy = -8.6 - 1.8 * r
                if player is not None:
                    dx = player.center_x - self.center_x
                    dist = abs(dx)
                    spd_cap = 5.2 + 3.8 * r
                    spd = min(spd_cap, max(2.4 + 1.8 * r, dist / (32.0 - 12.0 * r)))
                    self.vx = spd if dx > 0 else -spd
                    self.facing_right = (dx > 0)
                else:
                    self.vx = (2.8 + 1.8 * r) if self.facing_right else -(2.8 + 1.8 * r)

        elif self.state == "JUMP_SLAM_AIR":
            # Accelerate downward even harder when dropping for a meteor smash!
            if self.vy > 0:
                grav_boost = 0.48 + 0.38 * r
                max_fall = 10.5 + 4.5 * r
                self.vy = min(self.vy + grav_boost, max_fall)
                if self.anim_timer % 2 == 0:
                    room.spawn_particle_burst(self.center_x, self.y + 8, (255, 110, 40), count=2)
            self._apply_physics(room)
            if self.on_ground:
                # Fearsome meteor ground-pound impact: heavy screen shake, stacked booming SFX, flying rubble & tall shockwaves!
                room.screen_shake_timer = 46
                if audio:
                    audio.play_sfx("toad_land_heavy")
                    audio.play_sfx("toad_stomp_impact")
                    audio.play_sfx("toad_slam")
                room.spawn_particle_burst(self.center_x, self.rect.bottom, COLOR_BOSS_GOLD, count=36)
                room.spawn_particle_burst(self.center_x, self.rect.bottom, (255, 115, 35), count=30)
                for deb_i in range(16):
                    dir_sign = -1 if deb_i % 2 == 0 else 1
                    room.particles.append(
                        Particle(
                            self.center_x + dir_sign * random.uniform(4, 24),
                            self.rect.bottom - 3,
                            dir_sign * random.uniform(1.8, 5.2),
                            random.uniform(-5.4, -2.0),
                            (130, 108, 88) if deb_i % 3 else (255, 195, 75),
                            28,
                            3.2,
                        )
                    )

                sw_speed = self.current_shockwave_speed
                room.boss_projectiles.append(GigaShockwave(self.rect.left - 18, self.rect.bottom - 22, dir_x=-1, speed=sw_speed))
                room.boss_projectiles.append(GigaShockwave(self.rect.right - 6, self.rect.bottom - 22, dir_x=1, speed=sw_speed))

                self.state = "PANTING"
                self.state_timer = max(46, int(round(135 - 78 * r)))
                self.slam_impact_timer = 12
                self.vx = 0.0

        elif self.state == "CHARGE_PUNCH_WINDUP":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            self.vx *= 0.7
            self._apply_physics(room)
            if self.anim_timer % 3 == 0:
                p_col = (255, 60, 60) if self.phase == 3 else (255, 200, 70)
                room.spawn_particle_burst(self.center_x, self.center_y, p_col, count=4)
            if self.state_timer <= 0:
                self.state = "CHARGE_PUNCH_DASH"
                self.state_timer = max(28, int(round(48 - 16 * r)))
                dash_speed = self.current_dash_speed
                self.vx = dash_speed if self.facing_right else -dash_speed
                if audio:
                    audio.play_sfx("toad_punch_whoosh")

        elif self.state == "CHARGE_PUNCH_DASH":
            hit_wall = self._apply_physics(room)
            if self.anim_timer % 2 == 0:
                room.spawn_particle_burst(self.center_x, self.rect.bottom, (235, 180, 110), count=4)
            if hit_wall or self.state_timer <= 0:
                room.screen_shake_timer = 32 if hit_wall else 22
                if audio:
                    audio.play_sfx("toad_wall_crash" if hit_wall else "toad_land_heavy")
                    audio.play_sfx("stun")
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 230, 90), count=24)
                self.state = "DAZED"
                self.state_timer = max(48, int(round(145 - 86 * r)))
                self.vx = 0.0

        elif self.state in ("PANTING", "DAZED"):
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            self.vx *= 0.75
            self._apply_physics(room)
            if self.anim_timer % 10 == 0:
                room.spawn_particle_burst(self.center_x, self.y - 4, (255, 235, 90), count=4)
            if self.state_timer <= 0:
                self.state = "BRAWLER_IDLE"
                self.state_timer = max(14, int(round(46 - 28 * r)))

        elif self.state == "HURT":
            self.vx *= 0.82
            self._apply_physics(room)
            if self.state_timer <= 0:
                self.state = "BRAWLER_IDLE"
                self.state_timer = max(12, int(round(36 - 20 * r)))

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return

        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)

        # Dynamic additive boss lighting aura
        if assets:
            if self.phase == 3:
                lt = assets.lights.get("crimson")
            elif self.state in ("PANTING", "DAZED"):
                lt = assets.lights.get("gold")
            else:
                lt = assets.lights.get("emerald")
            if lt:
                surface.blit(lt, (sx + self.width // 2 - lt.get_width() // 2,
                                  sy + self.height // 2 - lt.get_height() // 2),
                             special_flags=pygame.BLEND_RGB_ADD)

        # Smooth continuous multi-frame Battletoad animations scaled by Giga Toad's rising rage speed!
        sprite = None
        if self.state == "JUMP_SLAM_WINDUP":
            slam_frames = self.anims.get("slam_frames") or []
            if len(slam_frames) >= 2:
                sprite = slam_frames[0] if self.state_timer > 10 else slam_frames[1]
            else:
                sprite = self.anims.get("slam")
        elif self.state == "JUMP_SLAM_AIR":
            slam_frames = self.anims.get("slam_frames") or []
            if len(slam_frames) >= 4:
                sprite = slam_frames[2] if self.vy <= 1.2 else slam_frames[3]
            else:
                sprite = self.anims.get("slam")
            # Fearsome meteor slam velocity lines when plummeting toward the floor
            if self.vy > 1.2:
                for lx_off in (-20, 0, 20):
                    pygame.draw.line(surface, (255, 195, 75), (sx + self.width // 2 + lx_off, sy - 16), (sx + self.width // 2 + lx_off, sy + 14), 2)
        elif self.state == "CHARGE_PUNCH_WINDUP":
            punch_frames = self.anims.get("punch_frames") or []
            if len(punch_frames) >= 2:
                sprite = punch_frames[0] if self.state_timer > 6 else punch_frames[1]
            else:
                sprite = self.anims.get("punch")
        elif self.state == "CHARGE_PUNCH_DASH":
            punch_frames = self.anims.get("punch_frames") or []
            if len(punch_frames) >= 3:
                dash_seq = punch_frames[1:3]
                sprite = dash_seq[(self.anim_timer // 4) % len(dash_seq)]
            else:
                sprite = self.anims.get("punch")
        elif self.state in ("PANTING", "DAZED", "HURT"):
            slam_frames = self.anims.get("slam_frames") or []
            if self.state == "PANTING" and self.slam_impact_timer > 0 and len(slam_frames) >= 4:
                sprite = slam_frames[3]
            else:
                dazed_frames = self.anims.get("dazed_frames") or []
                if dazed_frames:
                    sprite = dazed_frames[(self.anim_timer // 9) % len(dazed_frames)]
                else:
                    sprite = self.anims.get("dazed")
        elif abs(self.vx) > 0.35:
            walk_frames = self.anims.get("walk_frames") or []
            step_div = max(3, int(round(7 - 3.5 * self.missing_hp_ratio)))
            if walk_frames:
                sprite = walk_frames[(self.anim_timer // step_div) % len(walk_frames)]
            else:
                sprite = self.anims.get("walk_0" if (self.anim_timer // 7) % 2 == 0 else "walk_1")
        elif self.phase == 3 and (self.anims.get("enraged_frames") or self.anims.get("enraged")):
            enr_frames = self.anims.get("enraged_frames") or [self.anims.get("enraged")]
            sprite = enr_frames[(self.anim_timer // 6) % len(enr_frames)]
        else:
            idle_frames = self.anims.get("idle_frames") or []
            idle_div = max(6, int(round(12 - 5 * self.missing_hp_ratio)))
            if idle_frames:
                sprite = idle_frames[(self.anim_timer // idle_div) % len(idle_frames)]
            else:
                sprite = self.anims.get("idle" if (self.anim_timer // 16) % 2 == 0 else "idle_1")

        sprite = sprite or self.anims.get("idle")
        if sprite:
            draw_x = sx + (self.width - sprite.get_width()) // 2
            draw_y = sy + self.height - sprite.get_height() + 4
            draw_sp = pygame.transform.flip(sprite, True, False) if self.facing_right else sprite
            draw_sprite_with_flash(surface, draw_sp, draw_x, draw_y, self.flash_timer)
        else:
            col = (220, 60, 60) if self.state in ("PANTING", "DAZED") else (60, 160, 80)
            pygame.draw.rect(surface, col, (sx, sy, self.width, self.height), border_radius=6)

        # Render Giga Toad's Championship Brawler Guard Shield arc when raised!
        if self.shield_active:
            shield_col = (255, 255, 255) if self.shield_flash_timer > 0 else (
                (255, 95, 115) if self.phase == 3 else (255, 215, 75)
            )
            inner_col = (95, 245, 165) if self.phase < 3 else (255, 185, 75)
            sh_x = sx + (self.width - 10 if self.facing_right else -14)
            sh_rect = pygame.Rect(sh_x, sy - 14, 24, self.height + 6)
            start_ang = -1.15 if self.facing_right else (math.pi - 1.15)
            stop_ang = 1.15 if self.facing_right else (math.pi + 1.15)
            pygame.draw.arc(surface, shield_col, sh_rect, start_ang, stop_ang, 3)
            pygame.draw.arc(surface, inner_col, sh_rect.inflate(-4, -4), start_ang, stop_ang, 2)


class SnowballProjectile:
    """Rolling and bouncing snowball launched by Falo the Snowman."""
    def __init__(self, x, y, vx, vy=0.0):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.radius = 7.0
        self.max_radius = 15.0
        self.alive = True
        self.lifetime = 175
        self.rect = pygame.Rect(int(self.x - 7), int(self.y - 7), 14, 14)

    def update(self, room):
        self.lifetime -= 1
        if self.lifetime <= 0:
            self.alive = False
            return
        if self.radius < self.max_radius:
            self.radius += 0.05

        self.vy += 0.22
        self.x += self.vx
        self.y += self.vy
        r_int = int(round(self.radius))
        self.rect = pygame.Rect(int(self.x - r_int), int(self.y - r_int), r_int * 2, r_int * 2)

        if room.rect_collides_with_solid(self.rect):
            if self.vy > 0:
                self.vy = -self.vy * 0.65
                self.y -= 2
            else:
                self.alive = False
                room.spawn_particle_burst(self.x, self.y, (240, 245, 255), count=12)

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        r = int(round(self.radius))
        pygame.draw.circle(surface, (230, 240, 255), (sx, sy), r)
        pygame.draw.circle(surface, (255, 255, 255), (sx - 2, sy - 2), max(1, r - 3))
        pygame.draw.circle(surface, (180, 210, 240), (sx, sy), r, 1)


class CarrotBoomerang:
    """Detachable razor carrot nose thrown by Falo the Evil Snowman!"""
    def __init__(self, x, y, target_x, target_y, owner_boss):
        self.x = float(x)
        self.y = float(y)
        self.owner = owner_boss
        dx = target_x - x
        dy = target_y - y
        dist = max(1.0, math.hypot(dx, dy))
        speed = 6.4
        self.vx = (dx / dist) * speed
        self.vy = (dy / dist) * speed
        self.returning = False
        self.age = 0
        self.max_outward_frames = 65
        self.alive = True
        self.rect = pygame.Rect(int(self.x - 6), int(self.y - 6), 12, 12)

    def update(self, room):
        self.age += 1
        if not self.returning:
            self.x += self.vx
            self.y += self.vy
            if self.age >= self.max_outward_frames:
                self.returning = True
        else:
            dest_x = self.owner.center_x
            dest_y = self.owner.y + 16
            dx = dest_x - self.x
            dy = dest_y - self.y
            dist = math.hypot(dx, dy)
            if dist < 12:
                self.alive = False
                self.owner.carrot_attached = True
                return
            speed = 7.5
            self.x += (dx / dist) * speed
            self.y += (dy / dist) * speed

        self.rect.topleft = (int(self.x - 6), int(self.y - 6))
        if self.age % 3 == 0:
            room.spawn_particle_burst(self.x, self.y, (255, 140, 20), count=2)

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        angle = self.age * 0.45
        pts = [
            (sx + math.cos(angle) * 8, sy + math.sin(angle) * 8),
            (sx + math.cos(angle + 2.5) * 5, sy + math.sin(angle + 2.5) * 5),
            (sx + math.cos(angle - 2.5) * 5, sy + math.sin(angle - 2.5) * 5)
        ]
        pygame.draw.polygon(surface, (255, 120, 10), pts)
        stem_x = int(pts[1][0] + pts[2][0]) // 2
        stem_y = int(pts[1][1] + pts[2][1]) // 2
        pygame.draw.circle(surface, (80, 220, 60), (stem_x, stem_y), 2)


class ShieldSnowflakeProjectile:
    """Chilling crystalline snowflake peeled from Falo's 6-flake shield!
    Deals impact damage AND sharply drops Froggy's body_temp (-54),
    making 2 consecutive hits push Froggy directly into hypothermia."""
    def __init__(self, x, y, vx, vy, chill_amount=54.0):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.chill_amount = float(chill_amount)
        self.radius = 8
        self.age = 0
        self.max_age = 175
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 6), int(self.y - 6), 12, 12)

    def update(self, room):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        if self.age % 5 == 0:
            room.spawn_particle_burst(self.x, self.y, (165, 240, 255), count=1)
        if self.age >= self.max_age or room.is_point_inside_solid(self.x, self.y):
            self.alive = False
            room.spawn_particle_burst(self.x, self.y, (215, 248, 255), count=6)

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        if assets and "cyan" in assets.lights:
            lt = assets.lights["cyan"]
            surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        ang = self.age * 0.22
        for k in range(3):
            a = ang + k * (math.pi / 3.0)
            dx = math.cos(a) * 7.0
            dy = math.sin(a) * 7.0
            pygame.draw.line(surface, (185, 242, 255), (int(sx - dx), int(sy - dy)), (int(sx + dx), int(sy + dy)), 2)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), 3)
        pygame.draw.circle(surface, (95, 215, 255), (sx, sy), 7, 1)


class FaloSnowmanBoss(BaseEnemy):
    """
    Chapter 7D: Glacial Snowman Colossus: FALO THE EVIL SNOWMAN!
    84 HP 3-phase boss centered on his 6-Snowflake Shield & Hypothermia loop:
      1. Begins with 6 orbiting Shield Snowflakes (invulnerable while any remain).
      2. Hurls each of the 6 snowflakes at Froggy one-by-one; each hit damages
         and sharply chills Froggy (-54 body_temp, so 2 hits trigger Hypothermia!).
      3. Only becomes VULNERABLE once all 6 snowflakes are gone (ice_shield_hp == 0).
      4. ALWAYS channels a partial-screen Cold Beam after taking a hit OR on vulnerable
         timeout, rapidly chilling Froggy inside the beam while regenerating all 6 flakes!
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y - 20, width=38, height=48)
        self.anims = enemy_anims.get("falo", {})
        self.is_boss = True
        self.name = "FALO THE EVIL SNOWMAN"
        self.max_hp = BOSS_MAX_HP_FALO
        self.hp = BOSS_MAX_HP_FALO
        self.ice_shield_max = 6
        self.ice_shield_hp = 6
        self.shield_flash_timer = 0
        self.shield_throw_timer = 32
        self.beam_regen_step = 0
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.facing_right = False
        self.carrot_attached = True
        self.state = "DORMANT"
        self.state_timer = 0
        self.flash_timer = 0
        self.awakened = False
        self.attack_cycle = 0
        self.move_dir = -1.0

    def awaken(self):
        if not self.awakened:
            self.awakened = True
            self.ice_shield_hp = self.ice_shield_max
            self.state = "INTRO"
            self.state_timer = 60

    @property
    def phase(self):
        if self.hp > 56:
            return 1
        elif self.hp > 28:
            return 2
        return 3

    def _deflect_shielded_hit(self, room, audio=None):
        """Clangs harmlessly when Froggy attacks while Falo still has shield snowflakes or is beaming."""
        self.shield_flash_timer = 14
        room.spawn_particle_burst(self.center_x, self.center_y, (135, 240, 255), count=14)
        if room.custom_banner_timer <= 0:
            room.show_banner("SNOWFLAKE SHIELD INVULNERABLE! WAIT FOR ALL 6 FLAKES TO LAUNCH!")
        if audio:
            audio.play_sfx("shield_clang")

    def _start_cold_beam_recharge(self, room, player=None, audio=None):
        """Triggers Falo's partial-screen Cold Beam to chill Froggy and regenerate all 6 snowflakes!"""
        self.state = "COLD_BEAM_RECHARGE"
        self.state_timer = 130  # 34 warning + 96 active chill beam
        self.beam_regen_step = 0
        self.vx = 0.0
        fw = getattr(room, "frost_wind", None)
        if fw is not None:
            band = "LOW"
            if player is not None and player.rect.centery < fw.band_split_y:
                band = "HIGH"
            w_dir = -1.0 if self.center_x >= room.world_width * 0.5 else 1.0
            fw.summon_gale(
                wind_dir=w_dir,
                band_mode=band,
                warning_frames=34,
                gale_frames=96,
                chill_rate=0.52 if self.phase < 3 else 0.62,
            )
            hint = "JUMP / GRAPPLE HIGH OR SEEK A HEAT VENT!" if band == "LOW" else "DROP LOW OR SEEK A HEAT VENT!"
            room.show_banner(f"FALO CHANNELS COLD BEAM TO RECHARGE! ({hint})")
        if audio:
            audio.play_sfx("frost_wind")

    def check_stomp(self, player_rect, player_vy):
        """Allows Mario-style stomping onto Falo's top hat (rebounds harmlessly while shielded, damages when exposed)."""
        if player_vy > 0 and self.alive and self.awakened and self.state != "DORMANT":
            return (player_rect.bottom >= self.rect.top - 4 and
                    player_rect.bottom <= self.rect.top + 14 and
                    player_rect.right > self.rect.left + 4 and
                    player_rect.left < self.rect.right - 4)
        return False

    def _apply_vulnerable_damage(self, dmg, room, p_col, audio=None):
        """Applies direct damage during VULNERABLE and ALWAYS transitions into COLD_BEAM_RECHARGE if Falo survives."""
        self.hp -= dmg
        self.flash_timer = 20
        room.spawn_particle_burst(self.center_x, self.center_y, p_col, count=24)
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=18)
        if self.hp <= 0:
            self._die(room, audio)
        else:
            if audio:
                audio.play_sfx("boss_hit")
            self._start_cold_beam_recharge(room, getattr(room, "active_player_ref", None), audio)

    def take_stomp_damage(self, room, audio=None):
        if self.ice_shield_hp > 0 or self.state != "VULNERABLE":
            self._deflect_shielded_hit(room, audio)
            return
        self._apply_vulnerable_damage(12, room, (240, 245, 255), audio)

    def hit_by_spore_boomerang(self, room, is_red=False):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
        if self.ice_shield_hp > 0 or self.state != "VULNERABLE":
            self._deflect_shielded_hit(room, audio)
            return True
        dmg = 10 if is_red else 8
        p_col = COLOR_BOOMERANG_RED if is_red else (180, 235, 255)
        if is_red:
            room.spawn_particle_burst(self.center_x, self.center_y, (255, 120, 40), count=15)
        self._apply_vulnerable_damage(dmg, room, p_col, audio)
        return True

    def hit_by_tongue_whip(self, room, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        if self.ice_shield_hp > 0 or self.state != "VULNERABLE":
            self._deflect_shielded_hit(room, audio)
            return True
        self._apply_vulnerable_damage(8, room, (255, 220, 80), audio)
        return True

    def hit_by_muhlaser(self, room, charge_ratio, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        if self.ice_shield_hp > 0 or self.state != "VULNERABLE":
            self._deflect_shielded_hit(room, audio)
            return True
        dmg = max(10, int(round(10 + 8 * charge_ratio)))
        self._apply_vulnerable_damage(dmg, room, (95, 250, 255), audio)
        return True

    def _die(self, room, audio=None):
        self.alive = False
        self.ice_shield_hp = 0
        self.state = "DEFEATED"
        room.screen_shake_timer = 65
        if getattr(room, "frost_wind", None) is not None:
            room.frost_wind.calm()
        # Drops the Falo Glacial Core key fragment AND Falo's Heart Relic!
        room.powerups.append(CollectiblePowerup(self.center_x - 18, self.center_y - 12, "KEY_FALO", room.assets))
        room.powerups.append(CollectiblePowerup(self.center_x + 18, self.center_y - 12, "falo_heart", room.assets))
        for _ in range(8):
            rx = self.center_x + random.randint(-24, 24)
            ry = self.center_y + random.randint(-24, 24)
            room.spawn_particle_burst(rx, ry, (240, 250, 255), count=20)
            room.spawn_particle_burst(rx, ry, (120, 215, 255), count=15)
            room.spawn_particle_burst(rx, ry, COLOR_BOSS_GOLD, count=15)
        room.on_boss_defeated(audio=audio, sfx_name="splat")

    def _apply_arena_physics(self, room):
        self.x += self.vx
        self.x = max(56.0, min(float(max(120, room.world_width - self.width - 56)), self.x))
        self.rect.x = int(round(self.x))
        self.vy = min(self.vy + 0.35, 8.5)
        self.y += self.vy
        self.rect.y = int(round(self.y))
        on_ground = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vy > 0:
                    self.rect.bottom = tile.top
                    on_ground = True
                elif self.vy < 0:
                    self.rect.top = tile.bottom
                self.y = float(self.rect.y)
                self.vy = 0.0
        # Fallback clamp above central exit chute if falling near middle gap
        floor_limit = float(max(120, room.world_height - 2 * TILE_SIZE - self.height))
        if self.y > floor_limit:
            self.y = floor_limit
            self.rect.y = int(round(self.y))
            self.vy = 0.0
            on_ground = True
        return on_ground

    def update(self, room):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return

        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.shield_flash_timer > 0:
            self.shield_flash_timer -= 1

        player = room.active_player_ref
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None

        if self.state == "INTRO":
            self.state_timer -= 1
            self.vx = 0.0
            on_ground = self._apply_arena_physics(room)
            if self.anim_timer % 4 == 0:
                room.spawn_particle_burst(self.center_x, self.center_y, (240, 250, 255), count=6)
            if self.state_timer <= 0 or (on_ground and self.state_timer <= 30):
                self.state = "SHIELD_VOLLEY"
                self.shield_throw_timer = 30
                self.ice_shield_hp = self.ice_shield_max
                room.show_banner("FALO RAISES HIS 6-SNOWFLAKE SHIELD! AVOID THE CHILL!")

        elif self.state == "SHIELD_VOLLEY":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            glide_spd = 1.15 if self.phase == 1 else (1.55 if self.phase == 2 else 2.05)
            self.vx = self.move_dir * glide_spd
            on_ground = self._apply_arena_physics(room)
            if self.x <= 60.0:
                self.move_dir = 1.0
            elif self.x >= room.world_width - self.width - 60.0:
                self.move_dir = -1.0
            elif on_ground and self.phase >= 2 and (self.anim_timer % 75 == 0):
                self.vy = -5.6

            self.shield_throw_timer -= 1
            if self.shield_throw_timer <= 0 and self.ice_shield_hp > 0:
                flake_idx = self.ice_shield_hp - 1
                ang = flake_idx * (math.tau / self.ice_shield_max) - self.anim_timer * 0.07
                sx = self.center_x + math.cos(ang) * 32.0
                sy = self.center_y + math.sin(ang) * 34.0
                tx = player.center_x if player is not None else (self.center_x - 160.0)
                ty = player.center_y if player is not None else self.center_y
                dx, dy = tx - sx, ty - sy
                dist = max(1.0, math.hypot(dx, dy))
                spd = 4.3 if self.phase == 1 else (4.9 if self.phase == 2 else 5.6)
                room.boss_projectiles.append(
                    ShieldSnowflakeProjectile(sx, sy, (dx / dist) * spd, (dy / dist) * spd, chill_amount=54.0)
                )
                room.spawn_particle_burst(sx, sy, (185, 245, 255), count=8)
                if audio:
                    audio.play_sfx("spore")
                self.ice_shield_hp -= 1
                self.shield_throw_timer = 36 if self.phase == 1 else (28 if self.phase == 2 else 22)

                if self.ice_shield_hp <= 0:
                    self.state = "VULNERABLE"
                    self.state_timer = 175 if self.phase == 1 else (150 if self.phase == 2 else 125)
                    self.vx = 0.0
                    room.screen_shake_timer = 16
                    room.spawn_particle_burst(self.center_x, self.center_y, (215, 250, 255), count=28)
                    room.show_banner("ALL 6 SNOWFLAKES GONE! FALO IS VULNERABLE — STRIKE NOW!")
                    if audio:
                        audio.play_sfx("ice_shatter")

        elif self.state == "VULNERABLE":
            self.state_timer -= 1
            self.vx *= 0.85
            self._apply_arena_physics(room)
            if self.anim_timer % 10 == 0:
                room.spawn_particle_burst(self.center_x, self.y + 4, (255, 235, 110), count=3)
            if self.state_timer <= 0:
                # Timed out without striking Falo -> immediately cold beams to recharge all 6 snowflakes!
                self._start_cold_beam_recharge(room, player, audio)

        elif self.state == "COLD_BEAM_RECHARGE":
            self.state_timer -= 1
            self.vx = 0.0
            self._apply_arena_physics(room)
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            # Progressively rebuild the 6 orbiting snowflakes during the 96-frame active Cold Beam!
            if 0 < self.state_timer <= 96 and (self.state_timer % 16 == 0) and self.ice_shield_hp < self.ice_shield_max:
                self.ice_shield_hp += 1
                self.shield_flash_timer = 6
                room.spawn_particle_burst(self.center_x, self.center_y, (130, 235, 255), count=10)
            if self.anim_timer % 5 == 0:
                room.spawn_particle_burst(self.center_x, self.y + 12, (165, 240, 255), count=4)
            if self.state_timer <= 0:
                self.ice_shield_hp = self.ice_shield_max
                self.state = "SHIELD_VOLLEY"
                self.shield_throw_timer = 28 if self.phase < 3 else 20

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.x - camera_x)
        sy = int(self.rect.y - camera_y)

        if not self.alive:
            melt_sp = self.anims.get("melt")
            if melt_sp:
                mx = sx + (self.width - melt_sp.get_width()) // 2
                my = sy + (self.height - melt_sp.get_height())
                surface.blit(melt_sp, (mx, my))
            return

        if self.state == "VULNERABLE":
            sp_key = "vulnerable" if "vulnerable" in self.anims else "idle"
        elif self.state in ("SHIELD_VOLLEY", "COLD_BEAM_RECHARGE"):
            sp_key = "throw_1" if ((self.anim_timer // 9) % 2 == 1 and "throw_1" in self.anims) else "throw"
        else:
            sp_key = "idle_1" if ((self.anim_timer // 14) % 2 == 1 and "idle_1" in self.anims) else "idle"
        sprite = self.anims.get(sp_key) or self.anims.get("idle")

        if sprite:
            draw_x = sx + (self.width - sprite.get_width()) // 2
            draw_y = sy + (self.height - sprite.get_height())
            draw_sp = pygame.transform.flip(sprite, True, False) if self.facing_right else sprite
            draw_sprite_with_flash(surface, draw_sp, draw_x, draw_y, self.flash_timer)
        else:
            pygame.draw.circle(surface, (230, 240, 255), (sx + self.width // 2, sy + self.height - 14), 16)
            pygame.draw.circle(surface, (230, 240, 255), (sx + self.width // 2, sy + self.height - 30), 12)
            pygame.draw.circle(surface, (230, 240, 255), (sx + self.width // 2, sy + 10), 9)

        # Draw crystalline Hexagonal Ice Shield & remaining orbiting snowflakes!
        if self.ice_shield_hp > 0:
            cx_s = int(self.center_x - camera_x)
            cy_s = int(self.center_y - camera_y)
            shield_col = (255, 255, 255) if (self.shield_flash_timer > 0 and self.shield_flash_timer % 2 == 0) else (120, 238, 255)
            hex_pts = []
            for k in range(6):
                ang = k * (math.tau / 6.0) + self.anim_timer * 0.04
                hex_pts.append((cx_s + int(math.cos(ang) * 28), cy_s + int(math.sin(ang) * 30)))
            pygame.draw.polygon(surface, shield_col, hex_pts, 2)
            for k in range(self.ice_shield_hp):
                ang = k * (math.tau / self.ice_shield_max) - self.anim_timer * 0.07
                ox = cx_s + int(math.cos(ang) * 32)
                oy = cy_s + int(math.sin(ang) * 34)
                pygame.draw.polygon(surface, (220, 250, 255), [(ox, oy - 5), (ox + 4, oy), (ox, oy + 5), (ox - 4, oy)])
                pygame.draw.circle(surface, (140, 230, 255), (ox, oy), 2)


class SharkToothTorpedo:
    """High-velocity abyssal bone-tooth / hydro-plasma torpedo fired by DEMON SHARK!"""
    def __init__(self, x, y, vx, vy, enraged=False):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.enraged = enraged
        self.radius = 7
        self.age = 0
        self.max_age = 160
        self.alive = True

    @property
    def rect(self):
        return pygame.Rect(int(self.x - 6), int(self.y - 6), 12, 12)

    def update(self, room):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        if self.age >= self.max_age or room.is_point_inside_solid(self.x, self.y):
            self.alive = False
            room.spawn_particle_burst(self.x, self.y, (95, 245, 255), count=6)

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        col = (255, 65, 95) if self.enraged else (75, 240, 255)
        pygame.draw.circle(surface, col, (sx, sy), self.radius)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), 3)


class AbyssalVortex:
    """Swirling underwater whirlpool summoned by Demon Shark that creates intense suction
    and hydrodynamic drag, making swimming noticeably harder inside its radius."""
    def __init__(self, x, y, radius=124.0, lifetime=225, clockwise=1, enraged=False):
        self.x = float(x)
        self.y = float(y)
        self.radius = float(radius)
        self.lifetime = int(lifetime)
        self.age = 0
        self.clockwise = 1 if clockwise >= 0 else -1
        self.enraged = bool(enraged)
        self.alive = True

    def apply_to_player(self, player):
        if not self.alive or not getattr(player, "in_water", False):
            return False
        dx = self.x - player.center_x
        dy = self.y - player.center_y
        dist = math.hypot(dx, dy)
        if dist >= self.radius or dist < 1e-4:
            return False
        falloff = max(0.0, min(1.0, 1.0 - (dist / self.radius)))
        nx = dx / dist
        ny = dy / dist
        # Tangential whirlpool spin + inward suction
        tx = -ny * self.clockwise
        ty = nx * self.clockwise
        pull = (0.36 + 0.14 * falloff) * (1.22 if self.enraged else 1.0)
        spin = (0.34 + 0.16 * falloff) * (1.2 if self.enraged else 1.0)
        # Viscous turbulence damping reduces player swim acceleration inside the vortex
        drag = max(0.74, 0.90 - 0.14 * falloff)
        player.vx = max(-4.9, min(4.9, player.vx * drag + nx * pull + tx * spin))
        player.vy = max(-4.4, min(4.4, player.vy * drag + ny * pull + ty * spin))
        return True

    def update(self, room):
        self.age += 1
        if self.age >= self.lifetime:
            self.alive = False
            return
        if self.age % 8 == 0:
            ang = self.age * 0.25 * self.clockwise
            rx = self.x + math.cos(ang) * (self.radius * 0.55)
            ry = self.y + math.sin(ang) * (self.radius * 0.55)
            col = (255, 85, 115) if self.enraged else (110, 245, 255)
            room.spawn_particle_burst(rx, ry, col, count=2)

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        fade = min(1.0, self.age / 16.0) * min(1.0, (self.lifetime - self.age) / 24.0)
        if fade <= 0.05:
            return
        r_max = int(self.radius)
        outer_col = (255, 75, 110) if self.enraged else (70, 225, 255)
        inner_col = (255, 190, 210) if self.enraged else (210, 250, 255)
        if assets and ("crimson" if self.enraged else "cyan") in assets.lights:
            lt = assets.lights["crimson" if self.enraged else "cyan"]
            surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        for ring_i in range(3):
            rr = max(12, int((r_max * (0.35 + ring_i * 0.30)) * (0.88 + 0.12 * math.sin(self.age * 0.14 + ring_i))))
            pygame.draw.circle(surface, outer_col, (sx, sy), rr, 1)
        for arm in range(3):
            base_ang = arm * (math.tau / 3.0) + self.age * 0.12 * self.clockwise
            pts = []
            for step in range(8):
                frac = step / 7.0
                rad = 10.0 + frac * (r_max * 0.88)
                ang = base_ang - frac * 1.9 * self.clockwise
                pts.append((int(sx + math.cos(ang) * rad), int(sy + math.sin(ang) * rad * 0.85)))
            pygame.draw.lines(surface, inner_col, False, pts, 2)
        pygame.draw.circle(surface, inner_col, (sx, sy), 6)


class DemonSharkBoss(BaseEnemy):
    """
    Chapter 8D: Colossal Swimming Area Boss: DEMON SHARK!
    The toughest boss in Froggy's adventure (85 HP), lurking in the Abyssal Trench
    and added as the final Stage 5 boss in Boss Rush mode!

    Key Mechanics:
      - Unstompable Abyssal Apex Predator: Cannot be stomped on his head in water;
        touching his dorsal fins or body deals contact damage.
      - Abyssal Vortex Summon: Conjures swirling underwater whirlpools that pull
        and resist Froggy's swim movement inside the vortex area.
      - WEAK TO CHARGED MUHLASER SHOTS: Blasting Demon Shark with a charged
        Muhlaser frogbeam sears through his armored hide, dealing massive bonus
        damage and stunning him into DAZED!
      - Hydro-Torpedo Charge & Current Surge: Rockets across the trench until
        crashing into a wall or solid obstacle, generating underwater surges.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=84, height=52)
        self.anims = enemy_anims.get("shark", {})
        self.is_boss = True
        self.name = "DEMON SHARK"
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.max_hp = BOSS_MAX_HP_SHARK
        self.hp = BOSS_MAX_HP_SHARK
        self.awakened = False
        self.state = "DORMANT"
        self.state_timer = 0
        self.anim_timer = 0
        self.flash_timer = 0
        self.facing_right = False
        self.attack_cycle = 0
        self.current_surge_dir = 0.0  # Extra room-wide current push during surges!

    def awaken(self):
        if not self.awakened:
            self.awakened = True
            self.state = "ABYSS_PROWL"
            self.state_timer = 65

    @property
    def phase(self):
        if self.hp <= self.max_hp * 0.32:
            return 3
        elif self.hp <= self.max_hp * 0.65:
            return 2
        return 1

    def check_stomp(self, player_rect, player_vy):
        """Demon Shark is never vulnerable to head-stomping in water."""
        return False

    def take_stomp_damage(self, room, audio=None):
        self.hp -= 5
        self.flash_timer = 22
        room.spawn_particle_burst(self.center_x, self.y + 4, COLOR_BOSS_GOLD, count=26)
        if self.hp <= 0:
            self._die(room, audio)
        else:
            if audio:
                audio.play_sfx("boss_hit")

    def hit_by_spore_boomerang(self, room, is_red=False):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
        # Demon Shark's armored hide resists uncharged boomerangs (only 1-2 chip dmg unless DAZED)
        dmg = (4 if is_red else 2) if self.state == "DAZED" else (2 if is_red else 1)
        self.hp -= dmg
        self.flash_timer = 12
        room.spawn_particle_burst(self.center_x, self.center_y, (180, 220, 255), count=12)
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("shield_clang" if self.state != "DAZED" else "boss_hit")
        return True

    def hit_by_tongue_whip(self, room, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        dmg = 3 if self.state == "DAZED" else 1
        self.hp -= dmg
        self.flash_timer = 12
        room.spawn_particle_burst(self.center_x, self.center_y, (255, 220, 90), count=14)
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("shield_clang" if self.state != "DAZED" else "boss_hit")
        return True

    def hit_by_muhlaser(self, room, charge_ratio, audio=None):
        """
        DEMON SHARK'S PRIMARY WEAKNESS:
        Charged Muhlaser shots sear right through his abyssal scales for balanced
        bonus damage (up to 12 HP on full charge) and stun him into DAZED!
        """
        if not self.alive or not self.awakened:
            return False
        if charge_ratio >= 0.25:
            dmg = max(5, int(round(5 + 7 * charge_ratio)))
            self.state = "DAZED"
            self.state_timer = 90
            self.vx = 0.0
            self.vy = 0.0
            self.current_surge_dir = 0.0
            room.screen_shake_timer = 24
            room.spawn_particle_burst(self.center_x, self.center_y, (95, 250, 255), count=36)
            room.spawn_particle_burst(self.center_x, self.center_y, (255, 85, 215), count=24)
        else:
            dmg = 1
            room.spawn_particle_burst(self.center_x, self.center_y, (95, 250, 255), count=16)

        self.hp -= dmg
        self.flash_timer = 26
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")
        return True

    def _die(self, room, audio=None):
        self.alive = False
        self.current_surge_dir = 0.0
        room.screen_shake_timer = 65
        # Conquering the Abyssal Demon Shark drops the Abyssal Pearl Relic!
        room.powerups.append(CollectiblePowerup(self.center_x, self.center_y - 12, "abyssal_pearl", room.assets))
        for _ in range(9):
            rx = self.center_x + random.randint(-34, 34)
            ry = self.center_y + random.randint(-24, 24)
            room.spawn_particle_burst(rx, ry, (75, 245, 255), count=24)
            room.spawn_particle_burst(rx, ry, (255, 65, 95), count=22)
            room.spawn_particle_burst(rx, ry, COLOR_BOSS_GOLD, count=18)
        room.on_boss_defeated(audio=audio, sfx_name="boss_roar")

    def update(self, room):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return

        self.anim_timer += 1
        self.state_timer -= 1
        if self.flash_timer > 0:
            self.flash_timer -= 1

        player = room.active_player_ref
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None

        if self.state == "ABYSS_PROWL":
            self.current_surge_dir = 0.0
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            spd_mult = 1.0 + (self.phase - 1) * 0.35
            target_x = self.home_x + math.sin(self.anim_timer * 0.032 * spd_mult) * 145.0
            target_y = self.home_y + math.sin(self.anim_timer * 0.064 * spd_mult) * 55.0
            min_x = 32.0
            max_x = float(max(220, room.world_width - self.width - 32))
            min_y = 24.0
            max_y = float(max(120, room.world_height - self.height - 24))
            next_x = max(min_x, min(max_x, self.x + (target_x - self.x) * 0.08))
            next_y = max(min_y, min(max_y, self.y + (target_y - self.y) * 0.08))
            probe_x = pygame.Rect(int(round(next_x)), int(round(self.y)), self.width, self.height)
            if not room.rect_collides_with_solid(probe_x.inflate(-4, -4)):
                self.x = next_x
            else:
                steer_up = max(min_y, self.y - 2.0)
                up_rect = pygame.Rect(int(round(self.x)), int(round(steer_up)), self.width, self.height)
                if not room.rect_collides_with_solid(up_rect.inflate(-4, -4)):
                    self.y = steer_up
                else:
                    steer_dn = min(max_y, self.y + 2.0)
                    dn_rect = pygame.Rect(int(round(self.x)), int(round(steer_dn)), self.width, self.height)
                    if not room.rect_collides_with_solid(dn_rect.inflate(-4, -4)):
                        self.y = steer_dn
            probe_y = pygame.Rect(int(round(self.x)), int(round(next_y)), self.width, self.height)
            if not room.rect_collides_with_solid(probe_y.inflate(-4, -4)):
                self.y = next_y
            self.rect.topleft = (int(round(self.x)), int(round(self.y)))

            if self.state_timer <= 0:
                self.attack_cycle += 1
                if self.attack_cycle % 2 == 1:
                    self.state = "TORPEDO_WINDUP"
                    self.state_timer = 32 if self.phase < 3 else 22
                    if self.phase >= 2 and len(getattr(room, "abyssal_vortices", [])) < 1:
                        self._summon_vortex(room, player, audio)
                    if audio:
                        audio.play_sfx("boss_roar")
                else:
                    self.state = "MAELSTROM_BARRAGE"
                    self.state_timer = 70 if self.phase < 3 else 55
                    self._summon_vortex(room, player, audio)

        elif self.state == "TORPEDO_WINDUP":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
                next_y = self.y + (player.center_y - self.center_y) * 0.09
                min_y = 24.0
                max_y = float(max(120, room.world_height - self.height - 24))
                next_y = max(min_y, min(max_y, next_y))
                probe = pygame.Rect(int(round(self.x)), int(round(next_y)), self.width, self.height)
                if not room.rect_collides_with_solid(probe.inflate(-4, -4)):
                    self.y = next_y
                self.rect.y = int(round(self.y))
            if self.anim_timer % 3 == 0:
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 65, 95), count=5)
            if self.state_timer <= 0:
                self.state = "TORPEDO_CHARGE"
                self.state_timer = 115
                dash_spd = 7.4 if self.phase == 1 else (8.4 if self.phase == 2 else 9.4)
                self.vx = dash_spd if self.facing_right else -dash_spd
                self.current_surge_dir = 1.0 if self.facing_right else -1.0

        elif self.state == "TORPEDO_CHARGE":
            self.x += self.vx
            self.rect.x = int(round(self.x))
            if self.anim_timer % 2 == 0:
                room.spawn_particle_burst(self.center_x, self.center_y, (85, 245, 255), count=5)

            min_x = 32.0
            max_x = float(max(220, room.world_width - self.width - 32))
            hit_wall = False
            if self.x <= min_x:
                self.x = min_x
                hit_wall = True
            elif self.x >= max_x:
                self.x = max_x
                hit_wall = True
            elif room.rect_collides_with_solid(self.rect.inflate(-6, -6)):
                self.x -= self.vx
                hit_wall = True
            self.rect.x = int(round(self.x))

            if hit_wall:
                # Only stuns when smashing into a wall or solid reef obstacle!
                self.vx = 0.0
                self.current_surge_dir = 0.0
                room.screen_shake_timer = 26
                if audio:
                    audio.play_sfx("toad_wall_crash")
                self.state = "DAZED"
                self.state_timer = 85 if self.phase == 1 else (70 if self.phase == 2 else 55)
            elif self.state_timer <= 0:
                # Open-water charge finishes smoothly without self-stunning
                self.vx *= 0.4
                self.current_surge_dir = 0.0
                self.state = "ABYSS_PROWL"
                self.state_timer = 35 if self.phase < 3 else 22

        elif self.state == "MAELSTROM_BARRAGE":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            # Generate an abyssal vortex current pushing Froggy while firing torpedoes!
            self.current_surge_dir = -1.0 if self.facing_right else 1.0
            if self.state_timer in (55, 35, 15) and player is not None:
                dx = player.center_x - self.center_x
                dy = player.center_y - self.center_y
                base_ang = math.atan2(dy, dx)
                spread = [-0.26, 0.0, 0.26] if self.phase >= 2 else [-0.15, 0.15]
                spd = 4.2 if self.phase < 3 else 5.0
                for off in spread:
                    ang = base_ang + off
                    room.boss_projectiles.append(
                        SharkToothTorpedo(self.center_x, self.center_y, math.cos(ang) * spd, math.sin(ang) * spd, enraged=(self.phase == 3))
                    )
            if self.state_timer <= 0:
                self.current_surge_dir = 0.0
                self.state = "ABYSS_PROWL"
                self.state_timer = 60 if self.phase == 1 else 42

        elif self.state == "DAZED":
            self.current_surge_dir = 0.0
            self.vx *= 0.8
            self.vy *= 0.8
            if self.state_timer <= 0:
                self.state = "ABYSS_PROWL"
                self.state_timer = 50 if self.phase < 3 else 35

    def _summon_vortex(self, room, player=None, audio=None):
        """Summons swirling underwater Abyssal Vortex zones that impede swimming."""
        vortices = getattr(room, "abyssal_vortices", None)
        if vortices is None:
            room.abyssal_vortices = []
            vortices = room.abyssal_vortices
        want = 2 if self.phase == 3 else 1
        max_keep = 3 if self.phase == 3 else 2
        if len(vortices) >= max_keep:
            del vortices[:len(vortices) - max_keep + 1]
        for idx in range(want):
            if idx == 0 and player is not None:
                vx_x = 0.55 * player.center_x + 0.45 * self.center_x
                vx_y = 0.55 * player.center_y + 0.45 * self.center_y
            else:
                vx_x = random.uniform(130.0, max(180.0, room.world_width - 130.0))
                vx_y = random.uniform(110.0, max(150.0, room.world_height - 90.0))
            vx_x = max(84.0, min(max(120.0, room.world_width - 84.0), vx_x))
            vx_y = max(84.0, min(max(120.0, room.world_height - 76.0), vx_y))
            vortices.append(
                AbyssalVortex(
                    vx_x, vx_y,
                    radius=128.0 if self.phase == 3 else 118.0,
                    lifetime=235 if self.phase >= 2 else 195,
                    clockwise=1 if (len(vortices) + idx) % 2 == 0 else -1,
                    enraged=(self.phase == 3),
                )
            )
            room.spawn_particle_burst(vx_x, vx_y, (95, 245, 255), count=18)
        if audio:
            audio.play_sfx("splash")

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive or not self.awakened:
            return
        sx = int(self.rect.x - 6 - camera_x)
        sy = int(self.rect.y - 6 - camera_y)
        cx_s = int(self.center_x - camera_x)
        cy_s = int(self.center_y - camera_y)

        if assets:
            l_key = "cyan" if self.state == "DAZED" else ("crimson" if self.phase >= 2 else "magenta")
            lt = assets.lights.get(l_key)
            if lt:
                surface.blit(lt, (cx_s - lt.get_width() // 2, cy_s - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        if self.state in ("TORPEDO_WINDUP", "TORPEDO_CHARGE"):
            sp_key = "enraged" if (self.phase == 3 and "enraged" in self.anims) else "charge"
        elif self.state == "MAELSTROM_BARRAGE":
            firing_burst = any(abs(self.state_timer - t_mark) <= 4 for t_mark in (55, 35, 15))
            if firing_burst:
                sp_key = "enraged" if (self.phase == 3 and "enraged" in self.anims) else "charge"
            else:
                sp_key = "roar" if "roar" in self.anims else "charge"
        elif self.state == "DAZED":
            sp_key = "dazed"
        elif self.phase == 3:
            sp_key = "enraged" if "enraged" in self.anims else "charge"
        else:
            sp_key = "idle" if (self.anim_timer // 12) % 2 == 0 else "idle_1"

        sprite = self.anims.get(sp_key) or self.anims.get("idle")
        if sprite:
            draw_x = int(self.x - camera_x) + (self.width - sprite.get_width()) // 2
            draw_y = int(self.y - camera_y) + (self.height - sprite.get_height()) // 2
            draw_sp = pygame.transform.flip(sprite, True, False) if self.facing_right else sprite
            draw_sprite_with_flash(surface, draw_sp, draw_x, draw_y, self.flash_timer)
        else:
            pygame.draw.ellipse(surface, (55, 85, 135), (sx, sy, self.width, self.height))


class SkyLightningBolt:
    """Crisp high-velocity golden-cyan lightning feather projectile fired by Tempest Roc."""
    def __init__(self, x, y, vx, vy, enraged=False):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.enraged = enraged
        self.is_damaging = True
        self.destroy_on_hit = True
        self.width = 14
        self.height = 14
        self.rect = pygame.Rect(int(x - 7), int(y - 7), 14, 14)
        self.age = 0
        self.alive = True

    def update(self, room=None):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        self.rect.center = (int(round(self.x)), int(round(self.y)))
        if self.age > 240:
            self.alive = False
            return
        if room is not None:
            if (
                self.x < 0 or self.x > room.world_width or
                self.y < 0 or self.y > room.world_height or
                room.rect_collides_with_solid(self.rect)
            ):
                self.alive = False

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        cx = int(round(self.x - camera_x))
        cy = int(round(self.y - camera_y))
        outer = (255, 95, 110) if self.enraged else (90, 235, 255)
        inner = (255, 235, 110) if not self.enraged else (255, 240, 210)
        pts = [(cx, cy - 8), (cx + 5, cy - 1), (cx + 1, cy - 1), (cx + 4, cy + 8), (cx - 4, cy + 1), (cx - 1, cy + 1)]
        pygame.draw.polygon(surface, outer, pts)
        pygame.draw.circle(surface, inner, (cx, cy), 3)


class TempestRocBoss(BaseEnemy):
    """
    Level 2 Sky Colossus ('K' in l2_sky_sanctum):
    3-Phase Aerial Storm Raptor with figure-8 Cloud Soar, diagonal Gale Swoops,
    Thunder Feather Volleys, and Boomerang-parry -> Dazed stomp/whip punish!
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims=None):
        super().__init__(spawn_x, spawn_y, 72, 58)
        self.is_boss = True
        self.name = "TEMPEST ROC"
        self.anims = enemy_anims.get("roc", {}) if enemy_anims else {}
        self.hp = BOSS_MAX_HP_ROC
        self.max_hp = BOSS_MAX_HP_ROC
        self.awakened = False
        self.state = "DORMANT"
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.state_timer = 65
        self.flight_timer = 0.0
        self.attack_cycle = 0
        self.dive_vx = 0.0
        self.dive_vy = 0.0
        self.facing_right = False

    @property
    def phase(self):
        if self.hp > 54:
            return 1
        elif self.hp > 27:
            return 2
        return 3

    def awaken(self):
        if self.state == "DORMANT":
            self.awakened = True
            self.state = "CLOUD_SOAR"
            self.state_timer = 65

    def hit_by_spore_boomerang(self, room, is_red=False):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        dmg = 4 if is_red else 2
        self.hp -= dmg
        self.flash_timer = 14
        room.spawn_particle_burst(self.center_x, self.center_y, (110, 240, 255), count=14)
        if self.state in ("GALE_SWOOP_WINDUP", "GALE_SWOOP"):
            self.state = "DAZED"
            self.state_timer = 95
            self.vx = 0.0
            self.vy = 1.0
            room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=20)
        if self.hp <= 0:
            self._die(room)
        return True

    def check_stomp(self, player_rect, player_vy):
        if self.alive and self.awakened and self.state != "DORMANT" and player_vy > 0:
            stomp_zone = pygame.Rect(int(self.x + 8), int(self.y - 6), self.width - 16, 18)
            return player_rect.colliderect(stomp_zone)
        return False

    def take_stomp_damage(self, room, audio=None):
        dmg = 8 if self.state == "DAZED" else 4
        self.hp -= dmg
        self.flash_timer = 20
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=24)
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")

    def hit_by_tongue_whip(self, room, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        dmg = 5 if self.state == "DAZED" else 2
        self.hp -= dmg
        self.flash_timer = 16
        room.spawn_particle_burst(self.center_x, self.center_y, COLOR_TONGUE_PINK, count=14)
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")
        return True

    def hit_by_muhlaser(self, room, charge_ratio, audio=None):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return False
        dmg = max(3, int(round(3 + 9 * charge_ratio)))
        self.hp -= dmg
        self.flash_timer = 24
        room.spawn_particle_burst(self.center_x, self.center_y, (95, 250, 255), count=22)
        if charge_ratio >= 0.45 and self.state != "DAZED":
            self.state = "DAZED"
            self.state_timer = 90
            self.vx = 0.0
            self.vy = 0.0
        if self.hp <= 0:
            self._die(room, audio)
        elif audio:
            audio.play_sfx("boss_hit")
        return True

    def _die(self, room, audio=None):
        self.alive = False
        room.screen_shake_timer = 60
        for _ in range(7):
            rx = self.center_x + random.randint(-30, 30)
            ry = self.center_y + random.randint(-22, 22)
            room.spawn_particle_burst(rx, ry, COLOR_BOSS_GOLD, count=24)
            room.spawn_particle_burst(rx, ry, (110, 240, 255), count=20)
        room.on_boss_defeated(audio=audio, sfx_name="boss_roar")

    def update(self, room):
        if not self.alive or not self.awakened or self.state == "DORMANT":
            return
        self.anim_timer += 1
        self.state_timer -= 1
        if self.flash_timer > 0:
            self.flash_timer -= 1

        player = room.active_player_ref
        audio = getattr(room.world_manager, "audio", None) if hasattr(room, "world_manager") else None
        min_x = 24.0
        max_x = float(max(180, room.world_width - self.width - 24))
        min_y = 24.0
        max_y = float(max(120, room.world_height - self.height - 24))

        if self.state == "CLOUD_SOAR":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            spd_mult = 1.0 + (self.phase - 1) * 0.32
            self.flight_timer += 0.036 * spd_mult
            anchor_x = max(min_x + 40.0, min(max_x - 40.0, room.world_width * 0.5 - self.width * 0.5))
            target_x = anchor_x + math.sin(self.flight_timer) * 185.0
            target_y = (self.home_y - 24.0) + math.sin(self.flight_timer * 2.0) * 44.0
            next_x = max(min_x, min(max_x, self.x + (target_x - self.x) * 0.11))
            next_y = max(min_y, min(max_y, self.y + (target_y - self.y) * 0.11))
            probe_x = pygame.Rect(int(round(next_x)), int(round(self.y)), self.width, self.height)
            if not room.rect_collides_with_solid(probe_x.inflate(-4, -4)):
                self.x = next_x
            probe_y = pygame.Rect(int(round(self.x)), int(round(next_y)), self.width, self.height)
            if not room.rect_collides_with_solid(probe_y.inflate(-4, -4)):
                self.y = next_y
            else:
                self.y = max(min_y, self.y - 1.5)
            self.rect.topleft = (int(round(self.x)), int(round(self.y)))

            if self.state_timer <= 0:
                self.attack_cycle += 1
                if self.attack_cycle % 2 == 1:
                    self.state = "GALE_SWOOP_WINDUP"
                    self.state_timer = 26 if self.phase < 3 else 18
                    if audio:
                        audio.play_sfx("boss_roar")
                else:
                    self.state = "THUNDER_FEATHER_VOLLEY"
                    self.state_timer = 64 if self.phase < 3 else 50

        elif self.state == "GALE_SWOOP_WINDUP":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            self.rect.x = int(round(self.x)) + random.randint(-2, 2)
            if self.state_timer <= 0:
                if player is not None:
                    dx = player.center_x - self.center_x
                    dy = player.center_y - self.center_y
                    dist = max(1.0, math.hypot(dx, dy))
                    spd = 6.8 if self.phase == 1 else (7.8 if self.phase == 2 else 8.8)
                    self.dive_vx = (dx / dist) * spd
                    self.dive_vy = (dy / dist) * spd
                else:
                    self.dive_vx = -6.0
                    self.dive_vy = 3.0
                self.state = "GALE_SWOOP"
                self.state_timer = 55

        elif self.state == "GALE_SWOOP":
            self.x += self.dive_vx
            self.y += self.dive_vy
            self.rect.topleft = (int(round(self.x)), int(round(self.y)))
            hit_solid = (
                self.x <= min_x or self.x >= max_x or
                self.y <= min_y or self.y >= max_y or
                room.rect_collides_with_solid(self.rect.inflate(-6, -6))
            )
            if hit_solid:
                self.x = max(min_x, min(max_x, self.x - self.dive_vx))
                self.y = max(min_y, min(max_y, self.y - self.dive_vy))
                self.rect.topleft = (int(round(self.x)), int(round(self.y)))
                room.screen_shake_timer = 20
                room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=18)
                self.state = "DAZED"
                self.state_timer = 75 if self.phase == 1 else (62 if self.phase == 2 else 48)
            elif self.state_timer <= 0:
                self.state = "CLOUD_SOAR"
                self.state_timer = 45 if self.phase < 3 else 30

        elif self.state == "THUNDER_FEATHER_VOLLEY":
            if player is not None:
                self.facing_right = (player.center_x > self.center_x)
            if self.state_timer in (52, 34, 16) and player is not None:
                dx = player.center_x - self.center_x
                dy = player.center_y - self.center_y
                base_ang = math.atan2(dy, dx)
                spread = (-0.28, 0.0, 0.28) if self.phase >= 2 else (-0.16, 0.16)
                spd = 4.4 if self.phase < 3 else 5.3
                for off in spread:
                    ang = base_ang + off
                    room.boss_projectiles.append(
                        SkyLightningBolt(self.center_x, self.center_y, math.cos(ang) * spd, math.sin(ang) * spd, enraged=(self.phase == 3))
                    )
                if audio:
                    audio.play_sfx("spore")
            if self.state_timer <= 0:
                self.state = "CLOUD_SOAR"
                self.state_timer = 55 if self.phase == 1 else 38

        elif self.state == "DAZED":
            self.vx *= 0.8
            self.vy *= 0.8
            if self.state_timer <= 0:
                self.state = "CLOUD_SOAR"
                self.state_timer = 50 if self.phase < 3 else 35

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        if self.state == "DAZED":
            sp_key = "dazed"
        elif self.state in ("GALE_SWOOP_WINDUP", "GALE_SWOOP"):
            sp_key = "enraged" if self.phase == 3 else "swoop"
        elif self.state == "THUNDER_FEATHER_VOLLEY":
            sp_key = "roar"
        elif self.phase == 3:
            sp_key = "enraged"
        else:
            sp_key = "idle" if (self.anim_timer // 11) % 2 == 0 else "idle_1"

        sprite = self.anims.get(sp_key) or self.anims.get("idle")
        if sprite:
            draw_x = int(self.x - camera_x) + (self.width - sprite.get_width()) // 2
            draw_y = int(self.y - camera_y) + (self.height - sprite.get_height()) // 2
            draw_sp = pygame.transform.flip(sprite, True, False) if self.facing_right else sprite
            draw_sprite_with_flash(surface, draw_sp, draw_x, draw_y, self.flash_timer)
        else:
            sx = int(self.rect.x - camera_x)
            sy = int(self.rect.y - camera_y)
            pygame.draw.ellipse(surface, (65, 115, 200), (sx, sy, self.width, self.height))

