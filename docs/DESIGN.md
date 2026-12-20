# mailframe design

**What it is:** a generator, a checker and an agent skill for HTML mail with an animated hero.
**Audience:** people and agents who send product mail and want it to look like the product.
**Version:** 0.3.0, 2026-12-20. **Review state:** one independent read before the first push; its findings are in section 3. Facts below are marked
seen (with the command or observation), reported (with the source) or inferred.

## 1. Context

Product mail is usually a plain template, because the things that make a product page look like
itself (CSS backgrounds, gradients, motion) do not survive mail clients. This project started from
one mail that did keep the look: a dark field with a pattern drawn into it, a mark that moves, cards
across the edge of the field, and a paper panel with one ask. The target is that result from one JSON file and one
command, with checks that stop the known failures before a reader sees them. Sending is out of scope.

## 2. Core constraint

A mail client is not a browser, and the sender decides what is in the message. Consequences, each
kept by the generator and tested:

1. Only files named by `<img>` are embedded by common senders, so every image is an `<img>` and there
   are no background images (seen: a first draft with two CSS background images had neither embedded by
   the sending script; test `test_no_background_images_scripts_or_style_blocks`).
2. Motion is one GIF whose first frame is the still (test `test_first_frame_is_the_mark_at_rest`).
3. Only the square around the mark changes between frames
   (test `test_every_frame_past_the_mark_square_is_untouched`).
4. A GIF stores frame time in hundredths of a second, so frame times are multiples of 10 ms
   (seen: 55 ms and 65 ms frames were written as 50 and 60; test `test_hero_is_an_animation_of_the_stated_size`).

## 3. Review findings and revisions

Assumptions challenged while building, and by one independent read before the first push:

| Assumption | What happened | Revision |
|---|---|---|
| Background images are fine if the files sit beside the HTML | The sender embedded `<img>` files only | Pattern drawn into the hero; hero fades to a flat colour; the edge is a CSS gradient |
| An animated hero near 190 KB is too heavy to embed | Reported: a 186 KB embedded hero arrived and animated in Gmail | Kept embedded; size is printed by `build` and `check` |
| The frame count equals the timeline length | Pillow merges identical neighbouring frames (29 poses, 26 frames written) | `build` reports the count read back from the file |
| Drawing a translucent line straight onto an RGBA image blends it | It replaced the pixels; the lines came out opaque | Lines are drawn on their own layer and composited |
| `eml --data` personalises the message | It filled the plain text only; the HTML was already built (found by an independent read, 2026-12-15) | Data is given to `build`, which writes both parts |
| The tests hold the rules they name | An independent read found the frame test covered one side of the square and most refusals had no test | Frame test compares everything outside the square; each refusal has a test |

## 4. Architecture

```
brand.json ─► brand.load (theme, mark and fonts under the spec's own)
      │
mail.json ──► render.theme_of ──► art.hero_gif ──► out/images/hero.gif
                    │             art.mark_png ──► out/images/mark.png
                    ├────────────► render.build_html ──► out/index.html
                    └────────────► render.build_text ──► out/mail.txt
out/ + mail.json ──► check.check ──► contrast, size, images, structure
out/ ──► eml.message ──► out/mail.eml (index.html, mail.txt, images as related parts)
out/ ──► preview (headless Chrome or Chromium) ──► out/preview.png
```

## 5. Subsystem designs

- **art.py** draws at 4 master pixels per point and scales to 2x. The still background is drawn
  once; each pose of the mark is composited onto the 132-point square and pasted in. One median-cut
  palette (256 colours) is built from the rest frame and three bright poses and used for every frame.
- **render.py** builds the HTML with tables and inline styles. All text is escaped. `{{key}}` is
  filled from the spec's `data` and from `--data`; an unknown key is left and reported by `check`.
  `pairs()` lists every text colour with its background, so the contrast check reads the same
  source as the renderer.
- **check.py** computes WCAG contrast in linear RGB, and again after the Machado, Oliveira and
  Fernandes (2009) matrices for protanopia, deuteranopia and tritanopia. It fails on contrast under
  4.5:1, HTML over 102 KB, a background image, a script or style block, a missing image, an image
  without `alt`, or a missing charset line. It warns on a missing preheader and unfilled placeholders.
  `build` writes the colours it drew with to `theme.json`, last; `check` fails when the spec and brand it is given
  would draw others, and warns when the folder has no `theme.json` to compare with. It never reads colours out of the HTML.
- **brand.py** reads a brand file and lays the spec over it before anything else sees the spec. The theme is
  mixed from four colours: `ink` is the dark field, `paper` the light ground and the text on the field, `primary` the
  accent and the warn tone, `secondary` the second glow. Intermediate tones are fixed mixes of those, except that the
  darkest bar and the lightest panel are mixed with black and white and the ok tone is one fixed green. A brand with an
  unknown key at any level (`voice` alone takes any name), a missing or malformed colour, `ink` no darker than `paper`, or a version other than 1 is refused.
  The brand's colours go through the same contrast check as any other theme.
- **eml.py** rewrites local `<img>` sources to `cid:` and adds each file as a related part. A file
  named in the HTML and missing on disk is an error, not a silent gap.
