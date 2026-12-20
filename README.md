<!-- markframe:start -->
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/hero.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/hero-light.svg"/><img src="./brand/readme/hero.svg" width="100%" alt="mailframe: email that looks like the product that sent it"/></picture>
</p>

<p align="center">
  <a href="#quick-start"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/nav-quick-start.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/nav-quick-start-light.svg"/><img src="./brand/readme/nav-quick-start.svg" alt="Quick start"/></picture></a>&nbsp;
  <a href="#why-mail-needs-its-own-tool"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/nav-the-rules.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/nav-the-rules-light.svg"/><img src="./brand/readme/nav-the-rules.svg" alt="The rules"/></picture></a>&nbsp;
  <a href="#what-has-been-seen-to-work"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/nav-clients.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/nav-clients-light.svg"/><img src="./brand/readme/nav-clients.svg" alt="Clients"/></picture></a>&nbsp;
  <a href="#the-spec"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/nav-the-spec.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/nav-the-spec-light.svg"/><img src="./brand/readme/nav-the-spec.svg" alt="The spec"/></picture></a>&nbsp;
  <a href="./SKILL.md"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/nav-agent-skill.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/nav-agent-skill-light.svg"/><img src="./brand/readme/nav-agent-skill.svg" alt="Agent skill"/></picture></a>
</p>

<p align="center">
  <a href="./SKILL.md"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/card-skill.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/card-skill-light.svg"/><img src="./brand/readme/card-skill.svg" width="48.8%" alt="Ask your agent for a product mail"/></picture></a>&nbsp;
  <a href="./docs/DESIGN.md"><picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/card-design.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/card-design-light.svg"/><img src="./brand/readme/card-design.svg" width="48.8%" alt="What is proven and what is not"/></picture></a>
</p>

---
<!-- markframe:end -->

<p align="center"><img src="./examples/welcome/out/images/hero.gif" width="600" alt="A mail hero: lines of swell across a dark field, and a small cube that hops, shimmers and sparkles above the words Your notebook is ready"></p>

That is the top of an email, not a web page. `mailframe` builds HTML mail that looks like the product
that sent it, with a mark that moves, and that still arrives whole in a real inbox.

<p align="center"><img src="./examples/welcome/out/preview.png" width="820" alt="The welcome example at desktop width and at phone width"></p>

The mail comes from one JSON file, [`examples/welcome/mail.json`](./examples/welcome/mail.json), and `build`. The picture of it comes from `preview`.

Two more specs give the same code to other made-up products. [`examples/release/mail.json`](./examples/release/mail.json)
uses the `banner` scene and a mark in its own colours.
[`examples/export/mail.json`](./examples/export/mail.json) uses the `prism` mark, a card in the `ok` tone and an arched edge under the cards.

<p align="center"><img src="./examples/release/out/preview.png" width="820" alt="The release-note example at desktop width and at phone width: an indigo field of dots, a kite mark at the left and the headline Sync, twice as fast beside it"></p>

<p align="center"><img src="./examples/export/out/preview.png" width="820" alt="The export example at desktop width and at phone width: a dark teal field, a green prism mark and the headline Your files are ready"></p>

<!-- markframe:block:sec-quick-start:start -->
<a id="quick-start"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-quick-start.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-quick-start-light.svg"/><img src="./brand/readme/section-sec-quick-start.svg" width="100%" alt="01 -- Quick start"/></picture>
</p>
<!-- markframe:block:sec-quick-start:end -->

```sh
git clone https://github.com/grassclaw/mailframe && cd mailframe
python3 -m pip install "pillow>=10.1"

python3 -m mailframe build   examples/welcome/mail.json --out out   # draw the hero, write out/index.html
python3 -m mailframe check   examples/welcome/mail.json --out out   # contrast, size, images, structure
python3 -m mailframe preview --out out                              # out/preview.png (needs Chrome or Chromium)
python3 -m mailframe eml     --out out --from "Hearthlog <hello@example.com>" --to you@example.com --subject "Your notebook is ready"
```

`eml` packs what `build` wrote into `out/mail.eml`: the HTML, the same words as plain text, and the
images embedded. Open it in a mail program to look at it, or hand it to the sender you already use.
Send it to yourself before you send it to anyone else.

Fill `{{placeholders}}` per reader at build time with `build --data name=Sam --data notes=3`, or from
the `data` block in the spec. Build once per reader, then `eml` once per reader.

<!-- markframe:block:sec-why-mail-needs-its-own-tool:start -->
<a id="why-mail-needs-its-own-tool"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-why-mail-needs-its-own-tool.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-why-mail-needs-its-own-tool-light.svg"/><img src="./brand/readme/section-sec-why-mail-needs-its-own-tool.svg" width="100%" alt="02 -- Why mail needs its own tool"/></picture>
</p>
<!-- markframe:block:sec-why-mail-needs-its-own-tool:end -->

A mail client is not a browser. These are the rules the generator keeps. `check` refuses a built mail
that breaks the ones it can read from the output; the rest are held by the generator and its tests.

