import email
import contextlib
import io
import json
import os
import re
import tempfile
import unittest
from email import policy

from PIL import Image

from mailframe import art, brand, check, eml, render
from mailframe.__main__ import build, load, main

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(HERE, "..", "examples", "welcome", "mail.json")
BANNER_SPEC = os.path.join(HERE, "..", "examples", "release", "mail.json")


def spec(path=SPEC):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def mark_square(scene):
    """The square of the hero that the mark's frames repaint, in image pixels."""
    cx, cy = art.mark_centre(scene)
    half = art.BOX // 2
    return ((cx - half) * art.D, (cy - half) * art.D, (cx + half) * art.D, (cy + half) * art.D)


def frames_outside(path, square):
    """Every frame with the square painted out. They must all be the same picture."""
    seen = []
    with Image.open(path) as im:
        for i in range(im.n_frames):
            im.seek(i)
            rgb = im.convert("RGB")
            rgb.paste((0, 0, 0), square)
            seen.append(rgb.tobytes())
    return seen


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
        seen = frames_outside(os.path.join(self.out, "images", "hero.gif"), mark_square("tide"))
        self.assertGreater(len(seen), 20)
        self.assertEqual(len(set(seen)), 1)

    def test_the_square_is_the_only_part_that_ever_changes(self):
        # The other half of the claim: inside the square, some frame does differ.
        square = mark_square("tide")
        with Image.open(os.path.join(self.out, "images", "hero.gif")) as im:
            ref = im.convert("RGB").crop(square).tobytes()
            im.seek(3)
            self.assertNotEqual(im.convert("RGB").crop(square).tobytes(), ref)

    def test_the_banner_scene_keeps_the_same_two_rules_around_its_own_square(self):
        # The banner scene puts the mark somewhere else, so its square is somewhere else too.
        self.assertNotEqual(mark_square("banner"), mark_square("tide"))
        with tempfile.TemporaryDirectory() as out:
            build(spec(BANNER_SPEC), out)
            path = os.path.join(out, "images", "hero.gif")
            seen = frames_outside(path, mark_square("banner"))
            self.assertGreater(len(seen), 20)
            self.assertEqual(len(set(seen)), 1)
            with Image.open(path) as im:
                ref = im.convert("RGB").crop(mark_square("banner")).tobytes()
                im.seek(3)
                self.assertNotEqual(im.convert("RGB").crop(mark_square("banner")).tobytes(), ref)
                im.seek(0)
                first = im.convert("RGB").tobytes()
                im.seek(im.n_frames - 1)
                self.assertEqual(first, im.convert("RGB").tobytes())

    def test_the_two_scenes_draw_different_heroes(self):
        theme = render.theme_of({})
        a = art.hero_background(theme, "Eyebrow", "Headline", scene="tide").tobytes()
        b = art.hero_background(theme, "Eyebrow", "Headline", scene="banner").tobytes()
        self.assertNotEqual(a, b)

    def test_the_edge_is_straight_unless_the_spec_asks_for_an_arc(self):
        s = spec()
        s.pop("edge", None)
        self.assertIn("linear-gradient(", render.build_html(s))
        self.assertNotIn("radial-gradient(", render.build_html(s))
        s["edge"] = "arc"
        self.assertIn("radial-gradient(", render.build_html(s))
        self.assertNotIn("linear-gradient(", render.build_html(s))

    def test_no_background_images_scripts_or_style_blocks(self):
        self.assertNotIn("url(", self.page)
        for tag in ("<script", "<style", "<link"):
            self.assertNotIn(tag, self.page)

    def test_placeholders_are_filled_from_the_spec_data(self):
        self.assertNotRegex(self.page, r"\{\{")
        self.assertIn("Hi Sam,", self.page)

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
        self.assertIn("Set up the backup", parsed.get_body(preferencelist=("plain",)).get_content())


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
        errors, _w, _r = self.broken(lambda p: p.replace("Hi Sam,", "Hi Sam, see url(here)", 1))
        self.assertEqual(errors, [])

    def test_unfilled_placeholder_is_a_warning(self):
        _errors, warnings, _rows = self.broken(lambda p: p.replace("Hi Sam,", "Hi {{name}},", 1))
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
            self.assertIn("Hi Robin,", parsed.get_body(preferencelist=("html",)).get_content())
            self.assertIn("Hi Robin,", parsed.get_body(preferencelist=("plain",)).get_content())


