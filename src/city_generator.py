"""
Procedural City Generator
Melid Forge - github.com/coderift
"""

import pygame
import random
import math
import sys
import argparse
from dataclasses import dataclass, field
from typing import Optional
import time


# ─── CONFIG ─────────────────────────────────────────────────────────────────

@dataclass
class CityConfig:
    seed: int = 42
    grid_w: int = 80          # hücre sayısı yatay
    grid_h: int = 60          # hücre sayısı dikey
    cell_size: int = 12       # piksel başına hücre boyutu
    block_size: int = 8       # bir blokta kaç hücre
    road_width: int = 2       # ana yol genişliği (hücre)
    alley_width: int = 1      # sokak genişliği (hücre)
    density: float = 0.75     # bina doluluk oranı (0-1)
    downtown_radius: float = 0.25  # merkez bölge oranı
    night_mode: bool = False


# ─── RENKLER ────────────────────────────────────────────────────────────────

class Palette:
    # Gündüz
    DAY_SKY        = (135, 180, 220)
    DAY_GROUND     = (60,  70,  55)
    DAY_ROAD       = (50,  50,  55)
    DAY_SIDEWALK   = (90,  88,  82)
    DAY_BUILDING   = [
        (180, 160, 140),  # bej
        (140, 150, 160),  # gri-mavi
        (160, 140, 130),  # kahve
        (170, 165, 155),  # açık gri
        (130, 145, 125),  # yeşilimsi
    ]
    DAY_ROOF       = [(100, 90, 80), (80, 90, 100), (110, 85, 75), (95, 95, 88)]
    DAY_WINDOW     = (210, 225, 240)
    DAY_LIGHT_OFF  = (180, 175, 140)

    # Gece
    NIGHT_SKY      = (8,   10,  25)
    NIGHT_GROUND   = (15,  20,  15)
    NIGHT_ROAD     = (20,  20,  25)
    NIGHT_SIDEWALK = (30,  30,  32)
    NIGHT_BUILDING = [
        (30,  35,  45),
        (25,  30,  40),
        (35,  30,  28),
        (28,  32,  36),
        (22,  30,  25),
    ]
    NIGHT_ROOF     = [(15, 15, 20)] * 4
    NIGHT_WINDOW_LIT   = (255, 240, 160)
    NIGHT_WINDOW_DARK  = (15,  25,  35)
    NIGHT_LIGHT_ON     = (255, 220, 100)
    NIGHT_LIGHT_HALO   = (255, 200, 80, 30)


# ─── VERİ YAPILARI ──────────────────────────────────────────────────────────

@dataclass
class Building:
    x: int          # grid koordinatı
    y: int
    w: int
    h: int
    floors: int
    style: int      # 0=konut, 1=ticari, 2=gökdelen, 3=sanayi
    color_idx: int
    windows: list = field(default_factory=list)   # (wx, wy, ww, wh) piksel


@dataclass
class Road:
    x1: int; y1: int; x2: int; y2: int
    width: int
    is_main: bool


@dataclass
class LightPole:
    x: int   # grid koordinatı
    y: int


# ─── GENERATOR ──────────────────────────────────────────────────────────────

