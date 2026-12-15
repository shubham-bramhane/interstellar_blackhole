"""Gargantua — 3D Interstellar Black Hole Gravitational Lensing in Python.

Real-time ray-bent accretion physics simulation: tilted relativistic plasma
disk wraps in front of the pitch-black event horizon while upper and lower
Einstein gravitational-lensing arches warp over and under the shadow, complete
with Doppler beaming (blue-gold approaching vs fiery crimson receding) and a
7.50s photon-ring surge.

Run live interactive window:
    python interstellar_blackhole.py [--size WxH]

Export verification snapshots:
    python interstellar_blackhole.py --snapshot ./check_frames

Controls:
    Space   Pause / Resume
    R       Restart timeline from 0.0s
    C       Cycle astrophysics spectra
    Esc/Q   Quit
"""

from __future__ import annotations

import argparse
import math
import os
import random
import time
from pathlib import Path

import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 540, 960
FPS = 60
DURATION = 14.00

HOOK_END = 0.55
IDE_START = 0.55
IDE_END = 2.55
SINGULARITY_START = 2.55
DROP_T = 7.50
QUOTE_START = 8.05
TITLE_START = 8.45

FONT_CONSOLA = r"C:\Windows\Fonts\consola.ttf"
FONT_CONSOLAB = r"C:\Windows\Fonts\consolab.ttf"
FONT_GEORGIAI = r"C:\Windows\Fonts\georgiai.ttf"
FONT_GEORGIAB = r"C:\Windows\Fonts\georgiab.ttf"

THEMES = [
    {
        "name": "Gargantua Molten Gold",
        "bg": (3, 4, 8),
        "hot_rgb": (1.00, 0.94, 0.80),
        "mid_rgb": (1.00, 0.56, 0.16),
        "cool_rgb": (0.68, 0.14, 0.04),
        "photon_rgb": (1.00, 0.88, 0.64),
        "title_fg": (255, 232, 182),
        "title_glow": (255, 138, 36),
        "quote_glow": (195, 112, 42),
    },
    {
        "name": "Sagittarius A* Cyan-Blue",
        "bg": (2, 4, 10),
        "hot_rgb": (0.86, 0.96, 1.00),
        "mid_rgb": (0.28, 0.66, 1.00),
        "cool_rgb": (0.24, 0.12, 0.58),
        "photon_rgb": (0.76, 0.92, 1.00),
        "title_fg": (218, 244, 255),
        "title_glow": (68, 168, 255),
        "quote_glow": (118, 92, 235),
    },
    {
        "name": "Crimson Event Horizon",
        "bg": (6, 3, 9),
        "hot_rgb": (1.00, 0.88, 0.82),
        "mid_rgb": (0.96, 0.24, 0.34),
        "cool_rgb": (0.46, 0.04, 0.26),
        "photon_rgb": (1.00, 0.72, 0.76),
        "title_fg": (255, 218, 224),
        "title_glow": (238, 52, 92),
        "quote_glow": (168, 42, 128),
    },
]

CODE_LINES = [
    ("# interstellar_blackhole.py — Gargantua", (118, 132, 162)),
    ("from relativity import Metric, AccretionDisk", (196, 148, 255)),
    ("", (200, 200, 200)),
    ("bh = Metric(schwarzschild=1.0, spin=0.94)", (128, 222, 248)),
    ("disk = AccretionDisk(doppler=True, tilt=12)", (162, 232, 172)),
    ("bh.lens_rays(upper_arch=True, lower_arch=True)", (255, 198, 112)),
    ("bh.ignite_photon_ring(at=7.5)", (255, 128, 92)),
]


def clamp01(val: float) -> float:
    return 0.0 if val < 0.0 else (1.0 if val > 1.0 else val)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    u = clamp01((x - edge0) / max(1e-6, edge1 - edge0))
    return u * u * (3.0 - 2.0 * u)


def ease_out_cubic(u: float) -> float:
    u = clamp01(u)
    return 1.0 - (1.0 - u) ** 3


def load_pil_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    sz = max(10, int(round(size)))
    if Path(path).exists():
        return ImageFont.truetype(path, sz)
    return ImageFont.load_default()


