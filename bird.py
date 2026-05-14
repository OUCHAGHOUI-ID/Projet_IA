"""
╔══════════════════════════════════════════════════════╗
║      BIRD EVOLUTION — Algorithme Génétique v2.0      ║
║         Design Ultra-Premium | AAA Quality           ║
╚══════════════════════════════════════════════════════╝
"""

import pygame
import pygame.gfxdraw
import random
import math

# ══════════════════════════════════════════════════════
#  CONFIGURATION
# ══════════════════════════════════════════════════════
WIDTH, HEIGHT   = 1200, 780
PANEL_W         = 280
SIM_W           = WIDTH - PANEL_W
POP_SIZE        = 130
LIFESPAN        = 480
MUTATION_RATE   = 0.018
MAX_SPEED       = 5.8
GRAVITY         = 0.065
TRAIL_LEN       = 28
MAX_HIST        = 50

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("🐦  Bird Evolution — Genetic AI")
clock  = pygame.time.Clock()

# ══════════════════════════════════════════════════════
#  FONTS  (cascade: Segoe → Calibri → Arial)
# ══════════════════════════════════════════════════════
def _font(names, size, bold=False):
    for n in names:
        try:
            f = pygame.font.SysFont(n, size, bold=bold)
            if f: return f
        except: pass
    return pygame.font.SysFont("Arial", size, bold=bold)

NAMES = ["Segoe UI", "Calibri", "Trebuchet MS", "Verdana"]
fnt_huge   = _font(NAMES, 48, bold=True)
fnt_title  = _font(NAMES, 20, bold=True)
fnt_med    = _font(NAMES, 15)
fnt_sm     = _font(NAMES, 12)
fnt_xs     = _font(NAMES, 10)

# ══════════════════════════════════════════════════════
#  COLOUR PALETTE
# ══════════════════════════════════════════════════════
# Deep-space background gradient layers
C_BG0        = ( 8, 10, 20)   # very dark navy
C_BG1        = (14, 17, 34)   # panel bg
C_PANEL      = (18, 21, 42)
C_DIVIDER    = (38, 46, 82)
C_GLASS      = (30, 36, 70, 120)   # semi-transparent

# Accent system
C_GOLD       = (255, 205,  80)
C_GOLD_DIM   = (180, 140,  50)
C_BLUE       = ( 90, 170, 255)
C_CYAN       = ( 60, 220, 210)
C_GREEN      = ( 80, 235, 145)
C_RED        = (255,  80, 105)
C_PURPLE     = (180, 100, 255)
C_ORANGE     = (255, 155,  50)

# Text
C_TEXT       = (225, 232, 255)
C_TEXT_DIM   = (110, 125, 165)
C_TEXT_XDIM  = ( 65,  75, 115)

# Environment
C_NEST       = (255, 215,  65)
C_OBS        = ( 38,  48,  88)
C_OBS_TOP    = ( 72,  90, 148)
C_OBS_STRIPE = ( 55,  65, 100, 18)
C_STAR_A     = (200, 210, 255)
C_NEBULA_A   = ( 60,  40, 120, 8)
C_NEBULA_B   = ( 20,  70, 120, 6)

