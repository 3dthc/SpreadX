#!/usr/bin/env python3
"""SpreadX skin art: draws the page background, the knob filmstrip and the power button, and writes
vst/layout.conf, so every coordinate lives here. Edit this, then rerun it (tools/skin.sh runs it in Docker).

    python3 tools/make_skin.py <fonts dir>        (Titillium Web .ttf files, e.g. mpc-vst-plugins/tools/html_art/fonts)

Page space: 1280 x 628 px (layout y = page y + 86). Everything is drawn at 2x and downsampled. The page uses the full
width: MPC's Q-Link panel covers x >= ~1025 only while a Q-Link is touched. Light comes from the top left; knob bodies are drawn once, only the pointer and the
value arc move between frames.
"""
import math
import os
import random
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VST = os.path.join(ROOT, "vst")
ART = os.path.join(VST, "art")
FONTS = sys.argv[1] if len(sys.argv) > 1 else "/mv/tools/html_art/fonts"

W, H = 1280, 628
S = 2                         # supersampling
Y_OFF = 86                    # layout y = page y + 86

# palette
BG_TOP, BG_BOT = (27, 33, 41), (16, 20, 25)
PANEL_TOP, PANEL_BOT = (35, 43, 52), (25, 31, 38)
EDGE = (48, 59, 70)
INK = (226, 232, 238)
INK_DIM = (160, 173, 186)     # secondary text: still well above the panel for contrast
INK_FAINT = (84, 96, 108)
ACCENT = (110, 242, 164)      # mint
ACCENT_DEEP = (38, 120, 82)
TRACK = (12, 16, 20)

# knobs: r=56 -> MPC frame s = 2r + 10 = 122 px, 128 frames (= 15616 px, under MPC's 16384 px limit)
R = 56
FRAME = 2 * R + 10
FRAMES = 128
ARC_R = 55                    # value arc radius inside the frame (frame px)
ARC_W = 5
SWEEP = 270                   # -135 .. +135 degrees from top

PANEL = (24, 92, 1256, 588)   # x0, y0, x1, y1 (page px): the full page width
KNOB_Y = 338
KNOBS = [  # key, name, cx, min text, max text
    ("rate", "RATE", 178, "0.25", "25"),
    ("intensity", "INTENSITY", 486, "0", "100"),
    ("ch_delay", "CHANNEL DELAY", 794, "0", "250"),
    ("mix", "MIX", 1102, "0", "100"),
]
POWER = (1222, 41, 44)          # cx, cy, size (page px)


def font(weight, px):
    return ImageFont.truetype(os.path.join(FONTS, "TitilliumWeb-%s.ttf" % weight), int(px * S))


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def vgradient(w, h, top, bot):
    g = Image.linear_gradient("L").resize((w, h))
    return Image.composite(Image.new("RGB", (w, h), bot), Image.new("RGB", (w, h), top), g)


def spaced_text(draw, xy, text, fnt, fill, spacing, anchor="mm"):
    """Letterspaced text centred (anchor mm) or left-aligned (anchor lm) at xy (already in 2x px)."""
    widths = [draw.textlength(c, font=fnt) for c in text]
    total = sum(widths) + spacing * S * (len(text) - 1)
    x = xy[0] - total / 2 if anchor == "mm" else xy[0]
    for c, w_ in zip(text, widths):
        draw.text((x, xy[1]), c, font=fnt, fill=fill, anchor="lm")
        x += w_ + spacing * S
    return total


def noise(w, h, amount, seed=7):
    rnd = random.Random(seed)
    n = Image.frombytes("L", (w, h), bytes(rnd.randint(128 - amount, 128 + amount) for _ in range(w * h)))
    return n.filter(ImageFilter.GaussianBlur(0.6))


def add_noise(img, amount=6):
    n = noise(img.width, img.height, amount)
    lo = ImageChops.subtract(Image.merge("RGB", [n] * 3), Image.new("RGB", img.size, (128,) * 3))
    hi = ImageChops.subtract(Image.new("RGB", img.size, (128,) * 3), Image.merge("RGB", [n] * 3))
    return ImageChops.subtract(ImageChops.add(img, lo), hi)


def rounded_mask(size, box, radius):
    m = Image.new("L", size, 0)
    ImageDraw.Draw(m).rounded_rectangle(box, radius=radius, fill=255)
    return m


