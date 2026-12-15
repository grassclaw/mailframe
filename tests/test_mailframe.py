import email
import json
import os
import tempfile
import unittest
from email import policy

from PIL import Image

from mailframe import art, check, eml, render
from mailframe.__main__ import build

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "..", "examples", "checkin", "mail.json")


def spec():
    with open(SPEC, encoding="utf-8") as f:
        return json.load(f)


class Contrast(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(check.contrast("#000000", "#ffffff"), 21.0, places=1)

    def test_same_colour_is_1_in_every_view(self):
        for view in [None] + sorted(check.CVD):
            self.assertAlmostEqual(check.contrast("#777777", "#777777", view), 1.0, places=3)

    def test_red_on_green_fails_for_colour_blind_readers_only(self):
        # A pair that passes on luminance for nobody: the check must not report it as readable.
        self.assertLess(check.contrast("#d00000", "#008000", "deuteranopia"), check.MIN_CONTRAST)

    def test_a_theme_colour_too_close_to_its_background_is_an_error(self):
        s = spec()
        s["theme"] = {"ink_muted": "#e9e4de"}
        with tempfile.TemporaryDirectory() as out:
            build(s, out)
            errors, _warnings, _rows = check.check(s, out)
        self.assertTrue(any("panel aside" in e for e in errors), errors)


class Built(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.out = cls.tmp.name
        cls.stats = build(spec(), cls.out)
        with open(os.path.join(cls.out, "index.html"), encoding="utf-8") as f:
            cls.page = f.read()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_hero_is_an_animation_of_the_stated_size(self):
        with Image.open(os.path.join(self.out, "images", "hero.gif")) as im:
            self.assertEqual(im.size, (art.W * art.D, art.HERO_H * art.D))
            self.assertEqual(im.n_frames, self.stats["frames"])
            self.assertGreater(im.n_frames, 20)
            total = 0
            for i in range(im.n_frames):
                im.seek(i)
                total += im.info["duration"]
            self.assertEqual(total, sum(ms for ms, _pose in art.timeline()))
            self.assertEqual(im.info.get("loop"), 0)

    def test_first_frame_is_the_mark_at_rest(self):
        # A client that shows no animation shows frame 0, so frame 0 must equal the last, resting frame.
        with Image.open(os.path.join(self.out, "images", "hero.gif")) as im:
            first = im.convert("RGB").copy()
            im.seek(im.n_frames - 1)
            last = im.convert("RGB")
            self.assertEqual(first.tobytes(), last.tobytes())

    def test_the_mark_moves(self):
        with Image.open(os.path.join(self.out, "images", "hero.gif")) as im:
            first = im.convert("RGB").copy()
            im.seek(3)
            self.assertNotEqual(first.tobytes(), im.convert("RGB").tobytes())

    def test_every_frame_past_the_mark_square_is_untouched(self):
        # Only the square around the mark may change; that is what keeps later frames small.
        # Paint the square black in every frame: what is left must be identical on all four sides of it.
        half = art.BOX // 2
        square = ((art.CX - half) * art.D, (art.CY - half) * art.D, (art.CX + half) * art.D, (art.CY + half) * art.D)

        def outside(frame):
            rgb = frame.convert("RGB")
            rgb.paste((0, 0, 0), square)
            return rgb.tobytes()

        with Image.open(os.path.join(self.out, "images", "hero.gif")) as im:
            ref = outside(im)
            for i in range(1, im.n_frames):
                im.seek(i)
                self.assertEqual(outside(im), ref, "frame %d" % i)

    def test_the_square_is_the_only_part_that_ever_changes(self):
        # The other half of the claim: inside the square, some frame does differ.
        half = art.BOX // 2
        square = ((art.CX - half) * art.D, (art.CY - half) * art.D, (art.CX + half) * art.D, (art.CY + half) * art.D)
        with Image.open(os.path.join(self.out, "images", "hero.gif")) as im:
            ref = im.convert("RGB").crop(square).tobytes()
            im.seek(3)
            self.assertNotEqual(im.convert("RGB").crop(square).tobytes(), ref)

    def test_no_background_images_scripts_or_style_blocks(self):
        self.assertNotIn("url(", self.page)
        for tag in ("<script", "<style", "<link"):
            self.assertNotIn(tag, self.page)

    def test_placeholders_are_filled_from_the_spec_data(self):
        self.assertNotRegex(self.page, r"\{\{")
        self.assertIn("Hey Sam :)", self.page)

    def test_text_is_escaped(self):
        s = spec()
        s["panel"]["heading"] = "<b>5 > 3</b>"
        self.assertIn("&lt;b&gt;5 &gt; 3&lt;/b&gt;", render.build_html(s))

    def test_check_passes_on_the_example(self):
        errors, warnings, _rows = check.check(spec(), self.out)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_check_reports_a_missing_image(self):
        with tempfile.TemporaryDirectory() as out:
            build(spec(), out)
            os.remove(os.path.join(out, "images", "mark.png"))
            errors, _w, _r = check.check(spec(), out)
        self.assertTrue(any("image missing: images/mark.png" in e for e in errors), errors)

    def test_eml_embeds_every_image_the_html_names(self):
        msg = eml.message(self.out, "a@example.com", "b@example.com", "s")
        self.assertTrue(msg["Date"] and msg["Message-ID"])
        parsed = email.message_from_bytes(bytes(msg), policy=policy.default)
        body = parsed.get_body(preferencelist=("html",)).get_content()
        self.assertNotIn('src="images/', body)
        cids = {p["Content-ID"].strip("<>") for p in parsed.walk() if p.get_content_maintype() == "image"}
        self.assertEqual(len(cids), 2)
        for cid in cids:
            self.assertIn("cid:" + cid, body)
        self.assertIn("Sign in to Northlight", parsed.get_body(preferencelist=("plain",)).get_content())


class Refusals(unittest.TestCase):
    """Each thing check must refuse, broken on purpose in an otherwise good build."""

    def broken(self, change):
        s = spec()
        with tempfile.TemporaryDirectory() as out:
            build(s, out)
            path = os.path.join(out, "index.html")
            with open(path, encoding="utf-8") as f:
                page = f.read()
            changed = change(page)
            self.assertNotEqual(changed, page, "the breakage did not apply")
            with open(path, "w", encoding="utf-8") as f:
                f.write(changed)
            return check.check(s, out)

    def assert_error(self, change, words):
        errors, _warnings, _rows = self.broken(change)
        self.assertTrue(any(words in e for e in errors), errors)

    def test_css_background_image(self):
        self.assert_error(lambda p: p.replace('style="margin:0;', "style=\"background-image:url('images/x.png');margin:0;", 1), "background image")

    def test_background_attribute(self):
        self.assert_error(lambda p: p.replace('<td align="center" bgcolor', '<td background="images/x.png" align="center" bgcolor', 1), "background image")

    def test_script(self):
        self.assert_error(lambda p: p + "<script>1</script>", "script, style block")

    def test_style_block(self):
        self.assert_error(lambda p: p + "<style>p{}</style>", "script, style block")

    def test_html_past_the_clip_size(self):
        self.assert_error(lambda p: p + "<!--" + "x" * check.HTML_LIMIT + "-->", "may clip")

    def test_missing_charset_line(self):
        self.assert_error(lambda p: p.replace('<meta charset="utf-8">', "", 1), "charset")

    def test_image_without_alt(self):
        self.assert_error(lambda p: p.replace(' alt=""', "", 1), "without alt")

    def test_the_words_url_in_visible_text_are_not_a_background_image(self):
        errors, _w, _r = self.broken(lambda p: p.replace("Hey Sam :)", "Hey Sam, see url(here) :)", 1))
        self.assertEqual(errors, [])

    def test_unfilled_placeholder_is_a_warning(self):
        _errors, warnings, _rows = self.broken(lambda p: p.replace("Hey Sam :)", "Hey {{name}} :)", 1))
        self.assertTrue(any("placeholders not filled: name" in w for w in warnings), warnings)

    def test_missing_preheader_is_a_warning(self):
        s = spec()
        del s["preheader"]
        with tempfile.TemporaryDirectory() as out:
            build(s, out)
            _errors, warnings, _rows = check.check(s, out)
        self.assertTrue(any("no preheader" in w for w in warnings), warnings)


class Specs(unittest.TestCase):
    def refused(self, change, words):
        s = spec()
        change(s)
        with tempfile.TemporaryDirectory() as out:
            with self.assertRaises(ValueError) as caught:
                build(s, out)
            self.assertIn(words, str(caught.exception))
            self.assertFalse(os.path.exists(os.path.join(out, "images", "hero.gif")), "drew before refusing")

    def test_unknown_tone(self):
        self.refused(lambda s: s["cards"][0].update(tone="danger"), "cards[0].tone")

    def test_short_colour(self):
        self.refused(lambda s: s.update(theme={"paper": "#fff"}), "theme.paper")

    def test_colour_that_is_markup(self):
        self.refused(lambda s: s.update(theme={"outer": '#fff"><script>'}), "theme.outer")

    def test_four_cards(self):
        self.refused(lambda s: s["cards"].append({"label": "x", "value": "y"}), "three at most")

    def test_script_link(self):
        self.refused(lambda s: s["panel"]["button"].update(href="javascript:alert(1)"), "href")

    def test_a_number_as_a_value_is_drawn_as_text(self):
        s = spec()
        s["cards"][0]["value"] = 14
        self.assertIn(">14</div>", render.build_html(s))

    def test_a_link_keeps_its_apostrophe(self):
        s = spec()
        s["panel"]["button"]["href"] = "https://example.com/o'brien?a=1&b=2"
        self.assertIn('href="https://example.com/o&#x27;brien?a=1&amp;b=2"', render.build_html(s))

    def test_parts_without_optional_sections_still_build(self):
        s = {"topbar": {"wordmark": "N"}, "hero": {"headline": "Hi"}}
        with tempfile.TemporaryDirectory() as out:
            build(s, out)
            errors, _w, _r = check.check(s, out)
        self.assertEqual(errors, [])

    def test_data_given_at_build_reaches_the_html_and_the_text_alike(self):
        with tempfile.TemporaryDirectory() as out:
            build(spec(), out, {"name": "Robin"})
            msg = eml.message(out, "a@example.com", "b@example.com", "s")
            parsed = email.message_from_bytes(bytes(msg), policy=policy.default)
            self.assertIn("Hey Robin :)", parsed.get_body(preferencelist=("html",)).get_content())
            self.assertIn("Hey Robin :)", parsed.get_body(preferencelist=("plain",)).get_content())


class Marks(unittest.TestCase):
    def test_unknown_preset_is_refused(self):
        with self.assertRaises(ValueError):
            art.resolve_mark("no-such-mark")

    def test_unknown_theme_key_is_refused(self):
        with self.assertRaises(ValueError):
            render.theme_of({"theme": {"feild": "#000000"}})


if __name__ == "__main__":
    unittest.main()