class Marks(unittest.TestCase):
    def test_unknown_preset_is_refused(self):
        with self.assertRaises(ValueError):
            art.resolve_mark("no-such-mark")

    def test_unknown_theme_key_is_refused(self):
        with self.assertRaises(ValueError):
            render.theme_of({"theme": {"feild": "#000000"}})


SCHEMA = os.path.join(HERE, "..", "mail.schema.json")
EXAMPLES = os.path.join(HERE, "..", "examples")
JSON_TYPES = {"object": dict, "array": list, "string": str, "number": (int, float)}
# Every keyword faults() reads, plus the ones that only describe. A keyword outside this set would be skipped.
KEYWORDS = {"$schema", "$id", "$defs", "$ref", "title", "description", "default", "type", "enum", "pattern", "minimum",
            "maximum", "minItems", "maxItems", "items", "properties", "required", "additionalProperties",
            "propertyNames", "oneOf"}


def faults(value, rule, root, where="spec"):
    """The ways value breaks rule, for the JSON Schema keywords mail.schema.json uses."""
    if "$ref" in rule:
        return faults(value, root["$defs"][rule["$ref"].rsplit("/", 1)[1]], root, where)
    if "oneOf" in rule:
        hits = [r for r in rule["oneOf"] if not faults(value, r, root, where)]
        return [] if len(hits) == 1 else ["%s: matches %d of the allowed forms" % (where, len(hits))]
    out = []
    kinds = rule.get("type")
    if kinds:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if isinstance(value, bool) or not any(isinstance(value, JSON_TYPES[k]) for k in kinds):
            return ["%s: not a %s" % (where, " or ".join(kinds))]
    if "enum" in rule and value not in rule["enum"]:
        out.append("%s: %r is not one of %s" % (where, value, rule["enum"]))
    if isinstance(value, str) and "pattern" in rule and not re.search(rule["pattern"], value):
        out.append("%s: %r does not match %s" % (where, value, rule["pattern"]))
    if isinstance(value, (int, float)) and not (rule.get("minimum", value) <= value <= rule.get("maximum", value)):
        out.append("%s: %r is out of range" % (where, value))
    if isinstance(value, list):
        if not rule.get("minItems", 0) <= len(value) <= rule.get("maxItems", len(value)):
            out.append("%s: %d items" % (where, len(value)))
        for i, item in enumerate(value):
            out += faults(item, rule.get("items", {}), root, "%s[%d]" % (where, i))
    if isinstance(value, dict):
        known = rule.get("properties", {})
        extra = rule.get("additionalProperties", True)
        for key in rule.get("required", []):
            if key not in value:
                out.append("%s: %s is missing" % (where, key))
        for key, item in value.items():
            if "propertyNames" in rule:
                out += faults(key, rule["propertyNames"], root, "%s key %r" % (where, key))
            if key in known:
                out += faults(item, known[key], root, "%s.%s" % (where, key))
            elif extra is False:
                out.append("%s: unknown key %s" % (where, key))
            elif isinstance(extra, dict):
                out += faults(item, extra, root, "%s.%s" % (where, key))
    return out


