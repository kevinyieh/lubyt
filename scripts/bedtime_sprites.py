#!/usr/bin/env python3
"""
12 Weather-Reactive Bedtime Sleeping Animations (11:00 PM -> Local Sunrise)
for the Tidbyt Capybara Clock (Lumei & Lulu).

Every Open-Meteo weather condition gets its own cozy bedroom scene with:
  - Consistent on-model draw_lumei_hi & draw_lulu_hi tucked under their starry quilt
  - Wide panoramic bedroom window (glass x=23..60, y=1..10) showing vivid animated weather
  - Charming per-weather sleeping variations & character reactions
  - 100% unobstructed 20x12 upper-left HUD (x=0..19, y=0..11)
  - Exact 150 frames @ 100 ms = 15.0s, loop=0, bit-for-bit seamless (f=0 == f=150)
"""

from __future__ import annotations

import math
from typing import Callable, Dict, Tuple

from PIL import Image

BEDTIME_STATES: Tuple[str, ...] = (
    "clear_bedtime",
    "partly_cloudy_bedtime",
    "overcast_bedtime",
    "fog_bedtime",
    "drizzle_bedtime",
    "freezing_rain_bedtime",
    "rain_bedtime",
    "rain_showers_bedtime",
    "snow_bedtime",
    "thunderstorm_bedtime",
    "thunderstorm_hail_bedtime",
    "windy_bedtime",
)