| Rule | Why | Held by |
|---|---|---|
| Every image is an `<img>`, present, with `alt` | Senders embed `<img>` files. An image named only in CSS is not embedded, so it goes missing. | `check` |
| No background images | Same reason. The edge under the cards is a CSS gradient with a flat colour behind it. | `check` |
| No `<style>` block, script or stylesheet link | Clients strip them. Every style is on its element. | `check` |
| Text contrast is at least 4.5:1 for four kinds of colour vision | Normal, protanopia, deuteranopia and tritanopia. Some of your readers are colour-blind. | `check` |
| The HTML stays under 102 KB | Past about that size Gmail clips a message. The welcome example's HTML is 5,729 bytes. | `check` |
| The animation is one GIF, and its first frame is the still | A client that plays no animation shows frame one. | tests |
| Only the square around the mark changes between frames | That is what keeps the file small. | tests |
| The hero fades to a flat colour at its foot | The live HTML under it can then sit on a plain background and the join does not show. | generator |
| The button and the lines beside it are inline blocks | They sit side by side on a wide screen and stack on a phone with no media query. The cards are table cells and stay side by side. | generator |

<!-- markframe:block:sec-how-the-hero-stays-small:start -->
<a id="how-the-hero-stays-small"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-how-the-hero-stays-small.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-how-the-hero-stays-small-light.svg"/><img src="./brand/readme/section-sec-how-the-hero-stays-small.svg" width="100%" alt="03 -- How the hero stays small"/></picture>
</p>
<!-- markframe:block:sec-how-the-hero-stays-small:end -->

The welcome example's hero is 1200 x 472 pixels (600 x 236 points at 2x), 26 frames and a 6.9 second loop. Built on macOS
with Arial Bold as the headline font it is 145,744 bytes; another headline font gives a slightly different size.

- One palette is shared by every frame, so nothing flickers.
- Only the 132-point square around the mark changes. Later frames are stored as that rectangle alone.
- The field, its pattern, the label and the headline are drawn once.

The mark hops twice, a band of light crosses it, two stars wink at its corner, and it rests for four seconds.

<!-- markframe:block:sec-what-has-been-seen-to-work:start -->
<a id="what-has-been-seen-to-work"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-what-has-been-seen-to-work.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-what-has-been-seen-to-work-light.svg"/><img src="./brand/readme/section-sec-what-has-been-seen-to-work.svg" width="100%" alt="04 -- What has been seen to work"/></picture>
</p>
<!-- markframe:block:sec-what-has-been-seen-to-work:end -->

| Client | State |
|---|---|
| Gmail | Reported. A mail of this same construction, with a 186 KB animated hero embedded in the message, arrived and animated in a Gmail inbox, by its reader's account, December 2026. |
| Chrome at 660 px and 375 px | Seen. This is what `preview` renders, and what the pictures at the top show. |
| Apple Mail, Outlook, Yahoo, others | Not tested. |
| Dark mode recolouring in any client | Not tested. |
| A client with no CSS gradients | Not tested. By design the cards sit wholly on the flat field colour. |

If you test a client, open an issue or a pull request with a screenshot and this table gets a row.

<!-- markframe:block:sec-the-spec:start -->
<a id="the-spec"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-the-spec.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-the-spec-light.svg"/><img src="./brand/readme/section-sec-the-spec.svg" width="100%" alt="05 -- The spec"/></picture>
</p>
<!-- markframe:block:sec-the-spec:end -->

```json
{
  "preheader": "The inbox preview line.",
  "topbar":  { "wordmark": "Hearthlog", "initials": "{{initials}}" },
  "hero":    { "eyebrow": "Welcome", "headline": "Your notebook is ready", "mark": "cube", "scene": "tide" },
  "line":    { "lead": "Hi {{name}},", "text": "One sentence under the hero." },
  "cards":   [ { "label": "Notes so far", "value": "3" }, { "label": "Backup", "value": "Not set up", "tone": "warn" } ],
  "panel":   { "heading": "The one ask", "body": "Why.", "button": { "label": "Set up the backup", "href": "https://example.com" }, "aside": ["as {{email}}"] },
  "note":    { "lead": "Not you?", "text": "Reply to this email." },
  "footer":  "Why the reader got this.",
  "edge":    "straight",
  "theme":   { "field": "#170f22", "accent": "#ffb86b" },
  "data":    { "name": "Sam" }
}
```

[`mail.schema.json`](./mail.schema.json) describes every key. [`examples/welcome/mail.json`](./examples/welcome/mail.json) names it under
`"$schema"`, which is how an editor that reads JSON Schema finds it. The schema refuses any key it does not know.
`build` is looser: it refuses an unknown theme key, a colour that is not `#rrggbb`, a fourth card, an unknown tone,
an unknown mark, scene or edge, a button link that is not http, https or mailto and a brand file it cannot read, and ignores other keys it does not read.

