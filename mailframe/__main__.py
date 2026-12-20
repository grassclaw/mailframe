"""Command line: build, check, preview, eml."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from . import __version__, art, brand, check as checks, eml, render
from .check import THEME_FILE

BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]


def load(path, brand_path=None):
    """The spec at path, laid over the brand it names or the one given on the command line."""
    try:
        with open(path, encoding="utf-8") as f:
            spec = json.load(f)
    except json.JSONDecodeError as err:
        raise ValueError("%s is not JSON: %s" % (path, err))
    if not isinstance(spec, dict):
        raise ValueError("%s: a spec is a JSON object" % path)
    return brand.load(spec, path, brand_path)


def result(command, ok, outputs=(), errors=(), warnings=(), **more):
    """What a command did, in the shape every command reports with --json."""
    out = {"tool": "mailframe", "version": __version__, "command": command, "ok": bool(ok),
           "outputs": [os.path.abspath(p) for p in outputs], "errors": list(errors), "warnings": list(warnings)}
    out.update(more)
    return json.dumps(out, indent=2)


def data_of(pairs):
    out = {}
    for item in pairs or []:
        if "=" not in item:
            raise ValueError("--data takes key=value, got %r" % item)
        k, v = item.split("=", 1)
        out[k] = v
    return out


def build(spec, out_dir, data=None):
    render.validate(spec)
    theme, hero = render.theme_of(spec), spec.get("hero", {})
    merged = dict(spec.get("data", {}), **(data or {}))
    os.makedirs(os.path.join(out_dir, "images"), exist_ok=True)
    drawn = os.path.join(out_dir, THEME_FILE)
    if os.path.lexists(drawn):   # a build that fails must not leave a fresh theme beside an old mail
        os.remove(drawn)
    stats = art.hero_gif(theme, render.fill(hero.get("eyebrow", ""), merged), render.fill(hero.get("headline", ""), merged).replace("'", "\u2019"),
                         hero.get("mark", "cube"), os.path.join(out_dir, "images", "hero.gif"), fonts=spec.get("fonts"),
                         scene=hero.get("scene", "tide"))
    art.mark_png(theme, hero.get("mark", "cube"), os.path.join(out_dir, "images", "mark.png"))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render.build_html(spec, data))
    with open(os.path.join(out_dir, "mail.txt"), "w", encoding="utf-8") as f:
        f.write(render.build_text(spec, data))
    with open(drawn, "w", encoding="utf-8") as f:
        json.dump(theme, f, indent=2, sort_keys=True)
        f.write("\n")
    return stats


def browser():
    for b in BROWSERS:
        if os.path.isfile(b) or shutil.which(b):
            return b
    return None


def preview(out_dir, png, phone=375):
    """One picture of the mail at desktop width and at phone width, taken with a headless browser."""
    if not os.path.isfile(os.path.join(out_dir, "index.html")):
        raise ValueError("no index.html in %s: run build first" % out_dir)
    exe = browser()
    if not exe:
        raise ValueError("preview needs Chrome or Chromium on this machine")
    page = "file://" + os.path.abspath(os.path.join(out_dir, "index.html"))
    with tempfile.TemporaryDirectory() as tmp:
        wrap = os.path.join(tmp, "wrap.html")
        with open(wrap, "w", encoding="utf-8") as f:
            f.write('<body style="margin:0;background:#8a8a8a"><iframe src="%s" style="width:660px;height:860px;border:0;float:left"></iframe>'
                    '<iframe src="%s" style="width:%dpx;height:860px;border:0;float:left;margin-left:10px"></iframe></body>' % (page, page, phone))
        subprocess.run([exe, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--window-size=%d,860" % (670 + phone), "--screenshot=" + os.path.abspath(png), "file://" + wrap],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    if not os.path.isfile(png):
        raise ValueError("the browser wrote no picture")
    return png


def main(argv=None):
    """Run one command. 0 when it worked, 1 when it did not, 2 when the arguments were wrong."""
    a = arguments(argv)
    try:
        return run(a)
    except (ValueError, OSError) as err:
        fault = str(err)
    except Exception as err:  # a spec whose parts are the wrong kind of value ends here
        if not a.json:
            raise
        fault = "%s: %s" % (type(err).__name__, err)
    if a.json:
        print(result(a.cmd, False, errors=[fault]))
    else:
        print("error: %s" % fault, file=sys.stderr)
    return 1


def arguments(argv=None):
    p = argparse.ArgumentParser(prog="mailframe", description="Build an HTML mail with an animated hero that survives real mail clients.")
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("--json", action="store_true", help="report the result as one JSON object")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="draw the hero and write index.html")
    b.add_argument("spec")
    b.add_argument("--out", default="out")
    b.add_argument("--data", action="append", metavar="key=value", help="fill {{key}}; repeat for more")
    b.add_argument("--brand", default=None, help="a brand file; it wins over the one the spec names")
    c = sub.add_parser("check", help="contrast for four kinds of colour vision, size, images, structure")
    c.add_argument("spec")
    c.add_argument("--out", default="out")
    c.add_argument("--brand", default=None, help="the brand file the mail was built with")
    v = sub.add_parser("preview", help="a picture of the built mail at desktop and phone width")
    v.add_argument("--out", default="out")
    v.add_argument("--png", default=None)
    e = sub.add_parser("eml", help="one .eml file from a built folder, with the images embedded")
    e.add_argument("--out", default="out")
    e.add_argument("--from", dest="sender", required=True)
    e.add_argument("--to", required=True)
    e.add_argument("--subject", required=True)
    e.add_argument("--file", default=None)
    return p.parse_args(argv)


def run(a):
    if a.cmd == "build":
        s = build(load(a.spec, a.brand), a.out, data_of(a.data))
        if a.json:
            print(result("build", True, [os.path.join(a.out, n) for n in ("index.html", "mail.txt", "images/hero.gif", "images/mark.png", THEME_FILE)], hero=s))
            return 0
        print("hero.gif  %d bytes, %d frames, %.1f s loop, %dx%d" % (s["bytes"], s["frames"], s["ms"] / 1000.0, s["width"], s["height"]))
        print("wrote     %s" % os.path.join(a.out, "index.html"))
        return 0
    if a.cmd == "check":
        spec = load(a.spec, a.brand)
        if a.json:
            errors, warnings, rows = checks.check(spec, a.out)
            print(result("check", not errors, errors=errors, warnings=warnings,
                         contrast=[{"text": w, "colour": fg, "on": bg, "worst": round(min(r), 2)} for w, fg, bg, r in rows]))
            return 1 if errors else 0
        lines, status = checks.report(spec, a.out)
        print("\n".join(lines))
        return status
    if a.cmd == "preview":
        png = preview(a.out, a.png or os.path.join(a.out, "preview.png"))
        print(result("preview", True, [png]) if a.json else png)
        return 0
    if a.cmd == "eml":
        path = a.file or os.path.join(a.out, "mail.eml")
        size = eml.write(a.out, path, a.sender, a.to, a.subject)
        print(result("eml", True, [path], bytes=size) if a.json else "%s  %d bytes" % (path, size))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
