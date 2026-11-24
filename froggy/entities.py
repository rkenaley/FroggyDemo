"""
Froggy 16-Bit Metroidvania — Regular Enemies, Ambient Props, Weapons & Friendly NPCs.
"""

from .constants import (
    math, random, pygame, np, HAS_NUMPY,
    TILE_SIZE, INTERNAL_WIDTH, INTERNAL_HEIGHT,
    GRAVITY, MAX_FALL_SPEED, MUHLASER_MAX_CHARGE,
    ENEMY_STUN_FRAMES, PLAYER_MAX_HP,
    COLOR_SPORE_CYAN, COLOR_BOOMERANG_RED, COLOR_BOSS_GOLD, COLOR_BOSS_CORE,
    create_silhouette_flash, draw_sprite_with_flash, _get_overlay_surface,
)


class HangingVine:
    def __init__(self, x, y, num_segments=6, sinister=False):
        self.anchor_x = float(x)
        self.anchor_y = float(y)
        self.num_segments = num_segments
        self.seg_len = 8.0
        self.angle = random.uniform(-0.08, 0.08)
        self.angular_vel = 0.0
        self.phase_offset = random.uniform(0.0, math.tau)
        self.sinister = sinister

    def update(self, player, pulse_timer):
        # Gentle ambient breeze + spring restoring force toward vertical (0 radians)
        wind = math.sin(pulse_timer * 0.04 + self.phase_offset) * 0.0012
        spring = -0.018 * self.angle
        self.angular_vel = (self.angular_vel + spring + wind) * 0.96
        self.angle += self.angular_vel

        # Check if Froggy brushes against the vine
        if player is not None:
            vine_h = self.num_segments * self.seg_len
            if (abs(player.center_x - self.anchor_x) < 12 and
                    self.anchor_y <= player.center_y <= self.anchor_y + vine_h):
                self.angular_vel += np.clip(player.vx * 0.012, -0.06, 0.06) if HAS_NUMPY else (player.vx * 0.01)

    def draw(self, surface, camera_x, camera_y):
        sx = self.anchor_x - camera_x
        sy = self.anchor_y - camera_y
        if sx < -32 or sx > INTERNAL_WIDTH + 32 or sy > INTERNAL_HEIGHT + 32:
            return

        col_main = (145, 32, 65) if self.sinister else (46, 152, 64)
        col_leaf = (225, 65, 105) if self.sinister else (112, 225, 92)

        curr_x, curr_y = sx, sy
        for i in range(1, self.num_segments + 1):
            # Lower segments bend slightly more for a whip-like curve
            seg_angle = self.angle * (1.0 + i * 0.18)
            next_x = curr_x + math.sin(seg_angle) * self.seg_len
            next_y = curr_y + math.cos(seg_angle) * self.seg_len
            pygame.draw.line(surface, col_main, (int(curr_x), int(curr_y)), (int(next_x), int(next_y)), 2)
            if i % 2 == 1:
                leaf_dx = 3 if (i % 4 == 1) else -3
                pygame.draw.circle(surface, col_leaf, (int(next_x + leaf_dx), int(next_y)), 2)
            curr_x, curr_y = next_x, next_y


