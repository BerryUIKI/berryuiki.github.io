"""Offline checks for the 7-locale production build (no browser or third-party packages)."""
import contextlib
from datetime import date
import html as html_mod
import io
import json
import struct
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


def cta_text(value):
    return value.split("\xa0")[0]


def schema_nodes(page):
    data = json.loads("".join(page.schema_text))
    return data["@graph"] if "@graph" in data else [data]


def schema_node(page, type_name):
    for node in schema_nodes(page):
        if node.get("@type") == type_name:
            return node
    raise AssertionError(f"Missing {type_name} in structured data")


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
        cls.posts = site.load_posts()
        cls.published = {post["lang"] for post in cls.posts}
        cls.css = (site.SRC / "styles" / "global.css").read_text(encoding="utf-8")
        cls.js = (cls.dist / "script.js").read_text(encoding="utf-8")
        cls.site_js = (site.SRC / "site.js").read_text(encoding="utf-8")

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
            raw = (site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8")
            data = json.loads(raw)
            shapes[code] = [key for key, _ in flatten(data)]
            for key, leaf in flatten(data):
                self.assertIsInstance(leaf, str, (code, key))
                self.assertTrue(leaf.strip(), (code, key))
                self.assertNotIn("�", leaf, (code, key))
            for placeholder in ("{date}", "{forks}", "{total}", "{cmd}", "{month}", "{n}", "{count}", "{range}"):
                self.assertIn(placeholder, raw, (code, placeholder))
        expected = shapes["en"]
        for code in self.codes:
            self.assertEqual(shapes[code], expected, code)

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
                if tag == "link" and attrs.get("rel") == "alternate" and attrs.get("hreflang") not in ("", "x-default", None)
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
            self.assertIn(esc(hero_copy["title"]), hero, code)
            if code in ("zh", "zh-hant"):
                self.assertIn('花雨琦 <span>@BerryUIKI</span>', hero)
            else:
                self.assertIn('<span>BerryUIKI</span>', hero)
                self.assertNotIn('花雨琦', source)
            self.assertIn(esc(hero_copy["subtitle"]), hero, code)
            self.assertIn(esc(hero_copy["subtitle2"]), hero, code)
            self.assertIn(esc(cta_text(hero_copy["cta1"])), hero, code)
            self.assertIn(esc(cta_text(hero_copy["cta2"])), hero, code)
            self.assertIn(f'href="/{site.LOCALE_BY_CODE[code]["path"]}/#research"', hero)
            self.assertIn(f'href="/{site.LOCALE_BY_CODE[code]["path"]}/#contact"', hero)
            self.assertIn("data-open-terminal", hero, code)
            self.assertNotIn("data-clock", source, code)
            self.assertNotIn("UTC+8:00", source, code)

    def test_hero_copy_follows_approved_researcher_direction(self):
        zh = site.T["zh"]["hero"]
        self.assertEqual(zh["title"], "探索智能与创造力的交汇")
        self.assertEqual(zh["subtitle"], "Researcher & Intelligent Systems Architect")
        self.assertIn("面向知识与创作", zh["subtitle2"])
        self.assertEqual(cta_text(zh["cta1"]), "探索研究项目")
        en = site.T["en"]["hero"]
        self.assertEqual(en["title"], "Where Intelligence Meets Creativity")
        for code in self.codes:
            self.assertNotIn("能跟着注意力走", json.dumps(site.T[code]["hero"], ensure_ascii=False), code)

    def test_home_sections_follow_the_pixel_lab_structure(self):
        for code in self.codes:
            expected = ["research", "about"]
            if code in self.published:
                expected.append("notes")
            expected.extend(["github", "creations", "toolbox", "principles", "contact"])
            route = self.home(code)
            page = self.pages[route]
            source = self.sources[route]
            for section in expected:
                self.assertIn(section, page.ids, (route, section))
            self.assertNotIn("directions", page.ids, code)
            self.assertNotIn("skills", page.ids, code)
            self.assertNotIn("experience", page.ids, code)
            positions = [source.index(f'id="{section}"') for section in expected]
            self.assertEqual(positions, sorted(positions), code)
            for index, anchor in enumerate(expected, start=1):
                label = site.kicker(index, anchor, site.T[code])
                self.assertIn(f'<p class="section-kicker">{site.esc(label)}</p>', source, (code, anchor))

    def test_project_evidence_and_reading_navigation(self):
        for code in self.codes:
            home = self.sources[self.home(code)]
            self.assertEqual(home.count('class="project-proof"'), 3)
            self.assertEqual(home.count('class="project-tags"'), 4)
            self.assertIn(site.T[code]["github"]["heatmap"]["swipe"], home)
            for route, page in self.sources.items():
                if route.startswith(self.home(code) + "blog/") and 'class="blog-post"' in page:
                    self.assertIn('class="note-pager"', page, route)
                    if page.count('<h2 id="part-') >= 3:
                        self.assertIn('class="note-index"', page, route)
                        self.assertIn('href="#part-1"', page, route)

    def test_cuevell_in_every_locale(self):
        repo = "https://github.com/BerryUIKI/Cuevell"
        vision = repo + "/blob/main/docs/PRODUCT_VISION.md"
        self.assertTrue((self.dist / "cuevell/logo-primary.svg").is_file())
        for code in self.codes:
            home = self.sources[self.home(code)]
            self.assertIn('href="#cuevell"', home)
            ids = ["demo-agent", "demo-evidence", "demo-collection", "cuevell", "demo-writing"]
            positions = [home.index(f'id="{key}"') for key in ids]
            self.assertEqual(sorted(positions), positions)
            card = home[positions[3]:].split("</article>", 1)[0]
            for url in (repo, vision, "https://berryuiki.com/Cuevell-Website/"):
                self.assertIn(f'href="{url}"', card)
            self.assertIn('alt="Cuevell"', card)
            self.assertIn(site.esc(site.T[code]["cuevell"]["stage"]), card)
            self.assertIn("04 Cuevell · 05 Taleno", home)
            self.assertTrue(any(route.startswith(self.home(code) + "blog/") and vision in source
                                for route, source in self.sources.items()), code)
        for route, source in self.sources.items():
            self.assertNotRegex(source, r"(?i)\b(?:berry[ -])?ai[ -]studio\b", route)

    def test_minifier_preserves_descendant_pseudo_classes(self):
        self.assertEqual(site.minify_css("body :is(input, textarea) { font-size: 16px; }"),
                         "body :is(input,textarea){font-size:16px;}")

    def test_about_portrait_switcher_and_toolbox_inventory(self):
        identity_chips = {
            "en": ["Aries", "ENFP · Happy Pup", "Gentle Bottom"],
            "zh": ["白羊座", "ENFP · 快乐小狗", "温柔受"],
            "zh-hant": ["牡羊座", "ENFP · 快樂小狗", "溫柔受"],
            "ja": ["牡羊座", "ENFP · ハッピーな子犬", "優しい受け"],
            "ko": ["양자리", "ENFP · 해피 퍼피", "젠틀 바텀"],
            "de": ["Widder", "ENFP · Happy Pup", "Gentle Bottom"],
            "fr": ["Bélier", "ENFP · Happy Pup", "Gentle Bottom"],
        }
        for code in self.codes:
            route = self.home(code)
            source = self.sources[route]
            about = source.split('<section class="section" id="about">', 1)[1].split("</section>", 1)[0]
            for asset in ("portrait.webp", "illustration.webp"):
                self.assertIn("/assets/" + asset, about, code)
                self.assertTrue((self.dist / "assets" / asset).is_file())
            self.assertIn(site.T[code]["about"]["avatarAlt"], about, code)
            self.assertIn(site.T[code]["about"]["portraitAlt"], about, code)
            self.assertEqual(site.T[code]["about"]["chips"][:3], identity_chips[code], code)
            for chip in identity_chips[code]:
                self.assertIn(f'<span class="chip">{html_mod.escape(chip)}</span>', about, code)
            self.assertGreaterEqual(len(site.T[code]["about"]["chips"]), 7, code)
            self.assertEqual(about.count('aria-pressed="true"'), 1)
            self.assertIn("<canvas", about, code)
            self.assertTrue((self.dist / "assets" / "avatar.webp").is_file())
            toolbox = source.split('<section class="section" id="toolbox">', 1)[1].split("</section>", 1)[0]
            self.assertEqual(toolbox.count("<details class=\"item\">"), 8, code)
            for item in (i for col in site.T[code]["toolbox"]["cols"] for i in col["items"]):
                self.assertIn(html_mod.escape(item["name"], quote=True), toolbox, code)
                self.assertIn(html_mod.escape(item["use"], quote=True), toolbox, code)

    def test_prototypes_and_author_identity(self):
        for code in self.codes:
            home = self.pages[self.home(code)]
            person = schema_node(home, "Person")
            self.assertEqual(person["@id"], "https://berryuiki.com/#person")
            self.assertTrue(person["knowsAbout"])
            self.assertEqual(person["sameAs"], site.SOCIAL_PROFILES)
            self.assertTrue((self.dist / urlsplit(person["image"]).path.lstrip("/")).is_file())
            website = schema_node(home, "WebSite")
            self.assertEqual(website["url"], "https://berryuiki.com/")
            self.assertEqual(website["publisher"]["@id"], site.PERSON_ID)
            self.assertEqual(website["inLanguage"], site.LOCALE_BY_CODE[code]["htmlLang"])
            for key in ("agent", "evidence", "collection"):
                self.assertIn("#demo-" + key, home.links)
        for post in self.posts:
            base = self.home(post["lang"])
            url = base + "blog/" + post["slug"] + "/"
            article = self.pages[url]
            schema = schema_node(article, "BlogPosting")
            self.assertEqual(schema["author"]["@id"], site.PERSON_ID)
            trail = schema_node(article, "BreadcrumbList")["itemListElement"]
            self.assertEqual([item["position"] for item in trail], [1, 2, 3])
            self.assertEqual(trail[0]["item"], site.SITE_URL + base)
            self.assertEqual(trail[-1]["item"], site.SITE_URL + url)
            if post["demo"]:
                self.assertIn(base + "#demo-" + post["demo"], article.links)
                self.assertIn('class="case-link" href="' + url + '"', self.sources[base])

    def test_interactive_demos_are_present_and_localized(self):
        for code in self.codes:
            t = site.T[code]
            source = self.sources[self.home(code)]
            for demo in ("writing", "collection", "agent"):
                self.assertIn(f'data-demo="{demo}"', source, (code, demo))
            self.assertIn(site.esc(t["demos"]["hint"]), source, code)
            self.assertIn(site.esc(t["demos"]["reset"]), source, code)
            self.assertIn('data-writing-view="reading"', source)
            self.assertIn('data-writing-view="writing"', source)
            self.assertIn('data-writing-view="source"', source)
            self.assertIn('role="tablist"', source)
            self.assertEqual(source.count('data-collection-item="'), len(t["demos"]["collection"]["items"]))
            self.assertIn('data-collection-filter="favorites"', source)
            self.assertIn('data-agent-approve', source)
            self.assertIn('data-agent-reject', source)
            self.assertIn(site.esc(t["demos"]["agent"]["waiting"]), source, code)
            self.assertIn(site.esc(t["demos"]["agent"]["approved"]), source, code)
            self.assertIn(site.esc(t["demos"]["agent"]["rejected"]), source, code)

    def test_personalization_controls_are_present(self):
        for code in self.codes:
            t = site.T[code]
            source = self.sources[self.home(code)]
            for hook in ("scroll-progress", "data-back-to-top", "data-palette", "data-terminal",
                         "data-pet", "data-copy-email", "data-theme-toggle", "data-sound-toggle",
                         "data-open-terminal", "data-tilt", "logo-heart"):
                self.assertIn(hook, source, (code, hook))
            payload = source.split('<script type="application/json" id="site-i18n">', 1)[1].split("</script>", 1)[0]
            payload = payload.replace("<\\/", "</")
            data = json.loads(payload)
            self.assertEqual(data["terminal"]["outputs"]["whoami"], t["ui"]["terminal"]["whoami"], code)
            for key in ("whoami", "help", "about", "research", "stack", "github", "contact", "love"):
                self.assertTrue(data["terminal"]["outputs"][key].strip(), (code, key))
            self.assertEqual(data["copy"]["done"], t["ui"]["copy"]["done"], code)
            self.assertIn('aria-controls="terminal-list"', source)
            self.assertIn('id="terminal-list"', source)
            self.assertIn("/", data["palette"]["placeholder"])
            self.assertIn("/", data["terminal"]["hint"])
            for name in [*data["terminal"]["outputs"], "clear"]:
                self.assertIn("/" + name, data["terminal"]["outputs"]["help"])
            self.assertIn("/lang", data["terminal"]["outputs"]["help"])
            self.assertIn("/language", data["terminal"]["outputs"]["help"])
            self.assertEqual(data["currentLocale"], code)
            self.assertEqual(len(data["locales"]), len(site.LOCALES))
            self.assertEqual(set(data["localePaths"]), set(site.LOCALE_CODES))
            self.assertEqual(data["language"]["usage"], t["ui"]["language"]["usage"])
            self.assertEqual(data["palette"]["navigate"], t["ui"]["palette"]["navigate"], code)
            self.assertEqual(data["theme"]["toLight"], t["ui"]["theme"]["toLight"], code)
            self.assertIn(site.esc(t["ui"]["backToTop"]), source, code)

    def test_language_selector_uses_globe_and_short_code(self):
        for code in self.codes:
            short = site.LOCALE_BY_CODE[code]["short"]
            home = self.sources[self.home(code)]
            trigger = home.split('<details class="lang-switch">', 1)[1].split("</summary>", 1)[0]
            self.assertIn('class="lang-switch__icon"', trigger, code)
            self.assertIn("<svg", trigger, code)
            self.assertIn(f'<span class="lang-switch__full">{site.esc(short)}</span>', trigger, code)
            self.assertNotIn(site.esc(site.LOCALE_BY_CODE[code]["label"]), trigger.replace(
                f'<span class="sr-only">{site.esc(site.T[code]["nav"]["language"])}: {site.esc(site.LOCALE_BY_CODE[code]["label"])}</span>', ""
            ), code)
        for snippet in ("executeLanguageCommand", "normalizeLanguageToken", "data.localePaths",
                        "openLanguageMenu", "berry-lang", "command: 'lang'", "command: 'language'"):
            self.assertIn(snippet, self.site_js)

    def test_about_heading_is_universal_about_me(self):
        for code in self.codes:
            self.assertEqual(site.T[code]["about"]["title"], "About Me", code)
            about = self.sources[self.home(code)].split('<section class="section" id="about">', 1)[1].split("</section>", 1)[0]
            self.assertIn('<h2 class="section-title">About Me</h2>', about, code)

    def test_sound_is_opt_in_and_off_by_default(self):
        source = self.sources[self.home("en")]
        self.assertIn('data-sound-toggle aria-pressed="false"', source)
        self.assertIn("load('berry-sound') === 'on'", self.site_js)
        self.assertNotIn("setItem('berry-sound', 'on')", source)
        self.assertIn("aria-pressed", self.site_js)
        self.assertNotIn("autoplay", self.site_js.lower())

    def test_prototypes_link_to_their_public_repositories(self):
        for code in self.codes:
            home = self.sources[self.home(code)]
            for key, repo in (("writing", "Taleno"), ("collection", "Omera"), ("agent", "CowBot"), ("evidence", "Indexa")):
                card = home.split(f'id="demo-{key}"', 1)[1].split("</article>", 1)[0]
                self.assertIn(f'href="https://github.com/BerryUIKI/{repo}"', card)

    def test_old_freelance_and_old_project_pages_are_gone(self):
        forbidden = ("SEND IDEA", "I SHIP CODE", "END TO END", "Berry AI Studio",
                     "OPEN FOR NEW", "过程不黑箱", "先方案后报价", "方案先行", "分期付款", "源码归你")
        for route, source in self.sources.items():
            for term in forbidden:
                self.assertNotIn(term, source, (route, term))
        for stale in ("/en/work/taleno/", "/zh/work/taleno/", "/en/blog/hello-world/", "/en/blog/local-first-writing/"):
            self.assertNotIn(stale, self.sources)
            self.assertNotIn(stale, (self.dist / "sitemap.xml").read_text(encoding="utf-8"))
        self.assertEqual([p for p in self.pages if "/work/" in p], [])

    def test_contact_is_the_only_call_to_action_beyond_research(self):
        for code in self.codes:
            t = site.T[code]
            source = self.sources[self.home(code)]
            self.assertIn('href="mailto:berrywahlberg@gmail.com"', source)
            self.assertIn('href="https://github.com/BerryUIKI"', source)
            self.assertIn('href="https://x.com/BerryUIKI"', source)
            self.assertIn(site.esc(cta_text(t["contact"]["cta"])), source, code)
            self.assertIn(site.esc(t["ui"]["copy"]["label"]), source, code)

    def test_notes_are_hidden_until_posts_exist(self):
        for code in self.codes:
            route = f"/{site.LOCALE_BY_CODE[code]['path']}/blog/"
            if code in self.published:
                self.assertIn('name="robots" content="index,follow', self.sources[route])
                continue
            self.assertIn('name="robots" content="noindex,follow"', self.sources[route])
            self.assertIn(site.T[code]["blog"]["empty"], self.sources[route], code)
            home = self.sources[self.home(code)]
            self.assertNotIn('id="notes"', home, code)
            self.assertNotIn(f'/{site.LOCALE_BY_CODE[code]["path"]}/#notes', home, code)

    def test_notes_appear_when_a_locale_has_posts(self):
        with tempfile.TemporaryDirectory(prefix="berry-posts-") as posts_dir, \
                tempfile.TemporaryDirectory(prefix="berry-dist-") as dist_dir:
            (Path(posts_dir) / "first-note.md").write_text(
                "---\ntitle: '第一篇笔记'\ndate: 2026-12-17\nlang: 'zh'\ndescription: '摘要'\n---\n\n## 小标题\n\n正文段落。\n",
                encoding="utf-8",
            )
            with patch.object(site, "POSTS_SRC", Path(posts_dir)), \
                    patch.object(site, "DIST", Path(dist_dir)), \
                    contextlib.redirect_stdout(io.StringIO()):
                site.main()
            zh_home = (Path(dist_dir) / "zh" / "index.html").read_text(encoding="utf-8")
            self.assertIn('id="notes"', zh_home)
            self.assertIn('/zh/#notes', zh_home)
            self.assertIn("第一篇笔记", zh_home)
            self.assertIn("// 03 笔记", zh_home)
            self.assertIn("// 08 联系", zh_home)
            en_home = (Path(dist_dir) / "en" / "index.html").read_text(encoding="utf-8")
            self.assertNotIn('id="notes"', en_home)
            self.assertIn("// 07 Contact", en_home)
            self.assertIn("第一篇笔记", (Path(dist_dir) / "zh" / "blog" / "first-note" / "index.html").read_text(encoding="utf-8"))
            sitemap = (Path(dist_dir) / "sitemap.xml").read_text(encoding="utf-8")
            self.assertIn("/zh/blog/first-note/", sitemap)
            self.assertIn("<loc>https://berryuiki.com/zh/blog/</loc>", sitemap)
            self.assertNotIn("/en/blog/", sitemap)
            blog = (Path(dist_dir) / "zh/blog/index.html").read_text(encoding="utf-8")
            self.assertIn('name="robots" content="index,follow', blog)
            self.assertNotIn('href="https://berryuiki.com/en/blog/"', blog)
            empty = (Path(dist_dir) / "en/blog/index.html").read_text(encoding="utf-8")
            self.assertIn('name="robots" content="noindex,follow"', empty)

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

    def test_home_share_cards(self):
        page = self.pages["/zh/"]
        meta = {a.get("property") or a.get("name"): a["content"]
                for tag, a in page.elements if tag == "meta" and "content" in a}
        title = "花雨琦 BerryUIKI - 探索智能与创造力的交汇"
        self.assertIn(f"<title>{title}</title>", self.sources["/zh/"])
        self.assertEqual(meta["og:url"], "https://berryuiki.com/zh/")
        self.assertNotIn("花雨琦", meta["description"])
        self.assertNotIn("BerryUIKI", meta["description"])
        for prefix in ("og", "twitter"):
            self.assertEqual(meta[prefix + ":title"], title)
            self.assertEqual(meta[prefix + ":description"], meta["description"])
        self.assertFalse((self.dist / "share-avatar.jpg").exists())
        for code in self.codes:
            home = self.pages[self.home(code)]
            home_meta = {a.get("property") or a.get("name"): a["content"]
                         for tag, a in home.elements if tag == "meta" and "content" in a}
            expected = f"https://berryuiki.com/og/home-{code}.png"
            for prefix in ("og", "twitter"):
                self.assertEqual(home_meta[prefix + ":image"], expected, code)
            self.assertEqual(home_meta["twitter:card"], "summary_large_image", code)
            self.assertEqual(home_meta["og:image:width"], "1200", code)
            self.assertEqual(home_meta["og:image:height"], "630", code)
            card = (self.dist / "og" / f"home-{code}.png").read_bytes()
            self.assertEqual(card[:8], b"\x89PNG\r\n\x1a\n", code)
            self.assertEqual(struct.unpack(">II", card[16:24]), (1200, 630), code)
        self.assertEqual(meta["og:image"], "https://berryuiki.com/og/home-zh.png")
        default_card = (self.dist / "og.png").read_bytes()
        self.assertEqual(struct.unpack(">II", default_card[16:24]), (1200, 630))

    def test_icons_and_manifest_publish_the_avatar(self):
        manifest = json.loads((self.dist / "site.webmanifest").read_text(encoding="utf-8"))
        self.assertEqual({icon["src"] for icon in manifest["icons"]},
                         {"/icon-192.png", "/icon-512.png", "/icon-maskable-512.png"})
        for name in ("apple-touch-icon.png", "favicon-32x32.png", "favicon.ico",
                     "icon-192.png", "icon-512.png", "icon-maskable-512.png"):
            self.assertTrue((self.dist / name).is_file(), name)
        self.assertIn(b"data:image/png;base64,", (self.dist / "favicon.svg").read_bytes())
        for code in self.codes:
            home = self.sources[self.home(code)]
            for snippet in ('rel="apple-touch-icon"', 'href="/favicon.ico"', 'rel="manifest"'):
                self.assertIn(snippet, home, (code, snippet))

    def test_contact_has_no_location_and_research_shows_recent_updates(self):
        for code in self.codes:
            self.assertNotIn("location", site.T[code]["contact"])
            source = self.sources[self.home(code)]
            for place in ("Shanghai", "上海", "상하이"):
                self.assertNotIn(place, source, (code, place))
            research = source.split('id="research"', 1)[1].split("</section>", 1)[0]
            self.assertIn('class="research-recent"', research, code)
            self.assertIn(site.esc(site.T[code]["research"]["recent"]), research, code)
            for project in site.RESEARCH_PROJECTS:
                self.assertIn(site.esc(project["locales"][code]["recent"]), research, (code, project["slug"]))
            notes = source.split('id="notes"', 1)[1].split("</section>", 1)[0]
            self.assertIn('href="/rss.xml"', notes, code)
            self.assertIn('href="/atom.xml"', notes, code)
        self.assertEqual(self.published, set(self.codes))
        for project in site.RESEARCH_PROJECTS:
            self.assertIn("recentDate", project)
            for code in self.codes:
                self.assertTrue(project["locales"][code]["recent"].strip(), (project["slug"], code))

    def test_production_domain(self):
        self.assertEqual(site.SITE_URL, "https://berryuiki.com")
        robots = (self.dist / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://berryuiki.com/sitemap.xml", robots)
        for route, source in self.sources.items():
            self.assertNotIn("https://berryuiki.github.io", source, route)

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
            nodes = schema["@graph"] if "@graph" in schema else [schema]
            main = next(node for node in nodes if node.get("@type") != "BreadcrumbList")
            expected_url = site.SITE_URL if main["@type"] == "Person" else site.SITE_URL + route
            self.assertEqual(main["url"], expected_url, route)
            if route not in {self.home(code) for code in self.codes}:
                self.assertTrue(any(node.get("@type") == "BreadcrumbList" for node in nodes), route)
            self.assertIn("main-content", page.ids)
            for tag, attrs in page.elements:
                if tag == "link" and attrs.get("rel") == "alternate":
                    target = urlsplit(attrs["href"]).path
                    if attrs.get("type") in ("application/rss+xml", "application/atom+xml"):
                        self.assertTrue((self.dist / target.lstrip("/")).is_file(), route)
                    else:
                        self.assertIn(target, self.pages, route)

    def test_gallery_navigation(self):
        for code in self.codes:
            target = f"{site.GALLERY}/{code}/"
            home = self.sources[self.home(code)]
            self.assertIn(f'href="{target}" {site.new_tab_attrs(code)}', home)
            self.assertIn(site.T[code]["gallery"]["enter"], home)

    def test_gallery_redirects(self):
        for code in self.codes:
            for route in site.GALLERY_ROUTES:
                legacy = self.sources[self.home(code) + "creations/" + route]
                destination = "stickers/" if route == "stickers/debug/" else route
                self.assertIn(f'location.replace("{site.GALLERY}/{code}/{destination}"', legacy)
                self.assertIn("location.search + location.hash", legacy)
        self.assertIn(site.GALLERY, self.sources["/creations/"])

    def test_sitemap_lists_all_locales_and_only_current_pages(self):
        tree = ET.fromstring((self.dist / "sitemap.xml").read_text(encoding="utf-8"))
        urls = [node.text for node in tree.findall(".//{*}loc")]
        self.assertEqual(len(urls), len(set(urls)))
        expected = {self.home(code) for code in self.codes}
        expected.update(self.home(code) + f'research/{project["slug"]}/' for code in self.codes for project in site.RESEARCH_PROJECTS)
        expected.update(self.home(code) + "blog/" for code in self.published)
        expected.update(self.home(p["lang"]) + f'blog/{p["slug"]}/' for p in self.posts)
        self.assertEqual(set(urls), {"https://berryuiki.com" + path for path in expected})
        for path in expected:
            self.assertIn(path, self.pages)

    def test_multilingual_404_has_pixel_art_and_working_home_link(self):
        source = self.sources["/404.html"]
        self.assertIn('name="robots" content="noindex,follow"', source)
        self.assertIn('class="not-found__art"', source)
        self.assertIn('href="/en/"', source)
        for loc in site.LOCALES:
            self.assertIn(f'href="/{loc["path"]}/"', source)
        self.assertIn("main-content", self.pages["/404.html"].ids)

    def test_post_titles_share_a_transition_only_within_a_locale(self):
        post = dict(lang="en", slug="wind", title="Wind", description="Demo",
                    translation="", date=date.today(), updated=date.today(), body="<p>Demo</p>")
        name = site.title_transition(post)
        self.assertNotEqual(name, site.title_transition(dict(post, lang="de")))
        self.assertNotEqual(name, site.title_transition(dict(post, slug="other")))
        for page in (site.render_blog_index("en", [post]),
                     site.render_blog_post("en", post, [post]),
                     site.render_notes_preview("en", [post])):
            self.assertEqual(page.count(name), 1)

    def test_frontmatter_slug_overrides_filename_and_is_unique_per_language(self):
        template = "---\ntitle: 'Note'\nslug: 'shared-topic'\ndate: 2026-12-18\nlang: '{lang}'\ntranslation: 'shared-topic'\ndescription: 'Demo'\n---\n\n## Heading\n\nBody.\n"
        with tempfile.TemporaryDirectory(prefix="berry-slugs-") as posts_dir:
            root = Path(posts_dir)
            (root / "shared-en.md").write_text(template.format(lang="en"), encoding="utf-8")
            (root / "shared-zh.md").write_text(template.format(lang="zh"), encoding="utf-8")
            with patch.object(site, "POSTS_SRC", root):
                posts = site.load_posts()
            self.assertEqual({(p["lang"], p["slug"]) for p in posts},
                             {("en", "shared-topic"), ("zh", "shared-topic")})
            (root / "duplicate-en.md").write_text(template.format(lang="en"), encoding="utf-8")
            with patch.object(site, "POSTS_SRC", root), self.assertRaises(ValueError):
                site.load_posts()

    def test_research_pages_cover_every_locale_with_project_evidence(self):
        for project in site.RESEARCH_PROJECTS:
            slug = project["slug"]
            self.assertTrue((self.dist / project["media"].lstrip("/")).is_file(), project["media"])
            self.assertTrue((self.dist / project["ogImage"].lstrip("/")).is_file(), project["ogImage"])
            for code in self.codes:
                route = site.locale_path(code, f"/research/{slug}/")
                source = self.sources[route]
                page = self.pages[route]
                ui = site.RESEARCH_UI[code]
                copy = project["locales"][code]
                self.assertIn(html_mod.escape(copy["summary"], quote=True), source, route)
                self.assertIn(html_mod.escape(copy["status"], quote=True), source, route)
                for item in copy["implemented"] + copy["exploring"]:
                    self.assertIn(html_mod.escape(item, quote=True), source, route)
                for label in ("architecture", "stack", "implemented", "exploring", "concept"):
                    self.assertIn(html_mod.escape(ui[label], quote=True), source, (route, label))
                self.assertIn(f'href="{project["repo"]}"', source, route)
                self.assertIn(f'href="{project["readme"]}"', source, route)
                for doc in project["docs"]:
                    self.assertIn(f'href="{doc["url"]}"', source, route)
                self.assertIn('tabindex="0"><code>', source, route)
                self.assertIn(site.locale_path(code, f'/#demo-{project["demo"]}'), source, route)
                self.assertIn(f'rel="canonical" href="{site.SITE_URL}{route}"', source, route)
                schema = schema_node(page, "SoftwareSourceCode")
                self.assertEqual(schema["@type"], "SoftwareSourceCode", route)
                self.assertEqual(schema["codeRepository"], project["repo"], route)
                self.assertEqual(schema["author"]["sameAs"], site.SOCIAL_PROFILES, route)
                trail = schema_node(page, "BreadcrumbList")["itemListElement"]
                self.assertEqual([item["position"] for item in trail], [1, 2, 3], route)
                self.assertEqual(trail[0]["item"], site.SITE_URL + self.home(code), route)
                self.assertEqual(trail[-1]["item"], site.SITE_URL + route, route)
                for other in site.LOCALES:
                    self.assertIn(site.locale_path(other["code"], f"/research/{slug}/"), source, (route, other["code"]))
                home = self.sources[self.home(code)]
                self.assertIn(f'href="{route}"', home, (code, slug))
            redirect_route = f"/research/{slug}/"
            self.assertNotIn("main-content", self.pages[redirect_route].ids, redirect_route)
            self.assertIn(f"location.replace('/' + target + '/research/{slug}/')", self.sources[redirect_route])

    def test_post_social_images_feeds_and_author_sameas(self):
        for post in self.posts:
            relative = post.get("og_image", "")
            self.assertTrue(relative.startswith("/og/"), post["slug"])
            image_path = self.dist / relative.lstrip("/")
            self.assertTrue(image_path.is_file(), relative)
            header = image_path.read_bytes()[:24]
            self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", header[16:24]), (1200, 630))
            route = site.locale_path(post["lang"], f'/blog/{post["slug"]}/')
            source = self.sources[route]
            self.assertIn(f'property="og:image" content="{site.SITE_URL}{relative}"', source)
            self.assertIn(f'name="twitter:image" content="{site.SITE_URL}{relative}"', source)
            self.assertIn('property="og:image:width" content="1200"', source)
            self.assertIn('property="og:image:height" content="630"', source)
            self.assertIn('application/rss+xml', source)
            self.assertIn('application/atom+xml', source)
        rss = ET.fromstring((self.dist / "rss.xml").read_text(encoding="utf-8"))
        atom = ET.fromstring((self.dist / "atom.xml").read_text(encoding="utf-8"))
        self.assertEqual(len(rss.findall("./channel/item")), len(self.posts))
        self.assertEqual(len(atom.findall("./{*}entry")), len(self.posts))
        post_urls = {site.post_canonical_url(post) for post in self.posts}
        self.assertEqual({node.text for node in rss.findall("./channel/item/link")}, post_urls)
        self.assertEqual({node.text for node in atom.findall("./{*}entry/{*}id")}, post_urls)
        self.assertIn('href="/rss.xml"', self.sources["/en/blog/"])
        self.assertIn('href="/atom.xml"', self.sources["/en/blog/"])

    def test_life_and_particle_hooks_in_each_locale(self):
        for code in self.codes:
            terminal = site.T[code]["ui"]["terminal"]
            self.assertIn("/life", terminal["help"])
            self.assertTrue(terminal["life"])
            self.assertIn('class="hero__flow" aria-hidden="true"', self.sources[self.home(code)])

    def test_motion_theme_and_overlay_hooks(self):
        for snippet in ('prefers-reduced-motion: reduce', '[data-theme="light"]',
                        "@media (hover: hover) and (pointer: fine)", "scaleX(0)", "translateY"):
            self.assertIn(snippet, self.css)
        self.assertEqual(self.css.count("cursor: url("), 1)
        self.assertIn(".item summary,[data-pet-toggle]{cursor:url(", site.minify_css(self.css))
        self.assertNotIn("[data-reveal]", self.css)
        for snippet in ("data-theme-toggle", "IntersectionObserver", "requestAnimationFrame",
                        "el.animate", "prefers-reduced-motion: reduce", "berry-theme",
                        "berry-sound", "berry-pet", "data-palette", "data-terminal",
                        "navigator.clipboard", "execCommand('copy')",
                        "aria-pressed"):
            self.assertIn(snippet, self.site_js)
        self.assertIn("@view-transition", self.sources[self.home("en")])
        self.assertIn("prefers-reduced-motion: no-preference", self.css)
        self.assertIn("hero__flow", self.js)
        self.assertIn("elapsed >= 520", self.js)
        for route in (self.home("en"), self.home("zh")):
            source = self.sources[route]
            self.assertEqual(source.count('<script type="application/json" id="site-i18n">'), 1)

    def test_menus_and_overlays_are_mutually_exclusive(self):
        js = site.SCRIPT_JS
        for snippet in ("function closeMenu", "function closeLang", "if (open) {",
                        "closeLang(false);", "if (langSwitch.open)", "closeMenu(false);",
                        "nav.contains(event.target)", "langSwitch.contains(event.target)",
                        "event.key !== 'Escape'", "menuToggle.focus()", "summary.focus()",
                        "berryCloseOverlays"):
            self.assertIn(snippet, js)
        for snippet in ("window.berryCloseOverlays", "window.berryCloseMenus", "closePalette",
                        "closeTerminal", "trapTab", "editableTarget"):
            self.assertIn(snippet, self.site_js)

    def test_language_switch_preserves_section_fragment_on_home_pages(self):
        js = site.SCRIPT_JS
        for snippet in ("function syncLangHash", "location.hash", "document.querySelector('.hero')",
                        "split('#')[0]", "href + hash", "missingNotes",
                        "hashchange"):
            self.assertIn(snippet, js)

    def test_layout_does_not_hide_overflow_and_wraps_long_text(self):
        body_start = self.css.index("body {")
        body_block = self.css[body_start:self.css.index("}", body_start)]
        self.assertNotIn("overflow-x: hidden", body_block)
        for selector in (".hero__title {", ".section-title {", ".direction-card__title {"):
            start = self.css.index(selector)
            block = self.css[start:self.css.index("}", start)]
            self.assertIn("overflow-wrap: break-word;", block, selector)
        for snippet in (".footer__col a,", "overflow-wrap: anywhere;", ".lang-switch__short",
                        "@media (max-width: 960px)", "@media (max-width: 380px)",
                        "grid-template-columns: minmax(0, 1fr) 264px"):
            self.assertIn(snippet, self.css)

    def test_heatmap_is_pink_and_never_shows_a_scrollbar(self):
        start = self.css.index(".github-activity {")
        block = self.css[start:self.css.index("/* ---------- Toolbox", start)]
        self.assertIn("fill: var(--accent);", block)
        self.assertIn("background: var(--accent);", block)
        self.assertNotIn("var(--available)", block)
        self.assertNotIn("var(--green", block)
        self.assertIn("overflow: visible;", block)
        self.assertNotIn("overflow-x: auto", block)
        self.assertIn(".github-activity__scroll::-webkit-scrollbar", self.css)
        self.assertIn("scrollbar-width: none;", self.css)

    def test_heatmap_adds_details_months_and_summary(self):
        snapshot = site.CONTRIBUTIONS["days"]
        total = sum(day["count"] for day in snapshot)
        active_days = sum(1 for day in snapshot if day["count"] > 0)
        peak = max(snapshot, key=lambda d: d["count"])
        for code in self.codes:
            t = site.T[code]["github"]
            source = self.sources[self.home(code)]
            github = source.split('<section class="section" id="github">', 1)[1].split("</section>", 1)[0]
            self.assertIn('data-day-template=', github, code)
            self.assertIn('class="github-activity__tooltip"', github, code)
            self.assertIn(f'data-count="{active_days}"', github, code)
            self.assertIn(site.esc(t["peakValue"].format(date=peak["date"], count=peak["count"])), github, code)
            self.assertEqual(github.count("data-month="), 13, code)
            self.assertIn(f'data-month="0" data-total="{total}"', github, code)
            self.assertIn(site.esc(t["heatmap"]["keys"]), source, code)
            self.assertIn(site.esc(t["heatmap"]["allYear"]), github, code)
            for name in t["heatmap"]["months"]:
                self.assertIn(site.esc(name), github, code)

    def test_fonts_are_ofl_and_no_zpix_is_published(self):
        for name in ("PressStart2P.woff2", "PixelifySans.woff2",
                     "NotoSansSC-Headings.woff2", "NotoSansKR-Headings.woff2"):
            font = self.dist / "fonts" / name
            self.assertEqual(font.read_bytes()[:4], b"wOF2", name)
            self.assertIn(f"/fonts/{name}", self.css)
        self.assertFalse([p for p in (self.dist / "fonts").iterdir() if p.suffix == ".ttf"])
        for name in ("OFL-PressStart2P.txt", "OFL-PixelifySans.txt",
                     "OFL-NotoSansSC.txt", "OFL-NotoSansKR.txt"):
            self.assertTrue((self.dist / "fonts" / name).is_file(), name)
        self.assertIn('--font-display: "Pixelify Sans", "Noto Sans SC Headings", "Noto Sans KR Headings"', self.css)
        self.assertIn('--font-mono: "Cascadia Code", "Cascadia Mono"', self.css)
        for code in self.codes:
            home = self.sources[self.home(code)]
            self.assertIn('/fonts/PressStart2P.woff2" as="font" type="font/woff2" crossorigin', home)
            self.assertIn('/fonts/PixelifySans.woff2" as="font" type="font/woff2" crossorigin', home)
            self.assertIn('fetchpriority="high"', home)
            if code in ("zh", "zh-hant", "ja"):
                self.assertIn("/fonts/NotoSansSC-Headings.woff2", home)
                self.assertNotIn("NotoSansKR-Headings.woff2", home)
            elif code == "ko":
                self.assertIn("/fonts/NotoSansKR-Headings.woff2", home)
                self.assertNotIn("NotoSansSC-Headings.woff2", home)
            else:
                self.assertNotIn("NotoSansSC-Headings.woff2", home)
                self.assertNotIn("NotoSansKR-Headings.woff2", home)
        self.assertFalse([p for p in self.dist.rglob("*") if "zpix" in p.name.lower()])

    def test_display_typography_theme_and_scroll_hint(self):
        for selector in (".hero__title {", ".section-title {", ".direction-card__title {",
                         ".principle h3 {", ".blog-post h1 {", ".blog-post__body h2 {",
                         ".research-panel h2 {", ".concept-card h2 {"):
            start = self.css.index(selector)
            block = self.css[start:self.css.index("}", start)]
            self.assertIn("font-family: var(--font-display)", block, selector)
            self.assertIn("font-weight: 700", block, selector)
        kicker = self.css[self.css.index(".section-kicker {"):]
        kicker = kicker[:kicker.index("}")]
        self.assertIn("font-family: var(--font-mono)", kicker)
        self.assertNotIn("--font-pixel", kicker)
        for snippet in ("text-autospace: normal", "text-wrap: pretty", "--dimmer: #5a6274",
                        "mask-image: linear-gradient(to bottom, #000 calc(100% - 56px), transparent 100%)",
                        ".portrait-stage::after",
                        ".hero__scroll-pointer",
                        "scroll-pointer 1.6s steps(4) infinite"):
            self.assertIn(snippet, self.css)
        self.assertIn("@media (prefers-reduced-motion: no-preference) {\n  .hero__scroll {", self.css)
        for code in self.codes:
            home = self.sources[self.home(code)]
            self.assertIn('data-scroll-hint', home)
            self.assertIn('href="#research"', home)
            self.assertIn(f'aria-label="{site.esc_attr(site.T[code]["hero"]["scroll"])}"', home)
            blog = f"/{site.LOCALE_BY_CODE[code]['path']}/blog/"
            self.assertNotIn("data-scroll-hint", self.sources[blog])
        self.assertIn("data-scroll-hint", self.site_js)
        self.assertIn("is-hidden", self.site_js)

    def test_cta_arrows_stay_with_their_label(self):
        for code in self.codes:
            data = json.loads((site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8"))
            self.assertTrue(data["hero"]["cta1"].endswith("\xa0▸"), code)
            self.assertTrue(data["hero"]["cta2"].endswith("\xa0▸"), code)
            self.assertTrue(data["contact"]["cta"].endswith("\xa0▸"), code)
            raw = (site.I18N_SRC / f"{code}.json").read_text(encoding="utf-8")
            self.assertNotIn(" ▸", raw, code)

    def test_markdown_mixed_link_types(self):
        result = site.inline("[Story](/en/blog/) and [Source](https://github.com/BerryUIKI)")
        self.assertEqual(result, '<a href="/en/blog/">Story</a> and '
                         '<a href="https://github.com/BerryUIKI" target="_blank" rel="noopener">Source</a>')
        for unsafe in ("javascript:alert", "//example.com", "data:text/html,test"):
            self.assertNotIn("<a ", site.inline(f"[Unsafe]({unsafe})"))
        self.assertIn('<pre tabindex="0"><code>', site.md_to_html("```text\nline\n```"))


if __name__ == "__main__":
    unittest.main()