def build_bedtime_renderers(gs) -> Dict[str, Callable[[int], Image.Image]]:
    """Build all 12 <weather>_bedtime renderers using shared primitives from generate_sprites.py."""
    WIDTH = gs.WIDTH
    HEIGHT = gs.HEIGHT
    NUM_FRAMES = gs.NUM_FRAMES
    C = gs.C
    Canvas = gs.Canvas
    draw_lumei_hi = gs.draw_lumei_hi
    draw_lulu_hi = gs.draw_lulu_hi
    draw_tangerine_hi = gs.draw_tangerine_hi
    draw_heart = gs.draw_heart
    draw_exclaim = gs.draw_exclaim
    draw_zzz = gs.draw_zzz
    bob_offset = gs.bob_offset
    ease_in_out = gs.ease_in_out
    lerp_i = gs.lerp_i
    wave_sin = gs.wave_sin
    wrap_pos = gs.wrap_pos

    # Panoramic bedroom window: glass x=23..60 (38w), y=1..10 (10h); frame x=22..61, y=0..11
    # Leaves a crisp 3px margin from the 20x12 upper-left HUD (x=0..19, y=0..11) and 2px on right!
    WX0, WY0, WW, WH = 23, 1, 38, 10

    def draw_bedroom_wall_and_headboard(
        c,
        wall_top=(16, 14, 28, 255),
        wall_bot=(26, 22, 42, 255),
        pillow_col=(148, 156, 188, 255),
        pillow_hi=(182, 190, 218, 255),
    ) -> None:
        c.gradient_v(wall_top, wall_bot, 0, 22)
        # Wooden headboard below the panoramic window
        c.rect(14, 13, 48, 9, (68, 44, 34, 255))
        c.hline(14, 13, 48, (96, 64, 48, 255))
        # Left pillow (under Lumei) & Right pillow (under Lulu)
        c.rect(16, 14, 21, 9, pillow_col)
        c.hline(17, 14, 19, pillow_hi)
        c.rect(39, 14, 22, 9, pillow_col)
        c.hline(40, 14, 20, pillow_hi)

    def draw_window_frame(c, shift_x: int = 0, frost: bool = False, snow_sill: bool = False) -> None:
        fx = WX0 - 1 + shift_x
        fy = WY0 - 1
        # Crisp warm wood outer casing + single center mullion right between Lumei & Lulu
        c.hline(fx, fy, WW + 2, C["basket_dark"])
        c.hline(fx, fy + WH + 1, WW + 2, (112, 74, 46, 255))  # lit sill ledge
        c.vline(fx, fy, WH + 2, C["basket_dark"])
        c.vline(fx + WW + 1, fy, WH + 2, C["basket_dark"])
        c.vline(fx + WW // 2, fy + 1, WH, C["basket_dark"])
        if frost:
            # Crisp frost crystals glazing window corners & sill
            for dx, dy in [
                (1, 1), (2, 1), (3, 1), (1, 2), (2, 2), (1, 3),
                (WW, 1), (WW - 1, 1), (WW - 2, 1), (WW, 2), (WW - 1, 2), (WW, 3),
                (1, WH), (2, WH), (WW, WH), (WW - 1, WH),
                (WW // 2 - 1, 1), (WW // 2 + 1, 1),
            ]:
                c.set(fx + dx, fy + dy, C["ice_hi"])
        if snow_sill:
            # Fluffy white snow piled along the entire outer window sill!
            c.hline(fx + 1, fy + WH, WW, C["snow_bright"])
            for sx0, slen in [(2, 7), (12, 6), (21, 7), (31, 6)]:
                c.hline(fx + sx0, fy + WH - 1, slen, C["white"])

    def draw_window_moon(c, mx: int, my: int) -> None:
        c.hline(mx + 1, my, 2, C["moon"])
        c.vline(mx, my + 1, 2, C["moon"])
        c.hline(mx + 1, my + 3, 2, C["moon"])
        c.set(mx + 1, my + 1, C["moon"])

    def draw_blanket(
        c,
        blanket_y: int,
        lumei_offset: int = 0,
        lulu_offset: int = 0,
        lulu_mound: bool = False,
    ) -> None:
        for x in range(13, WIDTH):
            off = lumei_offset if x < 38 else lulu_offset
            mound = -1 if (lulu_mound and 42 <= x <= 58) else 0
            by = blanket_y + off + mound
            c.set(x, by, C["bonnet_ruffle"])
            c.set(x, by + 1, C["blanket_hi"])
            for y in range(by + 2, HEIGHT):
                col = C["blanket_main"] if ((x // 5 + y // 4) % 2 == 0) else C["blanket_dark"]
                c.set(x, y, col)
        for sx, sy in [(20, 26), (31, 28), (45, 26), (55, 28)]:
            c.set(sx, sy, C["blanket_star"])

    def draw_snooze_bubble(c, ux: int, uy: int, size: int) -> None:
        if size == 1:
            c.rect(ux + 7, uy + 10, 2, 2, C["rain_bright"])
        elif size == 2:
            c.rect(ux + 6, uy + 9, 3, 3, C["rain_bright"])
            c.set(ux + 6, uy + 9, C["white"])
        elif size == 3:
            c.rect(ux + 5, uy + 8, 4, 4, C["rain_bright"])
            c.set(ux + 6, uy + 9, C["white"])
            c.set(ux + 5, uy + 8, C["snow_mid"])

    # -----------------------------------------------------------------------
    # 1. CLEAR BEDTIME — Starry Panoramic Window, Shooting Star & Dream Smile!
    # -----------------------------------------------------------------------
    def render_clear_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(c)

        # Wide starry night sky + glowing crescent moon + sweeping shooting star!
        c.rect(WX0, WY0, WW, WH, (8, 14, 34, 255))
        draw_window_moon(c, 55, 2)
        stars = [
            (25, 2, 0), (30, 5, 4), (35, 3, 9), (39, 7, 2),
            (45, 2, 6), (49, 6, 11), (52, 3, 1), (28, 8, 7), (58, 8, 13),
        ]
        for sx, sy, ph in stars:
            c.set(sx, sy, C["star_bright"] if ((f + ph) % 15 < 9) else C["star_dim"])
        if 40 <= f < 66:
            st = (f - 40) / 26.0
            sx = lerp_i(24, 59, st)
            sy = lerp_i(2, 8, st)
            c.set(sx, sy, C["white"])
            for k, col in [(1, C["wish_gold"]), (2, C["wish_gold"]), (3, C["star_dim"])]:
                if sx - k >= WX0:
                    c.set(sx - k, max(WY0, sy - (k // 2)), col)
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_mood = "delighted" if (64 <= f < 104) else "sleep"
        lulu_mood = "happy" if (72 <= f < 104) else "sleep"

        draw_lumei_hi(c, 20, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, 41, 10 + lulu_breath, mood=lulu_mood)
        draw_blanket(c, 22 + breath)

        if 66 <= f < 98:
            draw_heart(c, 35, 12 - (f - 66) // 7)
        else:
            zt = f % 25
            if zt < 20:
                draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 2. PARTLY CLOUDY BEDTIME — Moonlit Drifting Clouds & Sleepy Snuggle Roll!
    # -----------------------------------------------------------------------
    def render_partly_cloudy_bedtime(f: int) -> Image.Image:
        c = Canvas()
        cloud_cover = 45 <= f < 95
        draw_bedroom_wall_and_headboard(
            c,
            wall_top=(14, 14, 26, 255) if cloud_cover else (18, 18, 34, 255),
            wall_bot=(22, 22, 38, 255) if cloud_cover else (30, 28, 48, 255),
        )

        c.rect(WX0, WY0, WW, WH, (10, 18, 38, 255))
        draw_window_moon(c, 55, 2)
        for sx, sy, ph in [(25, 2, 2), (33, 3, 6), (46, 2, 10), (50, 8, 4), (29, 8, 12)]:
            c.set(sx, sy, C["star_bright"] if ((f + ph) % 15 < 8) else C["star_dim"])
        # Two puffy silver-lit clouds drifting smoothly across the wide window
        cx1 = wrap_pos(0, 1, f, WW, direction=1)
        cx2 = wrap_pos(19, 1, f, WW, direction=1)
        for base_x, cy in [(cx1, 4), (cx2, 7)]:
            for dx in range(8):
                px = WX0 + (base_x + dx) % WW
                c.set(px, cy, C["cloud_light"] if 2 <= dx <= 5 else C["cloud_mid"])
                if 1 <= dx <= 6:
                    c.set(px, cy - 1, C["cloud_light"] if 2 <= dx <= 4 else C["cloud_mid"])
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_x, lulu_x = 20, 41
        lumei_mood, lulu_mood = "sleep", "sleep"

        if 46 <= f < 114:
            if f < 64:
                t = ease_in_out((f - 46) / 18.0)
                lulu_x = lerp_i(41, 38, t)
                lumei_x = lerp_i(20, 22, t)
            elif f < 96:
                lulu_x, lumei_x = 38, 22
                lumei_mood, lulu_mood = "delighted", "happy"
            else:
                t = ease_in_out((f - 96) / 18.0)
                lulu_x = lerp_i(38, 41, t)
                lumei_x = lerp_i(22, 20, t)

        draw_lumei_hi(c, lumei_x, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, lulu_x, 10 + lulu_breath, mood=lulu_mood)
        draw_blanket(c, 22 + breath)

        if 66 <= f < 94:
            draw_heart(c, 35, 12 - (f - 66) // 6)
        elif f < 44 or f >= 116:
            zt = f % 25
            if zt < 20:
                draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 3. OVERCAST BEDTIME — Classic Snooze Bubble Pop & Blanket Tug Snuggle!
    # -----------------------------------------------------------------------
    def render_overcast_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(c)

        # Layered dark overcast clouds filling the panoramic night window
        c.rect(WX0, WY0, WW, WH, (16, 22, 38, 255))
        wx1 = wrap_pos(0, 1, f, WW, direction=1)
        wx2 = wrap_pos(16, 1, f, WW, direction=1)
        for dx in range(13):
            c.set(WX0 + (wx1 + dx) % WW, 3, C["cloud_mid"] if 2 <= dx <= 10 else C["cloud_dark"])
            c.set(WX0 + (wx1 + dx) % WW, 4, C["cloud_dark"])
            c.set(WX0 + (wx2 + dx) % WW, 7, C["cloud_mid"] if 3 <= dx <= 9 else C["cloud_dark"])
            c.set(WX0 + (wx2 + dx) % WW, 8, C["cloud_dark"])
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_x, lulu_x = 20, 41
        lumei_mood, lulu_mood = "sleep", "sleep"
        bubble_size = 0
        lumei_blanket_drop = 0

        if 10 <= f < 46:
            bubble_size = 1 if f < 24 else (2 if f < 38 else 3)
        elif 46 <= f < 66:
            if f < 52:
                for dx, dy in [(-2, -1), (2, -1), (0, 2), (-1, -2)]:
                    c.set(48 + dx, 19 + dy, C["white"])
            lulu_x = lerp_i(41, 43, ease_in_out(min(1.0, (f - 46) / 10.0)))
            lumei_blanket_drop = 1
        elif 66 <= f < 98:
            lumei_mood = "happy" if f < 88 else "delighted"
            lumei_blanket_drop = 1 if f < 78 else 0
            lumei_x = lerp_i(20, 25, ease_in_out(max(0.0, (f - 76) / 16.0)))
            lulu_x = lerp_i(43, 40, ease_in_out(max(0.0, (f - 76) / 16.0)))
            lulu_mood = "happy" if f >= 86 else "sleep"
        elif 98 <= f < 134:
            t_ret = ease_in_out(max(0.0, (f - 118) / 16.0))
            lumei_x = lerp_i(25, 20, t_ret)
            lulu_x = lerp_i(40, 41, t_ret)
            lumei_mood = "delighted" if f < 126 else "sleep"
            lulu_mood = "happy" if f < 126 else "sleep"
            if f < 120:
                draw_heart(c, 37, 12 - (f - 98) // 5)
                if f >= 106:
                    draw_heart(c, 31, 11 - (f - 106) // 5)

        draw_lumei_hi(c, lumei_x, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, lulu_x, 10 + lulu_breath, mood=lulu_mood)
        draw_snooze_bubble(c, lulu_x, 10 + lulu_breath, bubble_size)
        draw_blanket(c, 22 + breath, lumei_offset=lumei_blanket_drop)

        if 6 <= f < 44:
            zt = (f - 6) % 19
            draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 4. FOG BEDTIME — Swirling Misty Window & Deep Rhythmic Snooze Bubble!
    # -----------------------------------------------------------------------
    def render_fog_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(c, wall_top=(18, 20, 32, 255), wall_bot=(28, 30, 46, 255))

        # Thick silver-blue mist banks rolling smoothly across the veiled moonlit window
        c.rect(WX0, WY0, WW, WH, (28, 38, 56, 255))
        draw_window_moon(c, 55, 2)
        m1 = wrap_pos(0, 1, f, WW, direction=1)
        m2 = wrap_pos(14, 2, f, WW, direction=-1)
        for dx in range(22):
            c.set(WX0 + (m1 + dx) % WW, 3, C["fog_night_hi"])
            c.set(WX0 + (m1 + dx) % WW, 4, C["fog_night_mid"])
            c.set(WX0 + (m2 + dx) % WW, 6, C["fog_night_hi"])
            c.set(WX0 + (m2 + dx) % WW, 7, C["fog_night_mid"])
            c.set(WX0 + (m1 + dx + 8) % WW, 9, C["fog_night_hi"])
        draw_window_frame(c)

        breath = bob_offset(f, period=50, phase=0)
        lulu_breath = bob_offset(f, period=50, phase=25)
        ph = f % 50
        bubble_size = (
            1 if ph in range(8, 16) or ph in range(36, 44)
            else (2 if ph in range(16, 24) or ph in range(30, 36)
                  else (3 if ph in range(24, 30) else 0))
        )

        draw_lumei_hi(c, 21, 10 + breath, mood="sleep", sprout_sway=1 if (f % 50) < 25 else 0)
        draw_lulu_hi(c, 40, 10 + lulu_breath, mood="sleep")
        draw_snooze_bubble(c, 40, 10 + lulu_breath, bubble_size)
        draw_blanket(c, 22 + breath)

        zt = f % 30
        if zt < 22:
            draw_zzz(c, 35, 12 - zt // 6)
        return c.img

    # -----------------------------------------------------------------------
    # 5. DRIZZLE BEDTIME — Soft Window Droplets & Cheek-to-Cheek Snooze!
    # -----------------------------------------------------------------------
    def render_drizzle_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(c, wall_top=(14, 18, 32, 255), wall_bot=(22, 26, 46, 255))

        # Gentle drizzle drops sliding softly across both windowpanes
        c.rect(WX0, WY0, WW, WH, (10, 18, 36, 255))
        drops = [
            (25, 1), (29, 5), (33, 2), (37, 7), (40, 4),
            (44, 2), (48, 6), (52, 3), (56, 8), (59, 4), (31, 9), (50, 9),
        ]
        for idx, (rx0, ry0) in enumerate(drops):
            ry = WY0 + (ry0 - WY0 + (5 * WH * f) // NUM_FRAMES) % WH
            c.set(rx0, ry, C["rain_bright"] if (idx % 2 == 0) else C["rain_dim"])
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_x = 20
        lumei_mood, lulu_mood = "sleep", "sleep"

        if 48 <= f < 118:
            if f < 66:
                lumei_x = lerp_i(20, 24, ease_in_out((f - 48) / 18.0))
            elif f < 100:
                lumei_x = 24
                lumei_mood, lulu_mood = "delighted", "sleep"
            else:
                lumei_x = lerp_i(24, 20, ease_in_out((f - 100) / 18.0))

        draw_lumei_hi(c, lumei_x, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, 41, 10 + lulu_breath, mood=lulu_mood)
        draw_blanket(c, 22 + breath)

        if 68 <= f < 96:
            draw_heart(c, 36, 12 - (f - 68) // 6)
        else:
            zt = f % 25
            if zt < 20:
                draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 6. FREEZING RAIN BEDTIME — Frosted Window, Sleet, Shiver & Blanket Pull!
    # -----------------------------------------------------------------------
    def render_freezing_rain_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(
            c,
            wall_top=(12, 20, 36, 255),
            wall_bot=(20, 30, 50, 255),
            pillow_col=(154, 168, 202, 255),
            pillow_hi=(196, 212, 238, 255),
        )

        # Icy cyan sleet pelting across the frost-rimmed panoramic window
        c.rect(WX0, WY0, WW, WH, (10, 22, 42, 255))
        sleet = [
            (25, 1), (30, 4), (35, 7), (39, 2), (44, 5), (49, 8),
            (54, 2), (59, 6), (28, 9), (47, 3), (57, 9), (37, 5),
        ]
        for idx, (rx0, ry0) in enumerate(sleet):
            rx = WX0 + (rx0 - WX0 - (3 * WW * f) // NUM_FRAMES) % WW
            ry = WY0 + (ry0 - WY0 + (10 * WH * f) // NUM_FRAMES) % WH
            c.set(rx, ry, C["ice_hi"] if (idx % 2 == 0) else C["ice_mid"])
        draw_window_frame(c, frost=True)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        shiver = (1 if (f % 2 == 0) else 0) if (30 <= f < 46) else 0
        lumei_x, lulu_x = 20 + shiver, 41
        lumei_mood, lulu_mood = "sleep", "sleep"
        blanket_lift = 0

        if 46 <= f < 124:
            if f < 62:
                t = ease_in_out((f - 46) / 16.0)
                lumei_x = lerp_i(20, 25, t)
                lulu_x = lerp_i(41, 39, t)
                blanket_lift = -2  # pulls blanket snugly right up to their chins!
            elif f < 108:
                lumei_x, lulu_x = 25, 39
                blanket_lift = -2
                lumei_mood, lulu_mood = "delighted", "happy"
            else:
                t = ease_in_out((f - 108) / 16.0)
                lumei_x = lerp_i(25, 20, t)
                lulu_x = lerp_i(39, 41, t)
                blanket_lift = -1 if f < 116 else 0

        draw_lumei_hi(c, lumei_x, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, lulu_x, 10 + lulu_breath, mood=lulu_mood)
        draw_blanket(c, 22 + breath, lumei_offset=blanket_lift, lulu_offset=blanket_lift)

        if 64 <= f < 98:
            draw_heart(c, 36, 12 - (f - 64) // 7)
        return c.img

    # -----------------------------------------------------------------------
    # 7. RAIN BEDTIME — Heavy Slanting Rain in Window & Cozy Rain Listening!
    # -----------------------------------------------------------------------
    def render_rain_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(c, wall_top=(12, 16, 30, 255), wall_bot=(20, 24, 42, 255))

        # Heavy pouring diagonal rain streaks outside the wide dark window
        c.rect(WX0, WY0, WW, WH, (8, 14, 30, 255))
        streaks = [
            (25, 2), (28, 6), (32, 3), (36, 8), (40, 4), (44, 2),
            (48, 7), (52, 3), (56, 8), (59, 4), (30, 9), (46, 5), (54, 9),
        ]
        for idx, (rx0, ry0) in enumerate(streaks):
            rx = WX0 + (rx0 - WX0 - (3 * WW * f) // NUM_FRAMES) % WW
            ry = WY0 + (ry0 - WY0 + (12 * WH * f) // NUM_FRAMES) % WH
            c.set(rx, ry, C["rain_bright"] if (idx % 2 == 0) else C["rain_dim"])
            if rx + 1 < WX0 + WW and ry - 1 >= WY0:
                c.set(rx + 1, ry - 1, C["rain_dim"])
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_mood = "sleep"
        if 56 <= f < 76:
            lumei_mood = "happy"  # peacefully listening to the rain!
        elif 76 <= f < 104:
            lumei_mood = "delighted"

        bubble = 1 if (18 <= f < 34) else (2 if (34 <= f < 50) else (1 if (50 <= f < 58) else 0))

        draw_lumei_hi(c, 20, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, 41, 10 + lulu_breath, mood="sleep")
        draw_snooze_bubble(c, 41, 10 + lulu_breath, bubble)
        draw_blanket(c, 22 + breath)

        if 78 <= f < 104:
            draw_heart(c, 35, 12 - (f - 78) // 6)
        elif f < 54 or f >= 110:
            zt = f % 25
            if zt < 20:
                draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 8. RAIN SHOWERS BEDTIME — Passing Shower Clears to Full Wide Moonbow!
    # -----------------------------------------------------------------------
    def render_rain_showers_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(c, wall_top=(14, 16, 32, 255), wall_bot=(24, 26, 46, 255))

        c.rect(WX0, WY0, WW, WH, (10, 16, 36, 255))
        raining = (f < 52) or (f >= 116)
        if raining:
            for idx, (rx0, ry0) in enumerate([
                (26, 2), (31, 7), (36, 4), (42, 9), (48, 3), (54, 8), (59, 5), (33, 9), (51, 6),
            ]):
                rx = WX0 + (rx0 - WX0 - (2 * WW * f) // NUM_FRAMES) % WW
                ry = WY0 + (ry0 - WY0 + (10 * WH * f) // NUM_FRAMES) % WH
                c.set(rx, ry, C["rain_bright"] if (idx % 2 == 0) else C["rain_dim"])
        else:
            # Glowing silvery-pastel moonbow arching grandly across the panoramic window!
            draw_window_moon(c, 55, 2)
            for bi, col in enumerate([
                (198, 152, 224, 255),
                (156, 206, 246, 255),
                (218, 244, 255, 255),
            ]):
                rx_rad = 15 - bi
                ry_rad = 8 - bi
                for deg in range(10, 171, 5):
                    rad = math.radians(deg)
                    bx = int(round(41 + rx_rad * math.cos(rad)))
                    by = int(round(10 - ry_rad * math.sin(rad)))
                    if WX0 <= bx < WX0 + WW and WY0 <= by < WY0 + WH:
                        c.set(bx, by, col)
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_mood = "sleep"
        if 64 <= f < 86:
            lumei_mood = "happy"  # spots the glowing moonbow through the window!
        elif 86 <= f < 108:
            lumei_mood = "delighted"

        draw_lumei_hi(c, 20, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, 41, 10 + lulu_breath, mood="sleep")
        draw_blanket(c, 22 + breath)

        if 86 <= f < 110:
            draw_heart(c, 35, 12 - (f - 86) // 6)
        else:
            zt = f % 25
            if zt < 20:
                draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 9. SNOW BEDTIME — Falling Snow Window, Snow Sill & Scarved Quilt Snuggle!
    # -----------------------------------------------------------------------
    def render_snow_bedtime(f: int) -> Image.Image:
        c = Canvas()
        draw_bedroom_wall_and_headboard(
            c,
            wall_top=(14, 20, 38, 255),
            wall_bot=(24, 32, 54, 255),
            pillow_col=(162, 174, 204, 255),
            pillow_hi=(204, 216, 238, 255),
        )

        # Gently drifting snowflakes outside the wide window + fluffy snow on sill!
        c.rect(WX0, WY0, WW, WH, (10, 18, 38, 255))
        flakes = [
            (25, 1), (30, 5), (35, 2), (40, 7), (45, 3), (50, 6),
            (55, 2), (59, 8), (28, 8), (38, 4), (48, 8), (57, 4),
        ]
        for idx, (sx0, sy0) in enumerate(flakes):
            sy = WY0 + (sy0 - WY0 + (3 * WH * f) // NUM_FRAMES) % WH
            sway = int(round(1.3 * wave_sin(f, cycles=5, phase=idx)))
            sx = WX0 + (sx0 - WX0 + sway) % WW
            c.set(sx, sy, C["white"] if idx % 2 == 0 else C["snow_mid"])
        draw_window_frame(c, snow_sill=True)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lumei_x, lulu_x = 20, 41
        lumei_mood, lulu_mood = "sleep", "sleep"

        if 48 <= f < 118:
            if f < 66:
                t = ease_in_out((f - 48) / 18.0)
                lumei_x = lerp_i(20, 24, t)
                lulu_x = lerp_i(41, 39, t)
            elif f < 100:
                lumei_x, lulu_x = 24, 39
                lumei_mood, lulu_mood = "delighted", "happy"
            else:
                t = ease_in_out((f - 100) / 18.0)
                lumei_x = lerp_i(24, 20, t)
                lulu_x = lerp_i(39, 41, t)

        # Cozy scarves peeking neatly right above the starry quilt!
        draw_lumei_hi(c, lumei_x, 9 + breath, mood=lumei_mood, scarf=True, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, lulu_x, 9 + lulu_breath, mood=lulu_mood, scarf=True)
        draw_blanket(c, 22 + breath)

        if 68 <= f < 98:
            draw_heart(c, 36, 12 - (f - 68) // 6)
        return c.img

    # -----------------------------------------------------------------------
    # 10. THUNDERSTORM BEDTIME — Lightning Flash & Lulu Ducks Leaving Tangerine!
    # -----------------------------------------------------------------------
    def render_thunderstorm_bedtime(f: int) -> Image.Image:
        flash_1 = f in (30, 31, 34)
        flash_2 = f in (78, 79, 82)
        is_flashing = flash_1 or flash_2
        shiver = (1 if (f % 2 == 0) else 0) if ((30 <= f <= 44) or (78 <= f <= 92)) else 0

        c = Canvas()
        if is_flashing:
            draw_bedroom_wall_and_headboard(
                c,
                wall_top=(72, 84, 122, 255),
                wall_bot=(42, 54, 88, 255),
                pillow_col=(192, 202, 226, 255),
                pillow_hi=C["white"],
            )
        else:
            draw_bedroom_wall_and_headboard(c, wall_top=(10, 12, 24, 255), wall_bot=(18, 20, 38, 255))

        # Stormy rain & blazing zigzag lightning bolts across the wide window!
        c.rect(WX0, WY0, WW, WH, (98, 114, 158, 255) if is_flashing else (6, 10, 22, 255))
        if flash_1 or flash_2:
            # Bolt 1 strikes left pane, Bolt 2 strikes right pane!
            bx0 = 33 if flash_1 else 52
            for i in range(9):
                bx = bx0 + (1 if i % 2 else -1) + (i // 4)
                by = WY0 + i
                c.set(bx - 1, by, C["bolt_glow"])
                c.set(bx + 1, by, C["bolt_glow"])
                c.set(bx, by, C["bolt_core"])
        for rx0, ry0 in [(26, 2), (31, 6), (37, 3), (45, 7), (51, 2), (56, 8), (60, 4), (40, 9)]:
            rx = WX0 + (rx0 - WX0 - (3 * WW * f) // NUM_FRAMES) % WW
            ry = WY0 + (ry0 - WY0 + (12 * WH * f) // NUM_FRAMES) % WH
            c.set(rx, ry, C["rain_bright"] if is_flashing else C["rain_dim"])
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lumei_y = 10 + breath + (1 if is_flashing else 0)
        lulu_y = 10 + breath
        lumei_mood = "sleep"
        lulu_mood = "sleep"

        if 30 <= f < 46:
            lumei_mood, lulu_mood = "startled", "startled"
            lulu_y = lerp_i(10, 22, ease_in_out((f - 30) / 14.0))
        elif 46 <= f < 104:
            # Lulu completely ducked under the covers — ONLY his tangerine pokes out!
            lulu_y = 22 + (1 if (78 <= f <= 92) else 0)
            lumei_mood = "startled" if (78 <= f <= 92) else "delighted"
            lulu_mood = "startled"
        elif 104 <= f < 134:
            lulu_y = lerp_i(22, 10, ease_in_out((f - 104) / 22.0))
            lumei_mood = "delighted" if f < 124 else "sleep"
            lulu_mood = "startled" if f < 118 else ("happy" if f < 128 else "sleep")

        draw_lumei_hi(c, 20 + shiver, lumei_y, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        if lulu_y < 19:
            draw_lulu_hi(c, 41 + shiver, lulu_y, mood=lulu_mood)

        draw_blanket(c, 21 + breath, lulu_mound=(lulu_y >= 19))

        # Plump tangerine poking hilariously above the blanket mound while ducked!
        if lulu_y >= 19:
            draw_tangerine_hi(c, 48 + shiver, 17 + breath)

        if 30 <= f < 38:
            draw_exclaim(c, 49, 2)
        elif 56 <= f < 74:
            draw_heart(c, 37, 12 - (f - 56) // 5)
        elif 94 <= f < 112:
            draw_heart(c, 37, 12 - (f - 94) // 5)
        return c.img

    # -----------------------------------------------------------------------
    # 11. THUNDERSTORM + HAIL BEDTIME — Hailstones Ping Glass & Tangerine Hops!
    # -----------------------------------------------------------------------
    def render_thunderstorm_hail_bedtime(f: int) -> Image.Image:
        is_flash = f in (56, 57)
        ping_1 = 26 <= f < 36
        ping_2 = 76 <= f < 86
        pinging = ping_1 or ping_2

        c = Canvas()
        if is_flash:
            draw_bedroom_wall_and_headboard(c, wall_top=(64, 78, 112, 255), wall_bot=(38, 50, 82, 255))
        else:
            draw_bedroom_wall_and_headboard(c, wall_top=(12, 16, 30, 255), wall_bot=(20, 24, 42, 255))

        # Bouncing bright white hailstones rattling off both panes of the wide window!
        c.rect(WX0, WY0, WW, WH, (86, 102, 142, 255) if is_flash else (8, 14, 28, 255))
        hail = [
            (26, 2), (31, 6), (37, 3), (44, 5), (49, 8), (54, 2), (59, 6), (34, 9), (51, 4),
        ]
        for hx0, hy0 in hail:
            hx = WX0 + (hx0 - WX0 - (2 * WW * f) // NUM_FRAMES) % WW
            hy = WY0 + (hy0 - WY0 + (15 * WH * f) // NUM_FRAMES) % WH
            c.set(hx, hy, C["hail_core"])
            if hx + 1 < WX0 + WW:
                c.set(hx + 1, hy, C["hail_rim"])
        if ping_1 or ping_2:
            px, py = (33, 5) if ping_1 else (53, 5)
            c.set(px, py, C["white"])
            c.set(px - 1, py - 1, C["hail_rim"]); c.set(px + 1, py - 1, C["hail_rim"])
            c.set(px - 1, py + 1, C["hail_rim"]); c.set(px + 1, py + 1, C["hail_rim"])
        draw_window_frame(c)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        shiver = (1 if (f % 2 == 0) else 0) if pinging else 0

        lumei_x, lumei_mood = 20, "sleep"
        lulu_y = 10 + lulu_breath
        lulu_mood = "sleep"
        tang_hop = 0

        if 26 <= f < 56:
            lulu_mood = "startled"
            lulu_y = 12 if f < 46 else lerp_i(12, 10, ease_in_out((f - 46) / 10.0))
            tang_hop = -2 if ping_1 else 0
            lumei_mood = "happy" if f >= 34 else "sleep"
        elif 76 <= f < 116:
            lulu_mood = "startled" if f < 98 else "happy"
            lulu_y = 12 if f < 96 else lerp_i(12, 10, ease_in_out((f - 96) / 12.0))
            tang_hop = -2 if ping_2 else 0
            lumei_mood = "delighted" if f >= 84 else "happy"
            lumei_x = lerp_i(20, 24, ease_in_out(min(1.0, (f - 82) / 12.0))) if f < 104 else lerp_i(24, 20, ease_in_out((f - 104) / 12.0))

        draw_lumei_hi(c, lumei_x, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, 41 + shiver, lulu_y, mood=lulu_mood, has_tangerine=(tang_hop == 0))
        if tang_hop != 0:
            draw_tangerine_hi(c, 48 + shiver, lulu_y - 3 + tang_hop)

        draw_blanket(c, 22 + breath)
        if 86 <= f < 110:
            draw_heart(c, 36, 12 - (f - 86) // 6)
        return c.img

    # -----------------------------------------------------------------------
    # 12. WINDY BEDTIME — Rattling Window, Swirling Leaves & Cozy Blanket Snuggle!
    # -----------------------------------------------------------------------
    def render_windy_bedtime(f: int) -> Image.Image:
        gust = 42 <= f < 66
        rattle = (1 if (f % 4 < 2) else 0) if gust else 0

        c = Canvas()
        draw_bedroom_wall_and_headboard(c, wall_top=(14, 18, 32, 255), wall_bot=(22, 28, 46, 255))

        # Howling wind ribbons & swirling autumn leaves whipping across the wide rattling window!
        c.rect(WX0 + rattle, WY0, WW, WH, (10, 18, 36, 255))
        for ry, off in [(3, 0), (6, 14), (9, 7)]:
            wx = (off + (5 * WW * f) // NUM_FRAMES) % WW
            for dx in range(9 if gust else 6):
                c.set(WX0 + rattle + (wx + dx) % WW, ry, C["wind_streak"] if dx >= 3 else C["wind_dim"])
        leaves = [
            (25, 2, "leaf_orange"), (36, 7, "leaf_gold"),
            (47, 4, "leaf_red"), (56, 8, "leaf_orange"),
        ]
        for idx, (lx0, ly0, ckey) in enumerate(leaves):
            lx = WX0 + rattle + (lx0 - WX0 + (5 * WW * f) // NUM_FRAMES) % WW
            ly = WY0 + (ly0 - WY0 + int(round(1.5 * wave_sin(f, cycles=5, phase=idx)))) % WH
            c.set(lx, ly, C[ckey])
        draw_window_frame(c, shift_x=rattle)

        breath = bob_offset(f, period=30, phase=0)
        lulu_breath = bob_offset(f, period=30, phase=15)
        lulu_x = 41
        lulu_mood = "sleep"
        lumei_mood = "sleep"

        if 46 <= f < 74:
            lulu_mood = "chill" if f < 64 else "blink"  # cracks a sleepy eye at the rattling window!
        elif 74 <= f < 118:
            if f < 88:
                lulu_x = lerp_i(41, 38, ease_in_out((f - 74) / 14.0))
                lulu_mood = "happy"
            elif f < 104:
                lulu_x = 38
                lulu_mood, lumei_mood = "sleep", "delighted"
            else:
                lulu_x = lerp_i(38, 41, ease_in_out((f - 104) / 14.0))

        draw_lumei_hi(c, 20, 10 + breath, mood=lumei_mood, sprout_sway=1 if (f % 30) < 15 else 0)
        draw_lulu_hi(c, lulu_x, 10 + lulu_breath, mood=lulu_mood)
        draw_blanket(c, 22 + breath)

        if 84 <= f < 106:
            draw_heart(c, 36, 12 - (f - 84) // 6)
        elif f < 42 or f >= 120:
            zt = f % 25
            if zt < 20:
                draw_zzz(c, 58, 13 - zt // 5)
        return c.img

    return {
        "clear_bedtime": render_clear_bedtime,
        "partly_cloudy_bedtime": render_partly_cloudy_bedtime,
        "overcast_bedtime": render_overcast_bedtime,
        "fog_bedtime": render_fog_bedtime,
        "drizzle_bedtime": render_drizzle_bedtime,
        "freezing_rain_bedtime": render_freezing_rain_bedtime,
        "rain_bedtime": render_rain_bedtime,
        "rain_showers_bedtime": render_rain_showers_bedtime,
        "snow_bedtime": render_snow_bedtime,
        "thunderstorm_bedtime": render_thunderstorm_bedtime,
        "thunderstorm_hail_bedtime": render_thunderstorm_hail_bedtime,
        "windy_bedtime": render_windy_bedtime,
    }
