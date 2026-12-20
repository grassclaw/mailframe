"""Hero art for a mail: a lit field, a pattern drawn into it, and a mark that moves.

A mail client will not run the CSS that draws this on a web page, so it is drawn once with
Pillow and shipped as one animated GIF. Three things keep that GIF small and safe:

* every frame shares one palette, so nothing flickers between frames;
* only the square around the mark changes, and Pillow stores later frames as that changed
  rectangle, so the whole loop costs little more than one frame;
* the first frame is the mark at rest, which is what a client that shows no animation displays.

There are two scenes. "tide" puts the mark in the middle over lines of swell, with the words
centred under it. "banner" puts the mark at the left over a field of dots, with the words beside it.

The field fades to its flat colour over the last 70 points, so the rows of live HTML under
the image can sit on a plain background colour and the join does not show.
"""
import math
import os
import re

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, HERO_H = 600, 236          # points
D, SS = 2, 2                  # device scale, supersample
K = D * SS                    # master pixels per point
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
BOX = 132                     # the square of the hero that the mark's frames repaint
SCENES = {"tide": (300, 82), "banner": (104, 128)}    # scene -> the mark's centre, in points

# Marks are polygons on a 100-unit box. "fill" is accent, light (white at alpha), dark (black at alpha)
# or a colour of its own as #rrggbb.
MARKS = {
    "cube": [
        {"points": [[50, 8], [86.4, 29], [86.4, 71], [50, 92], [13.6, 71], [13.6, 29]], "fill": "accent"},
        {"points": [[50, 8], [86.4, 29], [50, 50], [13.6, 29]], "fill": "light", "alpha": 0.30},
        {"points": [[50, 50], [86.4, 29], [86.4, 71], [50, 92]], "fill": "dark", "alpha": 0.20},
    ],
    "kite": [
        {"points": [[50, 6], [84, 44], [50, 94], [16, 44]], "fill": "accent"},
        {"points": [[50, 6], [50, 44], [16, 44]], "fill": "light", "alpha": 0.32},
        {"points": [[50, 44], [84, 44], [50, 94]], "fill": "dark", "alpha": 0.22},
        {"points": [[50, 44], [50, 94], [16, 44]], "fill": "dark", "alpha": 0.08},
    ],
    "prism": [
        {"points": [[50, 8], [90, 84], [10, 84]], "fill": "accent"},
        {"points": [[50, 8], [50, 84], [10, 84]], "fill": "light", "alpha": 0.26},
        {"points": [[50, 8], [90, 84], [62, 84]], "fill": "dark", "alpha": 0.16},
    ],
}