class Schema(unittest.TestCase):
    def setUp(self):
        with open(SCHEMA, encoding="utf-8") as f:
            self.schema = json.load(f)

    def test_the_schema_names_the_renderers_theme_keys_tones_and_marks(self):
        props = self.schema["properties"]
        self.assertEqual(set(props["theme"]["properties"]), set(render.THEME))
        self.assertEqual(self.schema["$defs"]["tone"]["enum"], list(render.TONES))
        self.assertEqual(props["hero"]["properties"]["mark"]["oneOf"][0]["enum"], sorted(art.MARKS))
        self.assertEqual(props["cards"]["maxItems"], 3)
        self.assertEqual(self.schema["$defs"]["scene"]["enum"], list(render.SCENES))
        self.assertEqual(set(render.SCENES), set(art.SCENES))
        self.assertEqual(self.schema["$defs"]["edge"]["enum"], list(render.EDGES))

    def test_a_shape_may_carry_a_colour_of_its_own(self):
        shape = {"points": [[10, 10], [90, 10], [50, 90]], "fill": "#3366cc"}
        s = dict(spec(), hero={"headline": "Hello", "mark": [shape]})
        self.assertEqual(faults(s, self.schema, self.schema), [])
        im = art.mark_layer([shape], (255, 0, 0), 200, 2.0, shadow=False, glow=False)
        self.assertEqual(im.getpixel((100, 80)), (0x33, 0x66, 0xcc, 255))
        bad = dict(spec(), hero={"headline": "Hello", "mark": [dict(shape, fill="blue")]})
        self.assertTrue(any("allowed forms" in f for f in faults(bad, self.schema, self.schema)))
        for fill in ("blue", "#12345", "#gggggg", "#12 456", "#+1+2+3", 5):
            with self.assertRaises(ValueError, msg=fill):
                art.resolve_mark([dict(shape, fill=fill)])
            self.assertNotEqual(faults(dict(spec(), hero={"mark": [dict(shape, fill=fill)]}), self.schema, self.schema), [])

    def test_a_shape_alpha_outside_0_to_1_is_refused_by_the_schema_and_the_build(self):
        shape = {"points": [[10, 10], [90, 10], [50, 90]], "fill": "light"}
        for alpha in (2, -1, "x", True):
            with self.assertRaises(ValueError, msg=alpha):
                art.resolve_mark([dict(shape, alpha=alpha)])
            self.assertNotEqual(faults(dict(spec(), hero={"mark": [dict(shape, alpha=alpha)]}), self.schema, self.schema), [])
        self.assertEqual(art.resolve_mark([dict(shape, alpha=0.5)])[0]["alpha"], 0.5)

    def test_every_preset_mark_draws_in_both_scenes(self):
        theme = render.theme_of({})
        for name in sorted(art.MARKS):
            for scene in render.SCENES:
                with tempfile.TemporaryDirectory() as out:
                    stats = art.hero_gif(theme, "Eyebrow", "Headline", name, os.path.join(out, "hero.gif"), scene=scene)
                    self.assertGreater(stats["frames"], 20, (name, scene))

    def test_an_unknown_scene_is_refused_by_the_art_module_too(self):
        with self.assertRaises(ValueError):
            art.mark_centre("spiral")

    def test_every_example_spec_fits_the_schema(self):
        names = sorted(n for n in os.listdir(EXAMPLES) if os.path.isfile(os.path.join(EXAMPLES, n, "mail.json")))
        self.assertTrue(names)
        for name in names:
            with open(os.path.join(EXAMPLES, name, "mail.json"), encoding="utf-8") as f:
                self.assertEqual(faults(json.load(f), self.schema, self.schema), [], name)

    def test_the_schema_and_the_build_both_refuse_these(self):
        for change, word in (({"theme": {"acent": "#ffb86b"}}, "unknown key acent"),
                             ({"theme": {"accent": "orange"}}, "does not match"),
                             ({"cards": [{}, {}, {}, {}]}, "4 items"),
                             ({"cards": [{"tone": "loud"}]}, "is not one of"),
                             ({"hero": {"mark": "sphere"}}, "allowed forms"),
                             ({"hero": {"scene": "spiral"}}, "is not one of"),
                             ({"edge": "wavy"}, "is not one of"),
                             ({"hero": {"mark": [{"points": [[0, 0], [1, 1]]}]}}, "allowed forms"),
                             ({"panel": {"button": {"label": "Go"}}}, "href is missing")):
            changed = dict(spec(), **change)
            found = faults(changed, self.schema, self.schema)
            self.assertTrue(any(word in f for f in found), (change, found))
            with tempfile.TemporaryDirectory() as out:
                with self.assertRaises(ValueError, msg=change):
                    build(changed, out)

    def test_the_schema_refuses_a_key_it_does_not_know(self):
        # The build ignores these; only the schema catches them.
        for change, word in (({"heading": "misplaced"}, "unknown key heading"),
                             ({"hero": {"headlin": "Hello"}}, "unknown key headlin"),
                             ({"cards": [{"lable": "Files"}]}, "unknown key lable")):
            found = faults(dict(spec(), **change), self.schema, self.schema)
            self.assertTrue(any(word in f for f in found), (change, found))

    def test_every_theme_key_in_the_schema_is_a_colour(self):
        for key, rule in self.schema["properties"]["theme"]["properties"].items():
            self.assertEqual(rule, {"type": "string", "pattern": render.COLOUR.pattern}, key)

    def test_the_schema_uses_only_keywords_the_test_validator_reads(self):
        used = set()

        def walk(node, is_rule):
            if isinstance(node, list):
                for item in node:
                    walk(item, is_rule)
            elif isinstance(node, dict):
                for key, item in node.items():
                    if is_rule:
                        used.add(key)
                    # The names under properties and $defs are spec keys, not keywords.
                    walk(item, not (is_rule and key in ("properties", "$defs")))

        walk(self.schema, True)
        self.assertEqual(used - KEYWORDS, set())

    def test_a_custom_mark_fits_the_schema(self):
        s = dict(spec(), hero={"headline": "Hello", "mark": art.MARKS["prism"]})
        self.assertEqual(faults(s, self.schema, self.schema), [])