class CityGenerator:
    def __init__(self, config: CityConfig):
        self.cfg = config
        self.rng = random.Random(config.seed)
        self.grid = [[0] * config.grid_w for _ in range(config.grid_h)]
        # 0=boş, 1=yol, 2=kaldırım, 3=bina
        self.buildings: list[Building] = []
        self.roads: list[Road] = []
        self.lights: list[LightPole] = []

    def generate(self):
        self._place_roads()
        self._place_buildings()
        self._place_lights()
        return self

    # ── YOL SİSTEMİ ─────────────────────────────────────────────────────────

    def _place_roads(self):
        cfg = self.cfg
        bs = cfg.block_size
        rw = cfg.road_width

        # Ana yollar: blok gridine göre yatay/dikey
        x = 0
        while x < cfg.grid_w:
            for row in range(cfg.grid_h):
                for dx in range(rw):
                    if x + dx < cfg.grid_w:
                        self.grid[row][x + dx] = 1
            if x > 0:
                self.roads.append(Road(x, 0, x, cfg.grid_h - 1, rw, True))
            x += bs + rw

        y = 0
        while y < cfg.grid_h:
            for col in range(cfg.grid_w):
                for dy in range(rw):
                    if y + dy < cfg.grid_h:
                        self.grid[y + dy][col] = 1
            if y > 0:
                self.roads.append(Road(0, y, cfg.grid_w - 1, y, rw, True))
            y += bs + rw

        # Kaldırımlar (yol kenarları)
        for gy in range(cfg.grid_h):
            for gx in range(cfg.grid_w):
                if self.grid[gy][gx] == 0:
                    if self._has_road_neighbor(gx, gy):
                        self.grid[gy][gx] = 2  # kaldırım

    def _has_road_neighbor(self, gx, gy):
        for dy in range(-1, 2):
            for dx in range(-1, 2):
                nx, ny = gx + dx, gy + dy
                if 0 <= nx < self.cfg.grid_w and 0 <= ny < self.cfg.grid_h:
                    if self.grid[ny][nx] == 1:
                        return True
        return False

    # ── BİNA SİSTEMİ ─────────────────────────────────────────────────────────

    def _place_buildings(self):
        cfg = self.cfg
        cx = cfg.grid_w / 2
        cy = cfg.grid_h / 2
        dr = cfg.downtown_radius * min(cfg.grid_w, cfg.grid_h)

        gx = 0
        while gx < cfg.grid_w:
            gy = 0
            while gy < cfg.grid_h:
                # Bu hücre boş mu?
                if self.grid[gy][gx] == 0:
                    # Blok boyutu bul (2-5 hücre)
                    bw = self.rng.randint(2, 5)
                    bh = self.rng.randint(2, 5)
                    # Sığıyor mu ve hep boş mu?
                    if self._block_is_free(gx, gy, bw, bh):
                        if self.rng.random() < cfg.density:
                            # Merkeze yakınlık → yükseklik artar
                            dist = math.hypot(gx - cx, gy - cy)
                            center_factor = max(0, 1 - dist / dr)

                            if center_factor > 0.6:
                                style = 2  # gökdelen
                                floors = self.rng.randint(20, 50)
                            elif center_factor > 0.3:
                                style = 1  # ticari
                                floors = self.rng.randint(5, 20)
                            else:
                                style = self.rng.choice([0, 0, 0, 3])  # ağırlıklı konut
                                floors = self.rng.randint(1, 6)

                            color_idx = self.rng.randint(0, 4)
                            b = Building(gx, gy, bw, bh, floors, style, color_idx)
                            self._mark_building(gx, gy, bw, bh)
                            self.buildings.append(b)
                gy += 1
            gx += 1

    def _block_is_free(self, gx, gy, bw, bh):
        if gx + bw > self.cfg.grid_w or gy + bh > self.cfg.grid_h:
            return False
        for dy in range(bh):
            for dx in range(bw):
                if self.grid[gy + dy][gx + dx] != 0:
                    return False
        return True

    def _mark_building(self, gx, gy, bw, bh):
        for dy in range(bh):
            for dx in range(bw):
                self.grid[gy + dy][gx + dx] = 3

    # ── IŞIK SİSTEMİ ─────────────────────────────────────────────────────────

    def _place_lights(self):
        cfg = self.cfg
        for gy in range(0, cfg.grid_h, cfg.block_size):
            for gx in range(0, cfg.grid_w, cfg.block_size):
                if self.grid[gy][gx] == 1:
                    self.lights.append(LightPole(gx, gy))


# ─── RENDERER ────────────────────────────────────────────────────────────────

