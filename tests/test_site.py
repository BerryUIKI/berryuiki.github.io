"""Offline checks for the 7-locale production build (no browser or third-party packages)."""
import contextlib
import html as html_mod
import io
import json
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_site as site


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.ids = []
        self.links = []
        self.assets = []
        self.elements = []
        self.schema_text = []
        self.in_schema = False
        self.feed(source)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.elements.append((tag, attrs))
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if tag in ("a", "link") and "href" in attrs:
            self.links.append(attrs["href"])
        if tag in ("img", "script", "source"):
            for attr in ("src", "srcset"):
                if attrs.get(attr):
                    self.assets.append(attrs[attr])
        if tag == "script" and attrs.get("type") == "application/ld+json":
            self.in_schema = True

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_schema = False

    def handle_data(self, data):
        if self.in_schema:
            self.schema_text.append(data)


def flatten(value, prefix=""):
    """Yield (dotted key, leaf) for recursive JSON structure comparison."""
    if isinstance(value, dict):
        for key in sorted(value):
            yield from flatten(value[key], f"{prefix}.{key}" if prefix else key)
    elif isinstance(value, list):
        for item in value:
            yield from flatten(item, prefix + "[]")
    else:
        yield prefix, value


class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="berry-site-tests-")
        cls.addClassCleanup(cls.temp.cleanup)
        cls.dist = Path(cls.temp.name)
        with patch.object(site, "DIST", cls.dist), contextlib.redirect_stdout(io.StringIO()):
            site.main()
        cls.sources = {}
        cls.pages = {}
        for path in cls.dist.rglob("*.html"):
            route = "/" + path.relative_to(cls.dist).as_posix()
            if route.endswith("index.html"):
                route = route[:-10]
            cls.sources[route] = path.read_text(encoding="utf-8")
            cls.pages[route] = Page(cls.sources[route])
        cls.codes = site.LOCALE_CODES

    def home(self, code):
        return f"/{site.LOCALE_BY_CODE[code]['path']}/"

    def test_seven_locales_with_dedicated_home_and_blog(self):
        self.assertEqual(self.codes, ["en", "zh", "zh-hant", "ja", "ko", "de", "fr"])
        for code in self.codes:
            self.assertIn(self.home(code), self.pages)
            self.assertIn(f"/{site.LOCALE_BY_CODE[code]['path']}/blog/", self.pages)

    def test_every_locale_file_has_the_same_keys_and_placeholders(self):
        shapes = {}
        for code in self.codes:
            data = json.loads((site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8"))
            shapes[code] = [key for key, _ in flatten(data)]
            for key, leaf in flatten(data):
                self.assertIsInstance(leaf, str, (code, key))
                self.assertTrue(leaf.strip(), (code, key))
                self.assertNotIn("�", leaf, (code, key))
        expected = shapes["en"]
        for code in self.codes:
            self.assertEqual(shapes[code], expected, code)
            for placeholder in ("{date}", "{forks}"):
                raw = (site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8")
                self.assertIn(placeholder, raw, code)
            self.assertIn("{total}", (site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8"))

    def test_language_switcher_and_hreflang_cover_all_locales(self):
        for code in self.codes:
            route = self.home(code)
            source = self.sources[route]
            page = self.pages[route]
            for other in site.LOCALES:
                target = f'/{other["path"]}/'
                self.assertIn(f'href="{target}"', source, (route, other["code"]))
                self.assertIn(f'hreflang="{other["hreflang"]}"', source, (route, other["code"]))
            alternates = [
                attrs["href"] for tag, attrs in page.elements
                if tag == "link" and attrs.get("rel") == "alternate" and attrs.get("hreflang") != "x-default"
            ]
            self.assertEqual(len(alternates), len(site.LOCALES), route)
            self.assertIn('hreflang="x-default"', source, route)

    def test_home_first_screen_is_localized_with_portrait(self):
        def esc(text):
            return html_mod.escape(text, quote=True)

        for code in self.codes:
            t = site.T[code]
            hero_copy = t["hero"]
            source = self.sources[self.home(code)]
            hero = source.split('<section class="hero"', 1)[1].split("</section>", 1)[0]
            self.assertEqual(hero.count("<img"), 1, code)
            self.assertIn('<img src="/assets/avatar.webp"', hero, code)
            self.assertIn(f'alt="{esc(t["about"]["portraitAlt"])}"', hero, code)
            self.assertIn('width="720" height="720"', hero, code)
            self.assertIn(esc(hero_copy["eyebrow"]), hero, code)
            self.assertIn(esc(hero_copy["title1"]), hero, code)
            self.assertIn(esc(hero_copy["title2"]), hero, code)
            self.assertIn(esc(hero_copy["subtitle"]), hero, code)
            self.assertIn(esc(hero_copy["cta1"]), hero, code)
            self.assertIn(esc(hero_copy["cta2"]), hero, code)
            self.assertIn(f'href="/{site.LOCALE_BY_CODE[code]["path"]}/#directions"', hero)
            self.assertIn(f'href="/{site.LOCALE_BY_CODE[code]["path"]}/#contact"', hero)

    def test_home_sections_and_avatar(self):
        for code in self.codes:
            route = self.home(code)
            page = self.pages[route]
            source = self.sources[route]
            for section in ("directions", "about", "skills", "experience", "principles", "notes", "contact"):
                self.assertIn(section, page.ids, (route, section))
            about = source.split('<section class="section" id="about">', 1)[1].split("</section>", 1)[0]
            for asset in ("portrait.webp", "illustration.webp"):
                self.assertIn("/assets/" + asset, about, code)
                self.assertTrue((self.dist / "assets" / asset).is_file())
            self.assertIn(site.T[code]["about"]["avatarAlt"], about, code)
            self.assertEqual(about.count('aria-pressed="true"'), 1)
            self.assertIn(site.T[code]["about"]["portraitAlt"], about, code)
            self.assertTrue((self.dist / "assets" / "avatar.webp").is_file())
            hero = source.split("</section>", 1)[0]
            self.assertEqual(hero.count("<img"), 1, code)

    def test_old_freelance_and_old_projects_are_gone(self):
        forbidden = ("SEND IDEA", "I SHIP CODE", "END TO END", "Taleno", "Berry AI Studio", "Axiara",
                     "OPEN FOR NEW", "过程不黑箱", "先方案后报价", "方案先行", "分期付款", "源码归你")
        for route, source in self.sources.items():
            for term in forbidden:
                self.assertNotIn(term, source, (route, term))
        for stale in ("/en/work/taleno/", "/zh/work/taleno/", "/en/blog/hello-world/", "/en/blog/local-first-writing/"):
            self.assertNotIn(stale, self.sources)
            self.assertNotIn(stale, (self.dist / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertEqual([p for p in self.pages if "/work/" in p], [])

    def test_contact_is_the_only_call_to_action_beyond_directions(self):
        for code in self.codes:
            source = self.sources[self.home(code)]
            self.assertIn('href="mailto:berrywahlberg@gmail.com"', source)
            self.assertIn('href="https://github.com/BerryUIKI"', source)
            self.assertIn('href="https://x.com/BerryUIKI"', source)
            self.assertIn(site.T[code]["contact"]["cta"], source)

    def test_blog_is_empty_in_every_locale(self):
        self.assertEqual(site.load_posts(), [])
        for code in self.codes:
            route = f"/{site.LOCALE_BY_CODE[code]['path']}/blog/"
            self.assertIn(site.T[code]["blog"]["empty"], self.sources[route], code)
            self.assertIn(site.T[code]["blog"]["empty"], self.sources[self.home(code)], code)

    def test_internal_links_fragments_and_assets(self):
        for route, page in self.pages.items():
            self.assertFalse([key for key, n in Counter(page.ids).items() if n > 1], route)
            for href in page.links + page.assets:
                if not href.startswith(("/", "#")) or href.startswith("//"):
                    continue
                target = urlsplit(urljoin(site.SITE_URL + route, href))
                path = unquote(target.path)
                if path in self.pages:
                    if target.fragment:
                        self.assertIn(unquote(target.fragment), self.pages[path].ids, (route, href))
                else:
                    self.assertTrue((self.dist / path.lstrip("/")).is_file(), (route, href))

    def test_indexable_pages_have_complete_metadata(self):
        for route, page in self.pages.items():
            source = self.sources[route]
            if route in ("/", "/m/") or 'content="noindex' in source:
                continue
            self.assertEqual(sum(tag == "h1" for tag, _ in page.elements), 1, route)
            self.assertIn(f'rel="canonical" href="{site.SITE_URL}{route}"', source)
            self.assertIn('name="description" content="', source)
            self.assertIn('property="og:image"', source)
            schema = json.loads("".join(page.schema_text))
            expected_url = site.SITE_URL if schema["@type"] == "Person" else site.SITE_URL + route
            self.assertEqual(schema["url"], expected_url, route)
            self.assertIn("main-content", page.ids)
            for tag, attrs in page.elements:
                if tag == "link" and attrs.get("rel") == "alternate":
                    self.assertIn(urlsplit(attrs["href"]).path, self.pages, route)

    def test_sitemap_lists_all_locales_and_only_current_pages(self):
        tree = ET.fromstring((self.dist / "sitemap.xml").read_text(encoding="utf-8"))
        urls = [node.text for node in tree.findall(".//{*}loc")]
        self.assertEqual(len(urls), len(set(urls)))
        paths = [urlsplit(url).path for url in urls]
        self.assertEqual(len(paths), len(self.codes) * 2)
        for code in self.codes:
            self.assertIn(self.home(code), paths)
            self.assertIn(f"/{site.LOCALE_BY_CODE[code]['path']}/blog/", paths)
        for path in paths:
            self.assertIn(path, self.pages)

    def test_multilingual_404(self):
        source = self.sources["/404.html"]
        self.assertIn('name="robots" content="noindex,follow"', source)
        for loc in site.LOCALES:
            self.assertIn(f'href="/{loc["path"]}/"', source)
        self.assertIn("main-content", self.pages["/404.html"].ids)

    def test_home_limits_motion_to_portrait_and_has_no_theme_switcher(self):
        js = (self.dist / "script.js").read_text(encoding="utf-8")
        for forbidden in ("theme-toggle", "scroll-progress", "startViewTransition", "IntersectionObserver",
                          "data-tilt", "addEventListener('scroll'"):
            self.assertNotIn(forbidden, js)
        self.assertNotIn("requestAnimationFrame", site.SCRIPT_JS)
        self.assertIn("prefers-reduced-motion: reduce", js)
        self.assertIn("cancelAnimationFrame", js)
        for code in self.codes:
            source = self.sources[self.home(code)]
            self.assertNotIn("theme-toggle", source)
            self.assertNotIn("scroll-progress", source)
            self.assertNotIn("hero__img", source)

    def test_fonts_are_ofl_and_no_zpix_is_published(self):
        self.assertTrue((self.dist / "fonts" / "PressStart2P.ttf").is_file())
        self.assertTrue((self.dist / "fonts" / "OFL-PressStart2P.txt").is_file())
        self.assertFalse([p for p in self.dist.rglob("*") if "zpix" in p.name.lower()])

    def test_heatmap_is_pink_and_never_shows_a_scrollbar(self):
        css = (site.SRC / "styles" / "global.css").read_text(encoding="utf-8")
        start = css.index(".github-activity {")
        block = css[start:css.index("/* ---------- Capabilities", start)]
        self.assertIn("fill: var(--accent);", block)
        self.assertIn("background: var(--accent);", block)
        self.assertNotIn("var(--available)", block)
        self.assertNotIn("var(--green", block)
        self.assertIn("overflow: visible;", block)
        self.assertNotIn("overflow-x: auto", block)
        self.assertNotIn("overflow-x: auto;\n  padding-bottom", block)
        self.assertIn(".github-activity__scroll::-webkit-scrollbar", css)
        self.assertIn("scrollbar-width: none;", css)

    def test_language_switcher_offers_compact_labels(self):
        for loc in site.LOCALES:
            self.assertTrue(loc.get("short", "").strip(), loc["code"])
            self.assertLessEqual(len(loc["short"]), 3, loc["code"])
        for code in self.codes:
            source = self.sources[self.home(code)]
            current = next(loc for loc in site.LOCALES if loc["code"] == code)
            self.assertIn(
                f'<span class="lang-switch__full">{site.esc(current["label"])}</span>'
                f'<span class="lang-switch__short" aria-hidden="true">{site.esc(current["short"])}</span>',
                source,
            )
            for loc in site.LOCALES:
                self.assertIn(f'data-lang="{loc["code"]}"', source)

    def test_menus_are_mutually_exclusive_and_close_on_escape_or_outside_click(self):
        js = site.SCRIPT_JS
        self.assertIn("function closeMenu", js)
        self.assertIn("function closeLang", js)
        self.assertIn("if (open) closeLang(false);", js)
        self.assertIn("if (langSwitch.open)", js)
        self.assertIn("closeMenu(false);", js)
        self.assertIn("nav.contains(event.target)", js)
        self.assertIn("langSwitch.contains(event.target)", js)
        self.assertIn("event.key !== 'Escape'", js)
        self.assertIn("menuToggle.focus()", js)
        self.assertIn("summary.focus()", js)

    def test_language_switch_preserves_section_fragment_on_home_pages(self):
        js = site.SCRIPT_JS
        self.assertIn("function syncLangHash", js)
        self.assertIn("location.hash", js)
        self.assertIn("document.querySelector('.hero')", js)
        self.assertIn("split('#')[0]", js)
        self.assertIn("href + hash", js)
        self.assertIn("location.href = href + location.hash", js)

    def test_layout_does_not_hide_overflow_and_wraps_long_words(self):
        css = (site.SRC / "styles" / "global.css").read_text(encoding="utf-8")
        body_start = css.index("body {")
        body_block = css[body_start:css.index("}", body_start)]
        self.assertNotIn("overflow-x: hidden", body_block)
        for selector in (".hero__title {", ".section-title {", ".direction-card__title {"):
            start = css.index(selector)
            block = css[start:css.index("}", start)]
            self.assertIn("overflow-wrap: break-word;", block, selector)
        for snippet in (".footer__col a,", "overflow-wrap: anywhere;", ".lang-switch__short",
                        "@media (max-width: 960px)", "@media (max-width: 380px)",
                        "html:lang(de) .hero__title"):
            self.assertIn(snippet, css)

    def test_cta_arrows_stay_with_their_label(self):
        for code in self.codes:
            raw = (site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8")
            self.assertNotIn(" ▸", raw, code)
            self.assertIn(" ▸", raw, code)

    def test_markdown_mixed_link_types(self):
        result = site.inline("[Story](/en/blog/) and [Source](https://github.com/BerryUIKI)")
        self.assertEqual(result, '<a href="/en/blog/">Story</a> and '
                         '<a href="https://github.com/BerryUIKI" target="_blank" rel="noopener">Source</a>')
        for unsafe in ("javascript:alert", "//example.com", "data:text/html,test"):
            self.assertNotIn("<a ", site.inline(f"[Unsafe]({unsafe})"))


if __name__ == "__main__":
    unittest.main()