def soft_shadow(size, box, radius, blur, offset, alpha):
    m = Image.new("L", size, 0)
    b = (box[0] + offset[0], box[1] + offset[1], box[2] + offset[0], box[3] + offset[1])
    ImageDraw.Draw(m).rounded_rectangle(b, radius=radius, fill=alpha)
    return m.filter(ImageFilter.GaussianBlur(blur))


def polar(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.sin(a), cy - r * math.cos(a)


# ---------------------------------------------------------------- background
def draw_background():
    w, h = W * S, H * S
    img = vgradient(w, h, BG_TOP, BG_BOT)
    img = add_noise(img, 5)
    d = ImageDraw.Draw(img)

    # header bar
    d.rectangle((0, 0, w, 80 * S), fill=(22, 27, 34))
    d.line((0, 80 * S, w, 80 * S), fill=(40, 49, 58), width=S)
    d.line((0, 81 * S, w, 81 * S), fill=(10, 13, 16), width=S)
    # logo mark: two offset arcs (a spread)
    lx, ly = 46 * S, 46 * S
    for i, col in enumerate((ACCENT, lerp(ACCENT, BG_TOP, 0.55))):
        off = (-5 + 10 * i) * S
        d.arc((lx - 16 * S + off, ly - 16 * S, lx + 16 * S + off, ly + 16 * S), 200 + 140 * i, 340 + 140 * i, fill=col, width=4 * S)
    tw = spaced_text(d, (78 * S, 44 * S), "SPREAD", font("Bold", 38), INK, 4, anchor="lm")
    tw += 4 * S + spaced_text(d, (78 * S + tw + 4 * S, 44 * S), "X", font("Bold", 38), ACCENT, 4, anchor="lm")
    spaced_text(d, (78 * S + tw + 24 * S, 46 * S), "STEREO MODULATION", font("SemiBold", 18), INK_DIM, 3, anchor="lm")

    # main panel: drop shadow, face, bevel
    x0, y0, x1, y1 = [v * S for v in PANEL]
    rad = 18 * S
    sh = soft_shadow((w, h), (x0, y0, x1, y1), rad, 14 * S, (0, 8 * S), 170)
    img = Image.composite(Image.new("RGB", (w, h), (4, 6, 8)), img, sh)
    face = vgradient(x1 - x0, y1 - y0, PANEL_TOP, PANEL_BOT)
    face = add_noise(face, 4)
    m = rounded_mask((w, h), (x0, y0, x1, y1), rad)
    full = Image.new("RGB", (w, h))
    full.paste(face, (x0, y0))
    img = Image.composite(full, img, m)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((x0, y0, x1, y1), radius=rad, outline=EDGE, width=S)
    d.arc((x0 + S, y0 + S, x0 + 2 * rad, y0 + 2 * rad), 180, 270, fill=(62, 75, 88), width=S)
    d.line((x0 + rad, y0 + S, x1 - rad, y0 + S), fill=(62, 75, 88), width=S)

    # column dividers
    for i in range(1, len(KNOBS)):
        x = (KNOBS[i - 1][2] + KNOBS[i][2]) // 2 * S
        d.line((x, y0 + 40 * S, x, y1 - 40 * S), fill=(20, 25, 31), width=S)
        d.line((x + S, y0 + 40 * S, x + S, y1 - 40 * S), fill=(44, 54, 64), width=S)

    # knob wells, names and scale
    for key, name, cx, lo, hi in KNOBS:
        cx2, cy2 = cx * S, KNOB_Y * S
        spaced_text(d, (cx2, (KNOB_Y - 128) * S), name, font("Bold", 26), INK, 3)
        well_r = (R + 14) * S
        # recessed well: darker floor, inner shadow, light lip at the bottom right
        wm = Image.new("L", (w, h), 0)
        ImageDraw.Draw(wm).ellipse((cx2 - well_r, cy2 - well_r, cx2 + well_r, cy2 + well_r), fill=255)
        img = Image.composite(Image.new("RGB", (w, h), (18, 23, 28)), img, wm)
        inner = ImageChops.subtract(wm, ImageChops.offset(wm, 3 * S, 4 * S).filter(ImageFilter.GaussianBlur(5 * S)))
        img = Image.composite(Image.new("RGB", (w, h), (6, 8, 10)), img, inner.point(lambda v: int(v * 0.8)))
        d = ImageDraw.Draw(img)
        d.arc((cx2 - well_r, cy2 - well_r, cx2 + well_r, cy2 + well_r), -45 - 20, 135 + 20, fill=(52, 64, 76), width=S)
        # contact shadow under the knob body (the body itself is in the filmstrip)
        cs = Image.new("L", (w, h), 0)
        br = int(R * 0.80) * S
        ImageDraw.Draw(cs).ellipse((cx2 - br + 4 * S, cy2 - br + 7 * S, cx2 + br + 4 * S, cy2 + br + 7 * S), fill=200)
        img = Image.composite(Image.new("RGB", (w, h), (2, 3, 4)), img, cs.filter(ImageFilter.GaussianBlur(6 * S)))
        d = ImageDraw.Draw(img)
        # scale ticks around the arc
        for i in range(11):
            deg = -SWEEP / 2 + SWEEP * i / 10
            a = polar(cx2, cy2, well_r + 5 * S, deg)
            b = polar(cx2, cy2, well_r + (11 if i in (0, 5, 10) else 8) * S, deg)
            d.line((a, b), fill=INK_FAINT if i not in (0, 10) else INK_DIM, width=S + (S if i in (0, 5, 10) else 0))
        # min / max
        lx, ly = polar(cx2, cy2, well_r + 22 * S, -SWEEP / 2)
        rx, ry = polar(cx2, cy2, well_r + 22 * S, SWEEP / 2)
        d.text((lx - 8 * S, ly + 14 * S), lo, font=font("SemiBold", 20), fill=INK_DIM, anchor="mm")
        d.text((rx + 8 * S, ry + 14 * S), hi, font=font("SemiBold", 20), fill=INK_DIM, anchor="mm")

    # value readout plates (MPC draws the live value text on top)
    for key, name, cx, lo, hi in KNOBS:
        py = (VALUE_Y + 2) * S
        box = (cx * S - PLATE_W // 2 * S, py - PLATE_H // 2 * S, cx * S + PLATE_W // 2 * S, py + PLATE_H // 2 * S)
        d.rounded_rectangle(box, radius=9 * S, fill=(14, 18, 22), outline=(40, 50, 60), width=S)
        d.line((box[0] + 9 * S, box[3] - S, box[2] - 9 * S, box[3] - S), fill=(52, 64, 76), width=S)

    # power button seat
    pcx, pcy, ps = POWER
    d.ellipse(((pcx - ps // 2 - 4) * S, (pcy - ps // 2 - 4) * S, (pcx + ps // 2 + 4) * S, (pcy + ps // 2 + 4) * S), fill=(12, 15, 19))

    img = img.resize((W, H), Image.LANCZOS)
    img.save(os.path.join(ART, "bg.png"), optimize=True)


VALUE_Y = KNOB_Y + R + 66     # centre of the live value text (page px)
VS = 40                       # live value text size (px, Titillium SemiBold, drawn by MPC)
VALUE_H = round(VS * 1.2)     # MPC value label box height for vs=VS
PLATE_W, PLATE_H = 200, 56    # readout plate behind the value


# ---------------------------------------------------------------- knob filmstrip
def knob_body(size):
    """The still, lit body: drawn once."""
    c = size / 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    br = R * 0.80 * S
    # skirt: dark ring with top-left light
    for i in range(int(br), 0, -1):
        t = i / br
        col = lerp((58, 68, 80), (30, 36, 44), 1 - t)
        d.ellipse((c - i, c - i, c + i, c + i), fill=col + (255,))
    # directional light on the skirt edge
    shade = Image.new("L", (size, size), 0)
    sd = ImageDraw.Draw(shade)
    sd.arc((c - br, c - br, c + br, c + br), 160, 330, fill=150, width=int(3 * S))
    shade = shade.filter(ImageFilter.GaussianBlur(2 * S))
    img = Image.composite(Image.new("RGBA", (size, size), (150, 165, 180, 255)), img, shade.point(lambda v: v // 2))
    d = ImageDraw.Draw(img)
    d.ellipse((c - br, c - br, c + br, c + br), outline=(12, 15, 19, 255), width=S)
    # cap: slightly domed top, gradient from the top left
    cr = br * 0.82
    cap = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    gx = Image.linear_gradient("L").rotate(45, expand=False).resize((int(2 * cr), int(2 * cr)))
    capface = Image.composite(Image.new("RGB", gx.size, (24, 29, 36)), Image.new("RGB", gx.size, (62, 73, 86)), gx)
    cm = Image.new("L", gx.size, 0)
    ImageDraw.Draw(cm).ellipse((0, 0, gx.size[0] - 1, gx.size[1] - 1), fill=255)
    cap.paste(capface, (int(c - cr), int(c - cr)), cm)
    img = Image.alpha_composite(img, cap)
    d = ImageDraw.Draw(img)
    d.ellipse((c - cr, c - cr, c + cr, c + cr), outline=(78, 92, 106, 255), width=S)
    # fixed specular patch
    sp = Image.new("L", (size, size), 0)
    ImageDraw.Draw(sp).ellipse((c - cr * 0.7, c - cr * 0.85, c + cr * 0.1, c - cr * 0.15), fill=60)
    sp = sp.filter(ImageFilter.GaussianBlur(6 * S))
    img = Image.composite(Image.new("RGBA", (size, size), (200, 215, 230, 255)), img, sp)
    return img


def draw_knob_strip():
    size = FRAME * S
    c = size / 2
    body = knob_body(size)
    frames = []
    ar = ARC_R * S
    aw = ARC_W * S
    for f in range(FRAMES):
        t = f / (FRAMES - 1)
        fr = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        d = ImageDraw.Draw(fr)
        box = (c - ar + aw / 2, c - ar + aw / 2, c + ar - aw / 2, c + ar - aw / 2)
        start = 90 + 45          # PIL angles: 0 = 3 o'clock, clockwise; -135 deg from top = 135
        d.arc(box, start, start + SWEEP, fill=TRACK + (255,), width=int(aw))
        if t > 0.002:
            # glow under the lit arc
            glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
            ImageDraw.Draw(glow).arc(box, start, start + SWEEP * t, fill=ACCENT + (150,), width=int(aw + 6 * S))
            fr = Image.alpha_composite(fr, glow.filter(ImageFilter.GaussianBlur(4 * S)))
            d = ImageDraw.Draw(fr)
            d.arc(box, start, start + SWEEP * t, fill=ACCENT + (255,), width=int(aw))
        fr = Image.alpha_composite(fr, body)
        d = ImageDraw.Draw(fr)
        deg = -SWEEP / 2 + SWEEP * t
        cr = R * 0.80 * 0.82 * S
        p0 = polar(c, c, cr * 0.30, deg)
        p1 = polar(c, c, cr * 0.92, deg)
        d.line((p0, p1), fill=(8, 10, 12, 255), width=int(5 * S))
        d.line((p0, p1), fill=(240, 246, 250, 255), width=int(3 * S))
        d.ellipse((p1[0] - 1.5 * S, p1[1] - 1.5 * S, p1[0] + 1.5 * S, p1[1] + 1.5 * S), fill=(240, 246, 250, 255))
        frames.append(fr.resize((FRAME, FRAME), Image.LANCZOS))
    strip = Image.new("RGBA", (FRAME, FRAME * FRAMES))
    for i, fr in enumerate(frames):
        strip.paste(fr, (0, i * FRAME))
    strip.save(os.path.join(ART, "knob_strip.png"), optimize=True)
    # min / mid / max side by side, for checking
    chk = Image.new("RGBA", (FRAME * 3, FRAME), (27, 33, 41, 255))
    for i, k in enumerate((0, FRAMES // 2, FRAMES - 1)):
        chk.alpha_composite(frames[k], (i * FRAME, 0))
    chk.save(os.path.join(ART, "knob_check.png"))


# ---------------------------------------------------------------- power button
def draw_power(on_bypass):
    """off image (bypass=0): plugin active, mint icon lit. on image (bypass=1): bypassed, dim icon."""
    _, _, ps = POWER
    size = ps * S
    c = size / 2
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((S, S, size - S, size - S), fill=(34, 41, 50, 255), outline=(60, 72, 84, 255), width=S)
    col = INK_FAINT if on_bypass else ACCENT
    if not on_bypass:
        glow = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glow)
        gd.arc((c - 11 * S, c - 11 * S, c + 11 * S, c + 11 * S), -50, 230, fill=ACCENT + (160,), width=6 * S)
        img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(3 * S)))
        d = ImageDraw.Draw(img)
    d.arc((c - 11 * S, c - 11 * S, c + 11 * S, c + 11 * S), -50, 230, fill=col + (255,), width=3 * S)
    d.line((c, c - 14 * S, c, c - 1 * S), fill=col + (255,), width=3 * S)
    img = img.resize((ps, ps), Image.LANCZOS)
    img.save(os.path.join(ART, "power_%s.png" % ("bypassed" if on_bypass else "active")))


# ---------------------------------------------------------------- layout.conf
def write_layout():
    pcx, pcy, ps = POWER
    lines = [
        "# SpreadX -- 3DTHC. Written by tools/make_skin.py: edit the design there and rerun it, not this file.",
        "# One page: four knobs (Rate, Intensity, Channel Delay, Mix) and a power button (Bypass) in the header.",
        "# Coordinates are layout space (page y + 86).",
        "",
        "theme_bg=1b2129",
        "theme_ink=e2e8ee",
        "theme_ink_dim=6ef2a4",
        "theme_accent=6ef2a4",
        "theme_accent_hi=b4ffd2",
        "theme_line=2c3641",
        "theme_box=0e1216",
        "theme_lcd=0e1216",
        "",
        "[tab SPREADER]",
        "art file=art/bg.png fit=stretch",
    ]
    for key, name, cx, lo, hi in KNOBS:
        vy = VALUE_Y + 2 - KNOB_Y - R - 2 - VALUE_H // 2   # value box top = cy + r + 2 + vy: centres the text on the plate
        lines.append('knob cx=%d cy=%d r=%d bw=%d ns=0 vs=%d vy=%d ink=e2e8ee ink_dim=6ef2a4 strip=art/knob_strip.png frames=%d '
                     'label="%s" key=%s' % (cx, KNOB_Y + Y_OFF, R, PLATE_W + 10, VS, vy, FRAMES, name, key))
    lines.append('toggle cx=%d cy=%d key=bypass label="BYPASS" img=art/power_active.png img_on=art/power_bypassed.png w=%d h=%d ns=0'
                 % (pcx, pcy + Y_OFF, ps, ps))
    lines.append('qlinks "SPREADER" = %s,bypass' % ",".join(k[0] for k in KNOBS))
    open(os.path.join(VST, "layout.conf"), "w").write("\n".join(lines) + "\n")


# ---------------------------------------------------------------- mockup (what MPC shows, values drawn as MPC does)
MOCK = {"rate": (0.57, "2.163 Hz"), "intensity": (0.83, "83 %"), "ch_delay": (0.82, "205 sam"), "mix": (0.50, "50 %")}


def draw_mock():
    page = Image.open(os.path.join(ART, "bg.png")).convert("RGBA")
    strip = Image.open(os.path.join(ART, "knob_strip.png")).convert("RGBA")
    d = ImageDraw.Draw(page)
    f = ImageFont.truetype(os.path.join(FONTS, "TitilliumWeb-SemiBold.ttf"), VS)
    for key, name, cx, lo, hi in KNOBS:
        t, text = MOCK[key]
        k = round(t * (FRAMES - 1))
        fr = strip.crop((0, k * FRAME, FRAME, (k + 1) * FRAME))
        page.alpha_composite(fr, (cx - FRAME // 2, KNOB_Y - FRAME // 2))
        d.text((cx, VALUE_Y + 2), text, font=f, fill=ACCENT, anchor="mm")
    pw = Image.open(os.path.join(ART, "power_active.png")).convert("RGBA")
    page.alpha_composite(pw, (POWER[0] - POWER[2] // 2, POWER[1] - POWER[2] // 2))
    page.convert("RGB").save(os.path.join(ART, "mockup.png"))


if __name__ == "__main__":
    os.makedirs(ART, exist_ok=True)
    draw_background()
    draw_knob_strip()
    draw_power(False)
    draw_power(True)
    write_layout()
    draw_mock()
    print("skin art written to", ART)
