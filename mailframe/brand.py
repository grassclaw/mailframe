"""The brand file: one description of a brand that mailframe and other tools can read.

A brand file names four colours, a mark, fonts and a voice (brand.schema.json). mailframe takes
the colours, the mark's shapes and two fonts. Its theme is mixed from the brand's colours, with
black and white for the darkest bar and the lightest panel and one fixed green for the ok tone.
Whatever the mail spec sets itself wins over the brand. The voice and the SVG mark are for other tools.
"""
import json
import os

from . import art, render

VERSION = 1
REQUIRED = ("primary", "ink", "paper")
COLOURS = REQUIRED + ("secondary",)
KEYS = ("$schema", "brand", "name", "colors", "mark", "fonts", "voice")
OK = "#6fd6a0"
LIMIT = 1024 * 1024   # a brand file is small; anything larger is not one


def _rgb(colour):
    v = colour.lstrip("#")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    """The colour t of the way from a to b, both #rrggbb."""
    return "#%02x%02x%02x" % tuple(int(round(x + (y - x) * t)) for x, y in zip(_rgb(a), _rgb(b)))


def _light(colour):
    """Relative luminance as WCAG 2 defines it, 0 for black to 1 for white."""
    def linear(c):
        c = c / 255.0
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (linear(c) for c in _rgb(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def validate(doc):
    """Refuse a brand file mailframe cannot use. Raises ValueError naming the fault."""
    if not isinstance(doc, dict):
        raise ValueError("a brand file is a JSON object")
    unknown = set(doc) - set(KEYS)
    if unknown:
        raise ValueError("unknown brand keys: %s" % ", ".join(sorted(unknown)))
    if doc.get("brand") != VERSION or isinstance(doc.get("brand"), bool):
        raise ValueError("brand must be %d, the version of the format, got %r" % (VERSION, doc.get("brand")))
    if not isinstance(doc.get("name"), str) or not doc["name"].strip():
        raise ValueError("brand name is missing")
    colours = doc.get("colors")
    if not isinstance(colours, dict):
        raise ValueError("brand colors is missing")
    unknown = set(colours) - set(COLOURS)
    if unknown:
        raise ValueError("unknown brand colors: %s" % ", ".join(sorted(unknown)))
    for key in REQUIRED:
        if key not in colours:
            raise ValueError("brand colors.%s is missing" % key)
    for key, value in colours.items():
        if not isinstance(value, str) or not render.COLOUR.fullmatch(value):
            raise ValueError("brand colors.%s must be a colour like #1a2b3c, got %r" % (key, value))
    if _light(colours["ink"]) >= _light(colours["paper"]):
        raise ValueError("brand colors.ink must be darker than colors.paper")
    if "$schema" in doc and not isinstance(doc["$schema"], str):
        raise ValueError("brand $schema must be text")
    mark = _part(doc, "mark", ("svg", "svg_light", "shapes"))
    for key in ("svg", "svg_light"):
        if key in mark and (not isinstance(mark[key], str) or not mark[key].strip()):
            raise ValueError("brand mark.%s must be a path, got %r" % (key, mark[key]))
    if "shapes" in mark:
        _shapes(mark["shapes"])
    fonts = _part(doc, "fonts", ("display", "body", "mono"))
    for role in fonts:
        font = _part(fonts, role, ("family", "file"), "fonts.")
        for key, value in font.items():
            if not isinstance(value, str):
                raise ValueError("brand fonts.%s.%s must be text, got %r" % (role, key, value))
    for key, value in _part(doc, "voice", None).items():
        if not isinstance(value, str):
            raise ValueError("brand voice.%s must be text, got %r" % (key, value))


def _part(doc, key, known, prefix=""):
    """The object under key, or an empty one when the key is absent. Anything else, or a key it does not know, is refused."""
    if key not in doc:
        return {}
    value = doc[key]
    if not isinstance(value, dict):
        raise ValueError("brand %s%s must be an object, got %r" % (prefix, key, value))
    if known is not None:
        unknown = set(value) - set(known)
        if unknown:
            raise ValueError("unknown brand %s%s keys: %s" % (prefix, key, ", ".join(sorted(unknown))))
    return value


def _shapes(shapes):
    if isinstance(shapes, str):
        raise ValueError("brand mark.shapes is a list of shapes, not a preset name")
    if not isinstance(shapes, list) or not shapes:
        raise ValueError("brand mark.shapes is a list of shapes")
    for shape in shapes:
        if not isinstance(shape, dict):
            raise ValueError("brand mark.shapes: a shape is an object, got %r" % (shape,))
        unknown = set(shape) - {"points", "fill", "alpha"}
        if unknown:
            raise ValueError("unknown brand shape keys: %s" % ", ".join(sorted(unknown)))
        points = shape.get("points")
        if not isinstance(points, list) or len(points) < 3:
            raise ValueError("brand mark.shapes: a shape has at least three points")
        for point in points:
            if (not isinstance(point, list) or len(point) != 2
                    or any(isinstance(n, bool) or not isinstance(n, (int, float)) for n in point)):
                raise ValueError("brand mark.shapes: a point is two numbers, got %r" % (point,))
    art.resolve_mark(shapes)


def theme(doc):
    """mailframe's theme, worked out from the brand's colours."""
    c = doc["colors"]
    primary, ink, paper = c["primary"], c["ink"], c["paper"]
    second = c.get("secondary", primary)
    soft = mix(paper, ink, 0.34)
    return {
        "outer": mix(paper, ink, 0.07),
        "field": ink,
        "bar": mix(ink, "#000000", 0.18),
        "bar_rule": mix(ink, paper, 0.14),
        "card": mix(ink, paper, 0.07),
        "card_rule": mix(ink, paper, 0.2),
        "on_field": paper,
        "on_field_muted": mix(paper, ink, 0.26),
        "label": soft,
        "headline": paper,
        "grid": mix(ink, paper, 0.36),
        "ring": mix(ink, paper, 0.5),
        "glow_dial": mix(ink, primary, 0.38),
        "glow_side": mix(ink, second, 0.3),
        "accent": primary,
        "edge": mix(primary, ink, 0.24),
        "warn": primary,
        "ok": OK,
        "paper": paper,
        "panel": mix(paper, "#ffffff", 0.5),
        "panel_rule": mix(paper, ink, 0.14),
        "ink": ink,
        "ink_muted": mix(ink, paper, 0.3),
        "button": ink,
        "button_text": paper,
        "foot_text": soft,
    }


def apply(spec, doc, folder="."):
    """The spec with the brand under it: the brand gives the theme, the mark and the fonts the spec leaves out."""
    validate(doc)
    out = dict(spec)
    out.pop("brand", None)
    out["theme"] = dict(theme(doc), **spec.get("theme", {}))
    shapes = (doc.get("mark") or {}).get("shapes")
    hero = dict(spec.get("hero", {}))
    if shapes and "mark" not in hero:
        hero["mark"] = shapes
        out["hero"] = hero
    fonts = dict(spec.get("fonts", {}))
    named = doc.get("fonts") or {}
    for mine, theirs in (("headline", ("display",)), ("label", ("mono", "body"))):
        for key in theirs:
            path = (named.get(key) or {}).get("file")
            if path and mine not in fonts:
                fonts[mine] = os.path.normpath(os.path.join(folder, path))
    if fonts:
        out["fonts"] = fonts
    return out


def load(spec, spec_path, brand_path=None):
    """Read the brand a build asked for and lay the spec over it.

    A path given on the command line wins over the spec's own "brand", which is a relative path
    read from the spec's folder; it may climb out of that folder, since one brand file serves
    several projects. The file must be a regular file of at most 1 MB. A spec with neither comes
    back as it was.
    """
    path = brand_path
    if "brand" in spec:
        named = spec["brand"]
        if not isinstance(named, str) or not named.strip():
            raise ValueError("brand must be a path to a brand file, got %r" % (named,))
        if os.path.isabs(named):
            raise ValueError("brand in a spec is a path from the spec's folder, not an absolute one")
        if path is None:
            path = os.path.join(os.path.dirname(os.path.abspath(spec_path)), named)
    if path is None:
        return spec
    if not isinstance(spec.get("theme", {}), dict):
        raise ValueError("theme must be an object, got %r" % (spec["theme"],))
    if not os.path.isfile(path):
        raise ValueError("brand file %s is not a file" % path)
    if os.path.getsize(path) > LIMIT:
        raise ValueError("brand file %s is larger than 1 MB" % path)
    try:
        with open(path, encoding="utf-8-sig") as f:
            doc = json.loads(f.read(LIMIT + 1))
    except (json.JSONDecodeError, UnicodeDecodeError) as err:
        raise ValueError("brand file %s is not JSON: %s" % (path, err))
    return apply(spec, doc, os.path.dirname(os.path.abspath(path)))
