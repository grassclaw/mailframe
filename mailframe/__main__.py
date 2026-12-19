"""Command line: build, check, preview, eml."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

from . import __version__, art, check as checks, eml, render

BROWSERS = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "/Applications/Chromium.app/Contents/MacOS/Chromium",
            "google-chrome", "google-chrome-stable", "chromium", "chromium-browser"]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def data_of(pairs):
    out = {}
    for item in pairs or []:
        if "=" not in item:
            raise SystemExit("--data takes key=value, got %r" % item)
        k, v = item.split("=", 1)
        out[k] = v
    return out


def build(spec, out_dir, data=None):
    render.validate(spec)
    theme, hero = render.theme_of(spec), spec.get("hero", {})
    merged = dict(spec.get("data", {}), **(data or {}))
    os.makedirs(os.path.join(out_dir, "images"), exist_ok=True)
    stats = art.hero_gif(theme, render.fill(hero.get("eyebrow", ""), merged), render.fill(hero.get("headline", ""), merged).replace("'", "\u2019"),
                         hero.get("mark", "cube"), os.path.join(out_dir, "images", "hero.gif"), fonts=spec.get("fonts"),
                         scene=hero.get("scene", "tide"))
    art.mark_png(theme, hero.get("mark", "cube"), os.path.join(out_dir, "images", "mark.png"))
    with open(os.path.join(out_dir, "index.html"), "w", encoding="utf-8") as f:
        f.write(render.build_html(spec, data))
    with open(os.path.join(out_dir, "mail.txt"), "w", encoding="utf-8") as f:
        f.write(render.build_text(spec, data))
    return stats


def browser():
    for b in BROWSERS:
        if os.path.isfile(b) or shutil.which(b):
            return b
    return None


def preview(out_dir, png, phone=375):
    """One picture of the mail at desktop width and at phone width, taken with a headless browser."""
    exe = browser()
    if not exe:
        raise SystemExit("preview needs Chrome or Chromium on this machine")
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
        raise SystemExit("the browser wrote no picture")
    return png


def main(argv=None):
    p = argparse.ArgumentParser(prog="mailframe", description="Build an HTML mail with an animated hero that survives real mail clients.")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="draw the hero and write index.html")
    b.add_argument("spec")
    b.add_argument("--out", default="out")
    b.add_argument("--data", action="append", metavar="key=value", help="fill {{key}}; repeat for more")
    c = sub.add_parser("check", help="contrast for four kinds of colour vision, size, images, structure")
    c.add_argument("spec")
    c.add_argument("--out", default="out")
    v = sub.add_parser("preview", help="a picture of the built mail at desktop and phone width")
    v.add_argument("--out", default="out")
    v.add_argument("--png", default=None)
    e = sub.add_parser("eml", help="one .eml file from a built folder, with the images embedded")
    e.add_argument("--out", default="out")
    e.add_argument("--from", dest="sender", required=True)
    e.add_argument("--to", required=True)
    e.add_argument("--subject", required=True)
    e.add_argument("--file", default=None)
    a = p.parse_args(argv)

    if a.cmd == "build":
        try:
            s = build(load(a.spec), a.out, data_of(a.data))
        except (ValueError, FileNotFoundError) as err:
            print("error: %s" % err, file=sys.stderr)
            return 1
        print("hero.gif  %d bytes, %d frames, %.1f s loop, %dx%d" % (s["bytes"], s["frames"], s["ms"] / 1000.0, s["width"], s["height"]))
        print("wrote     %s" % os.path.join(a.out, "index.html"))
        return 0
    if a.cmd == "check":
        lines, status = checks.report(load(a.spec), a.out)
        print("\n".join(lines))
        return status
    if a.cmd == "preview":
        print(preview(a.out, a.png or os.path.join(a.out, "preview.png")))
        return 0
    if a.cmd == "eml":
        path = a.file or os.path.join(a.out, "mail.eml")
        size = eml.write(a.out, path, a.sender, a.to, a.subject)
        print("%s  %d bytes" % (path, size))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