- `scene` lays out the hero: `tide` puts the mark in the middle over lines of swell with the words under it; `banner` puts the mark at the left over a field of dots with the words beside it.
- `mark` is a preset (`cube`, `kite`, `prism`) or your own list of polygons on a 100-unit box. A polygon's `fill` is `accent`, `light`, `dark` or a colour of its own such as `#3366cc`. Use your project's own mark.
- `edge` is the line under the cards where the field meets the paper: `straight` (the default) or `arc`. `scene` defaults to `tide`.
- `cards` takes up to three. `tone` is `neutral`, `warn` or `ok`.
- `panel.button.href` starts with `https://`, `http://` or `mailto:`.
- `theme` overrides any colour in [`mailframe/render.py`](./mailframe/render.py). A misspelled key is an error.
- `fonts` may name `headline` and `label` font files. Without it the first suitable system font is used, so the headline looks different from one machine to the next.
- `brand` names a brand file, described next.

### One brand file

A brand file holds a brand once: its name, four colours (`primary`, `ink`, `paper` and an optional `secondary`), its mark,
its fonts and its voice. [`brand.schema.json`](./brand.schema.json) describes it, and
[`examples/branded`](./examples/branded) is a mail whose spec sets no colour of its own.

```sh
python3 -m mailframe build examples/branded/mail.json --out out                    # the spec names its brand file
python3 -m mailframe build spec.json --brand brand.json --out out                  # or name one here; this one wins
python3 -m mailframe check spec.json --brand brand.json --out out                  # check it the way it was built
```

mailframe mixes its theme from the brand's colours, with black and white for the darkest bar and the lightest panel and
one fixed green for the `ok` tone. It draws the brand's `mark.shapes` when the spec names no mark, and takes the `display`
and `mono` (or `body`) font files for the hero. Whatever the spec sets itself wins over the brand.
`ink` must be darker than `paper`, and a key the brand file's schema does not know is refused.
The `brand` a spec names is a relative path from the spec's folder; it may point above that folder, since one brand file
serves several projects. A brand file is a regular file of at most 1 MB. An error about a brand file can quote the
value it refused, so build only specs you trust to name the file. A brand's colours are not excused from the contrast check: `check` judges the
mail they produce, and a failing pair is fixed with a `theme` key in the spec. mailframe does not read `mark.svg` or `voice`;
they are in the file for tools that do.

`build` writes the colours it drew with to `theme.json` beside the mail, last, so a build that fails leaves none. `check`
compares that file with the colours of the spec and brand it is given and fails when they differ. It does not read colours
out of the mail itself: with no `theme.json` in the folder it warns that nothing was compared and judges the spec's colours.

### Results a program can read

`--json`, given before the command, reports what happened as one JSON object: `tool`, `version`, `command`, `ok`, `outputs`
(absolute paths), `errors` and `warnings`, plus the hero's size after `build` and the contrast table after `check`.
A command that fails prints the same object with `ok` false and the fault in `errors`. The exit status is 0 when it
worked and 1 when it did not. Arguments the command line cannot read are the exception: they print a usage line and exit 2.

```sh
python3 -m mailframe --json build spec.json --out out
```

<!-- markframe:block:sec-agent-skill:start -->
<a id="agent-skill"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-agent-skill.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-agent-skill-light.svg"/><img src="./brand/readme/section-sec-agent-skill.svg" width="100%" alt="06 -- Agent skill"/></picture>
</p>
<!-- markframe:block:sec-agent-skill:end -->

[`SKILL.md`](./SKILL.md) is a standard agent skill. Clone this repository into your agent's skills
directory and ask it for a product mail. The skill carries the rules above and the order of work:
build, check, preview, send to yourself, then send.

<!-- markframe:block:sec-limits:start -->
<a id="limits"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-limits.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-limits-light.svg"/><img src="./brand/readme/section-sec-limits.svg" width="100%" alt="07 -- Limits"/></picture>
</p>
<!-- markframe:block:sec-limits:end -->

- One layout: top bar, hero, one line, up to three cards, one panel, one note, footer. The hero has two scenes and the edge two shapes.
- `mailframe` does not send mail. It writes the HTML and the `.eml`.
- The headline is drawn with a system font unless you name one.
- Left-to-right text only in the hero.

<!-- markframe:block:sec-development:start -->
<a id="development"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-development.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-development-light.svg"/><img src="./brand/readme/section-sec-development.svg" width="100%" alt="08 -- Development"/></picture>
</p>
<!-- markframe:block:sec-development:end -->

`make check` runs the unit tests, builds and checks the four examples, and compares the project page's
copies of the mail HTML with that build. The design and what remains
unproven are in [`docs/DESIGN.md`](./docs/DESIGN.md). See [`CONTRIBUTING.md`](./CONTRIBUTING.md).

The project page, with three of the examples shown live, is at [grassclaw.github.io/mailframe](https://grassclaw.github.io/mailframe/).

Sibling tools: [markframe](https://github.com/grassclaw/markframe) frames this README, and
[deckframe](https://github.com/grassclaw/deckframe) builds a presentation from Markdown or JSON as offline HTML,
editable PowerPoint and PDF.

MIT licensed.

<!-- markframe:footer:start -->
---

<div align="center">

<sub>Built with [markframe](https://github.com/grassclaw/markframe)</sub>

</div>
<!-- markframe:footer:end -->