def pil_to_rgb_surface(img: Image.Image) -> pygame.Surface:
    rgb = img.convert("RGB")
    return pygame.image.frombytes(rgb.tobytes(), rgb.size, "RGB")


def render_glow_text_surface(
    text: str,
    font_path: str,
    size: int,
    fg_rgb: tuple[int, int, int],
    glow_rgb: tuple[int, int, int],
    blur_radius: float = 8.5,
) -> pygame.Surface:
    font = load_pil_font(font_path, size)
    pad = max(14, int(round(blur_radius * 2.5)))
    dummy = Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = max(1, bbox[2] - bbox[0]), max(1, bbox[3] - bbox[1])
    cw, ch = tw + pad * 2, th + pad * 2
    tx, ty = pad - bbox[0], pad - bbox[1]

    glow_l = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(glow_l).text((tx, ty), text, font=font, fill=(*glow_rgb, 240))
    glow_l = glow_l.filter(ImageFilter.GaussianBlur(blur_radius))

    fg_l = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(fg_l).text((tx, ty), text, font=font, fill=(*fg_rgb, 255))

    base = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    comp = Image.alpha_composite(base, glow_l)
    comp = Image.alpha_composite(comp, fg_l)
    return pil_to_rgb_surface(comp)


def build_ide_card_surface(scale: float) -> pygame.Surface:
    cw = int(round(472 * scale))
    ch = int(round(360 * scale))
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 255))
    draw = ImageDraw.Draw(canvas)

    draw.rounded_rectangle(
        (2, 2, cw - 3, ch - 3),
        radius=max(10, int(round(18 * scale))),
        fill=(13, 14, 24, 255),
        outline=(138, 92, 52, 255),
        width=max(2, int(round(1.6 * scale))),
    )
    hdr_h = int(round(44 * scale))
    draw.rounded_rectangle(
        (4, 4, cw - 5, hdr_h + int(round(10 * scale))),
        radius=max(8, int(round(16 * scale))),
        fill=(20, 21, 34, 255),
    )
    draw.rectangle((4, hdr_h - 4, cw - 5, hdr_h + int(round(10 * scale))), fill=(20, 21, 34, 255))
    draw.line((6, hdr_h + 4, cw - 7, hdr_h + 4), fill=(52, 48, 68, 255), width=max(1, int(round(scale))))

    dot_r = max(3, int(round(5.5 * scale)))
    dot_y = hdr_h // 2 + 1
    for i, col in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        dx = int(round((22 + i * 19) * scale))
        draw.ellipse((dx - dot_r, dot_y - dot_r, dx + dot_r, dot_y + dot_r), fill=col)

    f_tab = load_pil_font(FONT_CONSOLA, max(10, int(round(12 * scale))))
    draw.text((int(round(88 * scale)), int(round(15 * scale))), "interstellar_blackhole.py", font=f_tab, fill=(204, 198, 214))

    bw = int(round(92 * scale))
    bh = int(round(26 * scale))
    bx = cw - bw - int(round(16 * scale))
    by = (hdr_h - bh) // 2 + 2
    draw.rounded_rectangle(
        (bx, by, bx + bw, by + bh),
        radius=bh // 2,
        fill=(48, 26, 12, 255),
        outline=(255, 168, 52, 255),
        width=max(1, int(round(1.5 * scale))),
    )
    f_btn = load_pil_font(FONT_CONSOLAB, max(10, int(round(11.5 * scale))))
    bbox = draw.textbbox((0, 0), "▶ Warp", font=f_btn)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((bx + (bw - tw) * 0.5 - bbox[0], by + (bh - th) * 0.5 - bbox[1]), "▶ Warp", font=f_btn, fill=(255, 224, 166))

    f_stat = load_pil_font(FONT_CONSOLA, max(9, int(round(10.5 * scale))))
    draw.text(
        (int(round(20 * scale)), ch - int(round(32 * scale))),
        "> Ready  ·  Kerr spacetime · Gravitational lensing",
        font=f_stat,
        fill=(152, 150, 174),
    )
    return pil_to_rgb_surface(canvas)


