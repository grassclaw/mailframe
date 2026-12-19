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

<p align="center"><img src="./examples/checkin/out/images/hero.gif" width="600" alt="A mail hero: a faint grid and rings on a dark field, a dial, and a small cube that hops, shimmers and sparkles above the words IT'S BEEN A WHILE"></p>

That is the top of an email, not a web page. `mailframe` builds HTML mail that looks like the product
that sent it, with a mark that moves, and that still arrives whole in a real inbox.

<p align="center"><img src="./examples/checkin/out/preview.png" width="820" alt="The example mail at desktop width and at phone width"></p>

The mail comes from one JSON file, [`examples/checkin/mail.json`](./examples/checkin/mail.json), and `build`. The picture of it comes from `preview`.

A second spec, [`examples/export/mail.json`](./examples/export/mail.json), gives the same layout to another product: its own
colours, the `prism` mark and a card in the `ok` tone.

<p align="center"><img src="./examples/export/out/preview.png" width="820" alt="A second example mail at desktop width and at phone width: a dark teal field, a green prism mark and the headline YOUR FILES ARE READY"></p>

<!-- markframe:block:sec-quick-start:start -->
<a id="quick-start"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-quick-start.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-quick-start-light.svg"/><img src="./brand/readme/section-sec-quick-start.svg" width="100%" alt="01 -- Quick start"/></picture>
</p>
<!-- markframe:block:sec-quick-start:end -->

```sh
git clone https://github.com/grassclaw/mailframe && cd mailframe
python3 -m pip install "pillow>=10.1"

python3 -m mailframe build   examples/checkin/mail.json --out out   # draw the hero, write out/index.html
python3 -m mailframe check   examples/checkin/mail.json --out out   # contrast, size, images, structure
python3 -m mailframe preview --out out                              # out/preview.png (needs Chrome or Chromium)
python3 -m mailframe eml     --out out --from "Northlight <hello@example.com>" --to you@example.com --subject "It's been a while"
```

`eml` packs what `build` wrote into `out/mail.eml`: the HTML, the same words as plain text, and the
images embedded. Open it in a mail program to look at it, or hand it to the sender you already use.
Send it to yourself before you send it to anyone else.

Fill `{{placeholders}}` per reader at build time with `build --data name=Sam --data days_left=14`, or from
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
| No background images | Same reason. The one curve is a CSS gradient with a flat colour behind it. | `check` |
| No `<style>` block, script or stylesheet link | Clients strip them. Every style is on its element. | `check` |
| Text contrast is at least 4.5:1 for four kinds of colour vision | Normal, protanopia, deuteranopia and tritanopia. Some of your readers are colour-blind. | `check` |
| The HTML stays under 102 KB | Past about that size Gmail clips a message. The example's HTML is 5,794 bytes. | `check` |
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

The example hero is 1200 x 472 pixels (600 x 236 points at 2x), 26 frames and a 6.9 second loop. Built on macOS with
Impact as the headline font it is 190,562 bytes; another headline font gives a slightly different size.

- One palette is shared by every frame, so nothing flickers.
- Only the 132-point square around the mark changes. Later frames are stored as that rectangle alone.
- The grid, rings, dial, label and headline are drawn once.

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
| Chrome at 660 px and 375 px | Seen. This is what `preview` renders, and what the two pictures at the top show. |
| Apple Mail, Outlook, Yahoo, others | Not tested. |
| Dark mode recolouring in any client | Not tested. |
| A client with no CSS gradients | Not tested. By design the cards sit on the flat field colour with a straight edge into the paper. |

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
  "topbar":  { "wordmark": "Northlight", "initials": "{{initials}}" },
  "hero":    { "eyebrow": "Account check-in", "headline": "It's been a while", "mark": "cube" },
  "line":    { "lead": "Hey {{name}} :)", "text": "One sentence under the hero." },
  "cards":   [ { "label": "Last seen", "value": "17 Aug" }, { "label": "Access expires in", "value": "14 days", "tone": "warn" } ],
  "panel":   { "heading": "The one ask", "body": "Why.", "button": { "label": "Sign in", "href": "https://example.com" }, "aside": ["as {{email}}"] },
  "note":    { "lead": "Need help?", "text": "Reply to this email." },
  "footer":  "Why the reader got this.",
  "theme":   { "field": "#170f22", "accent": "#ffb86b" },
  "data":    { "name": "Sam" }
}
```

[`mail.schema.json`](./mail.schema.json) describes every key. [`examples/checkin/mail.json`](./examples/checkin/mail.json) names it under
`"$schema"`, which is how an editor that reads JSON Schema finds it. The schema refuses any key it does not know.
`build` is looser: it refuses an unknown theme key, a colour that is not `#rrggbb`, a fourth card, an unknown tone,
an unknown mark and a button link that is not http, https or mailto, and ignores other keys it does not read.

- `mark` is a preset (`cube`, `prism`) or your own list of polygons on a 100-unit box. Use your project's own mark.
- `cards` takes up to three. `tone` is `neutral`, `warn` or `ok`.
- `panel.button.href` starts with `https://`, `http://` or `mailto:`.
- `theme` overrides any colour in [`mailframe/render.py`](./mailframe/render.py). A misspelled key is an error.
- `fonts` may name `headline` and `label` font files. Without it the first suitable system font is used, so the headline looks different from one machine to the next.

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

- One layout: top bar, hero, one line, up to three cards, one panel, one note, footer.
- `mailframe` does not send mail. It writes the HTML and the `.eml`.
- The headline is drawn with a system font unless you name one.
- Left-to-right text only in the hero.

<!-- markframe:block:sec-development:start -->
<a id="development"></a>
<p align="center">
  <picture><source media="(prefers-color-scheme: dark)" srcset="./brand/readme/section-sec-development.svg"/><source media="(prefers-color-scheme: light)" srcset="./brand/readme/section-sec-development-light.svg"/><img src="./brand/readme/section-sec-development.svg" width="100%" alt="08 -- Development"/></picture>
</p>
<!-- markframe:block:sec-development:end -->

`make check` runs the unit tests, builds and checks the two examples, and compares the project page's
copies of the mail HTML with that build. The design and what remains
unproven are in [`docs/DESIGN.md`](./docs/DESIGN.md). See [`CONTRIBUTING.md`](./CONTRIBUTING.md).

The project page, with both examples shown live, is at [grassclaw.github.io/mailframe](https://grassclaw.github.io/mailframe/).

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
