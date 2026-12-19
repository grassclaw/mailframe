"""The mail's HTML: tables and inline styles only, fluid up to 600 px, every image an <img>.

Rules this file keeps, each learned from a mail client:

* No CSS background images. Senders embed <img> files, not files named in CSS, so a
  background image is the first thing to go missing. The edge under the cards is a CSS
  gradient with a flat colour behind it for clients that draw no gradients.
* No <style> block and no web fonts. Everything a client needs is on the element.
* The button and the lines beside it are inline-block siblings, not table cells, so they
  sit side by side on a wide screen and stack on a phone with no media query. The cards
  are table cells and stay side by side at every width.
* Hidden preheader text first, so the inbox preview line is chosen and not scraped.
"""
import html
import re

THEME = {
    "outer": "#ebe6e0",          # behind the card
    "field": "#170f22",          # the dark field: hero, cards row
    "bar": "#130c1d",            # top bar and footer
    "bar_rule": "#2a1f38",
    "card": "#21172f",
    "card_rule": "#3b2d4f",
    "on_field": "#f3eef8",
    "on_field_muted": "#b9aecb",
    "label": "#a99dbd",
    "headline": "#f3eef8",
    "grid": "#6b5a86",
    "ring": "#8e7fb0",
    "glow_dial": "#5a2f86",
    "glow_side": "#2f3f8a",
    "accent": "#ffb86b",
    "edge": "#c98a4b",           # the hairline where the field meets the paper
    "warn": "#ffb86b",
    "ok": "#6fd6a0",
    "paper": "#f6f2ee",
    "panel": "#fbf9f6",
    "panel_rule": "#dcd6cf",
    "ink": "#24152e",
    "ink_muted": "#62566e",
    "button": "#170f22",
    "button_text": "#ffffff",
    "foot_text": "#a99dbd",
}
FONT = "-apple-system,'Segoe UI','Helvetica Neue',Helvetica,Arial,sans-serif"
PLACEHOLDER = re.compile(r"\{\{\s*([a-zA-Z0-9_]+)\s*\}\}")
COLOUR = re.compile(r"^#[0-9a-fA-F]{6}$")
TONES = ("neutral", "warn", "ok")
SCENES = ("tide", "banner")
EDGES = ("straight", "arc")
HREF = re.compile(r"^(https?://|mailto:)", re.I)


def validate(spec):
    """Refuse a spec the renderer cannot draw, before anything is drawn. Raises ValueError naming the fault."""
    for key, value in theme_of(spec).items():
        if not isinstance(value, str) or not COLOUR.match(value):
            raise ValueError("theme.%s must be a colour like #1a2b3c, got %r" % (key, value))
    scene = spec.get("hero", {}).get("scene", "tide")
    if scene not in SCENES:
        raise ValueError("hero.scene must be one of %s, got %r" % (", ".join(SCENES), scene))
    if spec.get("edge", "straight") not in EDGES:
        raise ValueError("edge must be one of %s, got %r" % (", ".join(EDGES), spec.get("edge")))
    cards = spec.get("cards", [])
    if len(cards) > 3:
        raise ValueError("cards: three at most, got %d" % len(cards))
    for i, c in enumerate(cards):
        if c.get("tone", "neutral") not in TONES:
            raise ValueError("cards[%d].tone must be one of %s, got %r" % (i, ", ".join(TONES), c.get("tone")))
    button = spec.get("panel", {}).get("button")
    if button:
        href = fill(button.get("href", ""), spec.get("data", {}))
        if not HREF.match(href) and not PLACEHOLDER.search(href):
            raise ValueError("panel.button.href must start with https://, http:// or mailto:, got %r" % href)


def theme_of(spec):
    t = dict(THEME)
    unknown = set(spec.get("theme", {})) - set(THEME)
    if unknown:
        raise ValueError("unknown theme keys: %s" % ", ".join(sorted(unknown)))
    t.update(spec.get("theme", {}))
    return t


def fill(text, data):
    """Replace {{key}} from data; a key that is not in data is left as it is."""
    return PLACEHOLDER.sub(lambda m: str(data[m.group(1)]) if m.group(1) in data else m.group(0), str(text))


def esc(text):
    return html.escape(text, quote=True).replace("&#x27;", "&rsquo;")


def pairs(spec):
    """Every text colour with the background it sits on: (where, foreground, background)."""
    t = theme_of(spec)
    tone = {"neutral": t["on_field"], "warn": t["warn"], "ok": t["ok"]}
    out = [("top bar wordmark", t["accent"], t["bar"]),
           ("top bar initials", t["on_field"], t["card"]),
           ("line", t["on_field_muted"], t["field"]),
           ("line lead", t["on_field"], t["field"]),
           ("card label", t["label"], t["card"]),
           ("panel heading", t["ink"], t["panel"]),
           ("panel body", t["ink"], t["panel"]),
           ("panel aside", t["ink_muted"], t["panel"]),
           ("button", t["button_text"], t["button"]),
           ("note", t["ink_muted"], t["paper"]),
           ("note lead", t["ink"], t["paper"]),
           ("footer", t["foot_text"], t["bar"])]
    for c in spec.get("cards", []):
        out.append(("card value (%s)" % c.get("tone", "neutral"), tone[c.get("tone", "neutral")], t["card"]))
    return out