- **Failure behaviour:** `render.validate` runs before anything is drawn. An unknown theme key, a
  colour that is not `#rrggbb`, an unknown tone, more than three cards, a button link that is not
  http, https or mailto, an unknown mark preset, scene or edge, a shape fill that is not accent, light, dark or `#rrggbb`, a shape alpha outside 0 to 1, or a missing font file named in the spec stops the
  build with the name of the thing that is wrong.
- **Per-reader data** is given to `build`. `eml` only packs what `build` wrote, so the HTML and the
  plain text always carry the same words (seen: a first version filled only the plain text).

## 6. Repositories

One repository. `mailframe/` is the package; `mail.schema.json` describes the spec, and a test holds
it to the renderer's own theme keys, tones, marks, scenes and edges; `examples/welcome/` is the
fixture the README shows first and the tests build, `examples/release/` and `examples/export/` are two
more specs with their own themes, marks, scene and edge, `examples/branded/` takes every colour from the brand file beside it, and the gate builds all four; `brand.schema.json` describes a brand file and `mailframe/brand.py` reads one; `tests/` is the unit suite; `docs/index.html` is the project page, which
shows the built examples copied in by `make site`; `SKILL.md` is the agent skill. Pillow is the only dependency.

## 7. Build roadmap

| Slice | Observable exit | State |
|---|---|---|
| 0.1 One layout, built and checked | `make check` passes from a fresh clone; the example renders at desktop and phone width | done (seen: `make check`, `make preview`) |
| 0.2 Client evidence | Screenshots of the example in Gmail, Apple Mail and Outlook, with dark mode, added to the README table | not started |
| 0.25 Two hero scenes | `tide` and `banner`, each held to the frame rules by a test; straight or arched edge | done (seen: `make check`, 2026-12-19) |
| 0.3 One brand file | A spec with no colour of its own builds from a brand file and passes the check | done (seen: `make check`, 2026-12-20) |
| 0.4 More layouts | A release note and a digest layout, each with a fixture | not started |
| 0.5 Bundled open headline font | The same headline on every machine | not started |

## 8. Risks and mitigations

| Risk | Evidence or uncertainty | Mitigation | Still to verify |
|---|---|---|---|
| A client draws no CSS gradient | Inferred from mail-client documentation; not tested | Flat field colour behind the edge | Slice 0.2 |
| A client recolours the mail in dark mode | Not tested | None yet | Slice 0.2 |
| The headline differs by machine | Seen: font lookup falls back through a list | `fonts.headline` names a file | Slice 0.5 |
| The colour-blind matrices misjudge a pair | The matrices are a model | 4.5:1 is required in every view, not only the modelled ones | A reader study is out of scope |

## 9. Verification

- `make check`: 36 unit tests, then the example built and checked (seen passing 2026-12-15, macOS, Python 3.11).
- One mutation run: with the background-image check removed, the two background tests fail (seen 2026-12-15).
- `make preview`: the example at 660 px and 375 px in headless Chrome (seen 2026-12-15).
- Continuous integration runs `make check` on Python 3.9 and 3.13 on Ubuntu 24.04 (seen passing on pull request 1, 2026-12-15, 36 tests each). The first run on `main` failed in setup: the newest Ubuntu image offers no Python 3.9, so the runner is pinned.
- `make check` after the spec schema was added: 43 unit tests (seen passing 2026-12-19, macOS, Python 3.11).
- `make check` with the second example and the project page: 44 unit tests, both examples built and checked,
  the page's copies of the mail HTML equal to the build (seen passing 2026-12-19, macOS, Python 3.11).
- 2026-12-19: the hero was redrawn. The first design (a grid, rings and a dial with a condensed capital headline) and
  the first example's words stood too close to the mail this project started from, so both were replaced: two scenes
  (`tide`, `banner`), a straight or arched edge under the cards, a shape colour of its own, and three examples for
  made-up products. `make check`: 51 unit tests, three examples built and checked (seen passing, macOS, Python 3.11). A spec with no
  `edge` now gets the straight line where it used to get the arc, so the version moves to 0.2.0.
- 2026-12-20: the brand file. `mailframe/brand.py` reads one description of a brand (`brand.schema.json`: name, four colours,
  mark, fonts, voice) and mixes the theme from the colours; the spec's own keys win. `--json` reports each
  command's result as one object, a failure included. A fourth example, `examples/branded`, sets no colour of its own.
  An independent read before the push found that `check` run without the brand passed a mail built with one, that several
  failures printed a traceback where `--json` promised an object, and that the reader let through brand files the schema
  refuses. `build` now writes `theme.json` and `check` holds its own colours to it; every command fails through one path;
  the reader refuses what the schema refuses, held by a test over such files. A second read, of a sibling tool, found a spec could name any file as its brand:
  the path is now relative, and the file a regular one of at most 1 MB. `make check`: 79 unit
  tests, four examples built and checked (seen passing, macOS, Python 3.11). The version moves to 0.3.0.
- Not verified: any mail client other than the report in the README. The branded example has not been sent to one.

## 10. Prerequisites and decisions

- Python 3.9 or later and Pillow 10.1 or later. Chrome or Chromium only for `preview`.
- Settled: Python, because the drawing is Pillow; no sending; MIT licence; fictional example data.
- Open: whether to bundle an open headline font, and which further layouts come first.