HEADLINE_FONTS = ["Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Helvetica.ttc"]
LABEL_FONTS = ["Arial Bold.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "Helvetica.ttc"]
FONT_DIRS = ["/System/Library/Fonts/Supplemental", "/System/Library/Fonts", "/Library/Fonts",
             os.path.expanduser("~/Library/Fonts"), "/usr/share/fonts", "/usr/local/share/fonts",
             os.path.expanduser("~/.fonts"), "C:\\Windows\\Fonts"]


def rgb(value):
    """'#rrggbb' -> (r, g, b)."""
    v = value.lstrip("#")
    try:
        if len(v) != 6:
            raise ValueError
        return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        raise ValueError("colour must be #rrggbb, got %r" % value) from None


def find_font(names, explicit=None):
    """The first font found: an explicit path, else the first name present in a system font folder."""
    if explicit:
        if not os.path.isfile(explicit):
            raise FileNotFoundError("font not found: %s" % explicit)
        return explicit
    index = {}
    for base in FONT_DIRS:
        if os.path.isdir(base):
            for root, _dirs, files in os.walk(base):
                for f in files:
                    index.setdefault(f.lower(), os.path.join(root, f))
    for name in names:
        if name.lower() in index:
            return index[name.lower()]
    return None


def _font(path, size_pt):
    if path:
        return ImageFont.truetype(path, int(size_pt * K))
    return ImageFont.load_default(int(size_pt * K))


def _layer(h):
    return Image.new("RGBA", (W * K, int(h * K)), (0, 0, 0, 0))


def _glow(h, cx, cy, r, colour, alpha):
    g = _layer(h)
    ImageDraw.Draw(g).ellipse([(cx - r) * K, (cy - r) * K, (cx + r) * K, (cy + r) * K], fill=colour + (int(255 * alpha),))
    return g.filter(ImageFilter.GaussianBlur(r * K * 0.45))


def mark_centre(scene):
    """Where the mark sits in a scene, in points."""
    if scene not in SCENES:
        raise ValueError("unknown scene %r (scenes: %s)" % (scene, ", ".join(sorted(SCENES))))
    return SCENES[scene]


def _swell(h, colours):
    """Lines of swell across the lower field: each a sine, longer and taller toward the foot."""
    layer = _layer(h)
    d = ImageDraw.Draw(layer)
    for i in range(8):
        y0, amp, length, phase = 100 + i * 19, 5 + i * 1.3, 170 + i * 22, i * 1.1
        pts = [(x * K, (y0 + amp * math.sin(2 * math.pi * x / length + phase)) * K) for x in range(-4, W + 5, 2)]
        d.line(pts, fill=colours[i % 2] + (int(255 * (0.16 + 0.025 * i)),), width=K, joint="curve")
    return layer


def _dots(h, colour, away_from):
    """A field of dots, strongest in the corners far from the words and gone around the mark."""
    layer = _layer(h)
    d = ImageDraw.Draw(layer)
    mx, my = away_from
    for gy in range(10, int(h), 16):
        for gx in range(10, W, 16):
            toward_right = (gx / float(W)) ** 1.4
            off_centre = abs(gy - h / 2.0) / (h / 2.0)
            near_mark = min(1.0, math.hypot(gx - mx, gy - my) / 96.0)
            a = (0.05 + 0.42 * toward_right * off_centre) * near_mark
            r = 1.15 * K
            d.ellipse([gx * K - r, gy * K - r, gx * K + r, gy * K + r], fill=colour + (int(255 * a),))
    return layer


def _tracked(text, font, tracking_pt, colour):
    """Text set with letter-spacing on its own transparent layer."""
    widths = [font.getlength(ch) for ch in text]
    total = int(sum(widths) + tracking_pt * K * max(0, len(text) - 1)) + 8 * K
    asc, desc = font.getmetrics()
    im = Image.new("RGBA", (total, asc + desc + 4 * K), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    x = 4 * K
    for ch, w in zip(text, widths):
        d.text((x, 2 * K), ch, font=font, fill=colour + (255,))
        x += w + tracking_pt * K
    return im


def _headline(im, theme, text, path, size, max_width, place):
    """Set the headline, shrinking it until it fits max_width points. place(layer, size) -> its top-left."""
    while True:
        hl = _tracked(text, _font(path, size), -size * 0.012, rgb(theme["headline"]))
        if hl.width <= max_width * K or size <= 16:
            break
        size -= 2
    pos = place(hl, size)
    halo = Image.new("RGBA", im.size, (0, 0, 0, 0))
    tint = Image.new("RGBA", hl.size, rgb(theme["glow_dial"]) + (0,))
    tint.putalpha(hl.getchannel("A").point(lambda a: int(a * 0.5)))
    halo.alpha_composite(tint, pos)
    im = Image.alpha_composite(im, halo.filter(ImageFilter.GaussianBlur(9 * K)))
    im.alpha_composite(hl, pos)
    return im


def hero_background(theme, eyebrow, headline, fonts=None, scene="tide"):
    """The still part of the hero at master scale: field, lights, the scene's pattern, eyebrow, headline."""
    fonts = fonts or {}
    cx, cy = mark_centre(scene)
    field, ring, grid, accent = rgb(theme["field"]), rgb(theme["ring"]), rgb(theme["grid"]), rgb(theme["accent"])
    im = Image.new("RGBA", (W * K, HERO_H * K), field + (255,))
    if scene == "tide":
        im = Image.alpha_composite(im, _glow(HERO_H, 500, 60, 190, rgb(theme["glow_side"]), 0.16))
        im = Image.alpha_composite(im, _glow(HERO_H, cx, cy, 120, rgb(theme["glow_dial"]), 0.30))
        im = Image.alpha_composite(im, _swell(HERO_H, (grid, ring)))
    else:
        im = Image.alpha_composite(im, _glow(HERO_H, 470, 20, 230, rgb(theme["glow_side"]), 0.20))
        im = Image.alpha_composite(im, _glow(HERO_H, cx, cy, 110, rgb(theme["glow_dial"]), 0.34))
        im = Image.alpha_composite(im, _dots(HERO_H, ring, (cx, cy)))
    # Fade to the flat field colour so the HTML rows below need no background image.
    h = HERO_H * K
    col = Image.new("L", (1, h))
    col.putdata([255 if y < h - 70 * K else int(255 * (h - y) / (70 * K)) for y in range(h)])
    im = Image.composite(im, Image.new("RGBA", im.size, field + (255,)), col.resize(im.size))
    # A soft disc of the accent under the mark, so the mark has a ground to sit on.
    disc = _layer(HERO_H)
    ImageDraw.Draw(disc).ellipse([(cx - 50) * K, (cy - 50) * K, (cx + 50) * K, (cy + 50) * K], fill=accent + (int(255 * 0.09),))
    im = Image.alpha_composite(im, disc.filter(ImageFilter.GaussianBlur(2 * K)))
    label = _font(find_font(LABEL_FONTS, fonts.get("label")), 10.5)
    path = find_font(HEADLINE_FONTS, fonts.get("headline"))
    if scene == "tide":
        # Words centred under the mark.
        if eyebrow:
            eb = _tracked(eyebrow.upper(), label, 10.5 * 0.30, accent)
            im.alpha_composite(eb, (int(cx * K - eb.width / 2 + 10.5 * 0.15 * K), 158 * K))
        if headline:
            im = _headline(im, theme, headline, path, 34, 540,
                           lambda hl, size: (int(cx * K - hl.width / 2), int((176 + (34 - size) * 0.55) * K)))
    else:
        # A short rule, then the words set left beside the mark.
        left = cx + 84
        rule = _layer(HERO_H)
        ImageDraw.Draw(rule).rectangle([left * K, 100 * K, left * K + int(1.5 * K), 158 * K], fill=accent + (int(255 * 0.65),))
        im = Image.alpha_composite(im, rule)
        if eyebrow:
            im.alpha_composite(_tracked(eyebrow.upper(), label, 10.5 * 0.30, accent), ((left + 12) * K, 98 * K))
        if headline:
            im = _headline(im, theme, headline, path, 34, W - left - 12 - 24,
                           lambda hl, size: ((left + 12) * K, int((117 + (34 - size) * 0.5) * K)))
    return im


def mark_layer(shapes, accent, size, unit, dy=0.0, shimmer=None, s1=0.0, s2=0.0, shadow=True, glow=True):
    """The mark on a transparent square. dy lifts it (units), shimmer 0..1 crosses it, s1/s2 0..1 are the stars."""
    n, u = int(size), unit
    ox = oy = n / 2 - 50 * u

    def pts(points):
        return [(ox + x * u, oy + (y + dy) * u) for x, y in points]

    def blank():
        return Image.new("RGBA", (n, n), (0, 0, 0, 0))

    def poly(points, rgba):
        layer = blank()
        ImageDraw.Draw(layer).polygon(pts(points), fill=rgba)
        return layer

    def fill_of(shape):
        kind = shape.get("fill", "accent")
        if kind == "accent":
            return accent + (255,)
        if kind.startswith("#"):
            return rgb(kind) + (int(255 * float(shape.get("alpha", 1.0))),)
        base = (255, 255, 255) if kind == "light" else (0, 0, 0)
        return base + (int(255 * float(shape.get("alpha", 0.2))),)

    body = Image.new("L", (n, n), 0)
    for s in shapes:
        ImageDraw.Draw(body).polygon(pts(s["points"]), fill=255)

    im = blank()
    if shadow:
        lift = -dy / 14.0
        sh = blank()
        w, h, cx, cy = (26 - 7 * lift) * u, 2.8 * u, ox + 50 * u, oy + 104 * u
        ImageDraw.Draw(sh).ellipse([cx - w, cy - h, cx + w, cy + h], fill=(0, 0, 0, int(130 - 55 * lift)))
        im = Image.alpha_composite(im, sh.filter(ImageFilter.GaussianBlur(u * 2.2)))
    if glow:
        halo = Image.new("RGBA", (n, n), accent + (0,))
        halo.putalpha(body.point(lambda a: int(a * 0.55)))
        im = Image.alpha_composite(im, halo.filter(ImageFilter.GaussianBlur(u * 8)))
    for s in shapes:
        im = Image.alpha_composite(im, poly(s["points"], fill_of(s)))
    if shimmer is not None:
        x = -30 + shimmer * 150
        band = poly([(x + 18, -10), (x + 40, -10), (x + 4, 110), (x - 18, 110)],
                    (255, 255, 255, int(140 * math.sin(math.pi * shimmer))))
        im = Image.alpha_composite(im, Image.composite(band, blank(), body))
    for (cx, cy, scale), t in (((84, 12, 1.0), s1), ((68, 27, 0.5), s2)):
        if t <= 0:
            continue
        r, rot, a = scale * (0.2 + 0.95 * math.sin(math.pi * t) ** 0.6), math.radians(45 * t), math.sin(math.pi * t)
        star = blank()
        tips = [(0, -12), (3, -3), (12, 0), (3, 3), (0, 12), (-3, 3), (-12, 0), (-3, -3)]
        ImageDraw.Draw(star).polygon(
            [(ox + (cx + (x * math.cos(rot) - y * math.sin(rot)) * r) * u,
              oy + (cy + dy + (x * math.sin(rot) + y * math.cos(rot)) * r) * u) for x, y in tips],
            fill=(255, 255, 255, int(255 * a)))
        im = Image.alpha_composite(im, Image.alpha_composite(star.filter(ImageFilter.GaussianBlur(u * 1.2)), star))
    return im


def resolve_mark(mark):
    """A preset name or a list of shapes -> a list of shapes."""
    if isinstance(mark, str):
        if mark not in MARKS:
            raise ValueError("unknown mark %r (presets: %s)" % (mark, ", ".join(sorted(MARKS))))
        return MARKS[mark]
    if not mark or not all("points" in s and len(s["points"]) >= 3 for s in mark):
        raise ValueError("a custom mark is a list of shapes, each with at least three points")
    for shape in mark:
        fill = shape.get("fill", "accent")
        if fill not in ("accent", "light", "dark") and not (isinstance(fill, str) and HEX.fullmatch(fill)):
            raise ValueError("a shape's fill is accent, light, dark or a colour like #1a2b3c, got %r" % (fill,))
        alpha = shape.get("alpha", 1)
        if isinstance(alpha, bool) or not isinstance(alpha, (int, float)) or not 0 <= alpha <= 1:
            raise ValueError("a shape's alpha is a number from 0 to 1, got %r" % (alpha,))
    return mark


def timeline():
    """(milliseconds, pose) per frame: rest, two hops, a shimmer with two stars, a long rest.

    A GIF stores frame time in hundredths of a second, so every duration is a multiple of 10 ms.
    """
    frames = [(900, {})]
    frames += [(60, {"dy": -14 * math.sin(math.pi * t / 0.48)}) for t in (0.08, 0.16, 0.24, 0.32, 0.40, 0.48)]
    frames += [(60, {"dy": -8 * math.sin(math.pi * t / 0.32)}) for t in (0.08, 0.16, 0.24, 0.32)]
    frames.append((260, {}))
    n = 16
    for i in range(1, n + 1):
        t = i / n
        frames.append((60, {"shimmer": t, "s1": max(0.0, min(1.0, (t - 0.15) / 0.7)), "s2": max(0.0, min(1.0, (t - 0.40) / 0.6))}))
    frames.append((4200, {}))
    return frames


def hero_gif(theme, eyebrow, headline, mark, path, fonts=None, colors=256, scene="tide"):
    """Write the animated hero. Returns {"bytes", "frames", "ms", "width", "height"}."""
    shapes, accent = resolve_mark(mark), rgb(theme["accent"])
    bg = hero_background(theme, eyebrow, headline, fonts, scene)
    cx, cy = mark_centre(scene)
    side = int(BOX * K)
    bx, by = int((cx - BOX / 2) * K), int((cy - BOX / 2) * K)
    patch = bg.crop((bx, by, bx + side, by + side))
    base = bg.convert("RGB").resize((W * D, HERO_H * D), Image.LANCZOS)
    unit = side * 0.0048
    frames, durations = [], []
    for ms, pose in timeline():
        p = Image.alpha_composite(patch, mark_layer(shapes, accent, side, unit, **pose))
        f = base.copy()
        f.paste(p.convert("RGB").resize((BOX * D, BOX * D), Image.LANCZOS), (bx // SS, by // SS))
        frames.append(f)
        durations.append(ms)
    # One palette for every frame: the rest frame plus the brightest moments of the mark.
    ref = Image.new("RGB", (W * D, HERO_H * D + BOX * D))
    ref.paste(frames[0], (0, 0))
    box = (bx // SS, by // SS, bx // SS + BOX * D, by // SS + BOX * D)
    for i, idx in enumerate((3, 16, 20)):
        ref.paste(frames[idx].crop(box), (i * BOX * D, HERO_H * D))
    pal = ref.quantize(colors=colors, method=Image.MEDIANCUT, dither=Image.NONE)
    q = [f.quantize(palette=pal, dither=Image.NONE) for f in frames]
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    q[0].save(path, save_all=True, append_images=q[1:], duration=durations, loop=0, optimize=False, disposal=1)
    with Image.open(path) as written:          # Pillow merges identical neighbours, so count what was written
        count = written.n_frames
    return {"bytes": os.path.getsize(path), "frames": count, "ms": sum(durations), "width": W * D, "height": HERO_H * D}


def mark_png(theme, mark, path, px=88):
    """The mark alone on a transparent square, for the top bar and the button."""
    n = px * SS
    im = mark_layer(resolve_mark(mark), rgb(theme["accent"]), n, n * 0.0088, shadow=False, glow=False)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    im.resize((px, px), Image.LANCZOS).save(path, optimize=True)
    return os.path.getsize(path)