BRAND_SCHEMA = os.path.join(HERE, "..", "brand.schema.json")
BRANDED = os.path.join(EXAMPLES, "branded")


def brand_doc():
    with open(os.path.join(BRANDED, "brand.json"), encoding="utf-8") as f:
        return json.load(f)


class Brand(unittest.TestCase):
    def setUp(self):
        with open(BRAND_SCHEMA, encoding="utf-8") as f:
            self.schema = json.load(f)

    def test_the_example_brand_fits_the_schema_and_the_reader(self):
        self.assertEqual(faults(brand_doc(), self.schema, self.schema), [])
        brand.validate(brand_doc())

    def test_the_brand_gives_every_theme_colour_and_nothing_else(self):
        theme = brand.theme(brand_doc())
        self.assertEqual(set(theme), set(render.THEME))
        for key, value in theme.items():
            self.assertRegex(value, render.COLOUR.pattern, key)

    def test_a_mail_with_no_theme_of_its_own_builds_and_passes_the_check(self):
        path = os.path.join(BRANDED, "mail.json")
        s = load(path)
        self.assertNotIn("theme", spec(path))
        self.assertEqual(s["theme"]["accent"], brand_doc()["colors"]["primary"])
        with tempfile.TemporaryDirectory() as out:
            build(s, out)
            errors, _, rows = check.check(s, out)
            self.assertEqual(errors, [])
            self.assertTrue(rows)

    def test_what_the_spec_sets_wins_over_the_brand(self):
        doc = brand_doc()
        s = brand.apply({"theme": {"accent": "#112233"}, "hero": {"mark": "prism"}}, doc)
        self.assertEqual(s["theme"]["accent"], "#112233")
        self.assertEqual(s["theme"]["field"], doc["colors"]["ink"])
        self.assertEqual(s["hero"]["mark"], "prism")

    def test_the_brands_mark_is_drawn_when_the_spec_names_none(self):
        doc = brand_doc()
        self.assertEqual(brand.apply({"hero": {"headline": "Hello"}}, doc)["hero"]["mark"], doc["mark"]["shapes"])
        self.assertNotIn("hero", brand.apply({}, dict(doc, mark={"svg": "mark.svg"})))

    def test_a_font_file_is_read_from_the_brands_folder(self):
        doc = dict(brand_doc(), fonts={"display": {"file": "fonts/Head.ttf"}, "body": {"file": "fonts/Body.ttf"}})
        fonts = brand.apply({}, doc, os.path.join("some", "where"))["fonts"]
        self.assertEqual(fonts, {"headline": os.path.join("some", "where", "fonts", "Head.ttf"),
                                 "label": os.path.join("some", "where", "fonts", "Body.ttf")})
        self.assertEqual(brand.apply({"fonts": {"headline": "mine.ttf"}}, doc, "x")["fonts"]["headline"], "mine.ttf")

    def test_the_schema_and_the_reader_both_refuse_these(self):
        base = brand_doc()
        for change, word in ((dict(base, brand=2), "is not one of"),
                             (dict(base, colors={"primary": "#f2b632", "ink": "#14212b"}), "paper is missing"),
                             (dict(base, colors=dict(base["colors"], primary="gold")), "does not match"),
                             (dict(base, colors=dict(base["colors"], tertiary="#000000")), "unknown key tertiary"),
                             (dict(base, colour="#000000"), "unknown key colour"),
                             (dict(base, mark={"shapes": [{"points": [[0, 0], [1, 1]]}]}), "2 items"),
                             ({"brand": 1, "colors": base["colors"]}, "name is missing")):
            found = faults(change, self.schema, self.schema, "brand")
            self.assertTrue(any(word in f for f in found), (change, found))
            with self.assertRaises(ValueError, msg=change):
                brand.validate(change)

    def test_ink_lighter_than_paper_is_refused(self):
        doc = dict(brand_doc(), colors={"primary": "#f2b632", "ink": "#f5f3ee", "paper": "#14212b"})
        with self.assertRaisesRegex(ValueError, "darker"):
            brand.validate(doc)

    def test_a_preset_name_is_not_a_brands_mark(self):
        with self.assertRaisesRegex(ValueError, "list of shapes"):
            brand.validate(dict(brand_doc(), mark={"shapes": "cube"}))

    def test_the_brand_schema_uses_only_keywords_the_test_validator_reads(self):
        used = set()

        def walk(node, is_rule):
            if isinstance(node, list):
                for item in node:
                    walk(item, is_rule)
            elif isinstance(node, dict):
                for key, item in node.items():
                    if is_rule:
                        used.add(key)
                    walk(item, not (is_rule and key in ("properties", "$defs")))

        walk(self.schema, True)
        self.assertEqual(used - KEYWORDS, set())

    def test_a_brand_given_on_the_command_line_wins_over_the_specs_own(self):
        with tempfile.TemporaryDirectory() as tmp:
            other = os.path.join(tmp, "other.json")
            with open(other, "w", encoding="utf-8") as f:
                json.dump(dict(brand_doc(), colors={"primary": "#66ccff", "ink": "#101820", "paper": "#f4f6f8"}), f)
            self.assertEqual(load(os.path.join(BRANDED, "mail.json"), other)["theme"]["accent"], "#66ccff")

    def test_the_reader_refuses_what_the_schema_refuses_inside_mark_fonts_and_voice(self):
        cases = [("mark", "cube"), ("mark", None), ("mark", {"shapes": [1]}), ("mark", {"shapes": {}}),
                 ("mark", {"shapes": []}), ("mark", {"svg": 5}), ("mark", {"colour": "#000000"}),
                 ("mark", {"shapes": [{"points": [[0, 0], [1, 0], [1, 1]], "stroke": 1}]}),
                 ("mark", {"shapes": [{"points": [[0, 0, 0], [1, 0, 0], [1, 1, 0]]}]}),
                 ("mark", {"shapes": [{"points": [["0", "0"], [1, 0], [1, 1]]}]}),
                 ("fonts", "Inter"), ("fonts", None), ("fonts", {"heading": {"family": "Inter"}}),
                 ("fonts", {"display": "a.ttf"}), ("fonts", {"display": {"file": 5}}),
                 ("fonts", {"display": {"path": "a.ttf"}}),
                 ("voice", "plain"), ("voice", {"mail": 5}), ("$schema", 5), ("name", "  "), ("mark", {"svg": " "}),
                 ("mark", []), ("voice", ["x"])]
        for key, value in cases:
            doc = dict(brand_doc(), **{key: value})
            with self.subTest(key=key, value=value):
                self.assertTrue(faults(doc, self.schema, self.schema, "brand"), "the schema let it through")
                with self.assertRaises(ValueError):
                    brand.validate(doc)

    def test_the_command_line_brand_reaches_build_and_check(self):
        # welcome names no brand; only --brand can make the built colours the example brand's
        primary = brand_doc()["colors"]["primary"]
        with tempfile.TemporaryDirectory() as tmp:
            bare = os.path.join(tmp, "mail.json")
            with open(bare, "w", encoding="utf-8") as f:
                json.dump({k: v for k, v in spec().items() if k not in ("theme", "fonts")}, f)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["build", bare, "--out", tmp, "--brand", os.path.join(BRANDED, "brand.json")]), 0)
            with open(os.path.join(tmp, "index.html"), encoding="utf-8") as f:
                page = f.read()
            self.assertIn(primary, page)
            self.assertNotIn(render.THEME["accent"], page)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["check", bare, "--out", tmp, "--brand", os.path.join(BRANDED, "brand.json")]), 0)

    def test_check_refuses_a_mail_built_with_other_colours(self):
        with tempfile.TemporaryDirectory() as tmp:
            bare = os.path.join(tmp, "mail.json")
            with open(bare, "w", encoding="utf-8") as f:
                json.dump({k: v for k, v in spec().items() if k not in ("theme", "fonts")}, f)
            with contextlib.redirect_stdout(io.StringIO()):
                main(["build", bare, "--out", tmp, "--brand", os.path.join(BRANDED, "brand.json")])
            errors, _, _ = check.check(load(bare), tmp)
            self.assertTrue(any("built with other colours" in e for e in errors), errors)
            errors, _, _ = check.check(load(bare, os.path.join(BRANDED, "brand.json")), tmp)
            self.assertEqual(errors, [])

    def test_a_failed_rebuild_leaves_no_theme_for_the_old_mail(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(spec(), tmp)
            self.assertTrue(os.path.isfile(os.path.join(tmp, "theme.json")))
            with self.assertRaises(OSError):
                build(dict(spec(), fonts={"headline": os.path.join(tmp, "none.ttf")}), tmp)
            self.assertFalse(os.path.exists(os.path.join(tmp, "theme.json")))
            _, warnings, _ = check.check(spec(), tmp)
            self.assertTrue(any("were not compared" in w for w in warnings), warnings)

    def test_a_theme_file_that_is_not_one_fails_the_check_by_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            build(spec(), tmp)
            for text in ("{", "[]", "null", '"x"'):
                with open(os.path.join(tmp, "theme.json"), "w", encoding="utf-8") as f:
                    f.write(text)
                errors, _, _ = check.check(spec(), tmp)
                self.assertTrue(any("theme.json" in e and "run build again" in e for e in errors), (text, errors))

    def test_load_reads_a_font_file_from_the_brands_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.mkdir(os.path.join(tmp, "kit"))
            doc = dict(brand_doc(), fonts={"display": {"family": "X", "file": "x.ttf"}})
            with open(os.path.join(tmp, "kit", "brand.json"), "w", encoding="utf-8") as f:
                json.dump(doc, f)
            with open(os.path.join(tmp, "mail.json"), "w", encoding="utf-8") as f:
                json.dump({"brand": "kit/brand.json"}, f)
            got = load(os.path.join(tmp, "mail.json"))
            self.assertEqual(got["fonts"]["headline"], os.path.join(os.path.abspath(tmp), "kit", "x.ttf"))

    def test_ink_equal_to_paper_and_a_version_that_is_true_are_refused(self):
        with self.assertRaises(ValueError):
            brand.validate(dict(brand_doc(), colors={"primary": "#f2b632", "ink": "#808080", "paper": "#808080"}))
        with self.assertRaises(ValueError):
            brand.validate(dict(brand_doc(), brand=True))
        with self.assertRaises(ValueError):
            brand.validate(dict(brand_doc(), mark={"shapes": [{"points": [[0, 0], [1, 0], [1, 1]], "fill": "#aabbcc\n"}]}))

    def test_ink_and_paper_are_ordered_by_relative_luminance(self):
        # the two orderings differ for these pairs; relative luminance is the one every reader uses
        fine = dict(brand_doc(), colors={"primary": "#f2b632", "ink": "#718191", "paper": "#e032cd"})
        brand.validate(fine)
        other = dict(brand_doc(), colors={"primary": "#f2b632", "ink": "#d81e68", "paper": "#6133fb"})
        with self.assertRaises(ValueError):
            brand.validate(other)
        with self.assertRaises(ValueError):
            brand.validate(dict(brand_doc(), colors={"primary": "#f2b632\n", "ink": "#14212b", "paper": "#f5f3ee"}))

    def test_a_brand_path_in_a_spec_that_is_empty_or_absolute_is_refused(self):
        good = os.path.join(BRANDED, "brand.json")
        for value in ("", " ", 0, False, [], os.path.abspath(good)):
            with self.assertRaises(ValueError):
                brand.load({"brand": value}, SPEC, None)
            with self.assertRaises(ValueError):       # the command line's brand does not excuse it
                brand.load({"brand": value}, SPEC, good)

    def test_a_brand_file_is_a_regular_file_of_at_most_a_megabyte(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError, "not a file"):
                brand.load({}, SPEC, tmp)
            with self.assertRaisesRegex(ValueError, "not a file"):
                brand.load({}, SPEC, os.devnull)
            big = os.path.join(tmp, "big.json")
            with open(big, "w", encoding="utf-8") as f:
                f.write(json.dumps(brand_doc()) + " " * brand.LIMIT)
            with self.assertRaisesRegex(ValueError, "larger than 1 MB"):
                brand.load({}, SPEC, big)
            marked = os.path.join(tmp, "bom.json")
            with open(marked, "w", encoding="utf-8-sig") as f:
                json.dump(brand_doc(), f)
            self.assertIn("theme", brand.load({}, SPEC, marked))

    def test_a_spec_with_no_brand_is_left_as_it_was(self):
        self.assertEqual(load(SPEC), spec())


class Json(unittest.TestCase):
    def run_main(self, argv):
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            status = main(argv)
        return status, json.loads(buf.getvalue())

    def test_build_and_check_report_one_object_each(self):
        with tempfile.TemporaryDirectory() as out:
            status, built = self.run_main(["--json", "build", SPEC, "--out", out])
            self.assertEqual((status, built["ok"], built["command"], built["tool"]), (0, True, "build", "mailframe"))
            self.assertTrue(all(os.path.isfile(p) and os.path.isabs(p) for p in built["outputs"]))
            self.assertEqual(len(built["outputs"]), 5)
            status, checked = self.run_main(["--json", "check", SPEC, "--out", out])
            self.assertEqual((status, checked["ok"], checked["errors"]), (0, True, []))
            self.assertTrue(checked["contrast"])

    def test_a_failure_is_reported_in_the_object_and_the_exit_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            bad = os.path.join(tmp, "mail.json")
            with open(bad, "w", encoding="utf-8") as f:
                json.dump(dict(spec(), cards=[{}, {}, {}, {}]), f)
            status, built = self.run_main(["--json", "build", bad, "--out", tmp])
            self.assertEqual((status, built["ok"], built["outputs"]), (1, False, []))
            self.assertIn("three at most", built["errors"][0])
            status, checked = self.run_main(["--json", "check", SPEC, "--out", os.path.join(tmp, "empty")])
            self.assertEqual((status, checked["ok"]), (1, False))
            self.assertTrue(any("run build first" in e for e in checked["errors"]))

    def test_every_failure_is_one_object(self):
        with tempfile.TemporaryDirectory() as tmp:
            def write(name, text):
                path = os.path.join(tmp, name)
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                return path
            cases = {
                "a missing spec": ["build", os.path.join(tmp, "none.json"), "--out", tmp],
                "a spec that is not JSON": ["build", write("a.json", "{"), "--out", tmp],
                "a spec that is a list": ["check", write("b.json", "[1, 2]"), "--out", tmp],
                "a misspelled theme key at check": ["check", write("c.json", json.dumps(dict(spec(), theme={"acent": "#000000"}))), "--out", tmp],
                "cards of the wrong kind": ["build", write("d.json", json.dumps(dict(spec(), cards="x"))), "--out", tmp],
                "a brand that is a folder": ["build", SPEC, "--out", tmp, "--brand", tmp],
                "a theme that is text, with a brand": ["build", write("e.json", json.dumps(dict(spec(), theme="dark"))), "--out", tmp,
                                                       "--brand", os.path.join(BRANDED, "brand.json")],
                "data with no value": ["build", SPEC, "--out", tmp, "--data", "novalue"],
                "a preview of nothing": ["preview", "--out", os.path.join(tmp, "none")],
                "an eml of nothing": ["eml", "--out", os.path.join(tmp, "none"), "--from", "a@example.com",
                                      "--to", "b@example.com", "--subject", "s"],
            }
            for name, argv in cases.items():
                with self.subTest(name):
                    status, got = self.run_main(["--json"] + argv)
                    self.assertEqual((status, got["ok"], got["command"], got["outputs"]), (1, False, argv[0], []))
                    self.assertTrue(got["errors"] and got["errors"][0])

    def test_without_the_flag_a_failure_is_one_error_line_and_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            for argv, word in ((["build", os.path.join(tmp, "none.json"), "--out", tmp], "none.json"),
                               (["preview", "--out", os.path.join(tmp, "none")], "run build first")):
                out, err = io.StringIO(), io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    status = main(argv)
                self.assertEqual((status, out.getvalue()), (1, ""))
                self.assertTrue(err.getvalue().startswith("error: "))
                self.assertEqual(err.getvalue().count("\n"), 1)
                self.assertIn(word, err.getvalue())

    def test_eml_reports_the_file_it_wrote(self):
        with tempfile.TemporaryDirectory() as out:
            self.run_main(["--json", "build", SPEC, "--out", out])
            status, got = self.run_main(["--json", "eml", "--out", out, "--from", "a@example.com",
                                         "--to", "b@example.com", "--subject", "s"])
            self.assertEqual((status, got["ok"], got["command"]), (0, True, "eml"))
            self.assertEqual(got["outputs"], [os.path.abspath(os.path.join(out, "mail.eml"))])
            self.assertEqual(got["bytes"], os.path.getsize(got["outputs"][0]))

    def test_preview_reports_the_picture(self):
        from mailframe import __main__ as cli
        seen = {}

        def stand_in(out_dir, png, width=760, height=1500):
            seen["args"] = (out_dir, png)
            return png
        real, cli.preview = cli.preview, stand_in
        try:
            status, got = self.run_main(["--json", "preview", "--out", "x"])
        finally:
            cli.preview = real
        self.assertEqual((status, got["ok"], got["command"]), (0, True, "preview"))
        self.assertEqual(got["outputs"], [os.path.abspath(os.path.join("x", "preview.png"))])


class Site(unittest.TestCase):
    def test_the_project_page_carries_the_committed_examples(self):
        # docs/ is what the project page serves; `make site` copies the built examples into it.
        # This compares committed copies with committed examples. The gate's `site-fresh` step
        # compares the HTML with a fresh build.
        root = os.path.join(HERE, "..")
        docs = os.path.join(root, "docs")
        names = sorted(n for n in os.listdir(os.path.join(docs, "examples"))
                       if os.path.isdir(os.path.join(docs, "examples", n)))
        self.assertEqual(names, ["export", "release", "welcome"])
        with open(os.path.join(docs, "index.html"), encoding="utf-8") as f:
            page = f.read()
        for name in names:
            for part in ("index.html", os.path.join("images", "hero.gif"), os.path.join("images", "mark.png")):
                with open(os.path.join(docs, "examples", name, part), "rb") as f:
                    shown = f.read()
                with open(os.path.join(EXAMPLES, name, "out", part), "rb") as f:
                    self.assertEqual(shown, f.read(), "%s/%s is stale: run make site" % (name, part))
            self.assertIn('href="examples/%s/index.html" data-example="%s"' % (name, name), page)
        with open(os.path.join(docs, "mark.svg"), "rb") as f:
            shown = f.read()
        with open(os.path.join(root, "brand", "mark.svg"), "rb") as f:
            self.assertEqual(shown, f.read(), "docs/mark.svg is stale: run make site")


if __name__ == "__main__":
    unittest.main()