# ══════════════════════════════════════════════════════
#  ENVIRONMENT
# ══════════════════════════════════════════════════════
TARGET_RECT   = pygame.Rect(SIM_W // 2 - 30, 52, 60, 60)
OBSTACLE_RECT = pygame.Rect(SIM_W // 4, HEIGHT // 2 - 10, SIM_W // 2, 24)
SPAWN         = pygame.Vector2(SIM_W // 2, HEIGHT - 55)

# ══════════════════════════════════════════════════════
#  PRE-BUILD BACKGROUND LAYERS (static surfaces)
# ══════════════════════════════════════════════════════
_stars = [(random.randint(4, SIM_W - 4),
           random.randint(4, HEIGHT - 4),
           random.random() * 1.6 + 0.3,
           random.random() * 6.28) for _ in range(180)]

# Nebula cloud patches
_nebulae = [(random.randint(50, SIM_W - 50),
             random.randint(50, HEIGHT - 50),
             random.randint(60, 160),
             random.randint(40, 120),
             random.choice([C_NEBULA_A, C_NEBULA_B]))
            for _ in range(18)]

def make_static_bg():
    surf = pygame.Surface((SIM_W, HEIGHT))
    surf.fill(C_BG0)
    # Gradient: slightly lighter at bottom (horizon effect)
    for y in range(0, HEIGHT, 3):
        alpha = int(y / HEIGHT * 14)
        s = pygame.Surface((SIM_W, 3))
        s.fill((alpha // 2, alpha // 3, alpha))
        s.set_alpha(alpha)
        surf.blit(s, (0, y))
    # Nebula blobs
    for nx, ny, rw, rh, col in _nebulae:
        nsurf = pygame.Surface((rw * 2, rh * 2), pygame.SRCALPHA)
        for step in range(6, 0, -1):
            a = col[3] if len(col) == 4 else 8
            a = int(a * step / 6)
            pygame.gfxdraw.filled_ellipse(nsurf, rw, rh,
                int(rw * step / 6), int(rh * step / 6),
                (col[0], col[1], col[2], a))
        surf.blit(nsurf, (nx - rw, ny - rh))
    # Subtle grid
    for gx in range(0, SIM_W, 90):
        s = pygame.Surface((1, HEIGHT), pygame.SRCALPHA)
        s.fill((255, 255, 255, 5))
        surf.blit(s, (gx, 0))
    for gy in range(0, HEIGHT, 90):
        s = pygame.Surface((SIM_W, 1), pygame.SRCALPHA)
        s.fill((255, 255, 255, 5))
        surf.blit(s, (0, gy))
    return surf

STATIC_BG = make_static_bg()

# ══════════════════════════════════════════════════════
#  HELPER DRAW FUNCTIONS
# ══════════════════════════════════════════════════════
def aacircle(surf, x, y, r, color):
    if r < 1: return
    pygame.gfxdraw.aacircle(surf, int(x), int(y), int(r), color)
    pygame.gfxdraw.filled_circle(surf, int(x), int(y), int(r), color)

def aaline(surf, c, p1, p2, w=1):
    if w <= 1:
        pygame.gfxdraw.line(surf, int(p1[0]), int(p1[1]),
                             int(p2[0]), int(p2[1]), c)
    else:
        pygame.draw.line(surf, c, (int(p1[0]), int(p1[1])),
                                  (int(p2[0]), int(p2[1])), w)

def draw_text(surf, text, pos, font, color, center=False, right=False):
    img = font.render(str(text), True, color)
    x, y = pos
    if center: x -= img.get_width() // 2
    if right:  x -= img.get_width()
    surf.blit(img, (x, y))
    return img.get_width()

def rounded_rect(surf, color, rect, r=8, alpha=None, border=None, border_color=None):
    if alpha is not None:
        s = pygame.Surface((rect.width, rect.height), pygame.SRCALPHA)
        pygame.draw.rect(s, (*color[:3], alpha), (0, 0, rect.width, rect.height), border_radius=r)
        surf.blit(s, rect.topleft)
    else:
        pygame.draw.rect(surf, color, rect, border_radius=r)
    if border and border_color:
        pygame.draw.rect(surf, border_color, rect, border, border_radius=r)

def draw_h_bar(surf, x, y, w, h, value, max_val, color, bg=(28, 33, 62), r=4):
    pygame.draw.rect(surf, bg, (x, y, w, h), border_radius=r)
    fill = int(w * min(1.0, value / max(0.001, max_val)))
    if fill > 2:
        pygame.draw.rect(surf, color, (x, y, fill, h), border_radius=r)
        # Shine strip on top
        shine = pygame.Surface((fill, h // 3), pygame.SRCALPHA)
        shine.fill((255, 255, 255, 28))
        surf.blit(shine, (x, y))

def draw_mini_graph(surf, data, x, y, w, h, color, fill_alpha=18):
    # Background
    rounded_rect(surf, (22, 28, 52), pygame.Rect(x, y, w, h), r=5)
    if len(data) < 2:
        return
    max_v = max(data) if max(data) > 0 else 1
    pts = []
    n = min(len(data), MAX_HIST)
    for i, v in enumerate(data[-n:]):
        px = x + int(i / (n - 1) * w)
        py = y + h - 2 - int(v / max_v * (h - 4))
        pts.append((px, py))
    # Fill under curve
    if fill_alpha > 0 and len(pts) >= 2:
        poly = [pts[0], *pts, (pts[-1][0], y + h), (pts[0][0], y + h)]
        fa = pygame.Surface((w, h), pygame.SRCALPHA)
        off_pts = [(p[0] - x, p[1] - y) for p in poly]
        pygame.gfxdraw.filled_polygon(fa, off_pts, (*color, fill_alpha))
        surf.blit(fa, (x, y))
    # Line
    pygame.draw.lines(surf, color, False, pts, 2)
    # Last dot
    aacircle(surf, pts[-1][0], pts[-1][1], 3, (*color, 255))

# ══════════════════════════════════════════════════════
#  STARS (animated)
# ══════════════════════════════════════════════════════
def draw_stars(surf, t):
    for sx, sy, sz, phase in _stars:
        bright = int(90 + 80 * math.sin(t * 0.7 + phase))
        r = max(1, int(sz * (0.85 + 0.15 * math.sin(t + phase * 2))))
        aacircle(surf, sx, sy, r, (bright, bright, min(255, bright + 35), bright))

# ══════════════════════════════════════════════════════
#  NEST (animated glowing target)
# ══════════════════════════════════════════════════════
def draw_nest(surf, t):
    cx, cy = TARGET_RECT.center
    # Outer halos
    for ring in [80, 60, 42]:
        pulse = int(12 + 10 * math.sin(t * 2.2))
        alpha = int((ring / 80) * pulse)
        s = pygame.Surface((ring * 2, ring * 2), pygame.SRCALPHA)
        pygame.gfxdraw.aacircle(s, ring, ring, ring - 1, (*C_NEST, alpha))
        surf.blit(s, (cx - ring, cy - ring))
    # Orbiting sparkles
    for i in range(8):
        angle = t * 1.8 + i * (math.pi * 2 / 8)
        r_orb = 36 + 5 * math.sin(t * 3 + i)
        ox = cx + int(math.cos(angle) * r_orb)
        oy = cy + int(math.sin(angle) * r_orb)
        bright = int(160 + 80 * math.sin(t * 2 + i))
        aacircle(surf, ox, oy, 2, (*C_NEST, bright))
    # Main nest body (rounded rect)
    pygame.draw.rect(surf, C_NEST, TARGET_RECT, border_radius=14)
    # Inner glow
    inner = TARGET_RECT.inflate(-10, -10)
    pygame.draw.rect(surf, (255, 240, 140), inner, border_radius=10)
    # Nest icon: stylised bird silhouette
    bx, by = cx, cy - 2
    aacircle(surf, bx + 8, by - 4, 6, (40, 25, 5))          # head
    aacircle(surf, bx, by + 2, 9, (55, 35, 8))               # body
    # Wings
    pygame.gfxdraw.filled_trigon(surf, bx - 2, by, bx - 16, by - 8, bx - 4, by + 4, (35, 20, 5))
    pygame.gfxdraw.filled_trigon(surf, bx + 2, by, bx + 14, by - 6, bx + 5, by + 4, (35, 20, 5))
    # Label
    lbl = fnt_xs.render("NESTING", True, (80, 50, 0))
    surf.blit(lbl, (cx - lbl.get_width() // 2, TARGET_RECT.bottom + 4))

# ══════════════════════════════════════════════════════
#  OBSTACLE
# ══════════════════════════════════════════════════════
def draw_obstacle(surf):
    r = OBSTACLE_RECT
    # Shadow
    shadow = r.inflate(4, 4).move(0, 5)
    rounded_rect(surf, (5, 7, 14), shadow, r=6, alpha=80)
    # Body
    rounded_rect(surf, C_OBS, r, r=5)
    # Top edge highlight
    pygame.draw.rect(surf, C_OBS_TOP, pygame.Rect(r.x, r.y, r.w, 4), border_radius=5)
    # Danger chevron pattern
    stripe_surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
    sw = 20
    for i in range(r.w // sw + 2):
        pts = [(i * sw, 0), (i * sw + sw, 0), (i * sw + sw - 10, r.h), (i * sw - 10, r.h)]
        pygame.gfxdraw.filled_polygon(stripe_surf, pts, (0, 0, 0, 18))
    surf.blit(stripe_surf, r.topleft)
    # Border glow
    pygame.draw.rect(surf, C_OBS_TOP, r, 1, border_radius=5)
    # Text label
    lbl = fnt_xs.render("⚠  OBSTACLE", True, C_OBS_TOP)
    surf.blit(lbl, (r.centerx - lbl.get_width() // 2, r.centery - lbl.get_height() // 2))

# ══════════════════════════════════════════════════════
#  SPAWN POINT
# ══════════════════════════════════════════════════════
def draw_spawn(surf, t):
    cx, cy = int(SPAWN.x), int(SPAWN.y)
    r_pulse = int(14 + 6 * math.sin(t * 3.5))
    s = pygame.Surface((r_pulse * 2 + 2, r_pulse * 2 + 2), pygame.SRCALPHA)
    pygame.gfxdraw.aacircle(s, r_pulse + 1, r_pulse + 1, r_pulse, (*C_BLUE, 60))
    surf.blit(s, (cx - r_pulse - 1, cy - r_pulse - 1))
    aacircle(surf, cx, cy, 5, (*C_BLUE, 200))
    aacircle(surf, cx, cy, 2, (255, 255, 255, 240))
    lbl = fnt_xs.render("SPAWN", True, (*C_TEXT_DIM,))
    surf.blit(lbl, (cx - lbl.get_width() // 2, cy + 10))

# ══════════════════════════════════════════════════════
#  BIRD CLASS
# ══════════════════════════════════════════════════════
class Bird:
    def __init__(self, dna=None, elite=False):
        self.pos        = pygame.Vector2(SPAWN)
        self.vel        = pygame.Vector2(0, 0)
        self.acc        = pygame.Vector2(0, 0)
        self.trail      = []
        self.fitness    = 0.0
        self.completed  = False
        self.crashed    = False
        self.finish_time= LIFESPAN
        self.elite      = elite
        self.wing_phase = random.uniform(0, math.pi * 2)
        self.wing_speed = random.uniform(0.28, 0.42)
        self.age        = 0
        self.size       = random.uniform(5.5, 7.0) if not elite else 7.5

        if dna:
            self.dna = dna
        else:
            self.dna = [
                pygame.Vector2(random.uniform(-1, 1),
                               random.uniform(-1, 1)).normalize() * 0.82
                for _ in range(LIFESPAN)
            ]

    # ── physics ──────────────────────────────────────
    def update(self, frame):
        if self.completed or self.crashed:
            return
        self.acc += pygame.Vector2(0, GRAVITY)
        self.acc += self.dna[frame]
        self.vel += self.acc
        if self.vel.length() > MAX_SPEED:
            self.vel.scale_to_length(MAX_SPEED)
        self.pos += self.vel
        self.acc  = pygame.Vector2(0, 0)
        self.age  = frame
        self.wing_phase += self.wing_speed + self.vel.length() * 0.04

        # Trail
        self.trail.append(pygame.Vector2(self.pos))
        if len(self.trail) > TRAIL_LEN:
            self.trail.pop(0)

        # Collision detection
        if TARGET_RECT.collidepoint(self.pos):
            self.completed    = True
            self.finish_time  = frame
        if (OBSTACLE_RECT.collidepoint(self.pos) or
                self.pos.x < 2 or self.pos.x > SIM_W - 2 or
                self.pos.y < 2 or self.pos.y > HEIGHT - 2):
            self.crashed = True

    # ── fitness ──────────────────────────────────────
    def calc_fitness(self):
        dist = max(1.0, self.pos.distance_to(pygame.Vector2(TARGET_RECT.center)))
        self.fitness = 1.0 / dist
        if self.completed:
            self.fitness *= 14
            self.fitness += (LIFESPAN - self.finish_time) * 0.09
        if self.crashed:
            self.fitness *= 0.06

    # ── color helpers ─────────────────────────────────
    def _colors(self):
        if self.completed:
            return C_GREEN, (120, 255, 180), (180, 255, 220)
        if self.crashed:
            return C_RED, (220, 60, 80), (255, 140, 150)
        if self.elite:
            return C_GOLD, (255, 230, 120), (255, 245, 190)
        # Dynamic: blend blue → cyan → white as fitness rises
        t = min(1.0, self.fitness * 600)
        r = int(70  + t * 185)
        g = int(140 + t * 95)
        b = int(255 - t * 20)
        return (r, g, b), (max(0,r-25), max(0,g-20), max(0,b-10)), (255,255,255)

    # ── draw ──────────────────────────────────────────
    def draw(self, surf):
        if not (0 < self.pos.x < SIM_W and 0 < self.pos.y < HEIGHT):
            return
        body_col, wing_col, hi_col = self._colors()
        x, y = int(self.pos.x), int(self.pos.y)
        sz = self.size

        # ── trail ──
        n = len(self.trail)
        for i, tp in enumerate(self.trail[:-1]):
            if not (0 < tp.x < SIM_W and 0 < tp.y < HEIGHT):
                continue
            prog = i / max(1, n)
            alpha = int(110 * prog)
            # Width tapers
            tw = max(1, int(sz * 0.25 * prog))
            r = min(255, int(body_col[0] * prog))
            g = min(255, int(body_col[1] * prog))
            b = min(255, int(body_col[2] * prog))
            aacircle(surf, int(tp.x), int(tp.y), max(1, tw), (r, g, b, alpha))

        # ── velocity arrow (elite only) ──
        if self.elite and self.vel.length() > 0.5:
            vn = self.vel.normalize()
            tip = (x + int(vn.x * sz * 2.5), y + int(vn.y * sz * 2.5))
            pygame.draw.line(surf, (*C_GOLD, 80), (x, y), tip, 1)

        # ── wings ──
        flap = math.sin(self.wing_phase)
        w_spread = sz * 2.2
        w_tip_y  = -sz * (0.7 + flap * 0.55)
        w_tip_y2 = -sz * (0.2 + flap * 0.2)

        # Left wing (two-triangle feathered)
        lx1, ly1 = int(x - w_spread), int(y + w_tip_y)
        lx2, ly2 = int(x - sz * 0.8), int(y + w_tip_y2)
        pygame.gfxdraw.filled_trigon(surf, x, y, lx1, ly1, lx2, ly2, (*wing_col, 210))
        pygame.gfxdraw.aatrigon(surf,     x, y, lx1, ly1, lx2, ly2, (*wing_col, 160))

        # Right wing
        rx1, ry1 = int(x + w_spread), int(y + w_tip_y)
        rx2, ry2 = int(x + sz * 0.8), int(y + w_tip_y2)
        pygame.gfxdraw.filled_trigon(surf, x, y, rx1, ry1, rx2, ry2, (*wing_col, 210))
        pygame.gfxdraw.aatrigon(surf,     x, y, rx1, ry1, rx2, ry2, (*wing_col, 160))

        # Wing highlights (feather shine)
        pygame.gfxdraw.filled_trigon(
            surf, x - 2, int(y + w_tip_y * 0.3),
            lx1 + int(w_spread * 0.3), int(ly1 * 0.6 + y * 0.4),
            lx2, int(ly2 * 0.5 + y * 0.5),
            (*hi_col, 40))
        pygame.gfxdraw.filled_trigon(
            surf, x + 2, int(y + w_tip_y * 0.3),
            rx1 - int(w_spread * 0.3), int(ry1 * 0.6 + y * 0.4),
            rx2, int(ry2 * 0.5 + y * 0.5),
            (*hi_col, 40))

        # ── body (elongated ellipse facing velocity) ──
        aacircle(surf, x, y, int(sz * 0.95), (*body_col, 235))
        # Belly highlight
        aacircle(surf, int(x - sz * 0.18), int(y - sz * 0.25), int(sz * 0.45), (*hi_col, 45))

        # ── head ──
        hx = int(x + sz * 0.85)
        hy = int(y - sz * 0.2)
        aacircle(surf, hx, hy, int(sz * 0.52), (*body_col, 250))
        # Eye white
        aacircle(surf, hx + int(sz * 0.22), hy - int(sz * 0.12), int(sz * 0.22), (240, 245, 255, 255))
        # Pupil
        aacircle(surf, hx + int(sz * 0.28), hy - int(sz * 0.1), int(sz * 0.12), (10, 10, 20, 255))
        # Eye glint
        aacircle(surf, hx + int(sz * 0.24), hy - int(sz * 0.18), int(sz * 0.07), (255, 255, 255, 255))

        # ── beak ──
        bx = int(hx + sz * 0.48)
        by_ = int(hy + sz * 0.05)
        pygame.gfxdraw.filled_trigon(surf,
            hx + int(sz * 0.4), hy - int(sz * 0.05),
            bx + int(sz * 0.35), by_,
            hx + int(sz * 0.35), hy + int(sz * 0.18),
            (*C_GOLD, 220))

        # ── tail feathers ──
        tx = int(x - sz * 0.85)
        ty = int(y + sz * 0.1)
        tail_flap = math.sin(self.wing_phase * 0.6) * sz * 0.4
        pygame.gfxdraw.filled_trigon(surf,
            tx, ty,
            tx - int(sz * 1.1), int(ty - sz * 0.5 + tail_flap),
            tx - int(sz * 0.8), int(ty + sz * 0.45),
            (*wing_col, 180))
        pygame.gfxdraw.filled_trigon(surf,
            tx, ty,
            tx - int(sz * 0.9), int(ty - sz * 0.2 + tail_flap * 0.5),
            tx - int(sz * 1.2), int(ty + sz * 0.3),
            (*wing_col, 120))

        # ── elite crown ──
        if self.elite:
            crown_r = int(sz * 1.8)
            cs = pygame.Surface((crown_r * 2, crown_r * 2), pygame.SRCALPHA)
            pygame.gfxdraw.aacircle(cs, crown_r, crown_r, crown_r - 1, (*C_GOLD, 55))
            surf.blit(cs, (x - crown_r, y - crown_r))
            # Star points
            for sp in range(5):
                ang = math.pi * 2 * sp / 5 - math.pi / 2
                sx_ = x + int(math.cos(ang) * crown_r * 0.7)
                sy_ = y + int(math.sin(ang) * crown_r * 0.7)
                aacircle(surf, sx_, sy_, 1, (*C_GOLD, 200))

# ══════════════════════════════════════════════════════
#  EVOLUTION
# ══════════════════════════════════════════════════════
def evolve(population):
    for b in population:
        b.calc_fitness()

    sorted_pop = sorted(population, key=lambda b: b.fitness, reverse=True)
    elites     = sorted_pop[:3]

    max_fit = max(b.fitness for b in population)
    if max_fit == 0: max_fit = 0.001

    pool = []
    for p in population:
        n = max(1, int((p.fitness / max_fit) * 100))
        pool.extend([p] * n)

    new_pop = []
    # Keep elites
    for e in elites:
        nb = Bird(list(e.dna), elite=True)
        new_pop.append(nb)

    # Breed rest
    while len(new_pop) < POP_SIZE:
        pa = random.choice(pool).dna
        pb = random.choice(pool).dna
        mid = random.randint(0, LIFESPAN)
        child_dna = pa[:mid] + pb[mid:]
        for i in range(LIFESPAN):
            if random.random() < MUTATION_RATE:
                child_dna[i] = pygame.Vector2(
                    random.uniform(-1, 1), random.uniform(-1, 1)
                ).normalize() * 0.82
        new_pop.append(Bird(child_dna))

    return new_pop

# ══════════════════════════════════════════════════════
#  PANEL DRAWING
# ══════════════════════════════════════════════════════
def draw_panel(surf, gen, frame, population, high_score, best_gen,
               success_hist, fit_hist, t):
    px = SIM_W
    pw = PANEL_W

    # Background
    pygame.draw.rect(surf, C_PANEL, (px, 0, pw, HEIGHT))
    # Left border glow
    glow_s = pygame.Surface((3, HEIGHT), pygame.SRCALPHA)
    for row in range(HEIGHT):
        alpha = int(40 + 30 * math.sin(t * 1.5 + row * 0.008))
        glow_s.set_at((0, row), (*C_BLUE, alpha // 3))
        glow_s.set_at((1, row), (*C_BLUE, alpha // 2))
        glow_s.set_at((2, row), (*C_BLUE, alpha // 6))
    surf.blit(glow_s, (px, 0))

    y = 16

    # ── Title ──
    title_surf = fnt_title.render("BIRD EVOLUTION", True, C_GOLD)
    surf.blit(title_surf, (px + pw // 2 - title_surf.get_width() // 2, y))
    y += 24
    sub = fnt_xs.render("Genetic Algorithm Simulator", True, C_TEXT_XDIM)
    surf.blit(sub, (px + pw // 2 - sub.get_width() // 2, y))
    y += 18

    # Top divider with gradient feel
    pygame.draw.line(surf, C_DIVIDER, (px + 10, y), (px + pw - 10, y))
    y += 10

    # ── Simulation info ──
    section_label(surf, "SIMULATION", px + 14, y)
    y += 18

    rows = [
        ("Génération",  str(gen),                    C_TEXT),
        ("Frame",       f"{frame} / {LIFESPAN}",     C_TEXT_DIM),
        ("Population",  str(POP_SIZE),               C_TEXT_DIM),
        ("Mutation",    f"{MUTATION_RATE*100:.1f}%", C_TEXT_DIM),
        ("Élites",      "3 conservés",               C_PURPLE),
    ]
    for label, val, col in rows:
        draw_text(surf, label, (px + 14, y), fnt_sm, C_TEXT_DIM)
        draw_text(surf, val, (px + pw - 14, y), fnt_sm, col, right=True)
        y += 18

    # Frame progress bar
    y += 2
    draw_h_bar(surf, px + 14, y, pw - 28, 7, frame, LIFESPAN, C_BLUE)
    y += 14
    pct_lbl = fnt_xs.render(f"{int(frame/LIFESPAN*100)}% de la génération", True, C_TEXT_XDIM)
    surf.blit(pct_lbl, (px + pw // 2 - pct_lbl.get_width() // 2, y))
    y += 14

    pygame.draw.line(surf, C_DIVIDER, (px + 10, y), (px + pw - 10, y))
    y += 10

    # ── Live Stats ──
    section_label(surf, "EN DIRECT", px + 14, y)
    y += 18

    alive   = sum(1 for b in population if not b.completed and not b.crashed)
    success = sum(1 for b in population if b.completed)
    crashed = sum(1 for b in population if b.crashed)
    fits    = [b.fitness for b in population]
    avg_fit = sum(fits) / len(fits) if fits else 0
    max_fit = max(fits) if fits else 0

    stat_rows = [
        ("Vivants",    str(alive),          C_BLUE),
        ("Succès",     str(success),        C_GREEN),
        ("Crashés",    str(crashed),        C_RED),
        ("Avg Fitness",f"{avg_fit:.5f}",    C_TEXT_DIM),
        ("Max Fitness",f"{max_fit:.5f}",    C_CYAN),
    ]
    for label, val, col in stat_rows:
        lbl = fnt_sm.render(label, True, C_TEXT_DIM)
        val_s = fnt_sm.render(val, True, col)
        surf.blit(lbl, (px + 14, y))
        surf.blit(val_s, (px + pw - 14 - val_s.get_width(), y))
        y += 18

    # Success bars
    y += 2
    draw_h_bar(surf, px + 14, y, pw - 28, 8, success, POP_SIZE, C_GREEN)
    y += 10
    draw_h_bar(surf, px + 14, y, pw - 28, 5, crashed, POP_SIZE, C_RED, r=3)
    y += 12
    succ_pct = fnt_xs.render(f"{int(success/POP_SIZE*100)}% réussite  |  {int(crashed/POP_SIZE*100)}% crash", True, C_TEXT_XDIM)
    surf.blit(succ_pct, (px + pw // 2 - succ_pct.get_width() // 2, y))
    y += 14

    pygame.draw.line(surf, C_DIVIDER, (px + 10, y), (px + pw - 10, y))
    y += 10

    # ── High Score ──
    section_label(surf, "RECORD HISTORIQUE", px + 14, y)
    y += 18

    # Glowing badge
    badge_r = pygame.Rect(px + 14, y, pw - 28, 52)
    rounded_rect(surf, (28, 22, 8), badge_r, r=8, alpha=180)
    pygame.draw.rect(surf, C_GOLD_DIM, badge_r, 1, border_radius=8)
    hs_surf = fnt_huge.render(f"{high_score:.4f}", True, C_GOLD)
    # Pulsing
    pulse = 0.92 + 0.08 * math.sin(t * 2.5)
    scaled = pygame.transform.smoothscale(
        hs_surf,
        (int(hs_surf.get_width() * pulse), int(hs_surf.get_height() * pulse)))
    surf.blit(scaled, (px + pw // 2 - scaled.get_width() // 2, y + 6))
    y += 56
    gen_txt = fnt_xs.render(f"Meilleur à la génération {best_gen}", True, C_TEXT_XDIM)
    surf.blit(gen_txt, (px + pw // 2 - gen_txt.get_width() // 2, y))
    y += 18

    pygame.draw.line(surf, C_DIVIDER, (px + 10, y), (px + pw - 10, y))
    y += 10

    # ── Fitness Graph ──
    section_label(surf, "FITNESS / GÉN.", px + 14, y)
    y += 17
    gh = 60
    draw_mini_graph(surf, fit_hist, px + 14, y, pw - 28, gh, C_GOLD, fill_alpha=22)
    # Min/Max labels on graph
    if fit_hist:
        draw_text(surf, f"{max(fit_hist):.4f}", (px + pw - 16, y + 2), fnt_xs, C_GOLD, right=True)
        draw_text(surf, f"{min(fit_hist):.4f}", (px + pw - 16, y + gh - 12), fnt_xs, C_TEXT_XDIM, right=True)
    y += gh + 6

    # ── Success Graph ──
    section_label(surf, "SUCCÈS / GÉN.", px + 14, y)
    y += 17
    sh = 50
    draw_mini_graph(surf, success_hist, px + 14, y, pw - 28, sh, C_GREEN, fill_alpha=18)
    if success_hist:
        draw_text(surf, str(max(success_hist)), (px + pw - 16, y + 2), fnt_xs, C_GREEN, right=True)
    y += sh + 6

    pygame.draw.line(surf, C_DIVIDER, (px + 10, y), (px + pw - 10, y))
    y += 10

    # ── Legend ──
    section_label(surf, "LÉGENDE", px + 14, y)
    y += 17
    legends = [
        (C_GOLD,  "Oiseau élite"),
        (C_GREEN, "Arrivé au nid"),
        (C_RED,   "Crashé"),
        (C_CYAN,  "Performance élevée"),
        (C_BLUE,  "En vol normal"),
    ]
    for col, txt in legends:
        aacircle(surf, px + 22, y + 6, 5, (*col, 220))
        draw_text(surf, txt, (px + 34, y), fnt_xs, C_TEXT_DIM)
        y += 16

    y += 6
    # FPS & keyboard hint
    pygame.draw.line(surf, C_DIVIDER, (px + 10, y), (px + pw - 10, y))
    y += 8
    fps = clock.get_fps()
    fps_col = C_GREEN if fps > 55 else (C_ORANGE if fps > 30 else C_RED)
    draw_text(surf, f"FPS: {fps:.0f}", (px + 14, y), fnt_xs, fps_col)
    draw_text(surf, "ESC = quitter", (px + pw - 14, y), fnt_xs, C_TEXT_XDIM, right=True)


def section_label(surf, text, x, y):
    lbl = fnt_xs.render(text, True, C_TEXT_XDIM)
    surf.blit(lbl, (x, y))
    # Underline
    pygame.draw.line(surf, C_DIVIDER,
                     (x, y + lbl.get_height() + 1),
                     (x + lbl.get_width(), y + lbl.get_height() + 1))

# ══════════════════════════════════════════════════════
#  GENERATION FLASH BANNER
# ══════════════════════════════════════════════════════
class FlashBanner:
    def __init__(self):
        self.text    = ""
        self.timer   = 0
        self.duration= 2.0

    def trigger(self, text):
        self.text  = text
        self.timer = self.duration

    def update(self, dt):
        self.timer = max(0, self.timer - dt)

    def draw(self, surf):
        if self.timer <= 0: return
        alpha = int(255 * min(1, self.timer * 4) * min(1, self.timer / self.duration * 3))
        fade_s = pygame.Surface((SIM_W, 44), pygame.SRCALPHA)
        fade_s.fill((20, 26, 60, int(alpha * 0.6)))
        surf.blit(fade_s, (0, HEIGHT // 2 - 22))
        lbl = fnt_title.render(self.text, True, (*C_GOLD, alpha))
        surf.blit(lbl, (SIM_W // 2 - lbl.get_width() // 2, HEIGHT // 2 - lbl.get_height() // 2))

# ══════════════════════════════════════════════════════
#  MAIN LOOP
# ══════════════════════════════════════════════════════
population    = [Bird() for _ in range(POP_SIZE)]
frame_count   = 0
gen_count     = 1
high_score    = 0.0
best_gen      = 1
fitness_hist  = []
success_hist  = []

banner = FlashBanner()
sim_surf = pygame.Surface((SIM_W, HEIGHT), pygame.SRCALPHA)

running = True
while running:
    dt = clock.tick(60) / 1000.0
    t  = pygame.time.get_ticks() / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                running = False

    # ── Simulation surface ──────────────────────────
    sim_surf.fill((0, 0, 0, 0))
    sim_surf.blit(STATIC_BG, (0, 0))
    draw_stars(sim_surf, t)
    draw_spawn(sim_surf, t)
    draw_obstacle(sim_surf)
    draw_nest(sim_surf, t)

    # Update & draw birds
    current_success = 0
    current_max_fit = 0.0
    for bird in population:
        bird.update(frame_count)
        bird.draw(sim_surf)
        bird.calc_fitness()
        if bird.completed:
            current_success += 1
        if bird.fitness > current_max_fit:
            current_max_fit = bird.fitness

    if current_max_fit > high_score:
        high_score = current_max_fit
        best_gen   = gen_count

    # Gen counter overlay (top-left of sim)
    gen_bg = pygame.Surface((120, 28), pygame.SRCALPHA)
    gen_bg.fill((12, 16, 34, 140))
    sim_surf.blit(gen_bg, (8, 8))
    draw_text(sim_surf, f"GÉN. {gen_count}", (14, 11), fnt_sm, C_TEXT_DIM)

    # Flash banner
    banner.update(dt)
    banner.draw(sim_surf)

    # Blit sim to screen
    screen.fill(C_BG0)
    screen.blit(sim_surf, (0, 0))

    # ── Side panel ─────────────────────────────────
    draw_panel(screen, gen_count, frame_count, population,
               high_score, best_gen, success_hist, fitness_hist, t)

    pygame.display.flip()

    # ── Next generation ─────────────────────────────
    frame_count += 1
    if frame_count >= LIFESPAN:
        for b in population:
            b.calc_fitness()

        gen_max  = max(b.fitness for b in population)
        gen_succ = sum(1 for b in population if b.completed)
        fitness_hist.append(gen_max)
        success_hist.append(gen_succ)

        population  = evolve(population)
        frame_count = 0
        gen_count  += 1

        banner.trigger(f"▶  GÉNÉRATION {gen_count}  — {gen_succ} succès")

pygame.quit()
