---
name: mailframe
description: Build a product email that looks like the product and survives real mail clients - an animated hero drawn as one small GIF, cards, one ask, with contrast checked for colour-blind readers. Use when asked for a system, account, onboarding or announcement email in HTML.
---

# mailframe

Use this skill when someone wants an HTML email that carries a product's own look. It is not for
plain personal mail.

## Order of work

1. **Find the product's real look first.** Read its stylesheet, tokens or site. Take the field colour,
   the accent, the paper colour, the text colours and the mark from there. Do not invent a brand, and
   do not copy another product's logo. If the product has a brand file (`brand.schema.json`), name it
   under `"brand"` in the spec or pass `--brand`, and set a `theme` key only where the check asks for one.
2. **Write the spec.** Copy `examples/welcome/mail.json`; `mail.schema.json` lists every key it may
   hold. One mail has one ask: one panel, one button.
   Cards hold facts the reader can check (a date, a count, a deadline), three at most.
   Pick the hero's `scene` (`tide` or `banner`) and the `edge` under the cards (`straight` or `arc`) to suit the product.
3. **Build.** `python3 -m mailframe build spec.json --out out`
4. **Check.** `python3 -m mailframe check spec.json --out out`, with the same `--brand` the build had if it had one.
   A failed check is fixed, not explained away.
   Put `--json` before the command when a program reads the result.
5. **Look.** `python3 -m mailframe preview --out out`, then open `out/index.html` in a browser for the
   person who asked. A picture you took is your own check; it is not their review.
6. **Send to yourself.** `python3 -m mailframe eml --out out --from ... --to ... --subject ...`, then send that one message to your own inbox
   and read it on a computer and on a phone. A browser is not a mail client.
7. **Send to readers only after the person who asked has said yes to the mail they saw.**

## Rules the mail must keep

- Every image is an `<img>`. Never a CSS or attribute background image: senders do not embed them.
- No `<style>` block, no script, no web font. Styles go on the element.
- The animated hero's first frame is the still frame. Say so if someone asks what a client that plays
  no animation will show.
- Text contrast is 4.5:1 or better for normal vision, protanopia, deuteranopia and tritanopia.
- Never state a deadline, an expiry or a consequence that nothing will carry out. Ask what happens on the date.
- Say what the reader must do, once, in plain words. No "exciting", no "we are thrilled".
- A claim that a mail client works says how you know: seen, documented, or not tested.

## Writing the words

- The headline is short enough to stay large: four words is a good length.
- The line under the hero names the reader and the one fact that explains the mail.
- The footer says why the reader got this mail.
- The preheader is the sentence you want beside the subject in the inbox.

## When it goes wrong

| What you see | Cause | Fix |
|---|---|---|
| A pattern or texture is missing in the inbox | It was a background image | Draw it into the hero image |
| The mail is wider than the phone | A `nowrap` run is wider than the screen | Let it wrap, or make the pieces inline blocks |
| The headline is small | It is too long and was shrunk to fit | Cut words |
| The headline looks different on another machine | A different system font was found | Name a font file under `fonts.headline` |
