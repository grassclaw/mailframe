"""Checks a built mail before anyone is sent it.

Contrast is measured for every text colour on its own background, as seen with normal
vision and with protanopia, deuteranopia and tritanopia. The colour-blind views use the
Machado, Oliveira and Fernandes (2009) matrices at full severity, applied in linear RGB.
"""
import json
import os
import re

from .render import PLACEHOLDER, pairs, theme_of

MIN_CONTRAST = 4.5
HTML_LIMIT = 102 * 1024       # Gmail clips the HTML of a message past about 102 KB
THEME_FILE = "theme.json"      # build writes the colours it drew with; check holds its own to them
CVD = {
    "protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
    "deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "tritanopia": ((1.255528, -0.076749, -0.178779), (-0.078411, 0.930809, 0.147602), (0.004733, 0.691367, 0.303900)),
}


def _linear(hex_colour):
    v = hex_colour.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(v[i:i + 2], 16) / 255.0
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def _seen(lin, matrix):
    if matrix is None:
        return lin
    return [min(1.0, max(0.0, sum(m * c for m, c in zip(row, lin)))) for row in matrix]


def contrast(fg, bg, view=None):
    """WCAG contrast ratio of two #rrggbb colours, optionally as seen with a colour-vision deficiency."""
    matrix = CVD[view] if view else None

    def lum(colour):
        r, g, b = _seen(_linear(colour), matrix)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    a, b = lum(fg), lum(bg)
    return (max(a, b) + 0.05) / (min(a, b) + 0.05)


def check(spec, out_dir):
    """Returns (errors, warnings, rows). rows are (where, fg, bg, [ratio per view])."""
    errors, warnings, rows = [], [], []
    views = [None] + sorted(CVD)
    for where, fg, bg in pairs(spec):
        ratios = [contrast(fg, bg, v) for v in views]
        rows.append((where, fg, bg, ratios))
        if min(ratios) < MIN_CONTRAST:
            errors.append("contrast: %s %s on %s is %.1f:1 at worst (needs %.1f)" % (where, fg, bg, min(ratios), MIN_CONTRAST))

    path = os.path.join(out_dir, "index.html")
    if not os.path.isfile(path):
        return errors + ["no index.html in %s: run build first" % out_dir], warnings, rows
    with open(path, encoding="utf-8") as f:
        page = f.read()
    built = os.path.join(out_dir, THEME_FILE)
    if not os.path.isfile(built):
        warnings.append("no %s in %s: the colours checked are the spec's, and were not compared with the build's" % (THEME_FILE, out_dir))
    else:
        drawn = {}
        try:
            with open(built, encoding="utf-8") as f:
                drawn = json.load(f)
        except (ValueError, OSError) as err:
            errors.append("%s is not readable (%s): run build again" % (built, err))
        else:
            if not isinstance(drawn, dict):
                drawn = {}
                errors.append("%s is not a theme: run build again" % built)
        mine = theme_of(spec)
        changed = sorted(k for k in mine if drawn.get(k) != mine[k]) if drawn else []
        if changed:
            errors.append("the mail in %s was built with other colours (%s): check it with the spec and the brand it was built with"
                          % (out_dir, ", ".join(changed[:4]) + (" ..." if len(changed) > 4 else "")))
    size = len(page.encode("utf-8"))
    if size > HTML_LIMIT:
        errors.append("html is %d bytes: past %d a client may clip the message" % (size, HTML_LIMIT))
    if not page.lstrip().startswith('<meta charset="utf-8">'):
        errors.append("first line must be <meta charset=\"utf-8\">: a browser preview has no other charset to go on")
    if re.search(r'style="[^"]*url\(', page) or re.search(r"<[^>]+\sbackground=", page):
        errors.append("a CSS or attribute background image: senders embed <img> files only, so it will be missing")
    if re.search(r"<(script|style|link)\b", page, re.I):
        errors.append("a script, style block or stylesheet link: mail clients strip them")
    if "display:none" not in page:
        warnings.append("no preheader: the inbox preview line will be scraped from the body")
    for tag in re.findall(r"<img\b[^>]*>", page):
        src = re.search(r'src="([^"]*)"', tag)
        if not src or re.match(r"(https?:)?//|data:|cid:", src.group(1)):
            continue
        if not os.path.isfile(os.path.join(out_dir, src.group(1))):
            errors.append("image missing: %s" % src.group(1))
        if 'alt="' not in tag:
            errors.append("image without alt: %s" % src.group(1))
    left = sorted(set(PLACEHOLDER.findall(page)))
    if left:
        warnings.append("placeholders not filled: %s" % ", ".join(left))
    return errors, warnings, rows


def report(spec, out_dir):
    """Printable lines and an exit status."""
    errors, warnings, rows = check(spec, out_dir)
    lines = ["%-28s %-8s %-8s %7s %7s %7s %7s" % ("text", "colour", "on", "normal", "deut", "prot", "trit")]
    for where, fg, bg, r in rows:
        lines.append("%-28s %-8s %-8s %7.1f %7.1f %7.1f %7.1f" % (where, fg, bg, r[0], r[1], r[2], r[3]))
    images = os.path.join(out_dir, "images")
    if os.path.isdir(images):
        for name in sorted(os.listdir(images)):
            lines.append("image  %-22s %9d bytes" % (name, os.path.getsize(os.path.join(images, name))))
    lines += ["warning: " + x for x in warnings] + ["error: " + x for x in errors]
    lines.append("check: %s" % ("failed" if errors else "passed"))
    return lines, (1 if errors else 0)