def build_html(spec, data=None):
    """The whole mail as one HTML fragment. Images are named images/hero.gif and images/mark.png."""
    validate(spec)
    t, d = theme_of(spec), dict(spec.get("data", {}), **(data or {}))

    def tx(key, section=None):
        src = spec.get(section, {}) if section else spec
        return esc(fill(src.get(key, ""), d))

    tone = {"neutral": t["on_field"], "warn": t["warn"], "ok": t["ok"]}
    hero, panel, top = spec.get("hero", {}), spec.get("panel", {}), spec.get("topbar", {})
    button = panel.get("button", {})
    href = fill(button.get("href", "#"), d)
    if button and not HREF.match(href):
        raise ValueError("panel.button.href must start with https://, http:// or mailto:, got %r" % href)
    href = html.escape(href, quote=True)
    out = []
    w = out.append

    w('<meta charset="utf-8">')
    w('<div style="margin:0;padding:0;background:%s;font-family:%s;">' % (t["outer"], FONT))
    if spec.get("preheader"):
        w('<div style="display:none;max-height:0;overflow:hidden;opacity:0;font-size:1px;line-height:1px;color:%s;">%s</div>'
          % (t["outer"], tx("preheader")))
    w('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="background:%s;"><tr><td align="center" style="padding:20px 12px;">' % t["outer"])
    w('<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="width:100%;max-width:600px;border-radius:14px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,0.18);">')

    # Top bar: mark and wordmark left, the reader's initials right.
    w('<tr><td bgcolor="%s" style="background:%s;border-bottom:1px solid %s;padding:9px 22px;">' % (t["bar"], t["bar"], t["bar_rule"]))
    w('<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>')
    w('<td valign="middle" style="font-size:15px;font-weight:800;letter-spacing:0.06em;color:%s;line-height:1;white-space:nowrap;">'
      '<img src="images/mark.png" width="24" height="24" alt="" style="display:inline-block;vertical-align:middle;border:0;margin-right:9px;">%s</td>'
      % (t["accent"], tx("wordmark", "topbar")))
    if top.get("initials"):
        w('<td valign="middle" align="right"><table role="presentation" cellpadding="0" cellspacing="0"><tr>'
          '<td width="34" height="34" align="center" valign="middle" bgcolor="%s" style="width:34px;height:34px;background:%s;border:1px solid %s;'
          'border-radius:50%%;color:%s;font-size:12px;font-weight:800;letter-spacing:0.04em;line-height:1;">%s</td></tr></table></td>'
          % (t["card"], t["card"], t["card_rule"], t["on_field"], tx("initials", "topbar")))
    w('</tr></table></td></tr>')

    # Hero: one animated image. The alt text is what a reader with images off sees.
    alt = esc(fill(". ".join(x for x in (hero.get("eyebrow"), hero.get("headline")) if x), d))
    w('<tr><td bgcolor="%s" style="background:%s;padding:0;font-size:0;line-height:0;">'
      '<img src="images/hero.gif" width="600" alt="%s" style="display:block;width:100%%;max-width:600px;height:auto;border:0;outline:none;'
      'color:%s;font-size:22px;line-height:1.4;font-weight:800;"></td></tr>' % (t["field"], t["field"], alt, t["on_field"]))

    # One line under the hero.
    line = spec.get("line", {})
    if line:
        w('<tr><td align="center" bgcolor="%s" style="background:%s;padding:8px 30px 18px 30px;">'
          '<div style="color:%s;font-size:15.5px;line-height:1.5;"><span style="color:%s;font-weight:800;">%s</span>&nbsp; %s</div></td></tr>'
          % (t["field"], t["field"], t["on_field_muted"], t["on_field"], tx("lead", "line"), tx("text", "line")))

    # Cards across the edge where the field meets the paper. The edge is one gradient, straight or an arc;
    # without gradients the cards sit on the flat field.
    cards = spec.get("cards", [])
    if cards:
        width = {1: 100, 2: 49, 3: 32}[len(cards)]
        if spec.get("edge", "straight") == "arc":
            edge = "radial-gradient(ellipse 86%% 200px at 50%% -130px, %s 98.5%%, %s 98.8%%, %s 99.85%%, %s 100%%)"
        else:
            edge = "linear-gradient(to bottom, %s 56%%, %s 56%%, %s 59%%, %s 59%%)"
        w('<tr><td bgcolor="%s" style="background-color:%s;background-image:%s;padding:6px 28px 0 28px;">'
          % (t["field"], t["field"], edge % (t["field"], t["edge"], t["edge"], t["paper"])))
        w('<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>')
        for i, c in enumerate(cards):
            if i:
                w('<td width="2%" style="width:2%;font-size:0;line-height:0;">&nbsp;</td>')
            rule = t["edge"] if c.get("tone") == "warn" else t["card_rule"]
            w('<td width="%d%%" valign="middle" bgcolor="%s" style="width:%d%%;background:%s;border:1px solid %s;border-radius:8px;padding:12px 14px 13px 14px;">'
              '<div style="color:%s;font-size:9.5px;font-weight:800;letter-spacing:0.2em;line-height:1.2;text-transform:uppercase;">%s</div>'
              '<div style="color:%s;font-size:16px;font-weight:700;line-height:1.2;margin-top:6px;">%s</div></td>'
              % (width, t["card"], width, t["card"], rule, t["label"], esc(fill(c.get("label", ""), d)),
                 tone[c.get("tone", "neutral")], esc(fill(c.get("value", ""), d))))
        w('</tr></table></td></tr>')

    # The paper: one panel with one ask.
    w('<tr><td bgcolor="%s" style="background:%s;padding:18px 28px 16px 28px;">' % (t["paper"], t["paper"]))
    if panel:
        w('<table role="presentation" width="100%%" cellpadding="0" cellspacing="0"><tr><td bgcolor="%s" style="background:%s;border:1px solid %s;border-radius:8px;padding:20px 24px 20px 24px;">'
          % (t["panel"], t["panel"], t["panel_rule"]))
        w('<div style="color:%s;font-size:20px;line-height:1.3;font-weight:800;letter-spacing:-0.01em;margin:0 0 6px 0;">%s</div>' % (t["ink"], tx("heading", "panel")))
        w('<div style="color:%s;font-size:15px;line-height:1.6;margin:0 0 16px 0;">%s</div>' % (t["ink"], tx("body", "panel")))
        if button:
            w('<table role="presentation" cellpadding="0" cellspacing="0" style="display:inline-table;vertical-align:middle;margin:0 16px 0 0;"><tr>'
              '<td bgcolor="%s" style="background:%s;border-radius:12px;"><a href="%s" style="display:inline-block;padding:14px 24px 14px 18px;font-size:15px;'
              'font-weight:700;color:%s;text-decoration:none;line-height:1;white-space:nowrap;">'
              '<img src="images/mark.png" width="18" height="18" alt="" style="display:inline-block;vertical-align:-3px;border:0;margin-right:9px;">%s</a></td></tr></table>'
              % (t["button"], t["button"], href, t["button_text"], esc(fill(button.get("label", ""), d))))
        if panel.get("aside"):
            w('<div style="display:inline-block;vertical-align:middle;color:%s;font-size:13px;line-height:1.5;padding:8px 0 6px 0;">%s</div>'
              % (t["ink_muted"], "<br>".join(esc(fill(a, d)) for a in panel["aside"])))
        w('</td></tr></table>')
    note = spec.get("note", {})
    if note:
        w('<div style="color:%s;font-size:13.5px;line-height:1.55;padding:14px 2px 0 2px;"><span style="color:%s;font-weight:700;">%s</span> %s</div>'
          % (t["ink_muted"], t["ink"], tx("lead", "note"), tx("text", "note")))
    w('</td></tr>')

    if spec.get("footer"):
        w('<tr><td bgcolor="%s" style="background:%s;padding:13px 30px 14px 30px;"><div style="color:%s;font-size:12px;line-height:1.55;">%s</div></td></tr>'
          % (t["bar"], t["bar"], t["foot_text"], tx("footer")))
    w('</table></td></tr></table></div>')
    return "\n".join(out) + "\n"


def build_text(spec, data=None):
    """The plain-text part: the same words, in the same order."""
    d = dict(spec.get("data", {}), **(data or {}))
    hero, line, panel, note = spec.get("hero", {}), spec.get("line", {}), spec.get("panel", {}), spec.get("note", {})
    parts = [hero.get("headline", ""), " ".join(x for x in (line.get("lead"), line.get("text")) if x)]
    parts += ["%s: %s" % (c.get("label", ""), c.get("value", "")) for c in spec.get("cards", [])]
    parts += [panel.get("heading", ""), panel.get("body", "")]
    if panel.get("button"):
        parts.append("%s: %s" % (panel["button"].get("label", ""), panel["button"].get("href", "")))
    parts += [" ".join(x for x in (note.get("lead"), note.get("text")) if x), spec.get("footer", "")]
    return "\n\n".join(fill(p, d) for p in parts if p) + "\n"
