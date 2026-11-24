"""
Froggy 16-Bit Metroidvania — Procedural SNES SFX Synthesizer & MIDI Audio Engine.
"""

from .constants import (
    io, math, os, random, struct, wave, pygame, np, HAS_NUMPY, midi_writer, HAS_MIDI_WRITER, PROJECT_ROOT
)


class RetroAudioEngine:
    """
    16-Bit Sound Effect Sample Bank & Multi-Track MIDI / Chiptune Audio Engine:
    Upgrades procedural waveforms to true 16-bit 44.1kHz stereo PCM WAV sample
    files stored in `assets/sfx/*.wav`, processed through an authentic SNES
    S-SMP / SPC700-inspired 8-tap stereo echo & reverb filter, multi-harmonic
    FM synthesis, and crunchy 16-bit transient layering.
    """
    SAMPLE_RATE = 44100

    def __init__(self):
        self.enabled = False
        self.sfx_dir = os.path.join(PROJECT_ROOT, "assets", "sfx")
        os.makedirs(self.sfx_dir, exist_ok=True)
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(self.SAMPLE_RATE, -16, 2, 512)
            self.enabled = True
            self.music_channel = pygame.mixer.Channel(0)
            self.music_channel.set_volume(0.48)

            # 1. Initialize Standard MIDI soundtrack files (.mid)
            music_dir = os.path.join(PROJECT_ROOT, "assets", "music")
            os.makedirs(music_dir, exist_ok=True)
            if HAS_MIDI_WRITER:
                req_midis = [
                    "volcanic_magma.mid",
                    "boss_shark.mid",
                    "boss_roc.mid",
                    "l2_tree_ascent.mid",
                    "l2_skyfrog.mid",
                ]
                if any(not os.path.exists(os.path.join(music_dir, m)) for m in req_midis):
                    midi_writer.build_all_midi_soundtrack()

            self.midi_files = {
                'level': os.path.join(music_dir, "jungle_vivaldi_reggae.mid"),
                'title': os.path.join(music_dir, "title_theme.mid"),
                'temple': os.path.join(music_dir, "temple_ruins.mid"),
                'cavern': os.path.join(music_dir, "bioluminescent_cavern.mid"),
                'sanctum': os.path.join(music_dir, "sanctum_mystery.mid"),
                'hound_palace': os.path.join(music_dir, "hound_palace.mid"),
                'victory': os.path.join(music_dir, "victory_sanctuary.mid"),
                'tree_ascent': os.path.join(music_dir, "l2_tree_ascent.mid"),
                'sky_clouds': os.path.join(music_dir, "l2_skyfrog.mid"),
                'boss': os.path.join(music_dir, "boss_mantis.mid"),
                'boss_mantis': os.path.join(music_dir, "boss_mantis.mid"),
                'boss_hound': os.path.join(music_dir, "boss_hound.mid"),
                'boss_toad': os.path.join(music_dir, "boss_toad.mid"),
                'boss_snowman': os.path.join(music_dir, "boss_snowman.mid"),
                'boss_shark': os.path.join(music_dir, "boss_shark.mid"),
                'boss_roc': os.path.join(music_dir, "boss_roc.mid"),
                'ice': os.path.join(music_dir, "ice_hot_springs.mid"),
                'volcanic': os.path.join(music_dir, "volcanic_magma.mid"),
                'underwater': os.path.join(music_dir, "sunken_grotto.mid"),
            }

            print("[Audio Engine] Building 16-Bit PCM/WAV Sound Effect Sample Bank & MIDI Soundtrack...")
            self.sfx = self._build_all_sfx()
            self.sounds = self.sfx
            self.music_tracks = self._build_all_music()
            self.current_track_name = None
            print("[Audio Engine] 16-Bit Sample Bank & Audio synthesis complete!")
        except Exception as err:
            print(f"[Audio Engine] Notice: Audio device unavailable ({err}). Running in silent mode.")

    @classmethod
    def _apply_snes_reverb(cls, samples, wet=0.28, decay=0.42, stereo_spread=True):
        """
        Applies an authentic SNES S-SMP / SPC700-style multi-tap stereo echo &
        FIR low-pass reverb tail to a 1D float sample array, returning a
        (N_with_tail, 2) float32 stereo array in [-1.0, 1.0].
        """
        sr = cls.SAMPLE_RATE
        if HAS_NUMPY:
            dry = np.asarray(samples, dtype=np.float32)
            tail_len = int(sr * 0.16) if wet > 0.05 else int(sr * 0.04)
            total_len = len(dry) + tail_len
            padded = np.zeros(total_len, dtype=np.float32)
            padded[:len(dry)] = dry

            # 16-bit DAC quantization crunch (simulating SNES BRR 16-bit sample warmth)
            padded = np.round(padded * 4096.0) / 4096.0

            left = padded.copy()
            right = padded.copy()

            if wet > 0.0:
                # 6-tap stereo echo network (delays in milliseconds inspired by SNES echo buffer)
                taps_l = [(17.0, 0.52), (34.0, 0.36 * decay), (53.0, 0.24 * decay), (79.0, 0.15 * decay * decay)]
                taps_r = [(23.0, 0.50), (41.0, 0.34 * decay), (61.0, 0.22 * decay), (89.0, 0.14 * decay * decay)]
                if not stereo_spread:
                    taps_r = taps_l

                echo_l = np.zeros(total_len, dtype=np.float32)
                echo_r = np.zeros(total_len, dtype=np.float32)
                for delay_ms, gain in taps_l:
                    d_samp = int(sr * (delay_ms / 1000.0))
                    if d_samp < total_len:
                        echo_l[d_samp:] += padded[:-d_samp] * gain
                for delay_ms, gain in taps_r:
                    d_samp = int(sr * (delay_ms / 1000.0))
                    if d_samp < total_len:
                        echo_r[d_samp:] += padded[:-d_samp] * gain

                # 3-point warm FIR low-pass damping on the wet reverb tail
                echo_l[1:-1] = 0.25 * echo_l[:-2] + 0.50 * echo_l[1:-1] + 0.25 * echo_l[2:]
                echo_r[1:-1] = 0.25 * echo_r[:-2] + 0.50 * echo_r[1:-1] + 0.25 * echo_r[2:]

                left = np.clip(left + echo_l * wet, -0.98, 0.98)
                right = np.clip(right + echo_r * wet, -0.98, 0.98)

            return np.column_stack((left, right))
        else:
            return samples

    @classmethod
    def _create_wav_sound(cls, samples, name=None, sfx_dir=None, wet=0.25, decay=0.40):
        """
        Packs float samples into a true 16-bit 44.1kHz stereo PCM WAV file
        (saving to `assets/sfx/<name>.wav` when `name` is provided) and returns
        a `pygame.mixer.Sound` instance.
        """
        wav_path = os.path.join(sfx_dir, f"{name}.wav") if (name and sfx_dir) else None
        if wav_path and os.path.exists(wav_path) and os.path.getsize(wav_path) > 256:
            try:
                return pygame.mixer.Sound(wav_path)
            except Exception:
                pass

        buf = io.BytesIO()
        wav_file = wave.open(buf, 'wb')
        if HAS_NUMPY:
            stereo = cls._apply_snes_reverb(samples, wet=wet, decay=decay)
            pcm16 = np.clip(stereo * 32767.0, -32767, 32767).astype('<i2')
            raw_bytes = pcm16.tobytes()
            wav_file.setnchannels(2)
            wav_file.setsampwidth(2)
            wav_file.setframerate(cls.SAMPLE_RATE)
            wav_file.writeframes(raw_bytes)
        else:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(cls.SAMPLE_RATE)
            data = bytearray()
            for s in samples:
                val = int(max(-32767, min(32767, s * 32767)))
                data.extend(struct.pack('<h', val))
            wav_file.writeframes(data)
        wav_file.close()

        wav_bytes = buf.getvalue()
        if wav_path:
            try:
                with open(wav_path, 'wb') as f:
                    f.write(wav_bytes)
            except Exception:
                pass

        buf.seek(0)
        return pygame.mixer.Sound(buf)

    def _register_sample(self, sfx_dict, name, samples, wet=0.26, decay=0.42):
        snd = self._create_wav_sound(samples, name=name, sfx_dir=self.sfx_dir, wet=wet, decay=decay)
        sfx_dict[name] = snd
        return snd

    def _build_all_sfx(self):
        sr = self.SAMPLE_RATE
        sfx = {}
        rng = random.Random(1616)

        # 1. Jump: Warm 16-bit rising FM triangle + sub-octave spring (150 Hz -> 520 Hz)
        n = int(sr * 0.13)
        samples = []
        for i in range(n):
            t = i / sr
            f = 150.0 + ((t / 0.13) ** 1.15) * 370.0
            p = (f * t) % 1.0
            tri = 4.0 * abs(p - 0.5) - 1.0
            sub = math.sin(2.0 * math.pi * (f * 0.5) * t) * 0.35
            overtone = math.sin(2.0 * math.pi * (f * 2.0) * t) * 0.18
            env = (1.0 - t / 0.13) ** 0.85
            samples.append((tri * 0.45 + sub + overtone) * env * 0.65)
        self._register_sample(sfx, 'jump', samples, wet=0.22, decay=0.35)

        # 2. Double Jump: Crisp dual-harmonic air-kick chirp + SNES shimmer
        n = int(sr * 0.15)
        samples = []
        for i in range(n):
            t = i / sr
            f = 340.0 + (t / 0.15) * 520.0
            pulse = 1.0 if ((f * t) % 1.0) < 0.32 else -1.0
            bell = math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.4
            whoosh = (rng.random() * 2.0 - 1.0) * max(0.0, 1.0 - t * 28.0) * 0.25
            env = (1.0 - t / 0.15)
            samples.append((pulse * 0.38 + bell * 0.32 + whoosh) * env)
        self._register_sample(sfx, 'double_jump', samples, wet=0.28, decay=0.45)

        # 3. Wall Jump: Crunchy stone kick-off thud + spring pop
        n = int(sr * 0.13)
        samples = []
        for i in range(n):
            t = i / sr
            f = 260.0 - (t / 0.13) * 110.0 if t < 0.04 else 180.0 + ((t - 0.04) / 0.09) * 320.0
            tri = 4.0 * abs(((f * t) % 1.0) - 0.5) - 1.0
            crunch = (rng.random() * 2.0 - 1.0) * max(0.0, 1.0 - t * 32.0)
            thud = math.sin(2.0 * math.pi * 92.0 * t) * max(0.0, 1.0 - t * 25.0)
            samples.append((tri * 0.38 + crunch * 0.34 + thud * 0.45) * (1.0 - t / 0.13))
        self._register_sample(sfx, 'wall_jump', samples, wet=0.26, decay=0.40)

        # 4. Tongue Whip & SNES Reverb Slap ('tongue' & 'reverb_slap'):
        # High-velocity whip snap transient + wet resonant slap + cathedral stereo echo
        n = int(sr * 0.14)
        samples = []
        for i in range(n):
            t = i / sr
            # Initial whip crack (0..25ms) followed by resonant wet slap (25..75ms)
            crack_noise = (rng.random() * 2.0 - 1.0) * math.exp(-t * 55.0) * 0.65
            slap_burst = (rng.random() * 2.0 - 1.0) * math.exp(-((t - 0.028) ** 2) * 3200.0) * 0.75
            f = 780.0 * math.exp(-t * 18.0) + 140.0
            fm_body = math.sin(2.0 * math.pi * f * t + 2.2 * math.sin(2.0 * math.pi * 240.0 * t)) * 0.48
            env = max(0.0, 1.0 - t / 0.14)
            samples.append((crack_noise + slap_burst + fm_body) * env)
        tongue_snd = self._register_sample(sfx, 'tongue', samples, wet=0.45, decay=0.60)
        sfx['reverb_slap'] = self._register_sample(sfx, 'reverb_slap', samples, wet=0.52, decay=0.68)

        # 5. Grapple Latch: Castlevania-style rich FM metallic temple bell clink
        n = int(sr * 0.22)
        samples = []
        for i in range(n):
            t = i / sr
            mod = math.sin(2.0 * math.pi * 2460.0 * t) * math.exp(-t * 28.0) * 1.8
            s1 = math.sin(2.0 * math.pi * 987.77 * t + mod) * 0.38
            s2 = math.sin(2.0 * math.pi * 1480.0 * t) * 0.28
            s3 = math.sin(2.0 * math.pi * 2960.0 * t) * math.exp(-t * 35.0) * 0.20
            samples.append((s1 + s2 + s3) * math.exp(-t * 16.0))
        self._register_sample(sfx, 'latch', samples, wet=0.38, decay=0.55)

        # 6. Spore Boomerang: Spinning stereo phaser / rotor blade oscillation
        n = int(sr * 0.18)
        samples = []
        for i in range(n):
            t = i / sr
            f = 360.0 + math.sin(2.0 * math.pi * 34.0 * t) * 135.0
            sq = 1.0 if ((f * t) % 1.0) < 0.36 else -1.0
            sine = math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.3
            samples.append((sq * 0.32 + sine) * (1.0 - t / 0.18))
        self._register_sample(sfx, 'spore', samples, wet=0.30, decay=0.45)

        # 7. Enemy Stun: Rich 16-bit FM spring boing & dizzy star warble
        n = int(sr * 0.22)
        samples = []
        for i in range(n):
            t = i / sr
            f = max(120.0, 560.0 - t * 1350.0) + math.sin(2.0 * math.pi * 28.0 * t) * 85.0
            harm = math.sin(2.0 * math.pi * (f * 2.0) * t) * 0.25
            samples.append((math.sin(2.0 * math.pi * f * t) * 0.55 + harm) * (1.0 - t / 0.22))
        self._register_sample(sfx, 'stun', samples, wet=0.28, decay=0.42)

        # 8. Enemy Swallow / Eat: Crunchy chitin gulp + 16-bit restorative harp chime
        n = int(sr * 0.26)
        samples = []
        for i in range(n):
            t = i / sr
            if t < 0.08:
                f = 190.0 + (t / 0.08) * 360.0
                crunch = (rng.random() * 2.0 - 1.0) * 0.28 * math.sin(math.pi * (t / 0.08))
                v = (4.0 * abs(((f * t) % 1.0) - 0.5) - 1.0) * 0.38 + crunch
            else:
                t2 = t - 0.08
                c1 = math.sin(2.0 * math.pi * 523.25 * t2) * 0.28
                c2 = math.sin(2.0 * math.pi * 659.25 * t2) * 0.26
                c3 = math.sin(2.0 * math.pi * 783.99 * t2) * 0.22
                v = (c1 + c2 + c3) * math.exp(-t2 * 12.0)
            samples.append(v)
        self._register_sample(sfx, 'eat', samples, wet=0.32, decay=0.48)

        # 9. Hurt: Heavy 16-bit crunch impact + descending synth groan
        n = int(sr * 0.20)
        samples = []
        for i in range(n):
            t = i / sr
            noise = (rng.random() * 2.0 - 1.0) * 0.48 * math.exp(-t * 14.0)
            f = max(52.0, 195.0 - t * 520.0)
            sq = (1.0 if ((f * t) % 1.0) < 0.5 else -1.0) * 0.35
            sub = math.sin(2.0 * math.pi * (f * 0.5) * t) * 0.40
            samples.append((noise + sq + sub) * (1.0 - t / 0.20))
        self._register_sample(sfx, 'hurt', samples, wet=0.25, decay=0.38)

        # 10. Door Portal: Shimmering crystal rune arpeggio with deep temple reverb
        n = int(sr * 0.32)
        samples = []
        pitches = [440.0, 554.37, 659.25, 880.0]
        for i in range(n):
            t = i / sr
            idx = min(3, int(t / 0.08))
            f = pitches[idx]
            local_t = t % 0.08
            s1 = math.sin(2.0 * math.pi * f * t) * 0.38
            s2 = math.sin(2.0 * math.pi * (f * 2.0) * t) * 0.18
            samples.append((s1 + s2) * (1.0 - local_t / 0.08))
        self._register_sample(sfx, 'door', samples, wet=0.45, decay=0.62)

        # 11. Cursor Move: Crisp 16-bit woodblock/marimba menu tick
        n = int(sr * 0.045)
        samples = []
        for i in range(n):
            t = i / sr
            s = math.sin(2.0 * math.pi * 740.0 * t + math.sin(2.0 * math.pi * 1480.0 * t)) * math.exp(-t * 65.0) * 0.45
            samples.append(s)
        self._register_sample(sfx, 'cursor', samples, wet=0.18, decay=0.25)

        # 12. Cursor Select: Two-tone 16-bit brass/bell affirmative fanfare
        n = int(sr * 0.16)
        samples = []
        for i in range(n):
            t = i / sr
            f = 523.25 if t < 0.075 else 783.99
            local_t = t if t < 0.075 else (t - 0.075)
            s = math.sin(2.0 * math.pi * f * t) * 0.35 + math.sin(2.0 * math.pi * (f * 2.0) * t) * 0.20
            samples.append(s * math.exp(-local_t * 14.0))
        self._register_sample(sfx, 'select', samples, wet=0.30, decay=0.45)

        # 13. Game Over: Dramatic descending cathedral pipe organ chords
        n = int(sr * 0.68)
        samples = []
        sad_pitches = [392.0, 349.23, 329.63, 261.63]
        for i in range(n):
            t = i / sr
            idx = min(3, int(t / 0.17))
            f = sad_pitches[idx]
            local_t = t % 0.17
            o1 = math.sin(2.0 * math.pi * f * t) * 0.32
            o2 = math.sin(2.0 * math.pi * (f * 0.5) * t) * 0.25
            o3 = math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.15
            samples.append((o1 + o2 + o3) * (1.0 - local_t / 0.17))
        self._register_sample(sfx, 'game_over', samples, wet=0.48, decay=0.65)

        # 14. Boss Core Hit: Heavy metallic armor clang + sub-bass impact
        n = int(sr * 0.25)
        samples = []
        for i in range(n):
            t = i / sr
            c1 = math.sin(2.0 * math.pi * 920.0 * t + 1.5 * math.sin(2.0 * math.pi * 1380.0 * t)) * 0.35
            c2 = math.sin(2.0 * math.pi * 1540.0 * t) * 0.28
            sub = math.sin(2.0 * math.pi * 75.0 * t) * math.exp(-t * 22.0) * 0.45
            noise = (rng.random() * 2.0 - 1.0) * 0.35 * math.exp(-t * 28.0)
            samples.append((c1 + c2 + sub + noise) * math.exp(-t * 12.0))
        self._register_sample(sfx, 'boss_hit', samples, wet=0.42, decay=0.58)

        # 15. Boss Awakening Roar: Menacing colossus screech + cavern sub-bass tremor
        n = int(sr * 0.58)
        samples = []
        for i in range(n):
            t = i / sr
            env = (1.0 - t / 0.58)
            screech_f = 580.0 - t * 420.0 + math.sin(2.0 * math.pi * 48.0 * t) * 95.0
            saw = 2.0 * ((screech_f * t) % 1.0) - 1.0
            sub = math.sin(2.0 * math.pi * 56.0 * t) * 0.48
            noise = (rng.random() * 2.0 - 1.0) * 0.24
            samples.append((saw * 0.32 + sub + noise) * env)
        self._register_sample(sfx, 'boss_roar', samples, wet=0.48, decay=0.65)

        # 16. Water Splash: Bubbly plunge & resonant droplet cascade
        n = int(sr * 0.24)
        samples = []
        for i in range(n):
            t = i / sr
            f = 220.0 + math.sin(2.0 * math.pi * 38.0 * t) * 95.0 + t * 260.0
            sine = math.sin(2.0 * math.pi * max(45.0, f) * t) * 0.38
            noise = (rng.random() * 2.0 - 1.0) * 0.32 * math.exp(-t * 14.0)
            env = max(0.0, 1.0 - t / 0.24)
            samples.append((sine + noise) * env)
        self._register_sample(sfx, 'splash', samples, wet=0.35, decay=0.50)

        # 17. Crunchy Stomp Thud ('stomp'):
        # Deep 62Hz sub-bass thud + bitcrushed 16-bit shell crunch + rising rebound pop
        n = int(sr * 0.19)
        samples = []
        held_noise = 0.0
        for i in range(n):
            t = i / sr
            # Sample-and-hold decimated crunch noise (every 6 samples = ~7.3kHz gritty SNES crunch)
            if i % 6 == 0:
                held_noise = (rng.random() * 2.0 - 1.0)
            crunch = held_noise * math.exp(-t * 26.0) * 0.52
            # Heavy sub-bass thud sweeping 135Hz -> 48Hz
            thud_f = 48.0 + 87.0 * math.exp(-t * 32.0)
            thud = math.sin(2.0 * math.pi * thud_f * t) * math.exp(-t * 16.0) * 0.68
            # Rising rebound harmonic pop after 35ms
            rebound = 0.0
            if t > 0.035:
                rt = t - 0.035
                rf = 165.0 + (rt / 0.155) * 410.0
                rebound = (4.0 * abs(((rf * rt) % 1.0) - 0.5) - 1.0) * (1.0 - rt / 0.155) * 0.38
            samples.append(crunch + thud + rebound)
        self._register_sample(sfx, 'stomp', samples, wet=0.32, decay=0.45)

        # 18. Power-Up Fanfare: Rich 16-bit triad fanfare (C4 - E4 - G4 - C5)
        n = int(sr * 0.40)
        samples = []
        fanfare_notes = [261.63, 329.63, 392.00, 523.25]
        for i in range(n):
            t = i / sr
            idx = min(3, int(t / 0.10))
            f = fanfare_notes[idx]
            local_t = t % 0.10
            sq = (1.0 if ((f * t) % 1.0) < 0.45 else -1.0) * 0.26
            sine = math.sin(2.0 * math.pi * f * t) * 0.28 + math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.14
            env = max(0.0, 1.0 - local_t / 0.10)
            samples.append((sq + sine) * env)
        self._register_sample(sfx, 'powerup', samples, wet=0.38, decay=0.55)

        # 19. Dread Hound Bark: Deep mechanical beast bark with pitch drop
        n = int(sr * 0.24)
        samples = []
        for i in range(n):
            t = i / sr
            f = max(65.0, 240.0 - t * 750.0)
            saw = 2.0 * ((f * t) % 1.0) - 1.0
            noise = (rng.random() * 2.0 - 1.0) * 0.35
            env = max(0.0, 1.0 - t / 0.24)
            samples.append((saw * 0.4 + noise * 0.3) * env)
        self._register_sample(sfx, 'hound_bark', samples, wet=0.34, decay=0.48)

        # 20. Dread Hound Colossus Roar: Low sub-bass growl & resonant beast tremor
        n = int(sr * 0.65)
        samples = []
        for i in range(n):
            t = i / sr
            mod = math.sin(2.0 * math.pi * 18.0 * t) * 35.0
            f = max(45.0, 160.0 - t * 140.0 + mod)
            saw = 2.0 * ((f * t) % 1.0) - 1.0
            sub = math.sin(2.0 * math.pi * 52.0 * t) * 0.5
            noise = (rng.random() * 2.0 - 1.0) * 0.32
            env = math.sin(math.pi * (t / 0.65)) * (1.0 - t * 0.5)
            samples.append((saw * 0.35 + sub + noise) * env)
        self._register_sample(sfx, 'hound_roar', samples, wet=0.45, decay=0.62)

        # 21. Giga Toad Seismic Ground Pound Slam: Deep bass tremor + stone crash
        n = int(sr * 0.34)
        samples = []
        for i in range(n):
            t = i / sr
            f = max(38.0, 115.0 - t * 240.0)
            sub = math.sin(2.0 * math.pi * f * t) * 0.58
            noise = (rng.random() * 2.0 - 1.0) * 0.48 * max(0.0, 1.0 - t * 7.5)
            env = max(0.0, 1.0 - t / 0.34)
            samples.append((sub + noise) * env)
        self._register_sample(sfx, 'toad_slam', samples, wet=0.40, decay=0.58)

        # 22. Giga Toad Brawler Grunt: Guttural bullfrog combat roar
        n = int(sr * 0.22)
        samples = []
        for i in range(n):
            t = i / sr
            f = 95.0 + math.sin(2.0 * math.pi * 18.0 * t) * 25.0
            saw = (2.0 * ((f * t) % 1.0) - 1.0) * 0.45
            noise = (rng.random() * 2.0 - 1.0) * 0.25
            env = max(0.0, 1.0 - t / 0.22)
            samples.append((saw + noise) * env)
        self._register_sample(sfx, 'toad_grunt', samples, wet=0.32, decay=0.46)

        # 23. Crystal Ice Shattering ('ice_shatter'):
        # 6 inharmonic crystalline bell partials + high-frequency ice shard bursts + stereo reverb
        n = int(sr * 0.30)
        samples = []
        crystal_freqs = [1760.0, 2380.0, 3120.0, 3950.0, 4820.0, 5680.0]
        shard_offsets = [0.0, 0.025, 0.055, 0.095]
        for i in range(n):
            t = i / sr
            chime_sum = 0.0
            for idx, cf in enumerate(crystal_freqs):
                t_start = shard_offsets[idx % len(shard_offsets)]
                if t >= t_start:
                    lt = t - t_start
                    chime_sum += math.sin(2.0 * math.pi * cf * lt) * math.exp(-lt * (18.0 + idx * 3.5)) * 0.16
            shard_crack = (rng.random() * 2.0 - 1.0) * math.exp(-t * 28.0) * 0.42
            samples.append(chime_sum + shard_crack)
        self._register_sample(sfx, 'ice_shatter', samples, wet=0.50, decay=0.68)

        # 24. Waterfall Cooling Mist Sizzle ('sizzle_mist'):
        # Refreshing cool waterfall mist hiss + soothing harmonic fifth chime
        n = int(sr * 0.26)
        samples = []
        for i in range(n):
            t = i / sr
            mist_noise = (rng.random() * 2.0 - 1.0) * math.sin(math.pi * (t / 0.26)) * 0.28
            c1 = math.sin(2.0 * math.pi * 587.33 * t) * math.exp(-t * 10.0) * 0.25
            c2 = math.sin(2.0 * math.pi * 880.00 * t) * math.exp(-t * 10.0) * 0.22
            samples.append(mist_noise + c1 + c2)
        self._register_sample(sfx, 'sizzle_mist', samples, wet=0.44, decay=0.60)

        # 25. Submarine Air Bubble Refill Pop ('bubble_pop'):
        # Deep submarine resonant water bloop + crisp oxygen bubble pop
        n = int(sr * 0.20)
        samples = []
        for i in range(n):
            t = i / sr
            if t < 0.09:
                f = 260.0 + ((t / 0.09) ** 1.6) * 580.0
                bloop = math.sin(2.0 * math.pi * f * t) * math.sin(math.pi * (t / 0.09)) * 0.52
            else:
                t2 = t - 0.09
                f2 = 420.0 + ((t2 / 0.11) ** 1.8) * 760.0
                bloop = math.sin(2.0 * math.pi * f2 * t2) * math.exp(-t2 * 22.0) * 0.58
            samples.append(bloop)
        self._register_sample(sfx, 'bubble_pop', samples, wet=0.42, decay=0.58)

        # 26. Friendly NPC Frog Voice Blip ('npc_talk'):
        # Expressive 16-bit amphibian ribbit/croak formant blip for comic speech bubbles
        n = int(sr * 0.065)
        samples = []
        for i in range(n):
            t = i / sr
            f = 280.0 + math.sin(2.0 * math.pi * 24.0 * t) * 90.0 + (t / 0.065) * 140.0
            ribbit = math.sin(2.0 * math.pi * f * t + 1.4 * math.sin(2.0 * math.pi * (f * 2.0) * t))
            env = math.sin(math.pi * (t / 0.065))
            samples.append(ribbit * env * 0.36)
        self._register_sample(sfx, 'npc_talk', samples, wet=0.22, decay=0.32)

        # 27. Village Shopkeeper Purchase Chime ('shop_buy'):
        # Classic 16-bit merchant coin clink + bright major triad bell register
        n = int(sr * 0.28)
        samples = []
        for i in range(n):
            t = i / sr
            if t < 0.07:
                s = math.sin(2.0 * math.pi * 987.77 * t) * math.exp(-t * 24.0) * 0.45
            else:
                t2 = t - 0.07
                s = (
                    math.sin(2.0 * math.pi * 1318.51 * t2) * 0.35 +
                    math.sin(2.0 * math.pi * 1975.53 * t2) * 0.25
                ) * math.exp(-t2 * 12.0)
            samples.append(s)
        self._register_sample(sfx, 'shop_buy', samples, wet=0.38, decay=0.52)

        # 28. Slush Meltdown Splat ('splat'):
        n = int(sr * 0.28)
        samples = []
        for i in range(n):
            t = i / sr
            f = 180.0 - t * 320.0 + math.sin(2.0 * math.pi * 35.0 * t) * 45.0
            squelch = math.sin(2.0 * math.pi * max(40.0, f) * t) * 0.42
            noise = (rng.random() * 2.0 - 1.0) * 0.35 * math.exp(-t * 10.0)
            samples.append((squelch + noise) * (1.0 - t / 0.28))
        self._register_sample(sfx, 'splat', samples, wet=0.35, decay=0.48)

        # 29. Muhlaser Frogbeam Blast ('laser_beam'):
        # Sci-fi 16-bit plasma cannon discharge + resonant sub-bass beam hum
        n = int(sr * 0.38)
        samples = []
        for i in range(n):
            t = i / sr
            f = 880.0 * math.exp(-t * 4.5) + 140.0 + math.sin(2.0 * math.pi * 55.0 * t) * 45.0
            saw = (2.0 * ((f * t) % 1.0) - 1.0) * 0.38
            sub = math.sin(2.0 * math.pi * 82.0 * t) * 0.42
            spark = (rng.random() * 2.0 - 1.0) * 0.25 * math.exp(-t * 12.0)
            env = max(0.0, 1.0 - t / 0.38)
            samples.append((saw + sub + spark) * env)
        self._register_sample(sfx, 'laser_beam', samples, wet=0.42, decay=0.60)

        # 30. Shield Clang ('shield_clang'):
        # Metallic deflection ring when hitting an armored boss shield
        n = int(sr * 0.16)
        samples = []
        for i in range(n):
            t = i / sr
            ring = (
                math.sin(2.0 * math.pi * 1240.0 * t) * 0.38 +
                math.sin(2.0 * math.pi * 1890.0 * t) * 0.28 +
                math.sin(2.0 * math.pi * 2720.0 * t) * 0.18
            ) * math.exp(-t * 24.0)
            samples.append(ring)
        self._register_sample(sfx, 'shield_clang', samples, wet=0.35, decay=0.48)

        # 31. Environmental Damage Tick ('env_damage'):
        # Subtle, distinct taking-damage tick for environmental conditions (hypothermia, overheat, drowning)
        n = int(sr * 0.16)
        samples = []
        for i in range(n):
            t = i / sr
            thud = math.sin(2.0 * math.pi * 75.0 * t) * math.exp(-t * 22.0) * 0.35
            snap = (rng.random() * 2.0 - 1.0) * math.exp(-t * 55.0) * 0.22
            samples.append((thud + snap) * (1.0 - t / 0.16))
        self._register_sample(sfx, 'env_damage', samples, wet=0.20, decay=0.30)

        # 32. Breath of the Wild style 1-Heart Low HP Chime ('low_hp_chime'):
        # Gentle, non-annoying dual-tone warning harmonic (E6 -> B5)
        n = int(sr * 0.36)
        samples = []
        for i in range(n):
            t = i / sr
            if t < 0.12:
                s = math.sin(2.0 * math.pi * 1318.51 * t) * math.exp(-t * 14.0) * 0.24
            else:
                t2 = t - 0.12
                s = math.sin(2.0 * math.pi * 987.77 * t2) * math.exp(-t2 * 10.0) * 0.20
            samples.append(s)
        self._register_sample(sfx, 'low_hp_chime', samples, wet=0.35, decay=0.55)

        # 33. Shivering Cold Warning Chime ('cold_warning'):
        # Crystalline shivering frost bell
        n = int(sr * 0.28)
        samples = []
        for i in range(n):
            t = i / sr
            f = 1760.0 + math.sin(2.0 * math.pi * 18.0 * t) * 80.0
            s = math.sin(2.0 * math.pi * f * t) * math.exp(-t * 12.0) * 0.22
            samples.append(s)
        self._register_sample(sfx, 'cold_warning', samples, wet=0.38, decay=0.55)

        # 34. Volcanic Heat Overheat Warning Chime ('heat_warning'):
        # Warm sizzling harmonic pulse
        n = int(sr * 0.28)
        samples = []
        for i in range(n):
            t = i / sr
            f = 520.0 + math.sin(2.0 * math.pi * 12.0 * t) * 60.0
            s = math.sin(2.0 * math.pi * f * t) * math.exp(-t * 10.0) * 0.24
            noise = (rng.random() * 2.0 - 1.0) * math.exp(-t * 20.0) * 0.08
            samples.append((s + noise) * (1.0 - t / 0.28))
        self._register_sample(sfx, 'heat_warning', samples, wet=0.30, decay=0.45)

        # 35. Submarine Low Oxygen Sonar Chime ('oxygen_warning'):
        # Breathless submarine sonar pulse
        n = int(sr * 0.32)
        samples = []
        for i in range(n):
            t = i / sr
            f = 440.0 + (t / 0.32) * 220.0
            s = (math.sin(2.0 * math.pi * f * t) * 0.26 + math.sin(2.0 * math.pi * (f * 2.0) * t) * 0.12) * math.exp(-t * 8.0)
            samples.append(s)
        self._register_sample(sfx, 'oxygen_warning', samples, wet=0.45, decay=0.60)

        # 36. Falo's Heart Relic Activation ('falo_heart'):
        # Shimmering icy crystal resonance & glacial thaw
        n = int(sr * 0.45)
        samples = []
        for i in range(n):
            t = i / sr
            f = 660.0 + (t / 0.45) * 1200.0
            s = math.sin(2.0 * math.pi * f * t) * 0.30 + math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.18
            shimmer = math.sin(2.0 * math.pi * 32.0 * t) * 0.12
            samples.append((s + shimmer) * (1.0 - t / 0.45) * 0.8)
        self._register_sample(sfx, 'falo_heart', samples, wet=0.45, decay=0.65)

        # 37. Quick-Slot Cooldown Denial Click ('cooldown'):
        n = int(sr * 0.08)
        samples = []
        for i in range(n):
            t = i / sr
            click = math.sin(2.0 * math.pi * 320.0 * t) * math.exp(-t * 70.0) * 0.28
            samples.append(click)
        self._register_sample(sfx, 'cooldown', samples, wet=0.15, decay=0.25)

        # 38. Giga Toad Fearsome Heavy Footstep / Meteor Jump-Slam Impact ('toad_land_heavy'):
        n = int(sr * 0.56)
        samples = []
        for i in range(n):
            t = i / sr
            sub_f = max(24.0, 118.0 * math.exp(-t * 9.5))
            sub = math.sin(2.0 * math.pi * sub_f * t) * 0.80 * math.exp(-t * 3.6)
            quake_overtone = math.sin(2.0 * math.pi * (sub_f * 2.02) * t) * 0.34 * math.exp(-t * 5.2)
            rumble = (rng.random() * 2.0 - 1.0) * 0.55 * math.exp(-t * 6.5)
            debris_crackle = ((rng.random() * 2.0 - 1.0) * 0.38 * math.exp(-abs(t - 0.14) * 18.0)) if t > 0.04 else 0.0
            crack = math.sin(2.0 * math.pi * 185.0 * t) * 0.42 * math.exp(-t * 20.0)
            samples.append(max(-0.98, min(0.98, sub + quake_overtone + rumble + debris_crackle + crack)))
        self._register_sample(sfx, 'toad_land_heavy', samples, wet=0.52, decay=0.68)

        # 39. Giga Toad Fearsome Stomp Shockwave Crush ('toad_stomp_impact'):
        n = int(sr * 0.36)
        samples = []
        for i in range(n):
            t = i / sr
            f = 235.0 * math.exp(-t * 11.5) + 38.0
            body = math.sin(2.0 * math.pi * f * t) * 0.72 * math.exp(-t * 6.2)
            punch = math.sin(2.0 * math.pi * (f * 1.5) * t) * 0.32 * math.exp(-t * 10.0)
            smack = (rng.random() * 2.0 - 1.0) * 0.48 * math.exp(-t * 18.0)
            samples.append(max(-0.98, min(0.98, body + punch + smack)))
        self._register_sample(sfx, 'toad_stomp_impact', samples, wet=0.42, decay=0.55)

        # 40. Giga Toad Brawler Punch Whoosh ('toad_punch_whoosh'):
        n = int(sr * 0.24)
        samples = []
        for i in range(n):
            t = i / sr
            sweep_f = 240.0 - 170.0 * (t / 0.24)
            whoosh = math.sin(2.0 * math.pi * sweep_f * t) * 0.32 * math.sin(math.pi * t / 0.24)
            wind = (rng.random() * 2.0 - 1.0) * 0.42 * math.sin(math.pi * t / 0.24)
            samples.append(max(-0.98, min(0.98, whoosh + wind)))
        self._register_sample(sfx, 'toad_punch_whoosh', samples, wet=0.35, decay=0.45)

        # 41. Giga Toad Colosseum Wall Crash ('toad_wall_crash'):
        n = int(sr * 0.48)
        samples = []
        for i in range(n):
            t = i / sr
            boom_f = max(24.0, 118.0 * math.exp(-t * 7.0))
            boom = math.sin(2.0 * math.pi * boom_f * t) * 0.72 * math.exp(-t * 3.8)
            rubble = (rng.random() * 2.0 - 1.0) * 0.52 * math.exp(-t * 6.5)
            samples.append(max(-0.98, min(0.98, boom + rubble)))
        self._register_sample(sfx, 'toad_wall_crash', samples, wet=0.48, decay=0.65)

        # 42. Falo Summoned Frosty Wind Gale ('frost_wind'):
        n = int(sr * 0.55)
        samples = []
        prev = 0.0
        for i in range(n):
            t = i / sr
            raw = rng.random() * 2.0 - 1.0
            prev = prev * 0.86 + raw * 0.14
            env = math.sin(math.pi * t / 0.55)
            whistle = math.sin(2.0 * math.pi * (440.0 + 180.0 * math.sin(2.0 * math.pi * 3.5 * t)) * t) * 0.16
            samples.append(max(-0.98, min(0.98, (prev * 2.2 + whistle) * env * 0.75)))
        self._register_sample(sfx, 'frost_wind', samples, wet=0.52, decay=0.68)

        # Register alias for legacy/checkpoint triggers
        sfx['checkpoint'] = sfx['powerup']

        return sfx

    def _build_jamaican_track(self, bpm, pattern):
        """Synthesizes the upbeat Jamaican Dub / Reggae level theme."""
        sr = self.SAMPLE_RATE
        step_dur = 60.0 / (bpm * 4.0)

        if HAS_NUMPY:
            num_steps = len(pattern)
            step_samples = int(sr * step_dur)
            total_samples = num_steps * step_samples
            out = np.zeros(total_samples, dtype=np.float32)
            t_step = np.linspace(0, step_dur, step_samples, endpoint=False)

            for i, (b_freq, (sk1, sk2), l_freq, drum) in enumerate(pattern):
                start = i * step_samples
                end = start + step_samples
                s = np.zeros(step_samples, dtype=np.float32)

                # 1. Warm Dub Bass (Triangle + Sub-Bass Sine)
                if b_freq > 0:
                    phase = (b_freq * t_step) % 1.0
                    tri = 4.0 * np.abs(phase - 0.5) - 1.0
                    sub = np.sin(2.0 * np.pi * b_freq * t_step) * 0.25
                    env_b = np.maximum(0.0, 1.0 - t_step / step_dur)
                    s += (tri + sub) * 0.35 * env_b

                # 2. Reggae Skank Chords (Offbeat percussive chops)
                if sk1 > 0:
                    p1 = (sk1 * t_step) % 1.0
                    p2 = (sk2 * t_step) % 1.0
                    sq1 = np.where(p1 < 0.35, 1.0, -1.0)
                    sq2 = np.where(p2 < 0.35, 1.0, -1.0)
                    env_sk = np.maximum(0.0, 1.0 - t_step * 16.0)
                    s += (sq1 + sq2) * 0.12 * env_sk

                # 3. Whimsical Island Froggy Lead
                if l_freq > 0:
                    vib = np.sin(2.0 * np.pi * 5.5 * t_step) * (l_freq * 0.02)
                    mf = l_freq + vib
                    p_lead = (mf * t_step) % 1.0
                    pulse = np.where(p_lead < 0.25, 1.0, -1.0)
                    env_l = np.maximum(0.0, 1.0 - t_step * 2.2)
                    s += pulse * 0.18 * env_l

                # 4. One-Drop Drums
                if drum in ('k', 'd'):
                    freq_k = np.maximum(35.0, 130.0 - t_step * 650.0)
                    kick = np.sin(2.0 * np.pi * freq_k * t_step) * 0.40 * np.maximum(0.0, 1.0 - t_step * 14.0)
                    s += kick
                if drum in ('s', 'd', 'f'):
                    noise = (np.random.rand(step_samples) * 2.0 - 1.0) * 0.22 * np.maximum(0.0, 1.0 - t_step * 15.0)
                    rim = np.sin(2.0 * np.pi * 220.0 * t_step) * 0.18 * np.maximum(0.0, 1.0 - t_step * 20.0)
                    s += noise + rim
                if drum == 'h':
                    hat = (np.random.rand(step_samples) * 2.0 - 1.0) * 0.06 * np.maximum(0.0, 1.0 - t_step * 38.0)
                    s += hat

                out[start:end] = s

            out = np.clip(out, -0.95, 0.95)
            pcm16 = (out * 32767).astype(np.int16)
            stereo = np.repeat(pcm16[:, np.newaxis], 2, axis=1)
            return pygame.sndarray.make_sound(stereo)
        else:
            return self._create_wav_sound([0.0] * 1000)

    def _build_sinister_boss_track(self, bpm, pattern):
        """
        Synthesizes a dark, menacing 16-bit Boss Theme for the Emperor Mantis!
        Unlike the cheerful Jamaican groove, this uses:
          - Aggressive Sawtooth + Sub-Octave Bass ostinato
          - Dissonant Gothic Cathedral Organ chords (detuned harmonics)
          - Piercing Phrygian Dominant / Harmonic Minor lead with eerie vibrato
          - Driving double-kick & metallic industrial snare percussion
        """
        sr = self.SAMPLE_RATE
        step_dur = 60.0 / (bpm * 4.0)

        if HAS_NUMPY:
            num_steps = len(pattern)
            step_samples = int(sr * step_dur)
            total_samples = num_steps * step_samples
            out = np.zeros(total_samples, dtype=np.float32)
            t_step = np.linspace(0, step_dur, step_samples, endpoint=False)

            for i, (b_freq, (org1, org2), l_freq, drum) in enumerate(pattern):
                start = i * step_samples
                end = start + step_samples
                s = np.zeros(step_samples, dtype=np.float32)

                # 1. Menacing Sawtooth + Sub-Octave Bass
                if b_freq > 0:
                    saw = 2.0 * ((b_freq * t_step) % 1.0) - 1.0
                    sub = np.sin(2.0 * np.pi * (b_freq * 0.5) * t_step)
                    env_b = np.maximum(0.0, 1.0 - t_step / (step_dur * 0.95))
                    s += (saw * 0.24 + sub * 0.28) * env_b

                # 2. Dark Gothic Organ / Pad (Dissonant minor/diminished intervals)
                if org1 > 0:
                    o1 = np.sin(2.0 * np.pi * org1 * t_step) + 0.5 * np.sin(4.0 * np.pi * org1 * t_step)
                    o2 = np.sin(2.0 * np.pi * org2 * t_step) + 0.5 * np.sin(4.0 * np.pi * org2 * t_step)
                    env_o = np.maximum(0.0, 1.0 - t_step * 4.5)
                    s += (o1 + o2) * 0.09 * env_o

                # 3. Sinister Chromatic / Phrygian Lead Synth
                if l_freq > 0:
                    vib = np.sin(2.0 * np.pi * 7.5 * t_step) * (l_freq * 0.028)
                    mf = l_freq + vib
                    p1 = (mf * t_step) % 1.0
                    p2 = ((mf * 1.006) * t_step) % 1.0  # Detuned chorus saw/pulse
                    lead_wave = np.where(p1 < 0.22, 1.0, -1.0) + (2.0 * p2 - 1.0) * 0.5
                    env_l = np.maximum(0.0, 1.0 - t_step * 2.6)
                    s += lead_wave * 0.16 * env_l

                # 4. Heavy Industrial / Tribal War Drums
                if drum in ('k', 'd'):
                    freq_k = np.maximum(30.0, 155.0 - t_step * 820.0)
                    kick = np.sin(2.0 * np.pi * freq_k * t_step) * 0.45 * np.maximum(0.0, 1.0 - t_step * 15.0)
                    s += kick
                if drum in ('s', 'd', 'f'):
                    noise = (np.random.rand(step_samples) * 2.0 - 1.0) * 0.28 * np.maximum(0.0, 1.0 - t_step * 14.0)
                    body = np.sin(2.0 * np.pi * 185.0 * t_step) * 0.22 * np.maximum(0.0, 1.0 - t_step * 22.0)
                    s += noise + body
                if drum == 'h':
                    hat = (np.random.rand(step_samples) * 2.0 - 1.0) * 0.07 * np.maximum(0.0, 1.0 - t_step * 42.0)
                    s += hat

                out[start:end] = s

            out = np.clip(out, -0.95, 0.95)
            pcm16 = (out * 32767).astype(np.int16)
            stereo = np.repeat(pcm16[:, np.newaxis], 2, axis=1)
            return pygame.sndarray.make_sound(stereo)
        else:
            return self._create_wav_sound([0.0] * 1000)

    def _build_all_music(self):
        # ---------------------------------------------------------------------
        # TRACK 1: 64-Step Jamaican Froggy Groove (G Major / Dub Reggae, 104 BPM)
        # ---------------------------------------------------------------------
        pattern_jamaica = [
            # BAR 1: G Major
            (0,     (0,0),         392.0, '.'),
            (98.0,  (0,0),         0,     'h'),
            (0,     (246.9,392.0), 329.6, 'h'),
            (98.0,  (0,0),         0,     'h'),
            (0,     (0,0),         293.7, 'h'),
            (146.8, (0,0),         0,     'h'),
            (0,     (246.9,392.0), 392.0, 'h'),
            (0,     (0,0),         0,     'h'),
            (98.0,  (0,0),         440.0, 'd'),
            (0,     (0,0),         0,     'h'),
            (0,     (246.9,392.0), 392.0, 'h'),
            (123.5, (0,0),         0,     'h'),
            (146.8, (0,0),         329.6, 'h'),
            (0,     (0,0),         0,     'h'),
            (0,     (246.9,392.0), 293.7, 'h'),
            (164.8, (0,0),         0,     'f'),

            # BAR 2: C Major
            (0,     (0,0),         261.6, '.'),
            (130.8, (0,0),         0,     'h'),
            (0,     (261.6,329.6), 329.6, 'h'),
            (130.8, (0,0),         0,     'h'),
            (0,     (0,0),         392.0, 'h'),
            (164.8, (0,0),         0,     'h'),
            (0,     (261.6,329.6), 523.2, 'h'),
            (0,     (0,0),         0,     'h'),
            (130.8, (0,0),         392.0, 'd'),
            (0,     (0,0),         0,     'h'),
            (0,     (261.6,329.6), 329.6, 'h'),
            (146.8, (0,0),         0,     'h'),
            (164.8, (0,0),         261.6, 'h'),
            (0,     (0,0),         0,     'h'),
            (0,     (261.6,329.6), 293.7, 'h'),
            (146.8, (0,0),         0,     'f'),

            # BAR 3: E Minor / D Major
            (0,     (0,0),         329.6, '.'),
            (82.4,  (0,0),         0,     'h'),
            (0,     (196.0,329.6), 392.0, 'h'),
            (82.4,  (0,0),         0,     'h'),
            (0,     (0,0),         440.0, 'h'),
            (123.5, (0,0),         0,     'h'),
            (0,     (196.0,329.6), 493.8, 'h'),
            (0,     (0,0),         0,     'h'),
            (146.8, (0,0),         392.0, 'd'),
            (0,     (0,0),         0,     'h'),
            (0,     (220.0,369.9), 329.6, 'h'),
            (110.0, (0,0),         0,     'h'),
            (146.8, (0,0),         293.7, 'h'),
            (0,     (0,0),         0,     'h'),
            (0,     (220.0,369.9), 246.9, 'h'),
            (123.5, (0,0),         0,     'f'),

            # BAR 4: D7 Turnaround
            (0,     (0,0),         293.7, '.'),
            (146.8, (0,0),         0,     'h'),
            (0,     (220.0,293.7), 369.9, 'h'),
            (146.8, (0,0),         0,     'h'),
            (0,     (0,0),         440.0, 'h'),
            (110.0, (0,0),         0,     'h'),
            (0,     (220.0,293.7), 493.8, 'h'),
            (0,     (0,0),         0,     'h'),
            (146.8, (0,0),         587.3, 'd'),
            (0,     (0,0),         0,     'h'),
            (0,     (220.0,293.7), 493.8, 'h'),
            (164.8, (0,0),         0,     'h'),
            (146.8, (0,0),         440.0, 'h'),
            (130.8, (0,0),         0,     's'),
            (123.5, (220.0,293.7), 392.0, 's'),
            (110.0, (0,0),         369.9, 'f'),
        ]

        # ---------------------------------------------------------------------
        # TRACK 2: 64-Step SINISTER EMPEROR MANTIS THEME (D Harmonic Minor /
        # Phrygian Dominant: D, Eb, F#, G, A, Bb, C# - 140 BPM)
        # ---------------------------------------------------------------------
        # Note frequencies used:
        # Bass: D2=73.4, Eb2=77.8, F2=87.3, G2=98.0, G#2=103.8, A2=110.0, Bb2=116.5, C#3=138.6
        # Lead: D4=293.7, Eb4=311.1, F4=349.2, F#4=370.0, G4=392.0, G#4=415.3, A4=440.0, Bb4=466.2, C#5=554.4, D5=587.3
        pattern_sinister_boss = [
            # BAR 1: Ominous D Minor / Eb Phrygian Stalking Ostinato
            (73.4,  (146.8,220.0), 587.3, 'k'),
            (73.4,  (0,0),         0,     'h'),
            (77.8,  (0,0),         554.4, 'k'),
            (73.4,  (0,0),         587.3, 'h'),
            (73.4,  (146.8,220.0), 440.0, 's'),
            (73.4,  (0,0),         0,     'h'),
            (103.8, (0,0),         466.2, 'k'),
            (110.0, (0,0),         440.0, 'h'),
            (73.4,  (146.8,220.0), 349.2, 'k'),
            (73.4,  (0,0),         0,     'k'),
            (77.8,  (155.6,233.1), 311.1, 'h'),
            (77.8,  (0,0),         0,     'h'),
            (73.4,  (146.8,220.0), 293.7, 's'),
            (0,     (0,0),         311.1, 'h'),
            (103.8, (207.7,293.7), 415.3, 'k'),
            (110.0, (0,0),         440.0, 'f'),

            # BAR 2: Rising Diminished / Chromatic Terror
            (73.4,  (146.8,220.0), 587.3, 'k'),
            (73.4,  (0,0),         0,     'h'),
            (87.3,  (0,0),         622.3, 'k'), # Eb5
            (73.4,  (0,0),         587.3, 'h'),
            (103.8, (207.7,293.7), 554.4, 's'),
            (103.8, (0,0),         0,     'h'),
            (110.0, (0,0),         466.2, 'k'),
            (73.4,  (0,0),         440.0, 'h'),
            (116.5, (233.1,349.2), 466.2, 'k'),
            (116.5, (0,0),         554.4, 'k'),
            (110.0, (220.0,329.6), 587.3, 'h'),
            (103.8, (0,0),         554.4, 'h'),
            (98.0,  (196.0,293.7), 466.2, 's'),
            (87.3,  (0,0),         440.0, 'h'),
            (77.8,  (155.6,233.1), 349.2, 'k'),
            (73.4,  (0,0),         311.1, 'f'),

            # BAR 3: Gothic Cathedral Organ & Scythe Arpeggio
            (116.5, (233.1,349.2), 466.2, 'k'),
            (116.5, (0,0),         349.2, 'h'),
            (116.5, (0,0),         293.7, 'k'),
            (116.5, (0,0),         466.2, 'h'),
            (110.0, (220.0,330.0), 440.0, 's'),
            (110.0, (0,0),         370.0, 'h'),
            (110.0, (0,0),         293.7, 'k'),
            (110.0, (0,0),         440.0, 'h'),
            (103.8, (207.7,311.1), 415.3, 'k'),
            (103.8, (0,0),         349.2, 'k'),
            (103.8, (0,0),         293.7, 'h'),
            (103.8, (0,0),         415.3, 'h'),
            (110.0, (220.0,330.0), 440.0, 's'),
            (110.0, (0,0),         466.2, 'k'),
            (138.6, (277.2,415.3), 554.4, 's'),
            (110.0, (0,0),         587.3, 'f'),

            # BAR 4: Frantic Diminished Climax & Loop Turnaround
            (73.4,  (146.8,220.0), 698.5, 'k'), # F5
            (77.8,  (0,0),         622.3, 'h'), # Eb5
            (73.4,  (0,0),         587.3, 'k'), # D5
            (103.8, (0,0),         554.4, 'h'), # C#5
            (110.0, (220.0,330.0), 466.2, 's'), # Bb4
            (103.8, (0,0),         440.0, 'h'), # A4
            (98.0,  (0,0),         415.3, 'k'), # G#4
            (87.3,  (0,0),         392.0, 'h'), # G4
            (77.8,  (155.6,233.1), 349.2, 'k'), # F4
            (77.8,  (0,0),         311.1, 'k'), # Eb4
            (87.3,  (0,0),         349.2, 's'),
            (98.0,  (0,0),         415.3, 'h'),
            (103.8, (207.7,311.1), 466.2, 'k'),
            (110.0, (220.0,330.0), 554.4, 's'),
            (138.6, (277.2,415.3), 587.3, 's'),
            (73.4,  (146.8,220.0), 293.7, 'f'),
        ]

        jamaican_music = self._build_jamaican_track(104, pattern_jamaica)
        boss_music = self._build_sinister_boss_track(140, pattern_sinister_boss)

        return {
            'title': jamaican_music,
            'level': jamaican_music,
            'boss': boss_music,
        }

    def play_sfx(self, name):
        if not self.enabled:
            return
        snd = self.sfx.get(name)
        if snd:
            snd.play()

    def play_music(self, track_name):
        if not self.enabled or track_name == self.current_track_name:
            return

        # 1. Prefer high-fidelity Standard MIDI soundtrack (.mid)
        midi_path = self.midi_files.get(track_name)
        if midi_path and os.path.exists(midi_path):
            try:
                pygame.mixer.music.load(midi_path)
                pygame.mixer.music.set_volume(0.65)
                pygame.mixer.music.play(-1)
                self.current_track_name = track_name
                return
            except Exception as err:
                print(f"[Audio Engine] Notice: MIDI playback error ({err}), falling back to synthesized track.")

        # 2. Fall back to synthesized Chiptune PCM sample buffers
        track = self.music_tracks.get(track_name)
        if track is None:
            fallback_key = 'boss' if 'boss' in track_name else 'level'
            track = self.music_tracks.get(fallback_key)
        if track:
            self.current_track_name = track_name
            self.music_channel.play(track, loops=-1)

    def play_room_music(self, room):
        """Plays the exploration soundtrack corresponding to a room's biome or sanctuary."""
        if room and getattr(room, "room_id", "") == "victory_chamber":
            self.play_music("victory")
            return
        theme = getattr(room, "theme", "canopy") if room else "canopy"
        track_map = {
            "temple": "temple",
            "cavern": "cavern",
            "sanctum": "sanctum",
            "hound_palace": "hound_palace",
            "ice": "ice",
            "volcanic": "volcanic",
            "underwater": "underwater",
            "tree_ascent": "tree_ascent",
            "sky_clouds": "sky_clouds",
        }
        self.play_music(track_map.get(theme, "level"))

    def stop_music(self):
        if self.enabled:
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
            self.music_channel.stop()
            self.current_track_name = None