class CityRenderer:
    def __init__(self, city: CityGenerator, screen: pygame.Surface):
        self.city = city
        self.screen = screen
        self.cfg = city.cfg
        self.cs = city.cfg.cell_size  # kısayol

    def _gxy(self, gx, gy):
        """Grid → piksel"""
        return gx * self.cs, gy * self.cs

    def draw(self, night: bool, tick: int = 0):
        cfg = self.cfg
        cs = self.cs
        p = Palette

        # ── ZEMIN ──
        bg = p.NIGHT_SKY if night else p.DAY_SKY
        self.screen.fill(bg)

        # ── HÜCRELERİ ÇİZ ──
        for gy in range(cfg.grid_h):
            for gx in range(cfg.grid_w):
                cell = self.city.grid[gy][gx]
                px, py = self._gxy(gx, gy)
                if cell == 1:
                    color = p.NIGHT_ROAD if night else p.DAY_ROAD
                elif cell == 2:
                    color = p.NIGHT_SIDEWALK if night else p.DAY_SIDEWALK
                elif cell == 0:
                    color = p.NIGHT_GROUND if night else p.DAY_GROUND
                else:
                    continue
                pygame.draw.rect(self.screen, color, (px, py, cs, cs))

        # ── BİNALAR ──
        for b in self.city.buildings:
            self._draw_building(b, night, tick)

        # ── IŞIKLAR ──
        if night:
            for lp in self.city.lights:
                self._draw_light(lp, tick)
        else:
            for lp in self.city.lights:
                px, py = self._gxy(lp.x, lp.y)
                pygame.draw.circle(self.screen, p.DAY_LIGHT_OFF, (px, py), 3)

    def _draw_building(self, b: Building, night: bool, tick: int):
        cs = self.cs
        p = Palette
        px, py = self._gxy(b.x, b.y)
        bw = b.w * cs
        bh = b.h * cs

        # Zemin katı rengi
        if night:
            base_color = p.NIGHT_BUILDING[b.color_idx]
        else:
            base_color = p.DAY_BUILDING[b.color_idx]

        # Yükseklik gölgesi (gündüz binalara sahte derinlik)
        height_factor = min(b.floors / 50, 1.0)
        if not night:
            shade = int(30 * height_factor)
            base_color = tuple(max(0, c - shade) for c in base_color)

        pygame.draw.rect(self.screen, base_color, (px, py, bw, bh))

        # Çatı
        if night:
            roof_col = p.NIGHT_ROOF[b.color_idx % len(p.NIGHT_ROOF)]
        else:
            roof_col = p.DAY_ROOF[b.color_idx % len(p.DAY_ROOF)]
        pygame.draw.rect(self.screen, roof_col, (px, py, bw, max(2, cs // 3)))

        # Pencereler
        if b.style == 2:  # gökdelen: ızgara pencere
            self._draw_skyscraper_windows(b, px, py, bw, bh, night, tick)
        elif b.style in (0, 1):  # normal bina
            self._draw_normal_windows(b, px, py, bw, bh, night, tick)

        # Kenar çizgisi
        border = (40, 40, 45) if night else (100, 95, 90)
        pygame.draw.rect(self.screen, border, (px, py, bw, bh), 1)

    def _draw_skyscraper_windows(self, b, px, py, bw, bh, night, tick):
        p = Palette
        ww, wh = 2, 2
        gap_x, gap_y = 3, 3
        for wy in range(py + 4, py + bh - 2, wh + gap_y):
            for wx in range(px + 2, px + bw - 1, ww + gap_x):
                if night:
                    # Bazı pencereler ışıklı, bazıları karanlık
                    seed_val = (b.x * 31 + b.y * 17 + wx + wy + tick // 180) % 100
                    lit = seed_val < 60
                    col = p.NIGHT_WINDOW_LIT if lit else p.NIGHT_WINDOW_DARK
                else:
                    col = p.DAY_WINDOW
                pygame.draw.rect(self.screen, col, (wx, wy, ww, wh))

    def _draw_normal_windows(self, b, px, py, bw, bh, night, tick):
        p = Palette
        cs = self.cs
        ww = max(2, cs // 3)
        wh = max(2, cs // 3)
        for wy in range(py + cs // 2, py + bh - cs // 2, wh + cs // 2):
            for wx in range(px + cs // 3, px + bw - cs // 3, ww + cs // 2):
                if night:
                    seed_val = (b.x * 13 + b.y * 7 + wx + wy + tick // 240) % 100
                    lit = seed_val < 45
                    col = p.NIGHT_WINDOW_LIT if lit else p.NIGHT_WINDOW_DARK
                else:
                    col = p.DAY_WINDOW
                pygame.draw.rect(self.screen, col, (wx, wy, ww, wh))

    def _draw_light(self, lp: LightPole, tick: int):
        p = Palette
        cs = self.cs
        px, py = self._gxy(lp.x, lp.y)

        # Hale efekti (yavaş titreme)
        pulse = 0.8 + 0.2 * math.sin(tick * 0.02 + lp.x * 0.3)
        halo_r = int(18 * pulse)

        # Hale yüzeyi
        halo_surf = pygame.Surface((halo_r * 2, halo_r * 2), pygame.SRCALPHA)
        pygame.draw.circle(halo_surf, (255, 210, 80, 30), (halo_r, halo_r), halo_r)
        self.screen.blit(halo_surf, (px - halo_r, py - halo_r))

        # Direk
        pygame.draw.line(self.screen, (60, 60, 70), (px, py), (px, py + cs), 1)
        # Lamba başı
        pygame.draw.circle(self.screen, p.NIGHT_LIGHT_ON, (px, py), 3)


# ─── MINIMAP ─────────────────────────────────────────────────────────────────

class MiniMap:
    def __init__(self, city: CityGenerator, size: int = 150):
        self.city = city
        self.size = size
        self.surf = pygame.Surface((size, size))

    def render(self, night: bool) -> pygame.Surface:
        cfg = self.city.cfg
        self.surf.fill((8, 10, 25) if night else (135, 180, 220))
        scale_x = self.size / cfg.grid_w
        scale_y = self.size / cfg.grid_h
        for gy in range(cfg.grid_h):
            for gx in range(cfg.grid_w):
                cell = self.city.grid[gy][gx]
                if cell == 1:
                    col = (20, 20, 25) if night else (50, 50, 55)
                elif cell == 3:
                    col = (60, 80, 110) if night else (160, 145, 130)
                else:
                    continue
                rx = int(gx * scale_x)
                ry = int(gy * scale_y)
                rw = max(1, int(scale_x))
                rh = max(1, int(scale_y))
                pygame.draw.rect(self.surf, col, (rx, ry, rw, rh))
        pygame.draw.rect(self.surf, (150, 150, 150), (0, 0, self.size, self.size), 1)
        return self.surf


# ─── UI OVERLAY ──────────────────────────────────────────────────────────────

def draw_ui(screen, cfg, font, night, fps, cam_x, cam_y):
    overlay = pygame.Surface((260, 120), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 140))
    screen.blit(overlay, (8, 8))

    lines = [
        f"Procedural City Generator",
        f"Seed: {cfg.seed}",
        f"Grid: {cfg.grid_w}x{cfg.grid_h}",
        f"Mod: {'Gece' if night else 'Gunduz'}",
        f"FPS: {fps:.0f}",
        f"Cam: ({int(cam_x)}, {int(cam_y)})",
    ]
    for i, line in enumerate(lines):
        col = (255, 220, 80) if i == 0 else (200, 200, 200)
        txt = font.render(line, True, col)
        screen.blit(txt, (14, 12 + i * 18))

    # Kısayollar
    hint_surf = pygame.Surface((300, 70), pygame.SRCALPHA)
    hint_surf.fill((0, 0, 0, 120))
    hints = ["[N] Gece/Gunduz  [R] Yeniden uret  [S] Ekran goruntusu",
             "[WASD/Oklar] Kamera  [+/-] Zoom  [ESC] Cikis"]
    for i, h in enumerate(hints):
        htxt = font.render(h, True, (170, 170, 170))
        hint_surf.blit(htxt, (6, 5 + i * 28))
    hy = screen.get_height() - 78
    screen.blit(hint_surf, (8, hy))


# ─── MAIN ────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Procedural City Generator")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--width", type=int, default=80)
    parser.add_argument("--height", type=int, default=60)
    parser.add_argument("--cell", type=int, default=12)
    parser.add_argument("--night", action="store_true")
    parser.add_argument("--density", type=float, default=0.75)
    args = parser.parse_args()

    pygame.init()
    SCREEN_W, SCREEN_H = 1280, 720
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H), pygame.RESIZABLE)
    pygame.display.set_caption("Procedural City Generator — Melid Forge")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("monospace", 13)

    def build_city(seed):
        cfg = CityConfig(
            seed=seed,
            grid_w=args.width,
            grid_h=args.height,
            cell_size=args.cell,
            density=args.density,
            night_mode=args.night,
        )
        gen = CityGenerator(cfg).generate()
        return gen, cfg

    current_seed = args.seed
    city, cfg = build_city(current_seed)
    minimap = MiniMap(city, 150)

    # Kamera (piksel offset)
    cam_x, cam_y = 0.0, 0.0
    cam_speed = 300.0  # piksel/saniye
    zoom = 1.0
    night = args.night
    tick = 0

    # Şehir yüzeyini önceden hazırla (perf)
    city_w = cfg.grid_w * cfg.cell_size
    city_h = cfg.grid_h * cfg.cell_size
    city_surf = pygame.Surface((city_w, city_h))
    renderer = CityRenderer(city, city_surf)
    needs_redraw = True

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        tick += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_n:
                    night = not night
                    needs_redraw = True
                elif event.key == pygame.K_r:
                    current_seed = random.randint(0, 99999)
                    city, cfg = build_city(current_seed)
                    minimap = MiniMap(city, 150)
                    city_w = cfg.grid_w * cfg.cell_size
                    city_h = cfg.grid_h * cfg.cell_size
                    city_surf = pygame.Surface((city_w, city_h))
                    renderer = CityRenderer(city, city_surf)
                    needs_redraw = True
                    cam_x, cam_y = 0, 0
                elif event.key in (pygame.K_EQUALS, pygame.K_PLUS):
                    zoom = min(zoom + 0.1, 3.0)
                elif event.key in (pygame.K_MINUS,):
                    zoom = max(zoom - 0.1, 0.3)
                elif event.key == pygame.K_s:
                    ts = int(time.time())
                    fname = f"screenshots/city_{current_seed}_{ts}.png"
                    import os; os.makedirs("screenshots", exist_ok=True)
                    pygame.image.save(screen, fname)
                    print(f"Kaydedildi: {fname}")

        # Kamera hareketi
        keys = pygame.key.get_pressed()
        dx, dy = 0, 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1
        if dx or dy:
            length = math.hypot(dx, dy)
            cam_x += (dx / length) * cam_speed * dt
            cam_y += (dy / length) * cam_speed * dt
            cam_x = max(0, min(cam_x, city_w - SCREEN_W / zoom))
            cam_y = max(0, min(cam_y, city_h - SCREEN_H / zoom))

        # Gece: pencereler her 3 saniyede değişsin → yeniden çiz
        if night and tick % 180 == 0:
            needs_redraw = True

        # Şehri sadece gerektiğinde yeniden çiz
        if needs_redraw:
            renderer.draw(night, tick)
            needs_redraw = False

        # Ekrana yüzeyi kamera + zoom ile bas
        sw = screen.get_width()
        sh = screen.get_height()
        src_w = int(sw / zoom)
        src_h = int(sh / zoom)
        src_x = int(cam_x)
        src_y = int(cam_y)
        src_rect = (src_x, src_y, min(src_w, city_w - src_x), min(src_h, city_h - src_y))

        scaled = pygame.transform.scale(
            city_surf.subsurface(src_rect),
            (sw, sh)
        )
        screen.blit(scaled, (0, 0))

        # Minimap
        mm = minimap.render(night)
        screen.blit(mm, (sw - 158, sh - 158))

        # UI
        draw_ui(screen, cfg, font, night, clock.get_fps(), cam_x, cam_y)

        pygame.display.flip()
        # Gece modunda pencerelerin titremesi için sık yenile
        if night:
            needs_redraw = (tick % 180 == 0)

    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()