class FireflySpore:
    def __init__(self, world_w, world_h, sinister=False):
        self.x = random.uniform(24, max(64, world_w - 24))
        self.y = random.uniform(24, max(64, world_h - 24))
        self.base_x = self.x
        self.base_y = self.y
        self.phase = random.uniform(0.0, math.tau)
        self.speed = random.uniform(0.02, 0.045)
        self.sinister = sinister
        if sinister:
            self.color = random.choice([(255, 75, 120), (210, 95, 255), (255, 190, 70)])
            self.light_key = "crimson" if self.color[0] > 230 else "magenta"
        else:
            self.color = random.choice([(130, 255, 235), (165, 255, 120), (255, 235, 110)])
            self.light_key = "cyan" if self.color[2] > 200 else "emerald"

    def update(self, pulse_timer):
        t = pulse_timer * self.speed + self.phase
        self.x = self.base_x + math.sin(t) * 18.0
        self.y = self.base_y + math.cos(t * 0.8) * 12.0

    def draw(self, surface, camera_x, camera_y, assets, pulse_timer):
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        if -32 <= sx <= INTERNAL_WIDTH + 32 and -32 <= sy <= INTERNAL_HEIGHT + 32:
            # Soft additive glow halo
            light_tex = assets.lights.get(self.light_key)
            if light_tex and (int(self.phase * 10) + pulse_timer) % 2 == 0:
                lw, lh = light_tex.get_size()
                surface.blit(light_tex, (sx - lw // 2, sy - lh // 2), special_flags=pygame.BLEND_RGB_ADD)
            pygame.draw.circle(surface, self.color, (sx, sy), 2)
            pygame.draw.circle(surface, (255, 255, 255), (sx, sy), 1)


class Particle:
    def __init__(self, x, y, vx, vy, color, lifetime, radius=2.0):
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.color = color
        self.lifetime = lifetime
        self.radius = float(radius)
        self.age = 0

    def update(self):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.14

    def draw(self, surface, camera_x, camera_y):
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        size = int(max(1, round(self.radius * max(0.2, (self.lifetime - self.age) / self.lifetime))))
        if size <= 1:
            surface.set_at((sx, sy), self.color)
        else:
            pygame.draw.circle(surface, self.color, (sx, sy), size)


class SporeBoomerang:
    """
    Froggy's Special Weapon (R Button):
    Launches a glowing bioluminescent spore along the 8-way D-Pad aim
    vector, then decelerates and accelerates backward to return like a boomerang!
    
    When upgraded with the Red Spore Boomerang Relic (vanquishing the Mantis):
      - Fires up to 4 simultaneous boomerangs
      - Flies with increased speed (8.2 px/frame) and extended range (175 frames)
      - Crimson trail and piercing force that damages bosses and shatters armor!
    """
    def __init__(self, x, y, dir_x, dir_y, is_red=False):
        self.x = float(x)
        self.y = float(y)
        self.is_red = is_red
        speed = 8.2 if is_red else 6.6
        self.vx = dir_x * speed
        self.vy = dir_y * speed
        accel = 0.08 if is_red else 0.14
        self.return_ax = -dir_x * accel
        self.return_ay = -dir_y * accel
        self.age = 0
        self.max_age = 175 if is_red else 115
        self.radius = 6 if is_red else 5
        self.alive = True
        self.hit_enemies = set()

    def update(self, room, audio=None):
        self.age += 1
        self.vx += self.return_ax
        self.vy += self.return_ay

        # Sub-step movement so Spore Boomerang cannot tunnel or penetrate solid blocks/ledges!
        steps = max(1, int(math.ceil(max(abs(self.vx), abs(self.vy)) / 4.0)))
        step_dx = self.vx / steps
        step_dy = self.vy / steps
        p_col = COLOR_BOOMERANG_RED if self.is_red else COLOR_SPORE_CYAN
        for _ in range(steps):
            self.x += step_dx
            self.y += step_dy
            if getattr(room, "horizontal_wrap", False) and room.world_width > 0:
                if self.x < 0.0:
                    self.x += room.world_width
                elif self.x >= room.world_width:
                    self.x -= room.world_width
            solid_core = pygame.Rect(int(self.x - 3), int(self.y - 3), 6, 6)
            if room.rect_collides_with_solid(solid_core):
                room.spawn_particle_burst(self.x, self.y, p_col, count=8)
                if audio:
                    audio.play_sfx("stun")
                self.alive = False
                return

        # Trail particles
        if self.age % 4 == 0:
            room.spawn_particle_burst(self.x, self.y, p_col, count=2)

        hit_box = pygame.Rect(int(self.x - 7), int(self.y - 7), 14, 14)

        for enemy in room.enemies:
            if enemy.alive and enemy.state not in ("YANKED",) and not enemy.is_boss and id(enemy) not in self.hit_enemies and enemy.rect.colliderect(hit_box):
                self.hit_enemies.add(id(enemy))
                if hasattr(enemy, "hit_by_spore_boomerang"):
                    enemy.hit_by_spore_boomerang(room)
                else:
                    enemy.stun(knockback_dir_x=(1.0 if self.vx >= 0 else -1.0))
                p_col = COLOR_BOOMERANG_RED if self.is_red else COLOR_SPORE_CYAN
                room.spawn_particle_burst(enemy.center_x, enemy.center_y, p_col, count=10)
                if audio:
                    audio.play_sfx("stun")

        boss = room.get_active_boss()
        if boss and boss.alive and boss.awakened and boss.rect.colliderect(hit_box):
            if hasattr(boss, "hit_by_spore_boomerang"):
                if boss.hit_by_spore_boomerang(room, is_red=self.is_red):
                    self.alive = False
                    if audio:
                        audio.play_sfx("stun")

        if self.age >= self.max_age:
            self.alive = False

    def draw(self, surface, camera_x, camera_y, assets=None):
        screen_x = int(self.x - camera_x)
        screen_y = int(self.y - camera_y)
        l_key = "crimson" if self.is_red else "cyan"
        if assets and l_key in assets.lights:
            lt = assets.lights[l_key]
            surface.blit(lt, (screen_x - lt.get_width() // 2, screen_y - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        
        main_col = COLOR_BOOMERANG_RED if self.is_red else COLOR_SPORE_CYAN
        angle = self.age * (0.45 if self.is_red else 0.35)
        for i in range(4):
            blade_angle = angle + i * (math.pi * 0.5)
            length = 7 if self.is_red else 6
            bx = screen_x + int(math.cos(blade_angle) * length)
            by = screen_y + int(math.sin(blade_angle) * length)
            pygame.draw.line(surface, main_col, (screen_x, screen_y), (bx, by), 2)
        pygame.draw.circle(surface, (255, 255, 255), (screen_x, screen_y), 2)


class MuhlaserBeam:
    """
    THE MUHLASER — Mouth-Based Charged Frogbeam!
    Can be charged up to 3.0 seconds (180 frames) for massive damage potential
    and burrows right through Cracked Burrow Rocks ('r' / 'B') to unlock new areas!
    """
    def __init__(self, owner, x, y, dir_x, dir_y, charge_frames):
        self.owner = owner
        self.x = float(x)
        self.y = float(y)
        mag = math.hypot(dir_x, dir_y)
        if mag < 0.01:
            dir_x = 1.0 if getattr(owner, "facing_right", True) else -1.0
            dir_y = 0.0
            mag = 1.0
        self.dir_x = float(dir_x) / mag
        self.dir_y = float(dir_y) / mag
        self.charge_frames = int(max(1, min(MUHLASER_MAX_CHARGE, charge_frames)))
        self.charge_ratio = self.charge_frames / float(MUHLASER_MAX_CHARGE)
        # Full screen beam reach across the entire 640px internal canvas!
        self.length = INTERNAL_WIDTH
        self.thickness = int(5 + 15 * self.charge_ratio)
        self.age = 0
        self.max_age = int(16 + 22 * self.charge_ratio)
        self.alive = True
        self.damaged_targets = set()

    def update(self, room, audio=None):
        self.age += 1
        if self.owner is not None:
            self.x = float(self.owner.mouth_x)
            self.y = float(self.owner.mouth_y)

        # Step along the beam in 12px increments to burrow through Cracked Rocks & hit foes
        steps = max(4, self.length // 12)
        actual_len = self.length
        half_t = max(4, self.thickness // 2 + 2)

        for step_i in range(1, steps + 1):
            dist = min(self.length, step_i * 12)
            px = self.x + self.dir_x * dist
            py = self.y + self.dir_y * dist
            probe_rect = pygame.Rect(int(px - half_t), int(py - half_t), half_t * 2, half_t * 2)

            # 1. Check Cracked Burrow Rocks ('r' / 'B'): Charged Muhlaser burrows right through them!
            stopped_by_rock = False
            if hasattr(room, "burrow_rocks") and room.burrow_rocks:
                for rock_rect in list(room.burrow_rocks):
                    if probe_rect.colliderect(rock_rect):
                        if self.charge_ratio >= 0.20:
                            room.destroy_burrow_rock(rock_rect, audio=audio)
                        else:
                            actual_len = dist
                            stopped_by_rock = True
                            break
            if stopped_by_rock:
                if self.age % 3 == 0:
                    room.spawn_particle_burst(px, py, (95, 250, 255), count=3)
                break

            # 2. Stop at normal solid terrain if not a burrow rock
            if room.is_point_inside_solid(px, py):
                actual_len = dist
                if self.age % 3 == 0:
                    room.spawn_particle_burst(px, py, (95, 250, 255), count=4)
                break

            # 3. Damage troop enemies along the beam
            for enemy in room.enemies:
                if not enemy.alive or enemy.is_boss or enemy.state == "YANKED" or isinstance(enemy, BossEnergyPearl) or id(enemy) in self.damaged_targets:
                    continue
                if enemy.rect.colliderect(probe_rect):
                    self.damaged_targets.add(id(enemy))
                    enemy.alive = False
                    if self.owner is not None:
                        self.owner.eaten_count += 1
                    room.spawn_particle_burst(enemy.center_x, enemy.center_y, (95, 250, 255), count=16)
                    if audio:
                        audio.play_sfx("stun")

            # 4. Damage Active Boss (only once per beam discharge)
            boss = room.get_active_boss()
            if boss and boss.alive and boss.awakened and id(boss) not in self.damaged_targets:
                if boss.rect.colliderect(probe_rect):
                    self.damaged_targets.add(id(boss))
                    if hasattr(boss, "hit_by_muhlaser"):
                        boss.hit_by_muhlaser(room, self.charge_ratio, audio=audio)
                    else:
                        dmg = max(1, int(round(1 + 3 * self.charge_ratio)))
                        boss.hp -= dmg
                        boss.flash_timer = 20
                        room.spawn_particle_burst(boss.center_x, boss.center_y, (95, 250, 255), count=24)
                        if boss.hp <= 0 and hasattr(boss, "_die"):
                            boss._die(room, audio)
                        elif hasattr(boss, "hit_by_spore_boomerang"):
                            boss.hit_by_spore_boomerang(room, is_red=True)
                        if audio:
                            audio.play_sfx("boss_hit")

        self.current_length = actual_len
        if self.age >= self.max_age:
            self.alive = False

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx1 = int(self.x - camera_x)
        sy1 = int(self.y - camera_y)
        cur_len = getattr(self, "current_length", self.length)
        sx2 = int(sx1 + self.dir_x * cur_len)
        sy2 = int(sy1 + self.dir_y * cur_len)

        pulse = 1.0 + 0.22 * math.sin(self.age * 0.85)
        outer_w = max(4, int(self.thickness * pulse))
        mid_w = max(2, int(outer_w * 0.62))
        core_w = max(1, int(outer_w * 0.32))

        outer_col = (255, 65, 195) if self.charge_ratio >= 0.85 else (45, 215, 255)
        mid_col = (95, 250, 255) if self.charge_ratio < 0.85 else (255, 225, 85)
        core_col = (255, 255, 255)

        pygame.draw.line(surface, outer_col, (sx1, sy1), (sx2, sy2), outer_w)
        pygame.draw.line(surface, mid_col, (sx1, sy1), (sx2, sy2), mid_w)
        pygame.draw.line(surface, core_col, (sx1, sy1), (sx2, sy2), core_w)
        # Mouth emitter orb & beam tip flare
        pygame.draw.circle(surface, outer_col, (sx1, sy1), outer_w // 2 + 3)
        pygame.draw.circle(surface, core_col, (sx1, sy1), max(2, mid_w // 2))
        pygame.draw.circle(surface, mid_col, (sx2, sy2), outer_w // 2 + 2)
        pygame.draw.circle(surface, core_col, (sx2, sy2), max(2, core_w))


class CollectiblePowerup:
    """
    Collectible Metroidvania Relics & Colossi Key Fragments:
      - 'stomping_boots' / 'J': Enables Mario-style enemy stomping by jumping on top of them.
      - 'red_boomerang' / 'R': Upgrades Spore Boomerang to 4 simultaneous shots, extended range & higher damage.
      - 'KEY_MANTIS': Mantis Jade Crest (from Emperor Mantis).
      - 'KEY_HOUND': Hound Obsidian Fang (from The Dread Hound).
      - 'KEY_TOAD': Toad Ruby Sigil (from Giga Toad).
      - 'KEY_FALO': Falo Glacial Core (from Falo the Snowman).
      - 'MASTER_KEY': Master Key of the Ancients.
    """
    def __init__(self, x, y, kind, assets=None):
        self.x = float(x)
        self.y = float(y)
        self.kind = kind
        self.assets = assets
        self.width = 24 if "KEY" in str(kind) else 20
        self.height = 24 if "KEY" in str(kind) else 20
        self.rect = pygame.Rect(int(self.x), int(self.y), self.width, self.height)
        self.anim_timer = 0
        self.collected = False

    @property
    def center_x(self):
        return self.x + self.width * 0.5

    @property
    def center_y(self):
        return self.y + self.height * 0.5

    def update(self, player, room, audio=None):
        if self.collected:
            return
        self.anim_timer += 1
        hover_offset = math.sin(self.anim_timer * 0.08) * 3.0
        self.rect.y = int(self.y + hover_offset)

        if self.rect.colliderect(player.rect):
            self.collected = True
            frag_map = {
                "KEY_MANTIS": ("mantis", "MANTIS JADE CREST", (40, 230, 110)),
                "KEY_HOUND": ("hound", "HOUND OBSIDIAN FANG", (245, 65, 55)),
                "KEY_TOAD": ("toad", "TOAD RUBY SIGIL", (255, 205, 45)),
                "KEY_FALO": ("falo", "FALO GLACIAL CORE", (85, 220, 255)),
            }
            if self.kind in frag_map:
                fid, fname, pcol = frag_map[self.kind]
                player.key_fragments.add(fid)
                room.spawn_particle_burst(self.center_x, self.center_y, pcol, count=35)
                count = len(player.key_fragments)
                if count >= 4:
                    player.has_master_key = True
                    room.show_banner("ALL 4 FRAGMENTS ASSEMBLED INTO THE MASTER KEY!")
                else:
                    room.show_banner(f"KEY FRAGMENT ({count}/4): {fname}!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind == "MASTER_KEY":
                player.has_master_key = True
                room.spawn_particle_burst(self.center_x, self.center_y, COLOR_BOSS_GOLD, count=45)
                room.show_banner("ACQUIRED THE MASTER KEY OF THE ANCIENTS!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind in ("stomping_boots", "J"):
                player.has_stomping_boots = True
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 215, 70), count=25)
                room.show_banner("POWER-UP: STOMPING BOOTS! JUMP ON TOP OF FOES TO CRUSH THEM!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind in ("red_boomerang", "R"):
                player.has_red_boomerang = True
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 60, 80), count=25)
                room.show_banner("UPGRADE: RED SPORE BOOMERANG! QUAD SHOT & PIERCING POWER!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind in ("muhlaser", "L"):
                player.has_muhlaser = True
                room.spawn_particle_burst(self.center_x, self.center_y, (75, 245, 255), count=30)
                room.show_banner("SPECIAL WEAPON: THE MUHLASER! HOLD [R] UP TO 3s FOR MEGA BEAM & ROCK BURROWING!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind in ("vitality_heart", "V"):
                player.max_hp = 6
                player.hp = 6
                player.has_vitality_heart = True
                room.spawn_particle_burst(self.center_x, self.center_y, (255, 60, 100), count=40)
                room.show_banner("VITALITY HEART CONTAINER CLAIMED! MAX HEALTH EXPANDED TO 6 HEARTS!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind in ("falo_heart", "snowflake"):
                player.has_falo_heart = True
                player.equipped_secondary = "falo_heart"
                room.spawn_particle_burst(self.center_x, self.center_y, (120, 230, 255), count=35)
                room.show_banner("ACQUIRED FALO'S HEART! MAPPED TO [L] TRIGGER FOR 30s HEAT GUARD!")
                if audio:
                    audio.play_sfx("powerup")
            elif self.kind == "abyssal_pearl":
                player.has_abyssal_pearl = True
                player.hp = player.max_hp
                player.oxygen = 100.0
                player.drown_timer = 0
                player.eaten_count += 10
                room.spawn_particle_burst(self.center_x, self.center_y, (90, 245, 255), count=45)
                room.show_banner("ABYSSAL PEARL CLAIMED! INFINITE AQUA BREATH + FULL RECOVERY!")
                if audio:
                    audio.play_sfx("powerup")

    def draw(self, surface, camera_x, camera_y):
        if self.collected:
            return
        sx = int(self.x - camera_x)
        sy = int(self.rect.y - camera_y)
        
        # Light aura
        light_key = "gold"
        if self.kind in ("red_boomerang", "R", "KEY_HOUND"):
            light_key = "crimson"
        elif self.kind == "KEY_MANTIS":
            light_key = "emerald"
        elif self.kind in ("KEY_FALO", "muhlaser", "L", "abyssal_pearl"):
            light_key = "cyan"
        elif self.kind in ("stomping_boots", "J", "KEY_TOAD", "MASTER_KEY"):
            light_key = "gold"

        if self.assets and light_key in getattr(self.assets, "lights", {}):
            lt = self.assets.lights[light_key]
            surface.blit(lt, (sx + self.width // 2 - lt.get_width() // 2, sy + self.height // 2 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        # Draw Sprite from cached AssetManager icons (no per-frame disk loading)
        sprite = None
        if self.assets:
            relics = getattr(self.assets, "relic_icons", {})
            keys = getattr(self.assets, "key_icons", {})
            relic_lookup = {
                "stomping_boots": "stomping_boots",
                "J": "stomping_boots",
                "red_boomerang": "red_boomerang",
                "R": "red_boomerang",
                "muhlaser": "muhlaser",
                "L": "muhlaser",
                "vitality_heart": "vitality_heart",
                "V": "vitality_heart",
                "falo_heart": "falo_heart",
                "snowflake": "falo_heart",
                "abyssal_pearl": "abyssal_pearl",
            }
            key_lookup = {
                "KEY_MANTIS": "mantis",
                "KEY_HOUND": "hound",
                "KEY_TOAD": "toad",
                "KEY_FALO": "falo",
                "MASTER_KEY": "master",
            }
            if self.kind in relic_lookup:
                sprite = relics.get(relic_lookup[self.kind])
            elif self.kind in key_lookup:
                sprite = keys.get(key_lookup[self.kind])

        if sprite:
            surface.blit(sprite, (sx + (self.width - sprite.get_width()) // 2, sy + (self.height - sprite.get_height()) // 2))
        else:
            col = (255, 215, 70)
            if self.kind == "abyssal_pearl": col = (120, 250, 255)
            elif self.kind == "KEY_MANTIS": col = (40, 230, 110)
            elif self.kind == "KEY_HOUND": col = (245, 65, 55)
            elif self.kind == "KEY_TOAD": col = (255, 205, 45)
            elif self.kind == "KEY_FALO": col = (85, 220, 255)
            elif self.kind in ("red_boomerang", "R"): col = (255, 60, 80)
            pygame.draw.rect(surface, col, (sx, sy, self.width, self.height), border_radius=4)


class BaseEnemy:
    def __init__(self, spawn_x, spawn_y, width, height):
        self.x = float(spawn_x)
        self.y = float(spawn_y)
        self.width = width
        self.height = height
        self.rect = pygame.Rect(int(self.x), int(self.y), self.width, self.height)
        self.vx = 0.0
        self.vy = 0.0
        self.dir_x = 1
        self.state = "PATROL"
        self.stun_timer = 0
        self.flash_timer = 0
        self.anim_timer = random.randint(0, 30)
        self.alive = True
        self.is_boss = False
        self.can_yank_immediately = False

    @property
    def center_x(self):
        return self.x + self.width * 0.5

    @property
    def center_y(self):
        return self.y + self.height * 0.5

    def set_center(self, cx, cy):
        self.x = cx - self.width * 0.5
        self.y = cy - self.height * 0.5
        self.rect.topleft = (int(self.x), int(self.y))

    def stun(self, knockback_dir_x=0.0):
        self.state = "STUNNED"
        self.stun_timer = ENEMY_STUN_FRAMES
        self.vx = knockback_dir_x * 1.8
        self.vy = -3.8

    def stomp_kill(self, room):
        """Mario-style stomp: defeats enemy and scatters star particles."""
        self.alive = False
        room.spawn_particle_burst(self.center_x, self.center_y, (255, 230, 90), count=14)


class BossEnergyPearl(BaseEnemy):
    """Glowing life-force pearl yanked from the Emperor Mantis's exposed core!"""
    def __init__(self, x, y):
        super().__init__(x, y, width=12, height=12)
        self.state = "YANKED"
        self.can_yank_immediately = True

    def update(self, room):
        self.anim_timer += 1

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.center_x - camera_x)
        sy = int(self.center_y - camera_y)
        if assets and "magenta" in assets.lights:
            lt = assets.lights["magenta"]
            surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.circle(surface, COLOR_BOSS_CORE, (sx, sy), 6)
        pygame.draw.circle(surface, COLOR_BOSS_GOLD, (sx, sy), 4)
        pygame.draw.circle(surface, (255, 255, 255), (sx, sy), 2)


class MossBeetle(BaseEnemy):
    """Armored ground patroller with cliff-feeler AI so it never walks off ledges."""
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y + 2, width=14, height=14)
        self.anims = enemy_anims["beetle"]
        self.patrol_speed = 0.85
        self.can_yank_immediately = False

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return

        if self.state == "STUNNED":
            self.stun_timer -= 1
            self.vx *= 0.88
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        self.vx = self.dir_x * self.patrol_speed
        self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
        self._move_and_collide(room, turn_at_ledges=True)

    def _move_and_collide(self, room, turn_at_ledges):
        self.x += self.vx
        self.rect.x = int(round(self.x))
        hit_wall = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                elif self.vx < 0:
                    self.rect.left = tile.right
                self.x = float(self.rect.x)
                hit_wall = True

        if hit_wall and self.state == "PATROL":
            self.dir_x *= -1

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

        if turn_at_ledges and on_ground:
            feeler_x = self.rect.right + 2 if self.dir_x > 0 else self.rect.left - 2
            feeler_y = self.rect.bottom + 2
            if not room.is_point_inside_solid(feeler_x, feeler_y):
                self.dir_x *= -1

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.x - 1 - camera_x)
        sy = int(self.rect.y - 1 - camera_y)
        f_timer = getattr(self, "flash_timer", 0)
        if self.state in ("STUNNED", "YANKED"):
            frames = self.anims["stunned"]
            speed = 4 if (self.state == "STUNNED" and self.stun_timer < 60) else 10
            sprite = frames[(self.anim_timer // speed) % len(frames)]
            draw_sprite_with_flash(surface, sprite, sx, sy, f_timer)

            if self.state == "STUNNED":
                star_angle = self.anim_timer * 0.18
                for i in range(2):
                    ang = star_angle + i * math.pi
                    star_x = int(self.center_x - camera_x + math.cos(ang) * 7)
                    star_y = int(self.rect.top - 5 - camera_y + math.sin(ang) * 2)
                    pygame.draw.circle(surface, (255, 240, 90), (star_x, star_y), 2)
        else:
            facing_key = "right" if self.dir_x > 0 else "left"
            frames = self.anims[facing_key]
            sprite = frames[(self.anim_timer // 8) % len(frames)]
            draw_sprite_with_flash(surface, sprite, sx, sy, f_timer)


class BuzzFly(BaseEnemy):
    """Bioluminescent flying insect that oscillates along a sine wave."""
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=14, height=14)
        self.anims = enemy_anims["fly"]
        self.base_y = float(spawn_y)
        self.patrol_origin_x = float(spawn_x)
        self.patrol_radius = 56.0
        self.fly_speed = 1.15
        self.can_yank_immediately = True

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return

        if self.state == "STUNNED":
            self.stun_timer -= 1
            self.y += 0.5
            self.rect.y = int(round(self.y))
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        self.x += self.dir_x * self.fly_speed
        self.rect.x = int(round(self.x))
        if (abs(self.x - self.patrol_origin_x) > self.patrol_radius or
                room.rect_collides_with_solid(self.rect)):
            self.dir_x *= -1
            self.x += self.dir_x * self.fly_speed * 2

        self.y = self.base_y + math.sin(self.anim_timer * 0.09) * 12.0
        self.rect.topleft = (int(round(self.x)), int(round(self.y)))

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.x - 1 - camera_x)
        sy = int(self.rect.y - 1 - camera_y)
        if assets and "cyan" in assets.lights:
            lt = assets.lights["cyan"]
            surface.blit(lt, (sx + 8 - lt.get_width() // 2, sy + 8 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        facing_key = "right" if self.dir_x > 0 else "left"
        frames = self.anims[facing_key]
        sprite = frames[(self.anim_timer // 4) % len(frames)]
        draw_sprite_with_flash(surface, sprite, sx, sy, getattr(self, "flash_timer", 0))


class SoldierAnt(BaseEnemy):
    """
    Soldier Ant ('N') - Armored Ground Charger:
    Patrols stone platforms, sensing ledges and walls so it never falls off cliffs.
    When Froggy enters its horizontal line-of-sight, the ant stops, quivers its
    antennae, and charges forward with snapping mandibles at high velocity!
    Can be stunned with the tongue/boomerang, eaten, or stomped with Stomping Boots.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=18, height=16)
        self.anims = enemy_anims.get("ant", {})
        self.patrol_speed = 0.95
        self.charge_speed = 3.2
        self.facing_right = True
        self.vx = self.patrol_speed
        self.state = "PATROL"  # "PATROL", "WINDUP", "CHARGING", "STUNNED", "YANKED"
        self.windup_timer = 0
        self.charge_timer = 0
        self.can_yank_immediately = False

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return

        if self.state == "STUNNED":
            self.stun_timer -= 1
            self.vx *= 0.88
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        player = room.active_player_ref

        if self.state == "PATROL":
            self.vx = self.patrol_speed if self.facing_right else -self.patrol_speed
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=True)

            # Line of Sight detection to initiate mandibular charge!
            if player and abs(player.center_y - self.center_y) < 24:
                dist_x = player.center_x - self.center_x
                if (self.facing_right and 0 < dist_x < 140) or (not self.facing_right and -140 < dist_x < 0):
                    self.state = "WINDUP"
                    self.windup_timer = 18
                    self.vx = 0.0

        elif self.state == "WINDUP":
            self.windup_timer -= 1
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if self.windup_timer <= 0:
                self.state = "CHARGING"
                self.charge_timer = 65
                self.vx = self.charge_speed if self.facing_right else -self.charge_speed

        elif self.state == "CHARGING":
            self.charge_timer -= 1
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if self.charge_timer <= 0:
                self.state = "PATROL"
                self.facing_right = not self.facing_right

    def _move_and_collide(self, room, turn_at_ledges):
        self.x += self.vx
        self.rect.x = int(round(self.x))
        hit_wall = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                    self.facing_right = False
                elif self.vx < 0:
                    self.rect.left = tile.right
                    self.facing_right = True
                self.x = float(self.rect.x)
                hit_wall = True
                if self.state == "CHARGING":
                    self.state = "PATROL"
                    room.spawn_particle_burst(self.center_x, self.center_y, (255, 180, 70), count=6)
                break

        if hit_wall and self.state == "PATROL":
            self.vx = self.patrol_speed if self.facing_right else -self.patrol_speed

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

        if turn_at_ledges and on_ground and self.state == "PATROL":
            feeler_x = self.rect.right + 3 if self.facing_right else self.rect.left - 3
            feeler_y = self.rect.bottom + 3
            if not room.is_point_inside_solid(feeler_x, feeler_y):
                self.facing_right = not self.facing_right

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.rect.x - 3 - camera_x)
        sy = int(self.rect.y - 3 - camera_y)
        facing_key = "right" if self.facing_right else "left"

        if self.state in ("STUNNED", "YANKED"):
            frames = self.anims.get("stunned", [])
            sprite = frames[0] if frames else None
        elif self.state in ("WINDUP", "CHARGING"):
            sprite = self.anims.get(f"charge_{facing_key}")
        else:
            frames = self.anims.get(facing_key, [])
            sprite = frames[(self.anim_timer // 6) % len(frames)] if frames else None

        if sprite:
            draw_sprite_with_flash(surface, sprite, sx, sy, getattr(self, "flash_timer", 0))
        else:
            col = (220, 80, 50) if self.state == "CHARGING" else (160, 65, 45)
            pygame.draw.rect(surface, col, (int(self.x - camera_x), int(self.y - camera_y), self.width, self.height))


class ShadowSpider(BaseEnemy):
    """
    Shadow Spider ('W') - Ceiling Web Ambusher:
    Hangs high above on an invisible silk anchor point. When Froggy passes
    underneath, it drops down rapidly on a glistening silk thread, snapping
    its venomous fangs, before reeling back up to the ceiling shadows!
    Froggy can whip it directly with his tongue or stomp it with Stomping Boots.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=18, height=16)
        self.anims = enemy_anims.get("spider", {})
        self.anchor_x = float(spawn_x + 9)
        self.anchor_y = float(spawn_y)
        self.silk_length = 4.0
        self.max_drop_length = 95.0
        self.state = "CEILING"  # "CEILING", "DROP", "HANG", "ASCEND", "STUNNED", "YANKED"
        self.hang_timer = 0
        self.can_yank_immediately = True

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return

        if self.state == "STUNNED":
            self.stun_timer -= 1
            next_len = self.silk_length + 0.5
            if not room.is_point_inside_solid(self.anchor_x, self.anchor_y + next_len + self.height):
                self.silk_length = next_len
            self.y = self.anchor_y + self.silk_length
            self.rect.y = int(round(self.y))
            if self.stun_timer <= 0:
                self.state = "ASCEND"
            return

        player = room.active_player_ref

        if self.state == "CEILING":
            self.silk_length = 4.0
            if player and abs(player.center_x - self.anchor_x) < 36 and player.y > self.anchor_y:
                self.state = "DROP"

        elif self.state == "DROP":
            self.silk_length += 4.5
            if (self.silk_length >= self.max_drop_length or
                    room.is_point_inside_solid(self.anchor_x, self.anchor_y + self.silk_length + 8)):
                self.state = "HANG"
                self.hang_timer = 45

        elif self.state == "HANG":
            self.hang_timer -= 1
            if self.hang_timer <= 0:
                self.state = "ASCEND"

        elif self.state == "ASCEND":
            self.silk_length -= 1.8
            if self.silk_length <= 4.0:
                self.silk_length = 4.0
                self.state = "CEILING"

        self.x = self.anchor_x - self.width * 0.5
        self.y = self.anchor_y + self.silk_length
        self.rect.topleft = (int(round(self.x)), int(round(self.y)))

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        ax_s = int(self.anchor_x - camera_x)
        ay_s = int(self.anchor_y - camera_y)
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)

        # Draw glowing silk web thread
        pygame.draw.line(surface, (230, 245, 255), (ax_s, ay_s), (sx + self.width // 2, sy + 3), 1)

        if self.state in ("STUNNED", "YANKED"):
            frames = self.anims.get("stunned", [])
            sprite = frames[0] if frames else None
        elif self.state == "DROP":
            sprite = self.anims.get("drop")
        else:
            frames = self.anims.get("idle", [])
            sprite = frames[(self.anim_timer // 8) % len(frames)] if frames else None

        if sprite:
            draw_sprite_with_flash(surface, sprite, sx - 3, sy - 3, getattr(self, "flash_timer", 0))
        else:
            pygame.draw.circle(surface, (60, 45, 80), (sx + self.width // 2, sy + self.height // 2), 7)


class SteamParticle:
    """Rising warm steam vapor bubble emitted by geothermal hot spring waters."""
    _surf_cache = {}

    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-0.35, 0.35)
        self.vy = random.uniform(-0.95, -0.45)
        self.radius = random.uniform(2.5, 5.0)
        self.lifetime = random.randint(45, 90)
        self.age = 0
        self.alive = True

    def update(self, room=None):
        self.age += 1
        self.x += self.vx
        self.y += self.vy
        self.radius += 0.04
        if self.age >= self.lifetime:
            self.alive = False

    def draw(self, surface, camera_x, camera_y):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        alpha = max(0, int(150 * (1.0 - (self.age / self.lifetime))))
        q_alpha = (alpha // 10) * 10
        r = max(1, int(round(self.radius)))
        key = (r, q_alpha)
        surf = self._surf_cache.get(key)
        if surf is None:
            if len(self._surf_cache) > 256:
                self._surf_cache.clear()
            surf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(surf, (220, 245, 255, q_alpha), (r + 1, r + 1), r)
            self._surf_cache[key] = surf
        surface.blit(surf, (sx - r - 1, sy - r - 1))


class PoisonGasCloud:
    """Lingering toxic gas cloud left behind when a Stink Bug is defeated or ruptured."""
    _surf_cache = {}

    def __init__(self, x, y, lifetime=240):
        self.x = float(x)
        self.y = float(y)
        self.radius = 5.0
        self.max_radius = 26.0
        self.lifetime = lifetime
        self.age = 0
        self.alive = True

    @property
    def rect(self):
        r = max(1, int(round(self.radius + 4.0)))
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def update(self, room=None):
        self.age += 1
        if self.radius < self.max_radius:
            self.radius += 0.26
        if self.age >= self.lifetime:
            self.alive = False

    def check_player_contact(self, player_rect):
        dist_sq = (self.x - player_rect.centerx) ** 2 + (self.y - player_rect.centery) ** 2
        return dist_sq <= (self.radius + 6.0) ** 2

    def draw(self, surface, camera_x, camera_y):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        alpha = max(0, int(145 * (1.0 - (self.age / self.lifetime) ** 2)))
        q_alpha = (alpha // 10) * 10
        r = max(2, int(round(self.radius)))
        key = (r, q_alpha)
        surf = self._surf_cache.get(key)
        if surf is None:
            if len(self._surf_cache) > 512:
                self._surf_cache.clear()
            surf = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(surf, (95, 225, 45, q_alpha), (r + 2, r + 2), r)
            pygame.draw.circle(surf, (180, 255, 90, int(q_alpha * 0.7)), (r + 2, r + 2), max(2, r - 6))
            self._surf_cache[key] = surf
        surface.blit(surf, (sx - r - 2, sy - r - 2))


class ThermalHeatVent:
    """Geothermal heat vent ('h') spawned randomly across choice spots in Falo's arena.
    Remains lit indefinitely until touched by Froggy, then provides 3.5s (210 frames) of
    active warming use (normalizing & slightly overshooting temperature) before disappearing."""
    MAX_USE_FRAMES = 210

    def __init__(self, x, y, index=0):
        self.x = float(x)
        self.y = float(y)
        self.base_rect = pygame.Rect(int(x), int(y), TILE_SIZE, TILE_SIZE)
        # Active thermal steam plume extends upward 36px so standing or hopping through warms Froggy
        self.warm_zone = pygame.Rect(int(x - 10), int(y - 36), TILE_SIZE + 20, TILE_SIZE + 36)
        self.anim_timer = index * 17
        self.touched = False
        self.use_frames_left = self.MAX_USE_FRAMES
        self._in_use_this_frame = False

    @property
    def state(self):
        if self.use_frames_left <= 0:
            return "SPENT"
        return "IN_USE" if self.touched else "ACTIVE"

    @property
    def is_active(self):
        return self.use_frames_left > 0

    def touch_and_warm(self):
        """Marks this vent as touched/used on the current frame so its 3.5s charge ticks down."""
        if self.use_frames_left > 0:
            self.touched = True
            self._in_use_this_frame = True

    def update(self, room):
        self.anim_timer += 1
        if self._in_use_this_frame and self.use_frames_left > 0:
            self.use_frames_left = max(0, self.use_frames_left - 1)
            if self.use_frames_left == 0:
                room.spawn_particle_burst(self.x + 8, self.y + 4, (255, 170, 60), count=14)
        self._in_use_this_frame = False
        if self.is_active and (self.anim_timer % 3 == 0):
            ex = self.x + random.uniform(2, TILE_SIZE - 2)
            ey = self.y + TILE_SIZE - 4
            room.particles.append(Particle(ex, ey, random.uniform(-0.35, 0.35), random.uniform(-2.0, -1.1), (255, 165, 55), 24))
            if self.anim_timer % 6 == 0:
                room.steam_particles.append(SteamParticle(ex, ey - 6))

    def draw(self, surface, camera_x, camera_y, assets=None, pulse_timer=0):
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        if sx < -40 or sx > INTERNAL_WIDTH + 40 or sy < -48 or sy > INTERNAL_HEIGHT + 32:
            return
        if self.is_active:
            if assets and "orange" in assets.lights:
                lt = assets.lights["orange"]
                surface.blit(lt, (sx + 8 - lt.get_width() // 2, sy - 6 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
            charge_ratio = self.use_frames_left / float(self.MAX_USE_FRAMES)
            # Translucent rising thermal glow column
            col_h = max(14, int(42 * (0.35 + 0.65 * charge_ratio)))
            col_surf = pygame.Surface((28, col_h), pygame.SRCALPHA)
            alpha = 85 + int(25 * math.sin(pulse_timer * 0.25))
            col_surf.fill((255, 130, 40, alpha))
            top_y = sy + 14 - col_h
            surface.blit(col_surf, (sx - 6, top_y))
            pygame.draw.line(surface, (255, 220, 110), (sx - 6, top_y), (sx + 21, top_y), 1)
            base_col = (255, 185, 65) if not self.touched else (255, 125, 45)
            # Small amber charge meter when being consumed so player sees remaining ~3.5s duration
            if self.touched:
                pygame.draw.rect(surface, (25, 18, 22), (sx - 1, sy + 17, 18, 3))
                fill_w = max(1, int(16 * charge_ratio))
                pygame.draw.rect(surface, (255, 195, 70), (sx, sy + 18, fill_w, 1))
        else:
            base_col = (85, 55, 48)
        # Cast-iron geothermal vent grate at base tile
        pygame.draw.rect(surface, (55, 45, 52), (sx + 1, sy + 11, 14, 5), border_radius=2)
        pygame.draw.rect(surface, base_col, (sx + 3, sy + 9, 10, 4), border_radius=1)


class StinkBug(BaseEnemy):
    """
    Stink Bug ('b') - Glacial Toxic Ground Patroller:
    Patrols icy platforms using cliff-feeler AI so it never walks off edges.
    When Froggy defeats it (tongue whip, Mario-stomp, or spore boomerang),
    its noxious abdominal gland bursts, leaving a lingering PoisonGasCloud
    that damages Froggy if he touches it!
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y + 2, width=16, height=14)
        self.anims = enemy_anims.get("stink_bug", {})
        self.patrol_speed = 0.75
        self.can_yank_immediately = True

    def stomp_kill(self, room):
        self.alive = False
        room.spawn_particle_burst(self.center_x, self.center_y, (120, 240, 60), count=18)
        room.poison_clouds.append(PoisonGasCloud(self.center_x, self.center_y, lifetime=240))

    def hit_by_spore_boomerang(self, room):
        self.alive = False
        room.spawn_particle_burst(self.center_x, self.center_y, (120, 240, 60), count=18)
        room.poison_clouds.append(PoisonGasCloud(self.center_x, self.center_y, lifetime=240))
        return True

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return

        if self.state == "STUNNED":
            self.stun_timer -= 1
            self.vx *= 0.88
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        self.vx = self.dir_x * self.patrol_speed
        self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
        self._move_and_collide(room, turn_at_ledges=True)

    def _move_and_collide(self, room, turn_at_ledges):
        self.x += self.vx
        self.rect.x = int(round(self.x))
        hit_wall = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                elif self.vx < 0:
                    self.rect.left = tile.right
                self.x = float(self.rect.x)
                hit_wall = True

        if hit_wall and self.state == "PATROL":
            self.dir_x *= -1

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

        if turn_at_ledges and on_ground:
            feeler_x = self.rect.right + 2 if self.dir_x > 0 else self.rect.left - 2
            feeler_y = self.rect.bottom + 2
            if not room.is_point_inside_solid(feeler_x, feeler_y):
                self.dir_x *= -1

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.rect.x - 4 - camera_x)
        sy = int(self.rect.y - 4 - camera_y)
        facing_key = "right" if self.dir_x > 0 else "left"
        frames = self.anims.get(facing_key, [])
        if frames:
            sprite = frames[(self.anim_timer // 8) % len(frames)]
            if self.state in ("STUNNED", "YANKED"):
                sprite = pygame.transform.flip(sprite, False, True)
            draw_sprite_with_flash(surface, sprite, sx, sy, getattr(self, "flash_timer", 0))
            if self.state == "STUNNED":
                star_angle = self.anim_timer * 0.18
                for i in range(2):
                    ang = star_angle + i * math.pi
                    star_x = int(self.center_x - camera_x + math.cos(ang) * 7)
                    star_y = int(self.rect.top - 5 - camera_y + math.sin(ang) * 2)
                    pygame.draw.circle(surface, (255, 240, 90), (star_x, star_y), 2)
        else:
            pygame.draw.ellipse(surface, (80, 160, 40), (sx + 4, sy + 4, 16, 12))
            pygame.draw.circle(surface, (140, 230, 45), (sx + 8, sy + 7), 3)


class IceWolfSpider(BaseEnemy):
    """
    Ice Wolf Spider ('w') - Glacial Ambush Predator:
    Starts in 'CAMOUFLAGE' mode, appearing as a harmless, glittering frost crystal
    mound sitting innocently on an icy ledge.
    When Froggy ventures close (< 95 px and line-of-sight):
      - Shivers for 14 frames ('SHIVER') telegraphing the leap.
      - Springs high into the air with sudden explosive momentum ('AMBUSH_LEAP')!
      - Lands and stalks Froggy relentlessly across the platform ('STALKING')!
    Can be stunned, stomped with Stomping Boots, or whipped with the tongue.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y + 2, width=16, height=14)
        self.anims = enemy_anims.get("ice_spider", {})
        self.state = "CAMOUFLAGE"
        self.shiver_timer = 0
        self.facing_right = True
        self.can_yank_immediately = False
        self.stalk_speed = 1.6

    def stomp_kill(self, room):
        self.alive = False
        room.spawn_particle_burst(self.center_x, self.center_y, (185, 230, 255), count=16)
        room.spawn_particle_burst(self.center_x, self.center_y, (255, 255, 255), count=12)

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return

        player = room.active_player_ref

        if self.state == "CAMOUFLAGE":
            self.vx = 0.0
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if player:
                dx = player.center_x - self.center_x
                dy = player.center_y - self.center_y
                dist = math.hypot(dx, dy)
                if dist < 95.0 and abs(dy) < 55.0:
                    self.state = "SHIVER"
                    self.shiver_timer = 15
                    self.facing_right = (dx > 0)
            return

        elif self.state == "SHIVER":
            self.shiver_timer -= 1
            if self.anim_timer % 3 == 0:
                room.spawn_particle_burst(self.center_x, self.rect.top, (180, 235, 255), count=2)
            if self.shiver_timer <= 0:
                self.state = "AMBUSH_LEAP"
                self.vy = -6.5
                self.vx = 4.2 if self.facing_right else -4.2
                room.spawn_particle_burst(self.center_x, self.rect.bottom, (220, 245, 255), count=10)

        elif self.state == "AMBUSH_LEAP":
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            hit_ground = self._move_and_collide(room, turn_at_ledges=False)
            if hit_ground and self.vy == 0.0:
                self.state = "STALKING"
                self.can_yank_immediately = True

        elif self.state == "STALKING":
            if player:
                self.facing_right = (player.center_x > self.center_x)
            self.vx = self.stalk_speed if self.facing_right else -self.stalk_speed
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=True)

        elif self.state == "STUNNED":
            self.stun_timer -= 1
            self.vx *= 0.85
            self.vy = min(self.vy + GRAVITY, MAX_FALL_SPEED)
            self._move_and_collide(room, turn_at_ledges=False)
            if self.stun_timer <= 0:
                self.state = "STALKING"

    def _move_and_collide(self, room, turn_at_ledges):
        self.x += self.vx
        self.rect.x = int(round(self.x))
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vx > 0:
                    self.rect.right = tile.left
                    self.facing_right = False
                elif self.vx < 0:
                    self.rect.left = tile.right
                    self.facing_right = True
                self.x = float(self.rect.x)
                if self.state == "STALKING":
                    self.vx = self.stalk_speed if self.facing_right else -self.stalk_speed
                break

        self.y += self.vy
        self.rect.y = int(round(self.y))
        hit_ground = False
        for tile in room.solid_tiles:
            if self.rect.colliderect(tile):
                if self.vy > 0:
                    self.rect.bottom = tile.top
                    hit_ground = True
                elif self.vy < 0:
                    self.rect.top = tile.bottom
                self.y = float(self.rect.y)
                self.vy = 0.0
                break

        if turn_at_ledges and hit_ground and self.state == "STALKING":
            feeler_x = self.rect.right + 3 if self.facing_right else self.rect.left - 3
            feeler_y = self.rect.bottom + 3
            if not room.is_point_inside_solid(feeler_x, feeler_y):
                self.facing_right = not self.facing_right

        return hit_ground

    def draw(self, surface, camera_x, camera_y, assets=None):
        if not self.alive:
            return
        sx = int(self.rect.x - 4 - camera_x)
        sy = int(self.rect.y - 4 - camera_y)
        f_timer = getattr(self, "flash_timer", 0)

        if self.state == "CAMOUFLAGE":
            camo_sp = self.anims.get("camo")
            if camo_sp:
                draw_sprite_with_flash(surface, camo_sp, sx, sy, f_timer)
            else:
                pygame.draw.polygon(surface, (180, 220, 245), [(sx + 8, sy), (sx + 2, sy + 14), (sx + 14, sy + 14)])
        elif self.state == "SHIVER":
            camo_sp = self.anims.get("camo")
            shake_x = sx + random.randint(-1, 1)
            if camo_sp:
                draw_sprite_with_flash(surface, camo_sp, shake_x, sy, f_timer)
            else:
                pygame.draw.polygon(surface, (210, 240, 255), [(shake_x + 8, sy), (shake_x + 2, sy + 14), (shake_x + 14, sy + 14)])
        elif self.state == "AMBUSH_LEAP":
            leap_key = "leap_right" if self.facing_right else "leap_left"
            leap_sp = self.anims.get(leap_key) or self.anims.get("leap")
            if leap_sp:
                draw_sprite_with_flash(surface, leap_sp, sx, sy, f_timer)
            else:
                pygame.draw.circle(surface, (200, 235, 255), (sx + 8, sy + 8), 7)
        else:
            stalk_sp = self.anims.get("stalk_right" if self.facing_right else "stalk_left")
            if stalk_sp:
                draw_sp = pygame.transform.flip(stalk_sp, False, True) if self.state in ("STUNNED", "YANKED") else stalk_sp
                draw_sprite_with_flash(surface, draw_sp, sx, sy, f_timer)
                if self.state == "STUNNED":
                    star_angle = self.anim_timer * 0.18
                    for i in range(2):
                        ang = star_angle + i * math.pi
                        star_x = int(self.center_x - camera_x + math.cos(ang) * 7)
                        star_y = int(self.rect.top - 5 - camera_y + math.sin(ang) * 2)
                        pygame.draw.circle(surface, (255, 240, 90), (star_x, star_y), 2)
            else:
                pygame.draw.circle(surface, (170, 215, 250), (sx + 8, sy + 8), 7)


class FrostWindLayer:
    """
    Separate foreground screen-layer Blizzard & Frosty Wind of Snowflakes!
    Summoned by Falo the Evil Snowman as a screen-wide environmental gale rather
    than simple projectiles. Alternates HIGH vs LOW wind-shear bands so Froggy
    must dodge up onto platforms/grapple idols or drop below the freezing stream.
    """
    def __init__(self, count=72):
        self.state = "CALM"         # "CALM", "WARNING", "GALE"
        self.state_timer = 0
        self.wind_dir = -1.0        # -1.0 (blowing left) or +1.0 (blowing right)
        self.band_mode = "LOW"      # "LOW" (lower half unsafe) or "HIGH" (upper half unsafe)
        self.band_split_y = int(INTERNAL_HEIGHT * 0.56)
        self.intensity = 0.0        # 0.0 .. 1.0
        self.chill_rate = 0.22
        self.flakes = []
        rng = random.Random(4242)
        for _ in range(count):
            depth = rng.choice([0, 1, 2])
            self.flakes.append({
                "x": rng.uniform(0.0, INTERNAL_WIDTH),
                "y": rng.uniform(0.0, INTERNAL_HEIGHT),
                "depth": depth,
                "size": 1 if depth == 0 else (2 if depth == 1 else 3),
                "vy": 0.35 + depth * 0.32,
                "vx": rng.uniform(-0.25, 0.25),
                "phase": rng.uniform(0.0, math.tau),
            })

    def summon_gale(self, wind_dir=None, band_mode=None, warning_frames=58, gale_frames=120, chill_rate=0.45):
        self.wind_dir = float(wind_dir if wind_dir is not None else random.choice([-1.0, 1.0]))
        self.band_mode = band_mode if band_mode in ("LOW", "HIGH") else random.choice(["LOW", "HIGH"])
        self.state = "WARNING"
        self.state_timer = warning_frames
        self._pending_gale_frames = gale_frames
        self.chill_rate = float(chill_rate)

    def calm(self):
        self.state = "CALM"
        self.state_timer = 0
        self.intensity = 0.0

    def is_player_in_gale_band(self, player_rect, camera_y=0.0):
        if player_rect is None:
            return False
        screen_cy = player_rect.centery - camera_y
        if self.band_mode == "LOW":
            return screen_cy >= (self.band_split_y - 6)
        return screen_cy <= (self.band_split_y + 6)

    def update(self, player=None, room=None, camera_y=0.0, audio=None):
        if self.state == "WARNING":
            self.state_timer -= 1
            self.intensity = min(0.45, self.intensity + 0.025)
            if self.state_timer <= 0:
                self.state = "GALE"
                self.state_timer = getattr(self, "_pending_gale_frames", 120)
                if audio:
                    audio.play_sfx("frost_wind")
        elif self.state == "GALE":
            self.state_timer -= 1
            self.intensity = min(1.0, self.intensity + 0.07)
            if player is not None and self.is_player_in_gale_band(player.rect, camera_y=camera_y):
                # Push Froggy horizontally and chill his amphibian skin inside the blizzard band!
                push_force = self.wind_dir * (0.28 if player.on_ground else 0.42)
                if player.tongue_state == "SWINGING":
                    player.swing_angular_vel += self.wind_dir * 0.0022
                else:
                    player.vx = max(-6.5, min(6.5, player.vx + push_force))
                if getattr(player, "cold_guard_timer", 0) <= 0 and not getattr(player, "has_falo_heart", False):
                    player.body_temp = max(0.0, player.body_temp - self.chill_rate)
                if room is not None and (room.assets is not None) and random.random() < 0.25:
                    room.particles.append(
                        Particle(player.center_x, player.center_y, self.wind_dir * 2.2, random.uniform(-0.8, 0.4), (195, 240, 255), 14)
                    )
            if self.state_timer <= 0:
                self.state = "CALM"
                self.state_timer = 0
        else:
            self.intensity = max(0.0, self.intensity - 0.03)

        gale_boost = (7.2 if self.state == "GALE" else (2.4 if self.state == "WARNING" else 0.35))
        for f in self.flakes:
            depth_scale = 0.7 + f["depth"] * 0.38
            in_band = (
                (self.band_mode == "LOW" and f["y"] >= self.band_split_y - 8) or
                (self.band_mode == "HIGH" and f["y"] <= self.band_split_y + 8)
            )
            wind_mult = gale_boost if in_band else (gale_boost * 0.35)
            f["x"] += (f["vx"] + self.wind_dir * wind_mult * depth_scale)
            f["y"] += f["vy"] + math.sin(f["phase"]) * 0.18
            f["phase"] += 0.08
            if f["x"] < -6:
                f["x"] += INTERNAL_WIDTH + 12
            elif f["x"] > INTERNAL_WIDTH + 6:
                f["x"] -= INTERNAL_WIDTH + 12
            if f["y"] > INTERNAL_HEIGHT + 6:
                f["y"] -= INTERNAL_HEIGHT + 12

    def draw(self, surface, pulse_timer=0):
        # Render frost band overlay + high-speed screen-layer snowflake drift
        band_y0 = self.band_split_y if self.band_mode == "LOW" else 0
        band_h = (INTERNAL_HEIGHT - self.band_split_y) if self.band_mode == "LOW" else self.band_split_y
        if self.state in ("WARNING", "GALE") or self.intensity > 0.05:
            tint_alpha = int((48 if self.state == "GALE" else 22) * max(0.25, self.intensity))
            if tint_alpha > 0 and band_h > 0:
                band_surf = pygame.Surface((INTERNAL_WIDTH, band_h), pygame.SRCALPHA)
                band_surf.fill((155, 225, 255, tint_alpha))
                surface.blit(band_surf, (0, band_y0))
            # Glowing wind shear divider line + streaks across the hazardous layer
            line_col = (145, 235, 255) if (pulse_timer // 6) % 2 == 0 else (230, 250, 255)
            pygame.draw.line(surface, line_col, (0, self.band_split_y), (INTERNAL_WIDTH, self.band_split_y), 1)
            if self.state == "GALE":
                for i in range(10):
                    sy = band_y0 + 10 + ((i * 29 + pulse_timer * 3) % max(16, band_h - 14))
                    sx = ((i * 97 + int(pulse_timer * 14 * self.wind_dir)) % (INTERNAL_WIDTH + 80)) - 40
                    pygame.draw.line(surface, (215, 248, 255), (sx, sy), (sx + 38, sy), 1)

        for f in self.flakes:
            fx = int(f["x"])
            fy = int(f["y"])
            r = f["size"]
            col = (240, 250, 255) if f["depth"] == 2 else ((195, 232, 255) if f["depth"] == 1 else (150, 200, 240))
            pygame.draw.circle(surface, col, (fx, fy), r)
            if r >= 2:
                surface.set_at((min(INTERNAL_WIDTH - 1, max(0, fx + 1)), max(0, min(INTERNAL_HEIGHT - 1, fy - 1))), (255, 255, 255))


class AirBubble:
    """
    Rising submarine oxygen bubble spawned from hydrothermal air vents ('o')
    in the Sunken Grotto. Swimming into an AirBubble or its vent refills
    Froggy's oxygen gauge to 100%!
    """
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.base_x = float(x)
        self.vy = random.uniform(-1.05, -0.65)
        self.radius = random.uniform(3.5, 5.5)
        self.age = 0
        self.lifetime = random.randint(75, 135)
        self.alive = True

    @property
    def rect(self):
        r = int(round(self.radius))
        return pygame.Rect(int(self.x - r), int(self.y - r), r * 2, r * 2)

    def update(self, room=None):
        self.age += 1
        self.y += self.vy
        self.x = self.base_x + math.sin(self.age * 0.14) * 2.5
        if self.age >= self.lifetime:
            self.alive = False
        elif room and room.is_point_inside_solid(self.x, self.y):
            self.alive = False

    def draw(self, surface, camera_x, camera_y):
        if not self.alive:
            return
        sx = int(self.x - camera_x)
        sy = int(self.y - camera_y)
        r = max(2, int(round(self.radius)))
        pygame.draw.circle(surface, (90, 235, 255), (sx, sy), r, 1)
        pygame.draw.circle(surface, (230, 255, 255), (sx - 1, sy - 1), max(1, r // 3))


# =============================================================================
# CHAPTER 7E. AQUATIC ENEMIES (PIRANHA, ANGLER, VOLT JELLY) & DEMON SHARK BOSS
# =============================================================================

class RazorPiranha(BaseEnemy):
    """
    Aquatic Enemy 1 ('p'): RAZOR PIRANHA!
    Darts horizontally through underwater trenches and lunges aggressively when
    Froggy swims into its depth lane.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=22, height=16)
        self.anims = enemy_anims.get("piranha", {})
        self.origin_x = float(spawn_x)
        self.base_y = float(spawn_y)
        self.patrol_radius = 72.0
        self.can_yank_immediately = True

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return
        if self.state == "STUNNED":
            self.stun_timer -= 1
            self.vx *= 0.88
            self.vy *= 0.88
            self.x += self.vx
            self.y += self.vy
            self.rect.topleft = (int(self.x), int(self.y))
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        player = room.active_player_ref
        lunge = False
        if player is not None and abs(player.center_y - self.center_y) < 34 and abs(player.center_x - self.center_x) < 165:
            self.dir_x = 1 if player.center_x >= self.center_x else -1
            lunge = True

        spd = 2.75 if lunge else 1.25
        self.vx = self.dir_x * spd
        self.x += self.vx
        self.y = self.base_y + math.sin(self.anim_timer * 0.11) * 4.5
        self.rect.topleft = (int(self.x), int(self.y))

        if room.rect_collides_with_solid(self.rect) or (not lunge and abs(self.x - self.origin_x) > self.patrol_radius):
            self.x -= self.vx * 1.5
            self.dir_x *= -1
            self.rect.topleft = (int(self.x), int(self.y))

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.x - 3 - camera_x)
        sy = int(self.rect.y - 2 - camera_y)
        side = "right" if self.dir_x > 0 else "left"
        frames = self.anims.get(side, [])
        if frames:
            sp = frames[(self.anim_timer // 6) % len(frames)]
            draw_sprite_with_flash(surface, sp, sx, sy, self.flash_timer)
        else:
            pygame.draw.ellipse(surface, (235, 65, 75), (sx, sy, 24, 16))


class AbyssalAngler(BaseEnemy):
    """
    Aquatic Enemy 2 ('a'): ABYSSAL ANGLERFISH!
    Deep-sea predator with a glowing bioluminescent lure that stalks Froggy
    and fires angler bio-plasma orbs when approached.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=26, height=20)
        self.anims = enemy_anims.get("angler", {})
        self.home_x = float(spawn_x)
        self.home_y = float(spawn_y)
        self.shot_cooldown = random.randint(45, 95)
        self.can_yank_immediately = True

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return
        if self.state == "STUNNED":
            self.stun_timer -= 1
            self.vx *= 0.85
            self.vy *= 0.85
            self.x += self.vx
            self.y += self.vy
            self.rect.topleft = (int(self.x), int(self.y))
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        player = room.active_player_ref
        if player is not None:
            dx = player.center_x - self.center_x
            dy = player.center_y - self.center_y
            dist = math.hypot(dx, dy)
            self.dir_x = 1 if dx >= 0 else -1
            if dist < 190:
                self.vx = (dx / max(1.0, dist)) * 1.15
                self.vy = (dy / max(1.0, dist)) * 0.95
                self.shot_cooldown -= 1
                if self.shot_cooldown <= 0:
                    from .bosses import BossScytheWave
                    self.shot_cooldown = 105
                    orb_vx = (dx / max(1.0, dist)) * 2.8
                    orb_vy = (dy / max(1.0, dist)) * 2.8
                    room.boss_projectiles.append(BossScytheWave(self.center_x, self.center_y, orb_vx, orb_vy, enraged=False))
            else:
                self.vx = (self.home_x + math.sin(self.anim_timer * 0.04) * 36.0 - self.x) * 0.05
                self.vy = (self.home_y + math.cos(self.anim_timer * 0.06) * 18.0 - self.y) * 0.05
        else:
            self.vx = math.cos(self.anim_timer * 0.04) * 0.8
            self.vy = math.sin(self.anim_timer * 0.06) * 0.6

        self.x += self.vx
        self.y += self.vy
        self.rect.topleft = (int(self.x), int(self.y))
        if room.rect_collides_with_solid(self.rect):
            self.x -= self.vx * 1.4
            self.y -= self.vy * 1.4
            self.rect.topleft = (int(self.x), int(self.y))

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.x - 3 - camera_x)
        sy = int(self.rect.y - 3 - camera_y)
        if assets and "cyan" in assets.lights:
            lt = assets.lights["cyan"]
            lure_x = sx + (28 if self.dir_x > 0 else 4)
            surface.blit(lt, (lure_x - lt.get_width() // 2, sy + 6 - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        side = "right" if self.dir_x > 0 else "left"
        frames = self.anims.get(side, [])
        if frames:
            sp = frames[(self.anim_timer // 8) % len(frames)]
            draw_sprite_with_flash(surface, sp, sx, sy, self.flash_timer)
        else:
            pygame.draw.ellipse(surface, (95, 75, 195), (sx, sy, 26, 20))


class VoltJelly(BaseEnemy):
    """
    Aquatic Enemy 3 ('j'): BIO-ELECTRIC JELLYFISH!
    Drifts vertically in rhythmic pulses and periodically discharges a crackling
    bio-electric shock ring around its bell.
    """
    def __init__(self, spawn_x, spawn_y, enemy_anims):
        super().__init__(spawn_x, spawn_y, width=18, height=22)
        self.anims = enemy_anims.get("jelly", {})
        self.base_x = float(spawn_x)
        self.base_y = float(spawn_y)
        self.can_yank_immediately = True

    @property
    def shock_active(self):
        return (self.anim_timer % 110) >= 78 and self.state != "STUNNED"

    def update(self, room):
        self.anim_timer += 1
        if self.flash_timer > 0:
            self.flash_timer -= 1
        if self.state == "YANKED":
            return
        if self.state == "STUNNED":
            self.stun_timer -= 1
            if self.stun_timer <= 0:
                self.state = "PATROL"
            return

        next_x = self.base_x + math.sin(self.anim_timer * 0.04) * 10.0
        next_y = self.base_y + math.sin(self.anim_timer * 0.065) * 30.0
        probe = pygame.Rect(int(next_x), int(next_y), self.width, self.height)
        if not room.rect_collides_with_solid(probe):
            self.x = next_x
            self.y = next_y
            self.rect.topleft = (int(self.x), int(self.y))

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.x - 3 - camera_x)
        sy = int(self.rect.y - 3 - camera_y)
        cx_s = int(self.center_x - camera_x)
        cy_s = int(self.center_y - camera_y)
        if assets and "cyan" in assets.lights:
            lt = assets.lights["cyan"]
            surface.blit(lt, (cx_s - lt.get_width() // 2, cy_s - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        frames = self.anims.get("idle", [])
        if frames:
            sp = frames[(self.anim_timer // 10) % len(frames)]
            draw_sprite_with_flash(surface, sp, sx, sy, getattr(self, "flash_timer", 0))
        else:
            pygame.draw.circle(surface, (85, 245, 255), (cx_s, cy_s), 10)
        if self.shock_active:
            r = 16 + (self.anim_timer % 5) * 2
            pygame.draw.circle(surface, (255, 245, 95), (cx_s, cy_s), r, 2)
            pygame.draw.circle(surface, (95, 250, 255), (cx_s, cy_s), r - 3, 1)


class FriendlyNPC:
    """
    Chapter 7F: Friendly NPC Frogs & Comic-Style Dialogue Bubbles!
    Supports:
      - 'elder': Elder Tree Frog with white beard, mystic robe, and glowing staff.
      - 'shopkeeper': Village Shopkeeper Frog with crimson vest, apron, and potion vial.
    When Froggy approaches within 64 px, a comic-book speech bubble with a triangular
    pointer tail and typewriter text reveal pops up above the NPC!
    Pressing [UP] (or calling `interact()`) cycles dialogue lines or purchases/claims
    the shopkeeper's tonic or the elder's blessing!
    """
    def __init__(self, x, y, kind="elder", name=None, dialogue=None, shop_cost=1, shop_item=None, enemy_anims=None):
        self.x = float(x)
        self.y = float(y)
        self.width = 32
        self.height = 42
        self.rect = pygame.Rect(int(self.x), int(self.y), self.width, self.height)
        self.kind = kind  # "elder" or "shopkeeper"
        if name:
            self.name = name
        else:
            self.name = "ELDER TREE FROG" if kind == "elder" else "VILLAGE SHOPKEEPER"
        if dialogue:
            self.dialogue_lines = list(dialogue)
        elif kind == "shopkeeper":
            self.dialogue_lines = [
                f"Welcome to my shop, Froggy! Press [UP] to trade {shop_cost} Bug for a Healing Tonic!",
                "Submarine vents ('o') refill Oxygen, and Cold Waterfalls ('c') cool volcanic heat!",
            ]
        else:
            self.dialogue_lines = [
                "Greetings, young amphibian! Use your 8-way tongue [Y] to swing across chasms!",
                "Seek the Cold Waterfall Mist in the Magma Chasm and Air Vents in the Sunken Grotto!",
            ]
        self.shop_cost = int(shop_cost)
        self.shop_item = shop_item or ("HEART NECTAR (+2 HP)" if kind == "shopkeeper" else "ELDER'S BLESSING")
        self.frames = []
        if enemy_anims:
            key = "npc_shopkeeper" if kind == "shopkeeper" else "npc_elder"
            self.frames = enemy_anims.get(key, [])

        self.anim_timer = random.randint(0, 40)
        self.facing_right = True
        self.player_near = False
        self.line_index = 0
        self.revealed_chars = 0
        self.typewriter_timer = 0
        self.purchases_made = 0

    def snap_to_ground(self, room):
        """Snaps the NPC's hitbox bottom flush onto the nearest solid platform tile below."""
        if room is None:
            return
        best_top = None
        probe_x = int(self.center_x)
        for tile in room.solid_tiles:
            if tile.left <= probe_x <= tile.right and tile.top >= int(self.y) - 8:
                if best_top is None or tile.top < best_top:
                    best_top = tile.top
        if best_top is not None and (best_top - self.y) <= 96:
            self.rect.bottom = best_top
            self.y = float(self.rect.y)

    @property
    def center_x(self):
        return self.x + self.width * 0.5

    @property
    def center_y(self):
        return self.y + self.height * 0.5

    @property
    def current_text(self):
        if not self.dialogue_lines:
            return ""
        return self.dialogue_lines[self.line_index % len(self.dialogue_lines)]

    def update(self, player, room, audio=None):
        self.anim_timer += 1
        if player is None:
            self.player_near = False
            return

        dx = player.center_x - self.center_x
        dy = player.center_y - self.center_y
        dist = math.hypot(dx, dy)
        was_near = self.player_near
        self.player_near = (dist <= 68.0)

        if self.player_near:
            self.facing_right = (dx >= 0)
            if not was_near:
                self.revealed_chars = 0
                self.typewriter_timer = 0
                if audio:
                    audio.play_sfx("npc_talk")
            full_len = len(self.current_text)
            if self.revealed_chars < full_len:
                self.typewriter_timer += 1
                self.revealed_chars = min(full_len, self.revealed_chars + 2)
                if self.typewriter_timer % 4 == 0 and audio:
                    audio.play_sfx("npc_talk")
        else:
            self.revealed_chars = 0

    def interact(self, player, room, audio=None):
        """
        Advances comic dialogue or triggers interactive shopkeeper emporium / elder blessing!
        Returns True if an interaction occurred.
        """
        if player is None:
            return False
        full_len = len(self.current_text)
        if self.revealed_chars < full_len:
            self.revealed_chars = full_len
            if audio:
                audio.play_sfx("npc_talk")
            return True

        if self.kind == "shopkeeper":
            # Chapter 7G: Launch modular interactive ShopMenu emporium!
            wm = getattr(room, "world_manager", None) or getattr(player, "world_manager_ref", None)
            if wm is not None:
                from .ui import ShopMenu
                wm.active_shop = ShopMenu(self.name, world_manager=wm)
            if audio:
                audio.play_sfx("select")
            return True
        else:
            # Advance to next line of dialogue
            self.line_index = (self.line_index + 1) % max(1, len(self.dialogue_lines))
            self.revealed_chars = 0
            # Elder Tree Frog bestows ancient wisdom & restores warmth/oxygen
            player.body_temp = 100.0
            player.oxygen = 100.0
            max_h = getattr(player, "max_hp", PLAYER_MAX_HP)
            if player.hp < max_h:
                player.hp = min(max_h, player.hp + 1)
            if room:
                room.show_banner(f"{self.name} BESTOWS ANCIENT AMPHIBIAN BLESSING!")
                room.spawn_particle_burst(self.center_x, self.center_y, (100, 245, 255), count=18)
            if audio:
                audio.play_sfx("npc_talk")
        return True

    def draw(self, surface, camera_x, camera_y, assets=None):
        sx = int(self.rect.centerx - camera_x)
        sy = int(self.rect.centery - camera_y)
        if assets:
            l_key = "gold" if self.kind == "shopkeeper" else "cyan"
            lt = assets.lights.get(l_key)
            if lt:
                surface.blit(lt, (sx - lt.get_width() // 2, sy - lt.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        if self.frames:
            frame = self.frames[(self.anim_timer // 16) % len(self.frames)]
            if not self.facing_right:
                frame = pygame.transform.flip(frame, True, False)
            draw_x = int(self.rect.centerx - frame.get_width() // 2 - camera_x)
            # 48x48 NPC sprites have feet anchored at y=46 (2px from bottom)
            draw_y = int(self.rect.bottom - frame.get_height() + 2 - camera_y)
            surface.blit(frame, (draw_x, draw_y))
        else:
            col = (210, 80, 60) if self.kind == "shopkeeper" else (70, 195, 115)
            pygame.draw.rect(surface, col, (int(self.rect.x - camera_x), int(self.rect.y - camera_y), self.width, self.height), border_radius=4)

    def draw_dialogue_bubble(self, surface, font, camera_x, camera_y):
        """
        Renders a crisp comic-book speech bubble above the NPC with:
          - Rounded parchment/comic card + drop shadow + ink border
          - Triangular pointer tail aimed at the NPC's head
          - Speaker title pill + wrapped typewriter text + '[UP] Talk/Trade' prompt
        """
        if not self.player_near or font is None:
            return

        shown_text = self.current_text[:max(1, self.revealed_chars)]
        # Word-wrap into up to 2 concise comic lines (~42 chars/line)
        words = shown_text.split(" ")
        lines = []
        current_line = ""
        for w in words:
            test = (current_line + " " + w).strip()
            if len(test) <= 44 or not current_line:
                current_line = test
            else:
                lines.append(current_line)
                current_line = w
        if current_line:
            lines.append(current_line)
        lines = lines[:3]

        if self.kind == "shopkeeper":
            prompt_str = "[UP] Trade/Buy"
        else:
            total_lines = max(1, len(self.dialogue_lines))
            prompt_str = (
                f"[UP] {self.line_index + 1}/{total_lines} Blessing"
                if total_lines > 1
                else "[UP] Next / Blessing"
            )
        header_str = f"{self.name}  ({prompt_str})"

        line_surfs = [font.render(line, True, (20, 26, 38)) for line in lines]
        header_surf = font.render(header_str, True, (255, 235, 110) if self.kind == "shopkeeper" else (130, 245, 255))

        content_w = max([header_surf.get_width()] + [s.get_width() for s in line_surfs] + [140])
        bubble_w = content_w + 16
        bubble_h = 18 + len(line_surfs) * 13 + 8

        npc_screen_x = int(self.center_x - camera_x)
        npc_screen_y = int(self.rect.top - camera_y)

        bx = max(8, min(INTERNAL_WIDTH - bubble_w - 8, npc_screen_x - bubble_w // 2))
        by = max(24, npc_screen_y - bubble_h - 12)

        bubble_rect = pygame.Rect(bx, by, bubble_w, bubble_h)
        shadow_rect = bubble_rect.move(2, 3)

        # 1. Drop shadow & comic speech bubble body
        pygame.draw.rect(surface, (10, 14, 24), shadow_rect, border_radius=6)
        pygame.draw.rect(surface, (248, 246, 236), bubble_rect, border_radius=6)
        border_col = (225, 165, 45) if self.kind == "shopkeeper" else (45, 165, 195)
        pygame.draw.rect(surface, border_col, bubble_rect, 2, border_radius=6)

        # 2. Speaker Header Ribbon inside top of bubble
        header_rect = pygame.Rect(bx + 2, by + 2, bubble_w - 4, 14)
        pygame.draw.rect(surface, (24, 32, 52), header_rect, border_radius=4)
        surface.blit(header_surf, (bx + 8, by + 3))

        # 3. Comic Speech Pointer Tail (Triangle pointing to NPC)
        tail_tip_x = max(bx + 12, min(bx + bubble_w - 12, npc_screen_x))
        tail_tip_y = by + bubble_h + 7
        tail_pts = [
            (tail_tip_x - 6, by + bubble_h - 1),
            (tail_tip_x + 6, by + bubble_h - 1),
            (tail_tip_x, tail_tip_y),
        ]
        pygame.draw.polygon(surface, (248, 246, 236), tail_pts)
        pygame.draw.lines(surface, border_col, False, [tail_pts[0], tail_pts[2], tail_pts[1]], 2)

        # 4. Render Typewriter Comic Text Lines
        for idx, l_surf in enumerate(line_surfs):
            surface.blit(l_surf, (bx + 8, by + 19 + idx * 13))

