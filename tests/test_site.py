"""Offline checks for the production build (no browser or third-party packages)."""
import contextlib
import io
import json
from collections import Counter
from datetime import date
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

    def test_home_has_no_placeholder_credentials(self):
        for locale in site.LANGS:
            source = self.sources[f"/{locale}/"]
            for term in ("Acme", "Nova Labs", "Pixel Works", "Sarah Kim", "Daniel Chen",
                         "Mia Zhou", "Placeholder", "占位", "2,000+", "34%", "60%"):
                self.assertNotIn(term, source)
            self.assertIn(site.T[locale]["principles"]["title"], source)
            self.assertIn(site.T[locale]["hero"]["subtitle"], source)
        self.assertIn("温柔受", self.sources["/zh/"])

    def test_repository_counts_are_derived_and_labelled(self):
        snapshot = site.GITHUB_SNAPSHOT
        repos = snapshot["repositories"]
        self.assertEqual(len(repos), len({r["name"] for r in repos}))
        date.fromisoformat(snapshot["checked_on"])
        for repo in repos:
            self.assertEqual(repo["url"], "https://github.com/BerryUIKI/" + repo["name"])
        counts = [len(repos), sum(not r["isFork"] for r in repos), len(site.CASES)]
        for locale in site.LANGS:
            source = self.sources[f"/{locale}/"]
            for count in counts:
                self.assertIn(f'class="about-stats__num">{count}</div>', source)
            self.assertIn(snapshot["checked_on"], source)
            for label in site.T[locale]["about"]["statsLabels"]:
                self.assertIn(label, source)

    def test_every_story_has_sources_and_bilingual_sections(self):
        slugs = {case["slug"] for case in site.CASES}
        self.assertEqual(len(slugs), len(site.CASES))
        for case in site.CASES:
            date.fromisoformat(case["checked_on"])
            self.assertTrue(case["sources"])
            for locale in site.LANGS:
                self.assertGreaterEqual(len(case[locale]["story"]), 4)
                route = f'/{locale}/work/{case["slug"]}/'
                self.assertIn(route, self.pages)
                self.assertIn(f'/{locale}/blog/{case[locale]["post"]}/', self.pages)
                for section in case[locale]["story"]:
                    self.assertTrue(section["title"])
                    self.assertTrue(section["paragraphs"])
        for locale in site.LANGS:
            for col in site.T[locale]["skills"]["cols"]:
                self.assertTrue(col["projects"])
                for project in col["projects"]:
                    if "slug" in project:
                        self.assertIn(project["slug"], slugs)

    def test_legacy_case_redirects(self):
        sitemap = (self.dist / "sitemap.xml").read_text(encoding="utf-8")
        for case in site.CASES:
            for alias in case.get("aliases", []):
                for locale in site.LANGS:
                    old = f"/{locale}/work/{alias}/"
                    new = f'/{locale}/work/{case["slug"]}/'
                    self.assertIn('content="noindex,follow"', self.sources[old])
                    self.assertIn(f'content="0;url={new}"', self.sources[old])
                    self.assertIn(f'href="{site.SITE_URL}{new}"', self.sources[old])
                    self.assertNotIn(old, sitemap)

    def test_internal_links_fragments_and_assets(self):
        for route, page in self.pages.items():
            self.assertFalse([key for key, n in Counter(page.ids).items() if n > 1], route)
            for href in page.links + page.assets:
                # Absolute project websites share the GitHub Pages origin but live
                # in other repositories, outside this site's build.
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
            if route in ("/", "/m/") or 'content="noindex,follow"' in source:
                continue
            self.assertEqual(sum(tag == "h1" for tag, _ in page.elements), 1, route)
            self.assertIn(f'rel="canonical" href="{site.SITE_URL}{route}"', source)
            self.assertIn('name="description" content="', source)
            self.assertIn('property="og:image"', source)
            schema = json.loads("".join(page.schema_text))
            expected_url = site.SITE_URL if schema["@type"] == "Person" else site.SITE_URL + route
            self.assertEqual(schema["url"], expected_url)
            self.assertIn("main-content", page.ids)
            for tag, attrs in page.elements:
                if tag == "link" and attrs.get("rel") == "alternate":
                    self.assertIn(urlsplit(attrs["href"]).path, self.pages, route)

    def test_blog_pairs_and_revision_dates(self):
        posts = site.load_posts()
        pairs = Counter((p["translation"], p["lang"]) for p in posts)
        self.assertTrue(all(n == 1 for n in pairs.values()))
        for post in posts:
            source = self.sources[f'/{post["lang"]}/blog/{post["slug"]}/']
            self.assertGreaterEqual(post["updated"], post["date"])
            schema = json.loads("".join(Page(source).schema_text))
            self.assertEqual(schema["datePublished"], post["date"].isoformat())
            self.assertEqual(schema["dateModified"], post["updated"].isoformat())
            self.assertNotRegex(post["body"], r"\[[^\]]+\]\((?:https?://|/)")
            for other in posts:
                if other["translation"] == post["translation"]:
                    path = f'/{other["lang"]}/blog/{other["slug"]}/'
                    self.assertIn(f'href="{path}" lang="{other["lang"]}"', source)
                    self.assertIn(site.SITE_URL + path, source)
            self.assertEqual(sum(p["translation"] == post["translation"] for p in posts), len(site.LANGS))

    def test_sitemap_only_lists_current_pages(self):
        tree = ET.fromstring((self.dist / "sitemap.xml").read_text(encoding="utf-8"))
        urls = [node.text for node in tree.findall(".//{*}loc")]
        self.assertEqual(len(urls), len(set(urls)))
        for url in urls:
            self.assertIn(urlsplit(url).path, self.pages)

    def test_markdown_mixed_link_types(self):
        result = site.inline("[Story](/en/work/taleno/) and [Source](https://github.com/BerryUIKI/Taleno)")
        self.assertEqual(result, '<a href="/en/work/taleno/">Story</a> and '
                         '<a href="https://github.com/BerryUIKI/Taleno" target="_blank" rel="noopener">Source</a>')
        for unsafe in ("javascript:alert", "//example.com", "data:text/html,test"):
            self.assertNotIn("<a ", site.inline(f"[Unsafe]({unsafe})"))


if __name__ == "__main__":
    unittest.main()