class BlackHoleEngine:
    """Analytic ray-bent Gargantua gravitational lensing + relativistic plasma shader."""

    def __init__(self, width: int = W, height: int = H, theme_idx: int = 0) -> None:
        self.w = int(width)
        self.h = int(height)
        self.scale = self.w / 540.0
        self.theme_idx = theme_idx % len(THEMES)

        # Shader resolution (upscaled smoothly via pygame.transform.smoothscale)
        self.gw = min(420, max(240, int(round(self.w * 0.5))))
        self.gh = int(round(self.gw * (self.h / float(self.w))))
        self.cx_g = self.gw * 0.5
        self.cy_g = self.gh * 0.465
        self.rs_g = self.gw * 0.132

        pygame.font.init()
        self.mono_font = pygame.font.Font(
            FONT_CONSOLAB if Path(FONT_CONSOLAB).exists() else None,
            max(12, int(round(14 * self.scale))),
        )

        self._precompute_field()
        self._init_stars_and_dust()
        self._init_theme_assets()

        self.ide_card = build_ide_card_surface(self.scale)
        self.ide_pos = ((self.w - self.ide_card.get_width()) // 2, int(round(self.h * 0.255)))

    def _precompute_field(self) -> None:
        """Precompute geometric black hole lensing fields on (gh, gw) grid."""
        yy, xx = np.mgrid[0:self.gh, 0:self.gw].astype(np.float32)
        # Tilted camera framing (subtle 10 deg roll adds cinematic IMAX weight)
        tilt_roll = -0.14
        cs, sn = math.cos(tilt_roll), math.sin(tilt_roll)
        dx0 = (xx - self.cx_g) / self.rs_g
        dy0 = (yy - self.cy_g) / self.rs_g
        self.dx = dx0 * cs - dy0 * sn
        self.dy = dx0 * sn + dy0 * cs

        self.r = np.sqrt(self.dx * self.dx + self.dy * self.dy)
        self.theta = np.arctan2(self.dy, self.dx)

        # 1. Foreground thin accretion disk crossing across the equator (tilt=0.18)
        dy_disk = self.dy / 0.19
        self.r_disk = np.sqrt(self.dx * self.dx + dy_disk * dy_disk)
        self.theta_disk = np.arctan2(dy_disk, self.dx)
        # Front foreground belt crosses IN FRONT of shadow when dy > -0.08
        front_half = np.clip((self.dy + 0.12) / 0.18, 0.0, 1.0)
        outside_shadow = np.clip((self.r - 1.01) / 0.08, 0.0, 1.0)
        self.disk_vis = np.maximum(front_half, outside_shadow)
        self.disk_radial = np.exp(-((self.r_disk - 1.55) / 1.05) ** 2) * np.clip((self.r_disk - 1.03) / 0.16, 0.0, 1.0)
        # Keep tight narrow bright equatorial lane crossing front of event horizon
        self.disk_radial *= np.exp(-((dy_disk) / (1.0 + 0.35 * np.abs(self.dx))) ** 2)

        # 2. Upper & Lower Gravitationally Lensed Halo Arches wrapping over black sphere
        r_arch = np.sqrt(self.dx * self.dx + (self.dy * (0.96 + 0.18 * np.abs(self.dx))) ** 2)
        self.r_arch = r_arch
        arch_outer = np.clip((r_arch - 1.00) / 0.05, 0.0, 1.0)
        arch_fall = np.exp(-np.maximum(0.0, r_arch - 1.06) / 0.38)
        # Suppress slightly at exact horizontal wings so primary disk dominates equator
        polar_w = 0.35 + 0.65 * np.abs(np.sin(self.theta))
        self.arch_base = arch_outer * arch_fall * polar_w

        # 3. Blazing Einstein Photon Sphere Ring tightly hugging r = 1.02
        self.photon_ring = np.exp(-((self.r - 1.02) / 0.048) ** 2)

        # 4. Relativistic Doppler Beaming (left approaching = hotter blue-gold, right receding = dimmer red)
        doppler = np.clip(1.0 + 0.54 * (-self.dx / np.maximum(0.65, np.abs(self.dx) + 0.35)), 0.38, 1.72)
        self.doppler = doppler
        self.theta_arch = np.arctan2(self.dy * 0.96, self.dx)

    def _init_stars_and_dust(self) -> None:
        rng = random.Random(2014)
        self.stars = []
        for _ in range(190):
            # Normalized relative to center
            nx = rng.uniform(-0.55, 0.55) * self.w
            ny = rng.uniform(-0.52, 0.52) * self.h
            rad = rng.uniform(0.8, 2.0) * self.scale
            br = rng.randint(120, 245)
            ph = rng.uniform(0.0, math.tau)
            self.stars.append((nx, ny, rad, br, ph))

    def _init_theme_assets(self) -> None:
        th = THEMES[self.theme_idx]
        self.badge_surf = render_glow_text_surface(
            "E V E N T   H O R I Z O N",
            FONT_GEORGIAB,
            int(round(16 * self.scale)),
            th["title_fg"],
            th["title_glow"],
            blur_radius=7.5 * self.scale,
        )
        self.quote_surf = render_glow_text_surface(
            '"Where time slows down and light bends around you."',
            FONT_GEORGIAI,
            int(round(14.5 * self.scale)),
            (248, 238, 224),
            th["quote_glow"],
            blur_radius=5.5 * self.scale,
        )
        self.title_surf = render_glow_text_surface(
            "G A R G A N T U A",
            FONT_GEORGIAB,
            int(round(24 * self.scale)),
            th["title_fg"],
            th["title_glow"],
            blur_radius=10.5 * self.scale,
        )

    def set_theme(self, idx: int) -> None:
        self.theme_idx = idx % len(THEMES)
        self._init_theme_assets()

    def _render_shader(self, cur_t: float, spin_phase: float, growth_u: float, surge_u: float, zoom_u: float) -> pygame.Surface:
        """Evaluate real-time relativistic accretion plasma + photon ring into pygame Surface."""
        th = THEMES[self.theme_idx]
        bg = np.array(th["bg"], dtype=np.float32) / 255.0

        # Scale coordinates softly with camera zoom after 7.50s drop
        # Precomputed fields scale seamlessly by zooming surface gently!
        # Animated logarithmic spiral plasma across primary accretion disk
        ang_d = self.theta_disk - spin_phase * 2.4 + 3.4 / np.maximum(0.65, self.r_disk)
        turb_d = (
            0.58
            + 0.28 * np.sin(3.0 * ang_d + 2.2 * self.r_disk)
            + 0.16 * np.cos(7.0 * ang_d - 3.8 * self.r_disk + spin_phase)
        )
        disk_i = self.disk_radial * self.disk_vis * np.clip(turb_d, 0.15, 1.25) * 1.45

        # Animated gravitationally lensed upper/lower halo plasma
        ang_a = self.theta_arch - spin_phase * 1.8 + 4.2 / np.maximum(0.75, self.r_arch)
        turb_a = 0.62 + 0.24 * np.sin(4.0 * ang_a + 3.1 * self.r_arch) + 0.14 * np.cos(9.0 * ang_a - spin_phase * 1.3)
        arch_i = self.arch_base * np.clip(turb_a, 0.20, 1.20) * 1.25

        # Photon ring surge right at 7.50s drop
        photon_i = self.photon_ring * (0.95 + 1.15 * surge_u)

        # Combine total raw intensity weighted by Doppler beaming & formation reveal
        form_mask = np.clip((growth_u * 3.8 - np.maximum(0.0, self.r - 0.95)) / 0.85, 0.0, 1.0)
        total_i = (disk_i + arch_i + photon_i) * self.doppler * form_mask

        # Map intensity smoothly through cool -> mid -> white-hot relativistic blackbody ramp
        hot = np.array(th["hot_rgb"], dtype=np.float32)[None, None, :]
        mid = np.array(th["mid_rgb"], dtype=np.float32)[None, None, :]
        cool = np.array(th["cool_rgb"], dtype=np.float32)[None, None, :]

        # Tone-map intensity via soft HDR curve
        ldr = 1.0 - np.exp(-total_i * 1.35)
        w_cool = np.clip(ldr * 2.2, 0.0, 1.0)[:, :, None]
        w_mid = np.clip((ldr - 0.25) * 2.0, 0.0, 1.0)[:, :, None]
        w_hot = np.clip((ldr - 0.58) * 2.6, 0.0, 1.0)[:, :, None]

        col = bg[None, None, :] + cool * (w_cool * 0.85) + mid * (w_mid * 0.95) + hot * (w_hot * 1.15)
        # Ensure black event horizon interior stays pitch black where disk doesn't cross in front
        core_black = np.clip((1.0 - self.r) / 0.08, 0.0, 1.0) * (1.0 - self.disk_vis * np.clip(disk_i * 1.8, 0.0, 1.0))
        col *= (1.0 - core_black[:, :, None] * 0.98)

        rgb_u8 = (np.clip(col, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
        g_surf = pygame.image.frombytes(rgb_u8.tobytes(), (self.gw, self.gh), "RGB")

        if abs(zoom_u - 1.0) > 0.005:
            zw = int(round(self.w * zoom_u))
            zh = int(round(self.h * zoom_u))
            scaled = pygame.transform.smoothscale(g_surf, (zw, zh))
            out = pygame.Surface((self.w, self.h))
            out.blit(scaled, (int(round(self.w * 0.5 * (1.0 - zoom_u))), int(round(self.h * 0.465 * (1.0 - zoom_u)))))
            return out

        return pygame.transform.smoothscale(g_surf, (self.w, self.h))

    def _render_ide_phase(self, surf: pygame.Surface, cur_t: float) -> None:
        ix, iy = self.ide_pos
        card = self.ide_card.copy()

        type_u = clamp01((cur_t - IDE_START) / 1.45)
        total_chars = sum(max(1, len(line)) for line, _ in CODE_LINES)
        chars_left = int(round(type_u * total_chars))

        y_off = int(round(68 * self.scale))
        x_pad = int(round(22 * self.scale))
        lh = int(round(32 * self.scale))
        code_pf = pygame.font.Font(FONT_CONSOLA if Path(FONT_CONSOLA).exists() else None, max(11, int(round(12.2 * self.scale))))

        for idx, (text, col) in enumerate(CODE_LINES):
            if chars_left <= 0:
                break
            take = min(len(text), chars_left)
            chars_left -= max(1, len(text))
            sub = text[:take]
            if sub:
                card.blit(code_pf.render(sub, True, col), (x_pad, y_off + idx * lh))
            if take < len(text) and int(cur_t * 6) % 2 == 0:
                tw = code_pf.size(sub)[0]
                pygame.draw.rect(card, (255, 186, 86), (x_pad + tw + 2, y_off + idx * lh + 2, max(2, int(round(2 * self.scale))), int(round(15 * self.scale))))
                break

        if cur_t >= 1.75:
            cu = ease_out_cubic(clamp01((cur_t - 1.75) / 0.45))
            cx0, cy0 = 210 * self.scale, 260 * self.scale
            cx1, cy1 = card.get_width() - 60 * self.scale, 24 * self.scale
            mx, my = cx0 + (cx1 - cx0) * cu, cy0 + (cy1 - cy0) * cu
            cs = 0.82 if 2.20 <= cur_t <= 2.34 else 1.0
            pts = [
                (mx, my),
                (mx, my + int(round(16 * self.scale * cs))),
                (mx + int(round(4.5 * self.scale * cs)), my + int(round(12.5 * self.scale * cs))),
                (mx + int(round(11 * self.scale * cs)), my + int(round(11.5 * self.scale * cs))),
            ]
            pygame.draw.polygon(card, (248, 244, 236), pts)
            pygame.draw.polygon(card, (18, 18, 28), pts, max(1, int(round(self.scale))))
            if cur_t >= 2.22:
                pr = int(round((cur_t - 2.22) * 160 * self.scale))
                if 2 < pr < int(round(46 * self.scale)):
                    pygame.draw.circle(card, (255, 168, 52), (int(cx1), int(cy1)), pr, max(1, int(round(1.5 * self.scale))))

        alpha_u = 1.0 - smoothstep(2.28, IDE_END, cur_t)
        if alpha_u > 0.02:
            card.set_alpha(int(round(alpha_u * 255)))
            surf.blit(card, (ix, iy))

    def _draw_lensed_stars(self, surf: pygame.Surface, cur_t: float, alpha_u: float, zoom_u: float) -> None:
        """Render starfield gravitating & orbiting gently around singularity shadow."""
        if alpha_u <= 0.02:
            return
        cx, cy = self.w * 0.5, self.h * 0.465
        rs = self.w * 0.132 * zoom_u
        for nx, ny, rad, br, ph in self.stars:
            # Slow orbital drift
            sx0 = nx * zoom_u
            sy0 = ny * zoom_u
            dist = math.hypot(sx0, sy0)
            r_norm = dist / max(1.0, rs)
            if r_norm < 1.06:
                continue
            # Gravitational lensing Einstein deflection outward
            lens = 1.0 + 0.32 / max(0.35, r_norm * r_norm)
            sx = cx + sx0 * lens
            sy = cy + sy0 * lens
            if 0 <= sx < self.w and 0 <= sy < self.h:
                tw = (0.55 + 0.45 * math.sin(cur_t * 2.8 + ph)) * alpha_u
                b = int(round(br * tw))
                pygame.draw.circle(surf, (b, b, min(255, int(b * 1.08))), (int(round(sx)), int(round(sy))), max(1, int(round(rad))))

    def render_frame(self, surf: pygame.Surface, cur_t: float) -> None:
        t = cur_t % DURATION
        th = THEMES[self.theme_idx]
        surf.fill(th["bg"])

        # 1. Opening 0.55s visual hook flash (IMAX Gargantua!)
        if t < HOOK_END:
            fade = 1.0 - smoothstep(0.32, HOOK_END, t)
            bh_s = self._render_shader(t, 6.2 + t, 1.0, 0.35, 1.12)
            bh_s.set_alpha(int(round(fade * 255)))
            surf.blit(bh_s, (0, 0))
            self._draw_lensed_stars(surf, t, fade * 0.85, 1.12)
            tp = self.title_surf.copy()
            tp.set_alpha(int(round(fade * 240)))
            surf.blit(tp, ((self.w - tp.get_width()) // 2, int(round(self.h * 0.82))), special_flags=pygame.BLEND_RGB_ADD)

        # 2. IDE Card phase
        if IDE_START <= t <= IDE_END:
            self._render_ide_phase(surf, t)

        # 3. Main Singularity Ignition & Relativistic Drop (2.35s -> 14.00s)
        if t >= 2.35:
            fa = smoothstep(2.35, 2.75, t)
            growth_u = ease_out_cubic(clamp01((t - SINGULARITY_START) / (DROP_T - SINGULARITY_START)))
            surge_u = math.exp(-3.2 * (t - DROP_T)) if t >= DROP_T else 0.0
            zoom_u = 1.0 + 0.22 * ease_out_cubic(clamp01((t - DROP_T) / 3.2)) if t >= DROP_T else 1.0

            bh_s = self._render_shader(t, t * 0.92, 0.15 + 0.85 * growth_u, surge_u, zoom_u)
            if fa < 0.99:
                bh_s.set_alpha(int(round(fa * 255)))
            surf.blit(bh_s, (0, 0))

            self._draw_lensed_stars(surf, t, fa * (0.45 + 0.55 * growth_u), zoom_u)

            # Expanding Einstein photon shockwave ring at 7.50s
            if DROP_T <= t <= DROP_T + 1.05:
                su = (t - DROP_T) / 1.05
                sr = int(round(self.w * (0.14 + 0.56 * ease_out_cubic(su))))
                sa = (1.0 - su) ** 1.3
                pcol = tuple(int(c * 255 * sa) for c in th["photon_rgb"])
                pygame.draw.circle(surf, pcol, (int(round(self.w * 0.5)), int(round(self.h * 0.465))), sr, max(1, int(round(2.4 * self.scale * sa))))

            # Top counter -> Event Horizon badge
            hdr_y = int(round(self.h * 0.10))
            if t < DROP_T + 0.15:
                hf = fa * (1.0 - smoothstep(DROP_T - 0.10, DROP_T + 0.15, t))
                if hf > 0.03:
                    spin_val = min(0.998, 0.72 + 0.278 * growth_u)
                    lbl = f"MASS 10⁸ M☉  ·  KERR SPIN a={spin_val:.3f}"
                    ts = self.mono_font.render(lbl, True, tuple(int(c * hf) for c in (248, 224, 188)))
                    surf.blit(ts, ((self.w - ts.get_width()) // 2, hdr_y - ts.get_height() // 2))

            if t >= DROP_T - 0.05:
                ba = smoothstep(DROP_T - 0.05, DROP_T + 0.40, t)
                bs = self.badge_surf.copy()
                bs.set_alpha(int(round(ba * 245)))
                surf.blit(bs, ((self.w - bs.get_width()) // 2, hdr_y - bs.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)

        # 4. Quote & title cleanly in lower black cosmos (y=79% & 85.2%)
        if t >= QUOTE_START:
            qa = smoothstep(QUOTE_START, QUOTE_START + 0.65, t)
            qc = self.quote_surf.copy()
            qc.set_alpha(int(round(qa * 245)))
            surf.blit(qc, ((self.w - qc.get_width()) // 2, int(round(self.h * 0.785))), special_flags=pygame.BLEND_RGB_ADD)

        if t >= TITLE_START:
            ta = smoothstep(TITLE_START, TITLE_START + 0.65, t)
            tc = self.title_surf.copy()
            tc.set_alpha(int(round(ta * 255)))
            surf.blit(tc, ((self.w - tc.get_width()) // 2, int(round(self.h * 0.845))), special_flags=pygame.BLEND_RGB_ADD)


def parse_size(s: str) -> tuple[int, int]:
    parts = s.lower().split("x")
    return int(parts[0]), int(parts[1])


def run_snapshots(out_dir: Path, width: int, height: int) -> None:
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    pygame.init()
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = BlackHoleEngine(width=width, height=height)
    surf = pygame.Surface((width, height))

    times_s = [0.20, 1.80, 3.60, 5.60, 7.35, 7.80, 9.50, 11.50]
    thumbs: list[Image.Image] = []
    ms_list: list[float] = []

    for ts in times_s:
        t0 = time.perf_counter()
        engine.render_frame(surf, ts)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        ms_list.append(dt_ms)

        im = Image.frombytes("RGB", (width, height), pygame.image.tobytes(surf, "RGB"))
        fname = out_dir / f"frame_{ts:.2f}s.png"
        im.save(fname, "PNG")
        thumbs.append(im.resize((270, 480), Image.Resampling.LANCZOS))
        print(f"Snapshot t={ts:5.2f}s -> {fname.name} ({dt_ms:5.2f} ms)")

    sheet = Image.new("RGB", (270 * 4, 480 * 2), (10, 10, 16))
    for i, th_im in enumerate(thumbs):
        sheet.paste(th_im, ((i % 4) * 270, (i // 4) * 480))
    sheet_path = out_dir / "contact_sheet.png"
    sheet.save(sheet_path, "PNG")
    print(f"Saved contact sheet: {sheet_path} | Avg render: {sum(ms_list)/len(ms_list):.2f} ms (max {max(ms_list):.2f} ms)")
    pygame.quit()


def run_live_preview(width: int, height: int) -> None:
    pygame.init()
    screen = pygame.display.set_mode((width, height))
    pygame.display.set_caption("2. Interstellar Black Hole")
    engine = BlackHoleEngine(width=width, height=height)
    clock = pygame.time.Clock()

    cur_t = 0.0
    paused = False
    running = True
    while running:
        dt = min(0.05, clock.tick(FPS) / 1000.0)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN:
                if ev.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif ev.key == pygame.K_SPACE:
                    paused = not paused
                elif ev.key == pygame.K_r:
                    cur_t = 0.0
                elif ev.key == pygame.K_c:
                    engine.set_theme(engine.theme_idx + 1)

        if not paused:
            cur_t = (cur_t + dt) % DURATION
        engine.render_frame(screen, cur_t)
        pygame.display.flip()
    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Gargantua 3D Black Hole Gravitational Lensing")
    parser.add_argument("--size", default=f"{W}x{H}", help="Window size WxH")
    parser.add_argument("--snapshot", type=Path, help="Output directory for diagnostic snapshots")
    args = parser.parse_args()
    width, height = parse_size(args.size)

    if args.snapshot:
        run_snapshots(args.snapshot, width, height)
    else:
        run_live_preview(width, height)


if __name__ == "__main__":
    main()
