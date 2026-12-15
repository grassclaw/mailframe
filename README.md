# mailframe

<p align="center">
  <img src="./examples/checkin/out/images/hero.gif" width="600" alt="A mail hero: a faint grid and rings on a dark field, a dial, and a small cube that hops, shimmers and sparkles above the words IT'S BEEN A WHILE">
</p>

That is the top of an email, not a web page. `mailframe` builds HTML mail that looks like the product
that sent it, with a mark that moves, and that still arrives whole in a real inbox.

<p align="center">
  <img src="./examples/checkin/out/preview.png" width="820" alt="The example mail at desktop width and at phone width">
</p>

The mail comes from one JSON file, [`examples/checkin/mail.json`](./examples/checkin/mail.json), and `build`. The picture of it comes from `preview`.

## Quick start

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

## Why mail needs its own tool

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

## How the hero stays small

The example hero is 1200 x 472 pixels (600 x 236 points at 2x), 26 frames and a 6.9 second loop. Built on macOS with
Impact as the headline font it is 190,562 bytes; another headline font gives a slightly different size.

- One palette is shared by every frame, so nothing flickers.
- Only the 132-point square around the mark changes. Later frames are stored as that rectangle alone.
- The grid, rings, dial, label and headline are drawn once.

The mark hops twice, a band of light crosses it, two stars wink at its corner, and it rests for four seconds.

## What has been seen to work

| Client | State |
|---|---|
| Gmail | Reported. A mail of this same construction, with a 186 KB animated hero embedded in the message, arrived and animated in a Gmail inbox, by its reader's account, December 2026. |
| Chrome at 660 px and 375 px | Seen. This is what `preview` renders, and what the picture above shows. |
| Apple Mail, Outlook, Yahoo, others | Not tested. |
| Dark mode recolouring in any client | Not tested. |
| A client with no CSS gradients | Not tested. By design the cards sit on the flat field colour with a straight edge into the paper. |

If you test a client, open an issue or a pull request with a screenshot and this table gets a row.

## The spec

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

- `mark` is a preset (`cube`, `prism`) or your own list of polygons on a 100-unit box. Use your project's own mark.
- `cards` takes up to three. `tone` is `neutral`, `warn` or `ok`.
- `panel.button.href` starts with `https://`, `http://` or `mailto:`.
- `theme` overrides any colour in [`mailframe/render.py`](./mailframe/render.py). A misspelled key is an error.
- `fonts` may name `headline` and `label` font files. Without it the first suitable system font is used, so the headline looks different from one machine to the next.

## Agent skill

[`SKILL.md`](./SKILL.md) is a standard agent skill. Clone this repository into your agent's skills
directory and ask it for a product mail. The skill carries the rules above and the order of work:
build, check, preview, send to yourself, then send.

## Limits

- One layout: top bar, hero, one line, up to three cards, one panel, one note, footer.
- `mailframe` does not send mail. It writes the HTML and the `.eml`.
- The headline is drawn with a system font unless you name one.
- Left-to-right text only in the hero.

## Development

`make check` runs the unit tests, then builds and checks the example. The design and what remains
unproven are in [`docs/DESIGN.md`](./docs/DESIGN.md). See [`CONTRIBUTING.md`](./CONTRIBUTING.md).

MIT licensed.
