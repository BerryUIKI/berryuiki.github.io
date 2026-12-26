# -*- coding: utf-8 -*-
"""
BerryUIKI — 个人网站静态生成器（纯 Python 标准库，无依赖）

- 7 语 i18n：locales.json + 每语言一个键值文件（src/i18n/<code>.json）
- 每种语言独立 URL / 独立页面与 hreflang；根路径按浏览器语言检测跳转
- Pixel Lab 视觉：暗色默认 + 可切换浅色主题、像素点缀、微型研究演示
- 博客：Markdown 预渲染为 HTML（src/content/posts/*.md 可留空）

用法: python build_site.py  （输出到 dist/）
"""
import hashlib
import html as html_mod
import json
import re
import shutil
from datetime import date, datetime, time, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from github_contributions import load_snapshot

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
ASSETS_SRC = SRC / "assets"
POSTS_SRC = SRC / "content" / "posts"
RESEARCH_SRC = SRC / "content" / "research"
I18N_SRC = SRC / "i18n"
PUBLIC_DIR = ROOT / "public"

# 资源版本号（内容哈希）—— CSS/JS 变更后 URL 自动变化
CSS_V = ""
PORTRAIT_V = hashlib.sha256((ASSETS_SRC / "portrait.webp").read_bytes()).hexdigest()[:8]
JS_V = ""

BASE = ""
SITE_URL = "https://berryuiki.com"
PERSON_ID = SITE_URL + "/#person"
INDEX_ROBOTS = "index,follow,max-image-preview:large"

# ============================================================
# i18n 配置与内容
# ============================================================
LOCALE_CONFIG = json.loads((I18N_SRC / "locales.json").read_text(encoding="utf-8"))
LOCALES = LOCALE_CONFIG["locales"]
LOCALE_CODES = [loc["code"] for loc in LOCALES]
LOCALE_BY_CODE = {loc["code"]: loc for loc in LOCALES}
DEFAULT_LOCALE = LOCALE_CONFIG["default"]

T = {code: json.loads((I18N_SRC / f"{code}.json").read_text(encoding="utf-8")) for code in LOCALE_CODES}
SOCIAL_PROFILES = ["https://github.com/BerryUIKI", "https://x.com/BerryUIKI"]
RESEARCH_UI = json.loads((RESEARCH_SRC / "ui.json").read_text(encoding="utf-8"))
RESEARCH_PROJECTS = sorted(
    (json.loads(path.read_text(encoding="utf-8")) for path in RESEARCH_SRC.glob("*.json") if path.name != "ui.json"),
    key=lambda project: project["number"],
)
RESEARCH_BY_SLUG = {project["slug"]: project for project in RESEARCH_PROJECTS}

GITHUB_SNAPSHOT = json.loads((SRC / "content" / "github-public.json").read_text(encoding="utf-8"))
CONTRIBUTIONS = load_snapshot()

# Section order: Hero, About, Research, Notes, Contributions, Toolbox, Principles, Contact.
# Notes is hidden (and removed from navigation) until posts exist.
ANCHORS = ["about", "research", "notes", "github", "toolbox", "creations", "principles", "contact"]
SECTION_INDEX = {anchor: i for i, anchor in enumerate(ANCHORS, 1)}

# Brand guide chart standard: heatmap on a 24px pitch, square corners.
HEAT_X0, HEAT_Y0 = 36, 30
HEAT_PITCH, HEAT_CELL = 24, 18

# Original pixel-art glyphs for the collection demo (8x8 grids).
PIXEL_COLORS = {"P": "#FF5FA2", "p": "#FF9BC6", "C": "#49E0C2", "W": "#CDD6E8", "D": "#6E7A93"}
COLLECTION_ICONS = [
    ["..P..P..", "..PPPP..", ".PPYpPP.", "PPPYYPPP", ".PPYpPP.", "..PPPP..", "..P..P..", "........"],
    ["..CCCC..", ".CCC....", "CCC.....", "CCC.....", "CCC.....", "CCC.....", ".CCC....", "..CCCC.."],
    ["....C...", "....C...", "...CCC..", "CCCCCCCC", "...CCC..", "....C...", "....C...", "........"],
    ["........", "..WWWW..", ".WWWWWW.", "WWWWWWWW", "WWWWWWWW", ".WWWWWW.", "........", "........"],
    ["........", ".PP..PP.", "PPPPPPPP", "PPPPPPPP", ".PPPPPP.", "..PPPP..", "...PP...", "........"],
    ["..P.P...", ".PPPPP..", "..P.P...", "...C....", "...C....", "..CC....", "...C....", "........"],
]
SLOT_ICONS = {
    "desktop": ["..CCC...", ".C...C..", "C.CCC.C.", "C.CCC.C.", "C.....C.", ".C...C..", "..CCC...", "........"],
    "editing": ["....P...", "...P....", "..P.....", ".PPPPPP.", "....P...", "...P....", "..P....P", "........"],
    "agents": ["..CCCC..", ".C....C.", "C..PP..C", "C.P..P.C", "C.P..P.C", "C..PP..C", ".C....C.", "..CCCC.."],
    "web": ["CCCCCCCC", "C......C", "C.CCCC.C", "C.C..C.C", "C.CCCC.C", "C......C", "CCCCCCCC", "........"],
}
PIXEL_COLORS["Y"] = "#FFE3EC"


def esc(s: str) -> str:
    return html_mod.escape(str(s), quote=True)


esc_attr = esc


def locale_path(code: str, suffix: str = "/") -> str:
    """Site-root-relative path for a locale page, e.g. /zh/blog/."""
    return f"/{LOCALE_BY_CODE[code]['path']}{suffix}"


def kicker(index: int, key: str, t: dict) -> str:
    """Section label like // 01 Research, in the page's own language."""
    return f"// {index:02d} {t['nav'][key]}"


def switch_paths(suffix: str = "/") -> dict:
    return {code: locale_path(code, suffix) for code in LOCALE_CODES}


def active_anchors(posts: list, locale: str) -> list:
    """Section navigation for a home page; Notes appears only when that locale has posts."""
    has_notes = any(p["lang"] == locale for p in posts)
    return [a for a in ANCHORS if a != "notes" or has_notes]


def cta_label(text: str) -> str:
    """Render a CTA string ending in NBSP + arrow as a text span and an animated arrow."""
    label = text.replace(" ▸", "").replace("▸", "").strip()
    return f'<span class="btn__text">{esc(label)}</span><span class="arrow" aria-hidden="true">▸</span>'


def pixel_icon(rows, label="") -> str:
    rects = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in PIXEL_COLORS:
                rects.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{PIXEL_COLORS[ch]}"/>')
    return f'<svg class="pixel-icon" viewBox="0 0 8 8" shape-rendering="crispEdges" aria-hidden="true" focusable="false">{"".join(rects)}</svg>'


BERRY_MOO = (SRC / "berrymoo.html").read_text(encoding="utf-8")


def slot_icon(name: str) -> str:
    rows = SLOT_ICONS[name]
    if name == "desktop":
        rows = [r.replace("C", "W") for r in rows]
    elif name == "agents":
        rows = [r.replace("C", "W") for r in rows]
    return pixel_icon(rows)


# ============================================================
# 组件渲染
# ============================================================
def lang_switch(locale: str, locale_paths: dict) -> str:
    loc = LOCALE_BY_CODE[locale]
    t = T[locale]
    links = []
    for other in LOCALES:
        code = other["code"]
        current = ' aria-current="true"' if code == locale else ""
        links.append(
            f'<a href="{BASE}{esc_attr(locale_paths[code])}" lang="{esc_attr(other["htmlLang"])}" '
            f'hreflang="{esc_attr(other["hreflang"])}" data-lang="{esc_attr(code)}"{current}>{esc(other["label"])}</a>'
        )
    globe = (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        'stroke-linecap="round" stroke-linejoin="round" focusable="false">'
        '<circle cx="12" cy="12" r="9"></circle>'
        '<path d="M3 12h18M12 3c2.8 2.7 2.8 15.3 0 18M12 3c-2.8 2.7-2.8 15.3 0 18"></path>'
        '</svg>'
    )
    return (
        f'<details class="lang-switch">'
        f'<summary><span class="sr-only">{esc(t["nav"]["language"])}: {esc(loc["label"])}</span>'
        f'<span class="lang-switch__icon" aria-hidden="true">{globe}</span>'
        f'<span class="lang-switch__full">{esc(loc["short"])}</span>'
        f'<span class="lang-switch__short">{esc(loc["short"])}</span></summary>'
        f'<div class="lang-switch__menu" role="group" aria-label="{esc_attr(t["nav"]["language"])}">{"".join(links)}</div>'
        f"</details>"
    )


def render_nav(locale: str, locale_paths=None, anchors=None) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    locale_paths = {**switch_paths("/"), **(locale_paths or {})}
    anchors = anchors or ANCHORS
    section_links = "".join(
        f'<li><a href="{BASE}/{path}/#{a}">{esc(t["nav"][a])}</a></li>' for a in anchors
    )
    mobile_links = "".join(
        f'<a href="{BASE}/{path}/#{a}">{esc(t["nav"][a])}</a>' for a in anchors
    )
    return f"""
<nav class="global-nav" aria-label="{esc_attr(t["nav"]["primary"])}">
  <div class="scroll-progress" role="progressbar" aria-label="{esc_attr(t["ui"]["progress"]["label"])}" aria-valuemin="0" aria-valuemax="100" aria-valuenow="0"><span></span></div>
  <a class="global-nav__logo" href="{BASE}/{path}/" aria-label="BerryUIKI — {esc_attr(t["nav"]["home"])}">BerryUIKI<span class="logo-heart" aria-hidden="true"></span></a>
  <ul class="global-nav__links">{section_links}</ul>
  <div class="global-nav__actions">
    <button class="nav-icon" type="button" data-open-palette aria-label="{esc_attr(t["ui"]["palette"]["open"])}" title="{esc_attr(t["ui"]["palette"]["shortcut"])}">⌘</button>
    {lang_switch(locale, locale_paths)}
    <button class="nav-menu-toggle" id="nav-menu-toggle" type="button" aria-label="{esc_attr(t["nav"]["openMenu"])}" data-open-label="{esc_attr(t["nav"]["openMenu"])}" data-close-label="{esc_attr(t["nav"]["closeMenu"])}" aria-controls="mobile-nav" aria-expanded="false">
      <span></span><span></span>
    </button>
  </div>
  <div class="global-nav__mobile" id="mobile-nav">{mobile_links}</div>
</nav>"""


def render_hero(locale: str) -> str:
    t = T[locale]
    hero = t["hero"]
    name = esc(hero["name"]) if locale in ("zh", "zh-hant") else ""
    handle = "@BerryUIKI" if name else "BerryUIKI"
    path = LOCALE_BY_CODE[locale]["path"]
    return f"""
<section class="hero" id="top">
  <canvas class="hero__flow" aria-hidden="true"></canvas>
  <div class="container">
    <div class="hero__main">
      <div class="hero__copy">
        <p class="hero__eyebrow">
          <button class="hero__prompt" type="button" data-open-terminal aria-label="{esc_attr(hero["terminalLabel"])}" title="{esc_attr(t["ui"]["terminal"]["open"])}">
            <span class="hero__prompt-text">{esc(hero["eyebrow"])}</span><span class="cursor" aria-hidden="true"></span>
          </button>
        </p>
        <h1 class="hero__title" tabindex="-1">{esc(hero["title"])}</h1>
        <p class="hero__identity">{name} <span>{handle}</span></p>
        <p class="hero__subtitle">{esc(hero["subtitle"])}</p>
        <p class="hero__subtitle2">{esc(hero["subtitle2"])}</p>
        <div class="hero__ctas">
          <a class="btn btn-primary" href="{BASE}/{path}/#research">{cta_label(hero["cta1"])}</a>
          <a class="btn btn-secondary" href="{BASE}/{path}/#contact">{cta_label(hero["cta2"])}</a>
        </div>
      </div>
      <figure class="hero__portrait" data-tilt>
        <span class="frame-corner frame-corner--tl" aria-hidden="true"></span>
        <span class="frame-corner frame-corner--tr" aria-hidden="true"></span>
        <span class="frame-corner frame-corner--bl" aria-hidden="true"></span>
        <span class="frame-corner frame-corner--br" aria-hidden="true"></span>
        <img src="{BASE}/assets/avatar.webp" alt="{esc_attr(t["about"]["portraitAlt"])}" width="720" height="720" fetchpriority="high" decoding="async" />
      </figure>
    </div>
  </div>
  <a class="hero__scroll" href="#about" data-scroll-hint aria-label="{esc_attr(hero["scroll"])}">
    <svg class="hero__scroll-pointer" width="18" height="18" viewBox="0 0 12 12" shape-rendering="crispEdges" aria-hidden="true" focusable="false"><path fill="currentColor" d="M5 1h2v5H5zM2 6h8v1H2zM3 7h6v1H3zM4 8h4v1H4zM5 9h2v1H5z"/></svg>
    <span aria-hidden="true">scroll</span>
  </a>
</section>"""


def render_demo_writing(locale: str) -> str:
    t = T[locale]
    d = t["demos"]
    w = d["writing"]
    return f"""
<div class="demo demo--writing" data-demo="writing" data-sample="{esc_attr(w["sample"])}" data-doc-label="{esc_attr(w["docLabel"])}" data-dirty-label="{esc_attr(w["dirty"])}" data-saved-label="{esc_attr(w["saved"])}">
  <div class="demo__bar"><span class="demo__title">{esc(w["docLabel"])}</span><span class="demo__status" data-writing-state role="status">{esc(w["saved"])}</span></div>
  <div class="demo__tabs" role="tablist" aria-label="{esc_attr(w["label"])}">
    <button type="button" role="tab" id="demo-w-tab-0" aria-selected="true" aria-controls="demo-w-pane-0" data-writing-view="reading" tabindex="0">{esc(w["reading"])}</button>
    <button type="button" role="tab" id="demo-w-tab-1" aria-selected="false" aria-controls="demo-w-pane-1" data-writing-view="writing" tabindex="-1">{esc(w["writing"])}</button>
    <button type="button" role="tab" id="demo-w-tab-2" aria-selected="false" aria-controls="demo-w-pane-2" data-writing-view="source" tabindex="-1">{esc(w["source"])}</button>
  </div>
  <div class="demo__pane" id="demo-w-pane-0" role="tabpanel" aria-labelledby="demo-w-tab-0" data-writing-pane="reading"><div class="demo__doc" data-writing-render></div></div>
  <div class="demo__pane" id="demo-w-pane-1" role="tabpanel" aria-labelledby="demo-w-tab-1" data-writing-pane="writing" hidden><textarea class="demo__editor" data-writing-input aria-label="{esc_attr(w["docLabel"])}" spellcheck="false" rows="4"></textarea></div>
  <div class="demo__pane" id="demo-w-pane-2" role="tabpanel" aria-labelledby="demo-w-tab-2" data-writing-pane="source" hidden><pre class="demo__code"><code data-writing-source></code></pre></div>
  <div class="demo__foot"><span class="demo__hint">{esc(d["hint"])}</span><button type="button" class="demo__reset" data-demo-reset>{esc(d["reset"])}</button></div>
</div>"""


def render_demo_collection(locale: str) -> str:
    t = T[locale]
    d = t["demos"]
    c = d["collection"]
    figures = "".join(
        f'<figure class="collection__item" data-collection-item="{i}" data-favorite="false" hidden>'
        f'<div class="collection__art">{pixel_icon(COLLECTION_ICONS[i])}</div>'
        f'<figcaption>{esc(name)}</figcaption></figure>'
        for i, name in enumerate(c["items"])
    )
    return f"""
<div class="demo demo--collection" data-demo="collection" data-counter="{esc_attr(c["counter"])}" data-favorite-label="{esc_attr(c["favorite"])}" data-favorited-label="{esc_attr(c["favorited"])}" data-empty-label="{esc_attr(c["empty"])}">
  <div class="demo__bar"><span class="demo__title">{esc(c["label"])}</span><span class="demo__status" data-collection-counter role="status"></span></div>
  <div class="demo__filters" role="group" aria-label="{esc_attr(c["label"])}">
    <button type="button" data-collection-filter="all" aria-pressed="true">{esc(c["all"])}</button>
    <button type="button" data-collection-filter="favorites" aria-pressed="false">{esc(c["favorites"])}</button>
  </div>
  <div class="collection__stage" data-collection-stage tabindex="0" role="group" aria-label="{esc_attr(c["label"])}">
    <button type="button" class="demo__nav" data-collection-prev aria-label="{esc_attr(c["prev"])}">◂</button>
    <div class="collection__viewport">{figures}<p class="collection__empty" data-collection-empty hidden>{esc(c["empty"])}</p></div>
    <button type="button" class="demo__nav" data-collection-next aria-label="{esc_attr(c["next"])}">▸</button>
  </div>
  <div class="demo__foot">
    <button type="button" class="collection__fav" data-collection-fav aria-pressed="false"><span class="collection__heart" aria-hidden="true">♡</span> <span data-collection-fav-label>{esc(c["favorite"])}</span></button>
    <span class="demo__hint">{esc(d["hint"])}</span>
    <button type="button" class="demo__reset" data-demo-reset>{esc(d["reset"])}</button>
  </div>
</div>"""


def render_demo_agent(locale: str) -> str:
    t = T[locale]
    d = t["demos"]
    a = d["agent"]
    steps = [(a["gather"], ""), (a["draft"], ""), (a["write"], "")]
    step_html = "".join(
        f'<li class="agent-step" data-agent-step="{i}">'
        f'<span class="agent-step__n">{i + 1:02d}</span>'
        f'<span class="agent-step__label">{esc(label)}</span>'
        f'<span class="agent-step__mark" aria-hidden="true"></span></li>'
        for i, (label, _) in enumerate(steps)
    )
    return f"""
<div class="demo demo--agent" data-demo="agent" data-ready-label="{esc_attr(a["ready"])}" data-paused-label="{esc_attr(a["paused"])}" data-waiting-label="{esc_attr(a["waiting"])}" data-approved-label="{esc_attr(a["approved"])}" data-rejected-label="{esc_attr(a["rejected"])}" data-step-template="{esc_attr(a["step"])}">
  <div class="demo__bar"><span class="demo__title">{esc(a["label"])}</span><span class="demo__status" data-agent-status role="status">{esc(a["ready"])}</span></div>
  <ol class="agent-steps">{step_html}</ol>
  <div class="agent-feedback">
    <p class="agent-note" data-agent-note aria-live="polite"></p>
    <div class="agent-trace" aria-hidden="true" hidden>
      <code><b>await</b> write(<i>"notes.md"</i>);</code>
      <code><i>✓</i> local.commit() <i>→ OK</i></code>
    </div>
  </div>
  <div class="demo__foot">
    <button type="button" class="btn-small btn-small--primary" data-agent-run>{esc(a["run"])}</button>
    <button type="button" class="btn-small" data-agent-approve disabled>{esc(a["approve"])}</button>
    <button type="button" class="btn-small" data-agent-reject disabled>{esc(a["reject"])}</button>
    <button type="button" class="demo__reset" data-demo-reset>{esc(d["reset"])}</button>
  </div>
</div>"""


def render_demo_evidence(locale: str) -> str:
    example = T[locale]["demos"]["evidence"]
    claims = "".join(
        f'<details><summary>{esc(c["answer"])} <span>[{i}]</span></summary>'
        f'<blockquote><strong>{esc(c["source"])}</strong> · {esc(c["body"])}</blockquote></details>'
        for i, c in enumerate(example["claims"], 1)
    )
    return f"""
<div class="demo demo--evidence" data-demo="evidence">
  <div class="demo__bar">{esc(example["label"])} <span class="demo__status">Indexa</span></div>
  <p>{esc(example["question"])}</p>
  {claims}
</div>"""


def render_research(locale: str, posts: list) -> str:
    t = T[locale]
    r = t["research"]
    ui = RESEARCH_UI[locale]
    demos = {
        "agent": ("CowBot", "cowbot", render_demo_agent),
        "evidence": ("Indexa", "indexa", render_demo_evidence),
        "collection": ("Omera", "omera", render_demo_collection),
        "writing": ("Taleno", None, render_demo_writing),
    }
    links, cards = [], []
    if len(demos) != len(r["items"]):
        raise ValueError(f"Missing prototype translation for {locale}")
    for (key, (project, slug, render_demo)), item in zip(demos.items(), r["items"]):
        if len(cards) < 3:
            links.append(
                f'<a href="#demo-{key}"><span>{esc(item["n"])} ↘</span>{esc(project)}</a>'
            )
        related = "".join(
            f'<a class="case-link" href="{locale_path(locale, "/blog/" + post["slug"] + "/")}">{esc(post["title"])} →</a>'
            for post in posts if post["lang"] == locale and post.get("demo") == key
        )
        if slug:
            project_name = RESEARCH_BY_SLUG[slug]["name"]
            project_link = (
                f'<a class="project-link" href="{locale_path(locale, f"/research/{slug}/")}">'
                f'{esc(project_name)} <span>{esc(ui["projectDetails"])} →</span></a>'
            )
            repo_link = (
                f'<a class="project-repo" href="https://github.com/BerryUIKI/{project}" '
                f'target="_blank" rel="noopener">GitHub ↗</a>'
            )
        else:
            project_name = project
            project_link = (
                f'<a class="project-link" href="https://github.com/BerryUIKI/{project}" '
                f'target="_blank" rel="noopener">{esc(project)} <span>GitHub ↗</span></a>'
            )
            repo_link = ""
        cards.append(
            f'<article class="direction-card card" id="demo-{key}" tabindex="-1" data-reveal>'
            f'<div class="direction-card__text">'
            f'<div class="direction-card__head"><span class="direction-card__n">{esc(item["n"])}</span>'
            f'<div class="direction-card__links">{project_link}{repo_link}</div></div>'
            f'<h3 class="direction-card__title">{esc(item["title"])}</h3>'
            f'<p class="direction-card__desc">{esc(item["desc"])}</p>'
            f'<p class="direction-card__concept">{esc(ui["conceptBadge"])} · {esc(ui["concept"])}</p>'
            f'<details class="direction-card__notes"><summary class="direction-card__label">{esc(item["notesLabel"])}</summary>'
            f'<p class="direction-card__note">{esc(item["notes"])}</p></details>{related}'
            f'</div>'
            f'<div class="direction-card__demo">{render_demo(locale)}</div>'
            f"</article>"
        )
    recent_projects = sorted(
        (p for p in RESEARCH_PROJECTS if p.get("recentDate") and p["locales"][locale].get("recent")),
        key=lambda p: p["recentDate"], reverse=True,
    )
    recent_links = ' <span aria-hidden="true">·</span> '.join(
        f'<a href="{locale_path(locale, f"/research/{p["slug"]}/")}">{esc(p["locales"][locale]["recent"])}</a>'
        for p in recent_projects
    )
    recent_line = (
        f'<p class="research-recent"><span>{esc(r["recent"])}</span>{recent_links}</p>'
        if recent_links else ""
    )
    return f"""
<section class="section" id="research">
  <div class="container">
    <div class="section-head" data-reveal>
      <p class="section-kicker">{esc(kicker(SECTION_INDEX["research"], "research", t))}</p>
      <h2 class="section-title">{esc(r["title"])}</h2>
      <p class="section-sub">{esc(r["subtitle"])}</p>
      <p class="research-disclosure"><strong>{esc(ui["concept"])}</strong> · {esc(ui["conceptDisclosure"])}</p>
      {recent_line}
    </div>
    <nav class="prototype-links" aria-label="{esc_attr(r["title"])}">{"".join(links)}</nav>
    <div class="directions-grid">{"".join(cards[:3])}</div>
    <details class="more-projects">
      <summary>{esc(r["more"])} · Taleno</summary>
      <div class="directions-grid">{"".join(cards[3:])}</div>
    </details>
  </div>
</section>"""


def new_tab_attrs(locale: str) -> str:
    hint = esc_attr(T[locale]["gallery"]["newTab"])
    return f'target="_blank" rel="noopener" aria-description="{hint}" title="{hint}"'


def render_about(locale: str) -> str:
    t = T[locale]
    a = t["about"]
    chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in a["chips"])
    return f"""
<section class="section" id="about">
  <div class="container about-grid">
    <div class="about-text" data-reveal>
      <div class="section-head">
        <p class="section-kicker">{esc(kicker(SECTION_INDEX["about"], "about", t))}</p>
        <h2 class="section-title">{esc(a["title"])}</h2>
        <p class="section-sub">{esc(a["subtitle"])}</p>
      </div>
      <p>{esc(a["p1"])}</p>
      <p>{esc(a["p2"])}</p>
      <div class="about-chips">{chips}</div>
    </div>
    <figure class="about-portrait card" data-reveal>
      <div class="portrait-stage" data-tilt>
        <img src="{BASE}/assets/portrait.webp?v={PORTRAIT_V}" alt="{esc_attr(a["portraitAlt"])}" width="960" height="1200" loading="lazy" />
        <img src="{BASE}/assets/illustration.webp" alt="{esc_attr(a["avatarAlt"])}" width="960" height="1200" loading="lazy" hidden />
        <canvas aria-hidden="true" hidden></canvas>
      </div>
      <figcaption hidden>
        <button type="button" aria-pressed="true">{esc(a["portraitLabel"])}</button>
        <button type="button" aria-pressed="false">{esc(a["avatarLabel"])}</button>
      </figcaption>
      <a class="album-link" href="{locale_path(locale, '/creations/')}" {new_tab_attrs(locale)}>{esc(t["gallery"]["title"])} ↗</a>
    </figure>
  </div>
</section>"""


def render_contributions(locale: str) -> str:
    t = T[locale]["github"]["heatmap"]
    days = CONTRIBUTIONS["days"]
    first = date.fromisoformat(days[0]["date"])
    last = date.fromisoformat(days[-1]["date"])
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks = (last - start).days // 7 + 1
    total = sum(day["count"] for day in days)
    active_days = sum(1 for day in days if day["count"] > 0)
    peak = max(days, key=lambda d: d["count"])
    month_totals = [0] * 12
    updated = CONTRIBUTIONS["updated_at"][:10]
    labels, cells = [], []
    for day in days:
        current = date.fromisoformat(day["date"])
        month_totals[current.month - 1] += day["count"]
        week, weekday = divmod((current - start).days, 7)
        x, y = HEAT_X0 + week * HEAT_PITCH, HEAT_Y0 + weekday * HEAT_PITCH
        if (current.day == 1 or (current == first and current.day < 15)) and week < weeks - 2:
            labels.append(f'<text x="{x}" y="15" aria-hidden="true">{esc(t["months"][current.month - 1])}</text>')
        label = t["dayLabel"].format(date=day["date"], count=day["count"])
        cells.append(
            f'<rect class="github-activity__day" data-date="{day["date"]}" data-level="{day["level"]}" '
            f'data-count="{day["count"]}" x="{x}" y="{y}" width="{HEAT_CELL}" height="{HEAT_CELL}">'
            f"<title>{esc(label)}</title></rect>"
        )
    for i, row in enumerate((1, 3, 5)):
        labels.append(f'<text x="0" y="{HEAT_Y0 + 9 + row * HEAT_PITCH}" aria-hidden="true">{esc(t["weekdays"][i])}</text>')
    legend = "".join(f'<span class="github-activity__level" data-level="{level}"></span>' for level in range(5))
    date_range = f"{first.isoformat()} — {last.isoformat()}"
    chart_width = HEAT_X0 + weeks * HEAT_PITCH
    chart_height = HEAT_Y0 + 7 * HEAT_PITCH + 8
    summary = t["summary"].format(total=f"{total:,}")
    month_buttons = f'<button type="button" data-month="0" data-total="{total}" aria-pressed="true">{esc(t["allYear"])}</button>' + "".join(
        f'<button type="button" data-month="{i + 1}" data-total="{month_totals[i]}" aria-pressed="false">{esc(name)}</button>'
        for i, name in enumerate(t["months"])
    )
    return f'''
<figure class="github-activity card" data-reveal>
  <div class="github-activity__header">
    <div><h3 id="github-activity-heading">{esc(t["heading"])}</h3><p>{esc(summary)}</p></div>
    <a href="https://github.com/{CONTRIBUTIONS['username']}?tab=overview">{esc(t["source"])} ↗</a>
  </div>
  <div class="github-activity__chart-wrap" data-heatmap data-day-template="{esc_attr(t["dayLabel"])}">
    <div class="github-activity__scroll" tabindex="0" role="region" aria-label="{esc_attr(t["scrollAria"])}" aria-describedby="github-chart-keys">
      <svg class="github-activity__chart" style="--calendar-width:{chart_width}px" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {chart_width} {chart_height}" role="img" aria-labelledby="github-chart-title github-chart-desc">
        <title id="github-chart-title">{esc(summary)}</title><desc id="github-chart-desc">{esc(t["chartDesc"].format(range=date_range))}</desc>
        {"".join(labels)}{"".join(cells)}
      </svg>
    </div>
    <div class="github-activity__tooltip" role="status" aria-live="polite" hidden></div>
  </div>
  <p id="github-chart-keys" class="sr-only">{esc(t["keys"])}</p>
  <div class="github-activity__filters" role="group" aria-label="{esc_attr(t["monthsLabel"])}">{month_buttons}</div>
  <p class="github-activity__month-status" data-month-status role="status" aria-live="polite" hidden></p>
  <figcaption class="github-activity__footer">
    <span>{date_range}<br>{esc(t["synced"].format(date=updated))}</span>
    <span class="github-activity__legend" aria-hidden="true">{esc(t["less"])}{legend}{esc(t["more"])}</span>
    <span class="github-activity__hint">{esc(t["hint"])} →</span>
  </figcaption>
</figure>
<script type="application/json" id="heatmap-data">{json.dumps({
    "peak": {"date": peak["date"], "count": peak["count"]},
    "activeDays": active_days,
    "total": total,
    "peakLabel": T[locale]["github"]["peakValue"].replace("{date}", peak["date"]).replace("{count}", str(peak["count"])),
})}</script>'''


def render_github(locale: str, anchors: list) -> str:
    t = T[locale]
    g = t["github"]
    repositories = GITHUB_SNAPSHOT["repositories"]
    forks = sum(repo["isFork"] for repo in repositories)
    contributions = sum(day["count"] for day in CONTRIBUTIONS["days"])
    active_days = sum(1 for day in CONTRIBUTIONS["days"] if day["count"] > 0)
    peak = max(CONTRIBUTIONS["days"], key=lambda d: d["count"])
    values = (len(repositories), len(repositories) - forks, contributions)
    stats = "".join(
        f'<div class="stat"><div class="stat__num" data-count="{v}" aria-hidden="true">{v:,}</div>'
        f'<div class="stat__label">{esc(label)}</div><span class="sr-only">{v:,}</span></div>'
        for v, label in zip(values, g["statsLabels"])
    )
    stats_note = g["statsNote"].format(date=GITHUB_SNAPSHOT["checked_on"], forks=forks)
    extra = (
        f'<div class="github-summary">'
        f'<div class="stat stat--small"><div class="stat__num" data-count="{active_days}" aria-hidden="true">{active_days:,}</div>'
        f'<div class="stat__label">{esc(g["activeDaysLabel"])}</div><span class="sr-only">{active_days:,}</span></div>'
        f'<div class="stat stat--small"><div class="stat__num stat__num--text">{esc(g["peakValue"].format(date=peak["date"], count=peak["count"]))}</div>'
        f'<div class="stat__label">{esc(g["peakLabel"])}</div></div>'
        f"</div>"
    )
    return f"""
<section class="section" id="github">
  <div class="container">
    <div class="section-head" data-reveal>
      <p class="section-kicker">{esc(kicker(anchors.index("github") + 1, "github", t))}</p>
      <h2 class="section-title">{esc(g["title"])}</h2>
      <p class="section-sub">{esc(g["subtitle"])}</p>
    </div>
    <div class="stats-row" data-reveal>{stats}</div>
    <p class="content-status" data-reveal>{esc(stats_note)} <a href="{esc_attr(GITHUB_SNAPSHOT['source'])}">GitHub ↗</a></p>
    {render_contributions(locale)}
    {extra}
  </div>
</section>"""


def render_toolbox(locale: str, anchors: list) -> str:
    t = T[locale]
    tb = t["toolbox"]
    slot_names = ["desktop", "editing", "agents", "web"]
    cols = ""
    for i, col in enumerate(tb["cols"]):
        items = "".join(
            f'<details class="item">'
            f'<summary><span class="item__icon">{slot_icon(slot_names[i])}</span><span class="item__name">{esc(item["name"])}</span></summary>'
            f'<p class="item__use">{esc(item["use"])}</p></details>'
            for item in col["items"]
        )
        cols += (
            f'<div class="slot card" data-reveal>'
            f'<div class="slot__head"><span class="slot__n">{i + 1:02d}</span><h3 class="slot__title">{esc(col["title"])}</h3></div>'
            f'<div class="slot__items">{items}</div></div>'
        )
    return f"""
<section class="section" id="toolbox">
  <div class="container">
    <div class="section-head" data-reveal>
      <p class="section-kicker">{esc(kicker(anchors.index("toolbox") + 1, "toolbox", t))}</p>
      <h2 class="section-title">{esc(tb["title"])}</h2>
      <p class="section-sub">{esc(tb["subtitle"])}</p>
    </div>
    <div class="toolbox-grid">{cols}</div>
    <p class="toolbox-hint">{esc(tb["hint"])}</p>
  </div>
</section>"""


PET_REPO = "https://github.com/BerryUIKI/Huayuqi-Pet-Releases"
ALBUMS = {
    "daily": ("huayuqi", 24), "ghost": ("spirit", 24),
    "code": ("huayuqi", 24), "ai": ("huayuqi", 24),
    "office": ("huayuqi", 24), "debug": ("huayuqi", 12),
}
# Populate only with verified WeChat album URLs and matching QR artwork.
WECHAT = {}
GALLERY_ROUTES = ["", "pets/huayuqi/", "characters/huayuqi/", "characters/spirit/"]
GALLERY_ROUTES.extend(f"stickers/{key}/" for key in ALBUMS)


def album_art(key, locale):
    if key not in ("office", "daily") or locale in ("zh", "zh-hant"):
        return key
    return key + ("-en" if locale == "en" else "-neutral")


def render_creations(locale, anchors, route=None):
    t = T[locale]
    g = {key: esc(value) for key, value in t["gallery"].items()}
    root = locale_path(locale, "/creations/")
    new_tab = new_tab_attrs(locale)
    pet = root + "pets/huayuqi/"
    media = BASE + "/creations/"
    if route is None:
        return f"""
<section class="section" id="creations">
  <div class="container">
    <p class="section-kicker">{esc(kicker(anchors.index("creations") + 1, "creations", t))}</p>
    <div class="studio-home">
      <a href="{root}" {new_tab}><img loading="lazy" src="{media}{album_art('daily', locale)}-cover.jpg" alt=""><strong>{g['stickers']} ↗</strong></a>
      <a href="{root}characters/spirit/" {new_tab}><img loading="lazy" src="{media}ghost-cover.jpg" alt=""><strong>{g['spirit']} ↗</strong></a>
      <a href="{pet}" {new_tab}><video muted playsinline preload="metadata" src="{media}pet.mp4#t=0.2" aria-hidden="true"></video><strong>Codex · {g['pets']} ↗</strong></a>
    </div>
  </div>
</section>"""

    suffix = "/creations/" + route
    title = g["title"]
    content = ""
    if route == "pets/huayuqi/":
        title = g["huayuqi"] + " · Codex"
        moves = "".join(f'<button type="button" data-move="{row}">{name}</button>'
                        for row, name in zip((0, 1, 3, 4, 6, 7), g["moves"].split()))
        content = f"""
<div class="pet-stage">
  <div><div class="pet-frame" role="img" aria-label="{title}"></div>
    <div class="studio-tabs" id="pet-moves" hidden>{moves}</div></div>
  <div><p class="section-kicker">Pets V2 · v1.0.1</p>
    <a class="btn btn-primary" href="{PET_REPO}/releases/latest/download/huayuqi-desktop.zip">{g['download']} ↓</a>
    <a class="album-link" href="{PET_REPO}" {new_tab}>GitHub ↗</a>
    <p>{g['rights']}</p>
  </div>
</div>
<h2>{g['install']}</h2>
<ol class="pet-steps"><li>{g['copy']}
  <p>macOS <code>~/.codex/pets/</code></p>
  <p>Windows <code>%USERPROFILE%\\.codex\\pets\\</code></p>
  <p>CODEX_HOME <code>$CODEX_HOME/pets/</code></p></li>
  <li>{g['select']}</li></ol>
<details><summary>Codex · {g['install']}</summary><p id="pet-prompt">{g['prompt']}</p>
<button type="button" data-copy-prompt hidden>⧉ Codex</button></details>
<a class="album-link" href="https://learn.chatgpt.com/docs/pets" {new_tab}>OpenAI · Pets ↗</a>"""
    elif route.startswith("stickers/"):
        key = route.split("/")[1]
        character, count = ALBUMS[key]
        title = g[key]
        content = f"""<a class="album-link" href="{root}characters/{character}/">← {g[character]} · {count}</a>"""
        if key in ("daily", "office"):
            variant = {"zh": "ZH", "zh-hant": "ZH", "en": "EN"}.get(locale, "NoText")
            # Published Telegram short names remain stable across display name changes.
            slug = "PixelOffice" if key == "office" else ("BerryUIKIDaily" if variant == "ZH" else "HuayuqiDaily")
            content += f'<a class="btn btn-primary" href="https://t.me/addstickers/{slug}_{variant}_by_BerryUIKI_bot" {new_tab}>Telegram ↗</a>'
        if key in WECHAT:
            link, qr = WECHAT[key]
            content += f"""<a class="btn btn-primary" href="{esc_attr(link)}" {new_tab}>{g['wechat']}</a>
<img width="180" src="{esc_attr(qr)}" alt="{g['wechat']}">"""
        content += f"""
<div class="poster-tools">
  <button type="button" data-zoom hidden aria-haspopup="dialog">＋ {g['zoom']}</button>
  <button type="button" data-share-album hidden>{g['share']}</button>
</div>
<dialog class="poster-dialog" aria-label="{title}">
  <form method="dialog"><button autofocus>× {g['closePreview']}</button></form>
  <div class="poster-scroll" tabindex="0"></div>
</dialog>
<img class="studio-poster" width="1080" height="{988 if count == 12 else 1745}" src="{media}{album_art(key, locale)}.jpg" alt="{title} · {count} {g['stickers']}">
<p>© BerryUIKI</p>"""
    else:
        selected = route.split("/")[1] if route else "all"
        if route:
            title = g[selected]
        filters = []
        for name in ("all", "huayuqi", "spirit"):
            href = root if name == "all" else root + f"characters/{name}/"
            current = ' aria-current="page"' if selected == name else ""
            filters.append(f'<a href="{href}"{current}>{g[name]}</a>')
        cards = []
        for key, (character, count) in ALBUMS.items():
            if selected not in ("all", character):
                continue
            cards.append(f"""<a href="{root}stickers/{key}/" {new_tab}>
<img loading="lazy" width="1080" height="567" src="{media}{album_art(key, locale)}-cover.jpg" alt="">
<strong>{g[key]} ↗</strong><small>{g[character]} · {count}</small></a>""")
        content = f'<div class="studio-tabs">{"".join(filters)}</div><div class="studio-grid">{"".join(cards)}</div>'

    sticker_active = ' aria-current="page"' if route != "pets/huayuqi/" else ""
    pet_active = ' aria-current="page"' if not sticker_active else ""
    body = render_nav(locale, switch_paths(suffix), anchors) + f"""
<main id="main-content"><section class="section page-intro"><div class="container">
<div class="studio-tabs"><a href="{root}"{sticker_active}>{g['stickers']}</a><a href="{pet}"{pet_active}>Codex · {g['pets']}</a></div>
<h1 class="section-title">{title}</h1>
{content}
</div></section></main>""" + render_footer(locale, anchors)
    url = SITE_URL + locale_path(locale, suffix)
    label = html_mod.unescape(title)
    schema = graph_schema(
        {"@type": "CollectionPage" if not route or route.startswith("characters/") else "WebPage",
         "name": label, "url": url}, breadcrumb_node(locale, [(label, url)]))
    return page_shell(locale, label, label + " · BerryUIKI", body, suffix,
                      alternate_paths=switch_paths(suffix), schema=schema, anchors=anchors)


def render_principles(locale: str, anchors: list) -> str:
    t = T[locale]
    p = t["principles"]
    rows = "".join(
        f'<div class="principle" data-reveal>'
        f'<span class="principle__n">{i + 1:02d}</span>'
        f'<div><h3>{esc(item["title"])}</h3><p>{esc(item["desc"])}</p></div></div>'
        for i, item in enumerate(p["items"])
    )
    return f"""
<section class="section" id="principles">
  <div class="container">
    <div class="section-head" data-reveal>
      <p class="section-kicker">{esc(kicker(anchors.index("principles") + 1, "principles", t))}</p>
      <h2 class="section-title">{esc(p["title"])}</h2>
      <p class="section-sub">{esc(p["subtitle"])}</p>
    </div>
    <div class="principles-list">{rows}</div>
  </div>
</section>"""


def title_transition(post: dict) -> str:
    # Stable across previews, index and detail, distinct between languages.
    key = hashlib.sha256((post["lang"] + "/" + post["slug"]).encode()).hexdigest()[:16]
    return f'style="view-transition-name:post-{key}"'


def render_notes_preview(locale: str, posts: list) -> str:
    """Notes section, rendered only when this locale has posts."""
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    mine = [p for p in posts if p["lang"] == locale][:3]
    if not mine:
        return ""
    cards = ""
    for post in mine:
        cards += (
            f'<article class="blog-teaser__card card"><div class="post-date">{render_post_date(post)}</div>'
            f'<h3 {title_transition(post)}><a href="{BASE}/{path}/blog/{post["slug"]}/">{esc(post["title"])}</a></h3>'
            f'<p>{esc(post["description"])}</p><a class="blog-teaser__read" href="{BASE}/{path}/blog/{post["slug"]}/">'
            f'{esc(t["blog"]["read"])} →</a></article>'
        )
    return f"""
<section class="section" id="notes" data-locales="{' '.join(sorted({p['lang'] for p in posts}))}">
  <div class="container">
    <div class="section-head" data-reveal>
      <p class="section-kicker">{esc(kicker(SECTION_INDEX["notes"], "notes", t))}</p>
      <h2 class="section-title">{esc(t["blog"]["latest"])}</h2>
      <p class="section-sub">{esc(t["blog"]["sub"])}</p>
    </div>
    <div class="blog-teaser__grid">{cards}</div>
    <a class="blog-teaser__all" href="{BASE}/{path}/blog/">{esc(t["blog"]["all"])} →</a>
    <p class="blog-feed"><a href="{BASE}/rss.xml">RSS</a> <span aria-hidden="true">·</span> <a href="{BASE}/atom.xml">Atom</a></p>
  </div>
</section>"""


def render_contact(locale: str, posts: list) -> str:
    t = T[locale]
    c = t["contact"]
    index = SECTION_INDEX["contact"] if any(p["lang"] == locale for p in posts) else SECTION_INDEX["contact"] - 1
    return f"""
<section class="section contact" id="contact">
  <div class="container">
    <div class="section-head" data-reveal>
      <p class="section-kicker">{esc(kicker(index, "contact", t))}</p>
      <h2 class="section-title">{esc(c["title"])}</h2>
      <p class="section-sub">{esc(c["subtitle"])}</p>
    </div>
    <div class="contact-terminal card" data-reveal>
      <div class="contact-terminal__bar" aria-hidden="true"><span class="dots"><i></i><i></i><i></i></span><span class="contact-terminal__title">contact</span></div>
      <div class="contact-terminal__body">
        <div class="contact__actions">
          <a class="btn btn-primary" href="mailto:{esc_attr(c["email"])}">{cta_label(c["cta"])}</a>
          <button class="btn btn-secondary" type="button" data-copy-email="{esc_attr(c["email"])}" data-copy-done="{esc_attr(t["ui"]["copy"]["done"])}" data-copy-failed="{esc_attr(t["ui"]["copy"]["failed"])}">{esc(t["ui"]["copy"]["label"])}</button>
          <span class="copy-status" role="status" aria-live="polite" data-copy-status></span>
        </div>
        <dl class="contact__meta">
          <div><dt>{esc(c["emailLabel"])}</dt><dd><a href="mailto:{esc_attr(c["email"])}">{esc(c["email"])}</a></dd></div>
          <div><dt>GitHub</dt><dd><a href="https://github.com/BerryUIKI">@BerryUIKI ↗</a></dd></div>
          <div><dt>X</dt><dd><a href="https://x.com/BerryUIKI">@BerryUIKI ↗</a></dd></div>
        </dl>
      </div>
    </div>
  </div>
</section>"""


def render_footer(locale: str, anchors=None) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    anchors = anchors or ANCHORS
    nav_links = "".join(f'<a href="{BASE}/{path}/#{a}">{esc(t["nav"][a])}</a>' for a in anchors)
    contact_col = (
        f'<a href="mailto:{esc_attr(t["contact"]["email"])}">{esc(t["contact"]["email"])}</a>'
    )
    ui = t["ui"]
    return f"""
<footer class="footer">
  <div class="container">
    <div class="footer__top">
      <div class="footer__brand"><div class="logo">BerryUIKI</div><p>{esc(t["footer"]["tagline"])}</p></div>
      <div class="footer__cols">
        <div class="footer__col"><h2>{esc(t["footer"]["navTitle"])}</h2>{nav_links}</div>
        <div class="footer__col"><h2>{esc(t["footer"]["socialTitle"])}</h2><a href="https://github.com/BerryUIKI">GitHub</a><a href="https://x.com/BerryUIKI">X</a></div>
        <div class="footer__col"><h2>{esc(t["footer"]["contactTitle"])}</h2>{contact_col}</div>
      </div>
    </div>
    <div class="footer__tools" role="group" aria-label="{esc_attr(ui["palette"]["title"])}">
      <button type="button" class="tool-button" data-theme-toggle title="{esc_attr(ui["theme"]["toLight"])}">{esc(ui["theme"]["group"])}</button>
      <button type="button" class="tool-button" data-sound-toggle aria-pressed="false" aria-label="{esc_attr(ui["sound"]["on"])}">{esc(ui["sound"]["label"])}</button>
      <button type="button" class="tool-button" data-pet-toggle aria-pressed="true" aria-label="{esc_attr(ui["pet"]["hide"])}">{esc(ui["pet"]["label"])}</button>
      <button type="button" class="tool-button" data-open-palette aria-keyshortcuts="Control+k Meta+k">{esc(ui["palette"]["title"])} <kbd>{esc(ui["palette"]["shortcut"])}</kbd></button>
    </div>
    <div class="footer__bottom"><span>{esc(t["footer"]["copyright"])}</span><span>{esc(t["footer"]["signature"])}</span></div>
  </div>
</footer>"""


def render_widgets(locale: str, anchors=None, has_hero: bool = True, locale_paths=None) -> str:
    """Overlays and persistent controls shared by every page."""
    t = T[locale]
    ui = t["ui"]
    anchors = anchors or ANCHORS
    page_paths = {code: (locale_paths or {}).get(code, locale_path(code, "/")) for code in LOCALE_CODES}
    terminal_outputs = {k: ui["terminal"][k] for k in ("whoami", "help", "about", "research", "stack", "github", "contact", "love")}
    payload = {
        "lang": LOCALE_BY_CODE[locale]["htmlLang"],
        "home": BASE + locale_path(locale),
        "currentLocale": locale,
        "locales": [
            {"code": loc["code"], "path": loc["path"], "short": loc["short"], "label": loc["label"], "htmlLang": loc["htmlLang"]}
            for loc in LOCALES
        ],
        "localePaths": page_paths,
        "language": ui["language"],
        "anchors": [{"id": a, "label": t["nav"][a]} for a in anchors],
        "theme": ui["theme"],
        "copy": ui["copy"],
        "sound": ui["sound"],
        "pet": ui["pet"],
        "palette": ui["palette"],
        "terminal": {
            "open": ui["terminal"]["open"],
            "close": ui["terminal"]["close"],
            "hint": ui["terminal"]["hint"],
            "clear": ui["terminal"]["clear"],
            "life": ui["terminal"]["life"],
            "unknown": ui["terminal"]["unknown"],
            "outputs": terminal_outputs,
        },
        "heatmap": {
            "monthTotal": t["github"]["heatmap"]["monthTotal"],
            "months": t["github"]["heatmap"]["months"],
        },
        "title": t["hero"]["title"],
    }
    data = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return f"""
<button id="pet" type="button" data-pet hidden aria-label="{esc_attr(ui["pet"]["label"])}">{BERRY_MOO}</button>
<canvas id="pet-dust" aria-hidden="true"></canvas>
<button class="back-to-top" type="button" aria-label="{esc_attr(ui["backToTop"])}" data-back-to-top hidden><span aria-hidden="true">▲</span></button>
<div class="overlay" data-palette hidden>
  <div class="palette card" role="dialog" aria-modal="true" aria-label="{esc_attr(ui["palette"]["title"])}">
    <input class="palette__input" type="text" data-palette-input autocapitalize="off" role="combobox" aria-expanded="true" aria-controls="palette-list" aria-autocomplete="list" placeholder="{esc_attr(ui["palette"]["placeholder"])}" aria-label="{esc_attr(ui["palette"]["title"])}" autocomplete="off" spellcheck="false" />
    <ul class="palette__list" id="palette-list" data-palette-list role="listbox" aria-label="{esc_attr(ui["palette"]["title"])}"></ul>
    <p class="palette__empty" data-palette-empty hidden>{esc(ui["palette"]["empty"])}</p>
  </div>
</div>
<div class="overlay" data-terminal hidden>
  <div class="terminal" role="dialog" aria-modal="true" aria-label="{esc_attr(ui["terminal"]["title"])}">
    <div class="terminal__bar"><span class="dots" aria-hidden="true"><i></i><i></i><i></i></span><span class="terminal__title">{esc(ui["terminal"]["title"])}</span><button type="button" class="terminal__close" data-terminal-close aria-label="{esc_attr(ui["terminal"]["close"])}">×</button></div>
    <div class="terminal__log" data-terminal-log role="log" aria-live="polite"></div>
    <ul class="palette__list" id="terminal-list" role="listbox" aria-label="{esc_attr(ui["terminal"]["input"])}" hidden></ul>
    <p class="palette__empty" data-terminal-empty role="status" hidden>{esc(ui["palette"]["empty"])}</p>
    <form class="terminal__form" data-terminal-form>
      <label class="sr-only" for="terminal-input">{esc(ui["terminal"]["input"])}</label>
      <span class="terminal__prompt" aria-hidden="true">$</span>
      <input id="terminal-input" class="terminal__input" data-terminal-input type="text" role="combobox" aria-expanded="false" aria-controls="terminal-list" aria-autocomplete="list" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="{esc_attr(ui["terminal"]["hint"])}" aria-label="{esc_attr(ui["terminal"]["input"])}" />
    </form>
  </div>
</div>
<script type="application/json" id="site-i18n">{data}</script>"""


# ============================================================
# 页面壳 + 核心交互脚本
# ============================================================
SCRIPT_JS = """// BerryUIKI — 导航、菜单与语言切换
document.addEventListener('DOMContentLoaded', function () {
  var nav = document.querySelector('.global-nav');
  var menuToggle = document.getElementById('nav-menu-toggle');
  var mobileNav = document.getElementById('mobile-nav');
  var langSwitch = document.querySelector('.lang-switch');

  function closeMenu(restoreFocus) {
    if (!nav || !menuToggle) return;
    var wasOpen = nav.classList.contains('is-menu-open');
    nav.classList.remove('is-menu-open');
    menuToggle.setAttribute('aria-expanded', 'false');
    menuToggle.setAttribute('aria-label', menuToggle.getAttribute('data-open-label'));
    if (wasOpen && restoreFocus) menuToggle.focus();
  }

  function closeLang(restoreFocus) {
    if (!langSwitch || !langSwitch.open) return;
    langSwitch.open = false;
    if (restoreFocus) {
      var summary = langSwitch.querySelector('summary');
      if (summary) summary.focus();
    }
  }

  window.berryCloseMenus = function () {
    closeMenu(false);
    closeLang(false);
  };

  if (menuToggle && nav) {
    menuToggle.addEventListener('click', function () {
      var open = !nav.classList.contains('is-menu-open');
      if (open) {
        closeLang(false);
        if (window.berryCloseOverlays) window.berryCloseOverlays();
      }
      nav.classList.toggle('is-menu-open', open);
      menuToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
      menuToggle.setAttribute('aria-label', menuToggle.getAttribute(open ? 'data-close-label' : 'data-open-label'));
      if (open && mobileNav) {
        var firstLink = mobileNav.querySelector('a');
        if (firstLink) firstLink.focus();
      }
    });
  }
  if (mobileNav) {
    mobileNav.addEventListener('click', function (event) {
      if (event.target.closest('a')) closeMenu(false);
    });
  }

  // 语言切换（details）与选择记忆：与导航菜单互斥，只保留一个展开。
  if (langSwitch) {
    var langLinks = langSwitch.querySelectorAll('a[data-lang]');

    // 切换语言时保留当前章节：首页各语言页面共用同一组 section id。
    function syncLangHash() {
      var hash = location.hash;
      if (!document.querySelector('.hero')) return;
      var notes = document.getElementById('notes');
      for (var j = 0; j < langLinks.length; j++) {
        var href = (langLinks[j].getAttribute('href') || '').split('#')[0];
        var lang = langLinks[j].getAttribute('data-lang');
        var missingNotes = hash === '#notes' && (!notes || notes.dataset.locales.split(' ').indexOf(lang) < 0);
        langLinks[j].setAttribute('href', missingNotes ? href : href + hash);
      }
    }
    syncLangHash();
    window.addEventListener('hashchange', syncLangHash);

    langSwitch.addEventListener('toggle', function () {
      if (langSwitch.open) {
        closeMenu(false);
        if (window.berryCloseOverlays) window.berryCloseOverlays();
        syncLangHash();
      }
    });
    for (var i = 0; i < langLinks.length; i++) {
      langLinks[i].addEventListener('click', function () {
        try { localStorage.setItem('berry-lang', this.getAttribute('data-lang')); } catch (e) {}
        syncLangHash();
      });
    }
  }

  document.addEventListener('click', function (event) {
    if (nav && nav.classList.contains('is-menu-open') && !nav.contains(event.target)) closeMenu(false);
    if (langSwitch && langSwitch.open && !langSwitch.contains(event.target)) langSwitch.open = false;
  });
  document.addEventListener('keydown', function (event) {
    if (event.key !== 'Escape') return;
    if (nav && nav.classList.contains('is-menu-open')) closeMenu(true);
    closeLang(true);
  });
  document.addEventListener('focusin', function (event) {
    if (langSwitch && langSwitch.open && !langSwitch.contains(event.target)) langSwitch.open = false;
  });

  // On small screens start the contribution calendar at the most recent weeks.
  var contributionScroll = document.querySelector('.github-activity__scroll');
  if (contributionScroll) {
    contributionScroll.scrollLeft = contributionScroll.scrollWidth - contributionScroll.clientWidth;
  }
});
"""

INDEX_REDIRECT = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>BerryUIKI</title>
<meta name="robots" content="noindex" />
<script>
(function () {{
  // 7 语 i18n：按已保存选择或浏览器首选语言跳到对应的独立 URL。
  var LANGS = ['zh-hant', 'zh', 'ja', 'ko', 'de', 'fr', 'en'];
  var DEFAULT = 'en';
  var target = null;
  try {{
    var saved = localStorage.getItem('berry-lang');
    if (saved && LANGS.indexOf(saved) !== -1) target = saved;
  }} catch (e) {{}}
  if (!target) {{
    var list = (navigator.languages && navigator.languages.length)
      ? navigator.languages
      : [navigator.language || DEFAULT];
    for (var i = 0; i < list.length && !target; i++) {{
      var raw = String(list[i]).toLowerCase();
      if (raw.indexOf('zh') === 0) {{
        target = (raw.indexOf('hant') !== -1 || raw.indexOf('tw') !== -1 || raw.indexOf('hk') !== -1 || raw.indexOf('mo') !== -1)
          ? 'zh-hant' : 'zh';
      }} else {{
        var code = raw.split('-')[0];
        if (LANGS.indexOf(code) !== -1) target = code;
      }}
    }}
  }}
  if (!target) target = DEFAULT;
  location.replace('/' + target + '/');
}})();
</script>
</head>
<body style="font-family:monospace;padding:24px;background:#07080C;color:#8A94AC">
<p>Redirecting to your language… / 正在为你切换语言…</p>
<p><a href="/en/" style="color:#49E0C2">English</a> · <a href="/zh/" style="color:#49E0C2">简体中文</a> · <a href="/zh-hant/" style="color:#49E0C2">繁體中文</a> · <a href="/ja/" style="color:#49E0C2">日本語</a> · <a href="/ko/" style="color:#49E0C2">한국어</a> · <a href="/de/" style="color:#49E0C2">Deutsch</a> · <a href="/fr/" style="color:#49E0C2">Français</a></p>
</body>
</html>"""


def graph_schema(*nodes) -> dict:
    return {"@context": "https://schema.org", "@graph": list(nodes)}


def breadcrumb_node(locale: str, trail: list) -> dict:
    """BreadcrumbList node. The localized home page is always the first item."""
    items = [("BerryUIKI", f"{SITE_URL}{locale_path(locale, '/')}")] + trail
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": index, "name": name, "item": url}
            for index, (name, url) in enumerate(items, 1)
        ],
    }


def page_shell(locale: str, title: str, desc: str, body: str, suffix: str = "/",
               alternate_paths=None, schema=None, og_type: str = "website",
               robots: str = INDEX_ROBOTS, anchors=None,
               include_widgets: bool = True, og_image: str = "", og_image_alt: str = "") -> str:
    loc = LOCALE_BY_CODE[locale]
    t = T[locale]
    meta = t["meta"]
    full_title = f"{title} — {meta['title']}" if title else meta["title"]
    description = desc or meta["description"]
    canonical_path = locale_path(locale, suffix)
    canonical_url = f"{SITE_URL}{canonical_path}"
    if og_image:
        share_path = og_image
        share_alt = og_image_alt or title or "BerryUIKI"
    elif suffix == "/":
        share_path = f"/og/home-{locale}.png"
        share_alt = t["hero"]["title"]
    else:
        share_path = "/og.png"
        share_alt = "BerryUIKI"
    share_image = SITE_URL + share_path
    lower_share = share_path.lower()
    if lower_share.endswith((".jpg", ".jpeg")):
        share_type = "image/jpeg"
    elif lower_share.endswith(".webp"):
        share_type = "image/webp"
    else:
        share_type = "image/png"
    share_width, share_height = 1200, 630

    alternates = alternate_paths if alternate_paths is not None else switch_paths(suffix)
    widget_paths = {code: alternates.get(code, locale_path(code, "/")) for code in LOCALE_CODES}
    alternate_links = ""
    for other in LOCALES:
        if other["code"] in alternates:
            alternate_links += (
                f'<link rel="alternate" hreflang="{esc_attr(other["hreflang"])}" '
                f'href="{SITE_URL}{esc_attr(alternates[other["code"]])}" />\n'
            )
    if DEFAULT_LOCALE in alternates:
        alternate_links += (
            f'<link rel="alternate" hreflang="x-default" '
            f'href="{SITE_URL}{esc_attr(alternates[DEFAULT_LOCALE])}" />\n'
        )

    person_node = {
        "@type": "Person",
        "@id": PERSON_ID,
        "image": f"{SITE_URL}/assets/avatar.webp",
        "description": t["hero"]["subtitle2"],
        "knowsAbout": ["Human–computer interaction", "Multi-agent systems", "Writing tools", "AI image management", "Evidence-grounded retrieval", "Human oversight of AI agents"],
        "name": "BerryUIKI",
        "url": SITE_URL,
        "email": "mailto:berrywahlberg@gmail.com",
        "sameAs": SOCIAL_PROFILES,
        "jobTitle": "Researcher & Intelligent Systems Architect",
    }
    if t["hero"]["name"] != person_node["name"]:
        person_node["alternateName"] = t["hero"]["name"]
    if schema is None:
        website_node = {
            "@type": "WebSite",
            "@id": f"{SITE_URL}/#website",
            "name": "BerryUIKI",
            "url": f"{SITE_URL}/",
            "description": t["hero"]["subtitle2"],
            "inLanguage": loc["htmlLang"],
            "publisher": {"@id": PERSON_ID},
        }
        schema = graph_schema(person_node, website_node)
    structured_data = json.dumps(schema, ensure_ascii=False, separators=(",", ":"))

    font_preloads = f'<link rel="preload" href="{BASE}/fonts/PixelifySans.woff2" as="font" type="font/woff2" crossorigin />'
    if locale in ("zh", "zh-hant", "ja"):
        font_preloads += f'\n  <link rel="preload" href="{BASE}/fonts/NotoSansSC-Headings.woff2" as="font" type="font/woff2" crossorigin />'
    elif locale == "ko":
        font_preloads += f'\n  <link rel="preload" href="{BASE}/fonts/NotoSansKR-Headings.woff2" as="font" type="font/woff2" crossorigin />'

    return f"""<!doctype html>
<html lang="{esc_attr(loc["htmlLang"])}">
<head>
<meta charset="UTF-8" />
<style>@media (prefers-reduced-motion: no-preference) {{ @view-transition {{ navigation: auto; }} }}</style>
<script>
(function () {{
  var d = document.documentElement;
  try {{
    var t = localStorage.getItem('berry-theme');
    if (t === 'light' || t === 'dark') d.setAttribute('data-theme', t);
  }} catch (e) {{}}
}})();
</script>
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(description)}" />
<meta name="author" content="BerryUIKI" />
<meta name="robots" content="{esc_attr(robots)}" />
<meta property="og:title" content="{esc(full_title)}" />
<meta property="og:description" content="{esc(description)}" />
<meta property="og:type" content="{esc_attr(og_type)}" />
<meta property="og:site_name" content="BerryUIKI" />
<meta property="og:locale" content="{esc_attr(loc["htmlLang"].replace("-", "_"))}" />
<meta property="og:url" content="{canonical_url}" />
<meta property="og:image" content="{share_image}" />
<meta property="og:image:type" content="{share_type}" />
<meta property="og:image:alt" content="{esc_attr(share_alt)}" />
<meta property="og:image:width" content="{share_width}" />
<meta property="og:image:height" content="{share_height}" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(full_title)}" />
<meta name="twitter:description" content="{esc(description)}" />
<meta name="twitter:image" content="{share_image}" />
<meta name="twitter:image:alt" content="{esc_attr(share_alt)}" />
<meta name="twitter:creator" content="@BerryUIKI" />
<meta name="theme-color" content="#07080C" />
<link rel="canonical" href="{canonical_url}" />
{alternate_links}  <link rel="alternate" type="application/rss+xml" title="BerryUIKI Notes · RSS" href="{SITE_URL}/rss.xml" />
  <link rel="alternate" type="application/atom+xml" title="BerryUIKI Notes · Atom" href="{SITE_URL}/atom.xml" />
  <link rel="icon" type="image/svg+xml" href="{BASE}/favicon.svg" />
  <link rel="icon" href="{BASE}/favicon.ico" sizes="any" />
  <link rel="icon" type="image/png" sizes="32x32" href="{BASE}/favicon-32x32.png" />
  <link rel="apple-touch-icon" sizes="180x180" href="{BASE}/apple-touch-icon.png" />
  <link rel="manifest" href="{BASE}/site.webmanifest" />
  <link rel="preload" href="{BASE}/fonts/PressStart2P.woff2" as="font" type="font/woff2" crossorigin />
  {font_preloads}
  <link rel="stylesheet" href="{BASE}/styles.css?v={CSS_V}" />
  <script type="application/ld+json">{structured_data}</script>
</head>
<body>
<a class="skip-link" href="#main-content">{esc(t["nav"]["skip"])}</a>
{body}
{render_widgets(locale, anchors, locale_paths=widget_paths) if include_widgets else ""}
<script src="{BASE}/script.js?v={JS_V}"></script>
</body>
</html>"""


def render_home(locale: str, posts: list) -> str:
    anchors = active_anchors(posts, locale)
    body = (
        render_nav(locale, anchors=anchors)
        + '<main id="main-content">'
        + render_hero(locale)
        + render_about(locale)
        + render_research(locale, posts)
        + render_notes_preview(locale, posts)
        + render_github(locale, anchors)
        + render_toolbox(locale, anchors)
        + render_creations(locale, anchors)
        + render_principles(locale, anchors)
        + render_contact(locale, posts)
        + "</main>"
        + render_footer(locale, anchors)
    )
    return page_shell(locale, "", "", body, "/", anchors=anchors)


# ============================================================
# 博客：frontmatter + 最小 Markdown 渲染
# ============================================================
def parse_md(text: str) -> dict:
    """解析 frontmatter (---\nkey: value\n---) + 正文，返回 {meta, body_html}"""
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    meta = {}
    body = text
    if m:
        for line in m.group(1).splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"').strip("'")
        body = m.group(2)
    return {"meta": meta, "body": md_to_html(body)}


def md_to_html(md: str) -> str:
    """最小 Markdown：h2、p、ul/li、strong、em、code、pre、链接、blockquote"""
    lines = md.splitlines()
    out = []
    i = 0
    in_list = False
    while i < len(lines):
        line = lines[i].rstrip()
        if line.startswith("```"):
            code = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                code.append(lines[i])
                i += 1
            out.append('<pre tabindex="0"><code>' + esc("\n".join(code)) + "</code></pre>")
        elif line.startswith("## "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append(f"<li>{inline(line[2:])}</li>")
        elif line.startswith("> "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<blockquote>{inline(line[2:])}</blockquote>")
        elif line.strip() == "":
            if in_list:
                out.append("</ul>")
                in_list = False
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(f"<p>{inline(line)}</p>")
        i += 1
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


def inline(s: str) -> str:
    s = esc(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)

    def link(match):
        label, href = match.groups()
        external = ' target="_blank" rel="noopener"' if href.startswith("http") else ""
        return f'<a href="{href}"{external}>{label}</a>'

    s = re.sub(r"\[([^\]\n]+)\]\((https?://[^)\s]+|/(?!/)[^)\s]+)\)", link, s)
    return s


def load_posts() -> list:
    posts = []
    seen_slugs = set()
    if POSTS_SRC.exists():
        for f in POSTS_SRC.glob("*.md"):
            parsed = parse_md(f.read_text(encoding="utf-8"))
            meta = parsed["meta"]
            lang = meta.get("lang", DEFAULT_LOCALE)
            if lang not in LOCALE_CODES:
                raise ValueError(f"Unsupported post language in {f}: {lang}")
            slug = meta.get("slug", f.stem)
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
                raise ValueError(f"Invalid post slug in {f}: {slug}")
            key = (lang, slug)
            if key in seen_slugs:
                raise ValueError(f"Duplicate post slug for {lang} in {f}: {slug}")
            seen_slugs.add(key)
            d = date.fromisoformat(meta["date"])
            updated = date.fromisoformat(meta.get("updated", meta["date"]))
            if updated < d:
                raise ValueError(f"Post updated date precedes publication: {f}")
            og_image = meta.get("og_image", "")
            if not og_image:
                for ext in (".png", ".jpg", ".webp"):
                    candidate = PUBLIC_DIR / "og" / f"{slug}-{lang}{ext}"
                    if candidate.is_file():
                        og_image = f"/og/{candidate.name}"
                        break
            posts.append({
                "slug": slug,
                "lang": lang,
                "title": meta.get("title", f.stem),
                "date": d,
                "updated": updated,
                "translation": meta.get("translation", ""),
                "demo": meta.get("demo", ""),
                "description": meta.get("description", ""),
                "og_image": og_image,
                "body": parsed["body"],
            })
    posts.sort(key=lambda p: (p["updated"], p["date"], p["slug"]), reverse=True)
    return posts


def render_post_date(post: dict, include_published: bool = False) -> str:
    published = f'<time datetime="{post["date"].isoformat()}">{post["date"].isoformat()}</time>'
    if post["updated"] == post["date"]:
        return published
    return f'{published} <span aria-hidden="true">·</span> <time datetime="{post["updated"].isoformat()}">{post["updated"].isoformat()}</time>'


def render_blog_index(locale: str, posts: list) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    anchors = active_anchors(posts, locale)
    mine = [p for p in posts if p["lang"] == locale]
    items = ""
    for p in mine:
        items += (
            f'<article class="blog-list__item"><h2 {title_transition(p)}><a href="{BASE}/{path}/blog/{p["slug"]}/">{esc(p["title"])}</a></h2>'
            f'<div class="post-date">{render_post_date(p)}</div><p>{esc(p["description"])}</p>'
            f'<a class="blog-list__read" href="{BASE}/{path}/blog/{p["slug"]}/">{esc(t["blog"]["read"])} →</a></article>'
        )
    if not items:
        items = f'<p class="empty-state">{esc(t["blog"]["empty"])}</p>'
    body = (
        render_nav(locale, switch_paths("/blog/"), anchors)
        + '<main id="main-content"><section class="section page-intro"><div class="container"><div class="section-head">'
        + f'<p class="section-kicker">{esc(t["nav"]["notes"])}</p>'
        + f'<h1 class="section-title">{esc(t["blog"]["title"])}</h1>'
        + f'<p class="section-sub">{esc(t["blog"]["sub"])}</p>'
        + f'<p class="blog-feed"><a href="{BASE}/rss.xml">RSS</a> <span aria-hidden="true">·</span> <a href="{BASE}/atom.xml">Atom</a></p></div>'
        + f'<div class="blog-list">{items}</div></div></section></main>'
        + render_footer(locale, anchors)
    )
    blog_url = f"{SITE_URL}{locale_path(locale, '/blog/')}"
    schema = graph_schema(
        {"@type": "Blog", "name": t["blog"]["title"], "description": t["blog"]["sub"],
         "url": blog_url, "inLanguage": LOCALE_BY_CODE[locale]["htmlLang"]},
        breadcrumb_node(locale, [(t["blog"]["title"], blog_url)]),
    )
    return page_shell(locale, t["blog"]["title"], t["blog"]["sub"], body, "/blog/",
                      schema=schema, anchors=anchors, robots=INDEX_ROBOTS if mine else "noindex,follow",
                      alternate_paths={p["lang"]: locale_path(p["lang"], "/blog/") for p in posts} if mine else {})


def render_blog_post(locale: str, post: dict, posts: list) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    anchors = active_anchors(posts, locale)
    translations = {
        p["lang"]: locale_path(p["lang"], f'/blog/{p["slug"]}/')
        for p in posts
        if post["translation"] and p["translation"] == post["translation"]
    }
    translations[locale] = locale_path(locale, f'/blog/{post["slug"]}/')
    body = (
        render_nav(locale, translations, anchors)
        + '<main id="main-content"><section class="section page-intro"><div class="container">'
        + f'<div style="margin-bottom:16px"><a href="{BASE}/{path}/blog/" style="font-size:14px">← {esc(t["blog"]["back"])}</a></div>'
        + '<article class="blog-post">'
        + f'<h1 {title_transition(post)}>{esc(post["title"])}</h1>'
        + f'<div class="post-date"><a href="{BASE}/{path}/#about" rel="author">BerryUIKI</a> · {render_post_date(post, include_published=True)}</div>'
        + f'<div class="blog-post__body">{post["body"]}</div></article>'
        + "</div></section></main>"
        + render_footer(locale, anchors)
    )
    post_url = f"{SITE_URL}{locale_path(locale, '/blog/' + post['slug'] + '/')}"
    schema = graph_schema(
        {
            "@type": "BlogPosting", "headline": post["title"],
            "description": post.get("description", ""), "datePublished": post["date"].isoformat(),
            "dateModified": post["updated"].isoformat(),
            "inLanguage": LOCALE_BY_CODE[locale]["htmlLang"],
            "url": post_url,
            "author": {"@type": "Person", "@id": PERSON_ID, "name": "BerryUIKI", "url": SITE_URL, "sameAs": SOCIAL_PROFILES},
        },
        breadcrumb_node(locale, [
            (t["blog"]["title"], f"{SITE_URL}{locale_path(locale, '/blog/')}"),
            (post["title"], post_url),
        ]),
    )
    return page_shell(locale, post["title"], post.get("description", ""), body,
                      f'/blog/{post["slug"]}/', alternate_paths=translations,
                      schema=schema, og_type="article", anchors=anchors,
                      og_image=post.get("og_image", ""), og_image_alt=post["title"])


def render_research_project(locale: str, project: dict, posts: list) -> str:
    ui = RESEARCH_UI[locale]
    copy = project["locales"][locale]
    slug = project["slug"]
    demo = project["demo"]
    alt_paths = {code: locale_path(code, f"/research/{slug}/") for code in LOCALE_CODES}
    anchors = active_anchors(posts, locale)
    related = [p for p in posts if p["lang"] == locale and p.get("demo") == demo]
    docs = "".join(
        f'<a href="{esc(doc["url"])}" target="_blank" rel="noopener">{esc(ui[doc["label"]])} ↗</a>'
        for doc in project["docs"]
    )
    implemented = "".join(f"<li>{esc(item)}</li>" for item in copy["implemented"])
    exploring = "".join(f"<li>{esc(item)}</li>" for item in copy["exploring"])
    stack = "".join(f'<span class="chip">{esc(item)}</span>' for item in project["stack"])
    diagram = esc("\n".join(project["diagram"]))
    actions = [
        f'<a class="btn btn-primary" href="{esc_attr(project["repo"])}" target="_blank" rel="noopener">'
        f'{esc(ui["repo"])} ↗</a>',
        f'<a class="btn btn-secondary" href="{esc_attr(project["readme"])}" target="_blank" rel="noopener">'
        f'{esc(ui["readme"])} ↗</a>',
    ]
    if project.get("product"):
        actions.append(
            f'<a class="btn btn-secondary" href="{esc_attr(project["product"])}" target="_blank" rel="noopener">'
            f'{esc(ui.get("productSite", "Website"))} ↗</a>'
        )
    related_links = "".join(
        f'<a class="case-link" href="{locale_path(locale, "/blog/" + post["slug"] + "/")}">{esc(post["title"])} →</a>'
        for post in related
    )
    related_section = (
        f'<div class="research-notes"><p class="section-kicker">{esc(ui["researchNote"])}</p>{related_links}</div>'
        if related_links else ""
    )
    index = RESEARCH_PROJECTS.index(project)
    previous = RESEARCH_PROJECTS[(index - 1) % len(RESEARCH_PROJECTS)]
    following = RESEARCH_PROJECTS[(index + 1) % len(RESEARCH_PROJECTS)]
    pager = (
        f'<nav class="research-pager container" aria-label="{esc_attr(ui["projectDetails"])}">'
        f'<a href="{locale_path(locale, f"/research/{previous["slug"]}/")}"><span>← {esc(ui["previousProject"])}</span>'
        f'{esc(previous["name"])}</a>'
        f'<a href="{locale_path(locale, f"/research/{following["slug"]}/")}" class="research-pager__next">'
        f'<span>{esc(ui["nextProject"])} →</span>{esc(following["name"])}</a></nav>'
    )
    body = (
        render_nav(locale, alt_paths, anchors)
        + '<main id="main-content">'
        + f'''<section class="section research-hero research-hero--{esc_attr(project["accent"])}">
  <div class="container">
    <a class="back-link" href="{locale_path(locale, "/#research")}">← {esc(ui["back"])}</a>
    <div class="research-hero__grid">
      <div class="research-hero__copy">
        <p class="section-kicker">// {esc(project["number"])} {esc(ui["kicker"])}</p>
        <h1 class="section-title">{esc(project["name"])}</h1>
        <p class="research-hero__role">{esc(copy["role"])}</p>
        <p class="research-hero__summary">{esc(copy["summary"])}</p>
        <p class="research-status"><span>{esc(ui["status"])}</span><strong>{esc(copy["status"])}</strong></p>
        <div class="research-actions">{"".join(actions)}</div>
      </div>
      <figure class="research-media card">
        <img src="{BASE}{esc_attr(project["media"])}" alt="{esc_attr(project["mediaAlt"])}" width="1200" height="760" loading="eager" decoding="async" />
        <figcaption><span>{esc(copy["mediaLabel"])}</span>{esc(copy["mediaCaption"])}</figcaption>
      </figure>
    </div>
  </div>
</section>
<section class="section research-detail">
  <div class="container research-detail__grid">
    <article class="card research-panel">
      <p class="section-kicker">{esc(ui["architecture"])}</p>
      <h2>{esc(project["name"])}</h2>
      <pre tabindex="0"><code>{diagram}</code></pre>
      <p class="section-kicker">{esc(ui["stack"])}</p>
      <div class="chip-row">{stack}</div>
      <div class="research-docs">{docs}</div>
    </article>
    <div class="research-lists">
      <article class="card research-panel">
        <p class="section-kicker">{esc(ui["implemented"])}</p>
        <ul class="signal-list signal-list--done">{implemented}</ul>
      </article>
      <article class="card research-panel">
        <p class="section-kicker">{esc(ui["exploring"])}</p>
        <ul class="signal-list signal-list--open">{exploring}</ul>
      </article>
    </div>
  </div>
</section>
<section class="section research-concept">
  <div class="container">
    <div class="concept-card card">
      <div>
        <p class="section-kicker">{esc(ui["concept"])}</p>
        <h2>{esc(project["name"])} · {esc(ui["conceptBadge"])}</h2>
        <p>{esc(ui["conceptDisclosure"])}</p>
      </div>
      <a class="btn btn-primary" href="{locale_path(locale, f"/#demo-{demo}")}">{esc(ui["openConcept"])} ↗</a>
    </div>
    {related_section}
  </div>
</section>'''
        + '</main>'
        + pager
        + render_footer(locale, anchors)
    )
    project_url = f"{SITE_URL}{locale_path(locale, f'/research/{slug}/')}"
    schema = graph_schema(
        {
            "@type": "SoftwareSourceCode",
            "name": project["name"],
            "description": copy["summary"],
            "url": project_url,
            "codeRepository": project["repo"],
            "programmingLanguage": project["stack"],
            "inLanguage": LOCALE_BY_CODE[locale]["htmlLang"],
            "author": {"@type": "Person", "@id": PERSON_ID, "name": "BerryUIKI", "url": SITE_URL, "sameAs": SOCIAL_PROFILES},
        },
        breadcrumb_node(locale, [
            (T[locale]["nav"]["research"], f"{SITE_URL}{locale_path(locale, '/')}#research"),
            (project["name"], project_url),
        ]),
    )
    return page_shell(locale, project["name"], copy["summary"], body,
                      f"/research/{slug}/", alternate_paths=alt_paths,
                      schema=schema, anchors=anchors,
                      og_image=project["ogImage"], og_image_alt=f'{project["name"]} — {copy["role"]}')


def render_locale_redirect(route: str, title: str) -> str:
    links = " · ".join(
        f'<a href="/{LOCALE_BY_CODE[code]["path"]}/{route}/">{esc(LOCALE_BY_CODE[code]["label"])}</a>'
        for code in LOCALE_CODES
    )
    return f'''<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(title)} · BerryUIKI</title>
<meta name="robots" content="noindex" />
<script>
(function () {{
  var LANGS = ['zh-hant', 'zh', 'ja', 'ko', 'de', 'fr', 'en'];
  var DEFAULT = 'en';
  var target = null;
  try {{
    var saved = localStorage.getItem('berry-lang');
    if (saved && LANGS.indexOf(saved) !== -1) target = saved;
  }} catch (e) {{}}
  if (!target) {{
    var list = (navigator.languages && navigator.languages.length) ? navigator.languages : [navigator.language || DEFAULT];
    for (var i = 0; i < list.length && !target; i++) {{
      var raw = String(list[i]).toLowerCase();
      if (raw.indexOf('zh') === 0) target = (raw.indexOf('hant') !== -1 || raw.indexOf('tw') !== -1 || raw.indexOf('hk') !== -1 || raw.indexOf('mo') !== -1) ? 'zh-hant' : 'zh';
      else {{
        var code = raw.split('-')[0];
        if (LANGS.indexOf(code) !== -1) target = code;
      }}
    }}
  }}
  if (!target) target = DEFAULT;
  location.replace('/' + target + '/{route}/');
}})();
</script>
</head>
<body style="font-family:monospace;padding:24px;background:#07080C;color:#8A94AC">
<p>Redirecting to your language… / 正在为你切换语言…</p>
<p>{links}</p>
</body>
</html>'''


def feed_iso(value: date) -> str:
    return value.isoformat() + "T00:00:00Z"


def post_canonical_url(post: dict) -> str:
    slug = post["slug"]
    return f"{SITE_URL}{locale_path(post['lang'], f'/blog/{slug}/')}"


def build_rss(posts: list) -> str:
    items = []
    for post in posts:
        url = post_canonical_url(post)
        pub_date = format_datetime(datetime.combine(post["date"], time.min, tzinfo=timezone.utc), usegmt=True)
        items.append(
            "    <item>\n"
            f"      <title>{esc(post['title'])}</title>\n"
            f"      <link>{esc(url)}</link>\n"
            f"      <guid isPermaLink=\"true\">{esc(url)}</guid>\n"
            f"      <pubDate>{esc(pub_date)}</pubDate>\n"
            f"      <description>{esc(post.get('description', ''))}</description>\n"
            "    </item>"
        )
    latest = max((post["updated"] for post in posts), default=date.today())
    build_date = format_datetime(datetime.combine(latest, time.min, tzinfo=timezone.utc), usegmt=True)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        "    <title>BerryUIKI Notes</title>\n"
        f"    <link>{SITE_URL}/</link>\n"
        f"    <description>{esc(T['en']['blog']['sub'])}</description>\n"
        f'    <atom:link href="{SITE_URL}/rss.xml" rel="self" type="application/rss+xml" />\n'
        f"    <lastBuildDate>{esc(build_date)}</lastBuildDate>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )


def build_atom(posts: list) -> str:
    entries = []
    for post in posts:
        url = post_canonical_url(post)
        lang = LOCALE_BY_CODE[post["lang"]]["htmlLang"]
        entries.append(
            f'  <entry xml:lang="{esc_attr(lang)}">\n'
            f"    <title>{esc(post['title'])}</title>\n"
            f'    <link rel="alternate" type="text/html" href="{esc(url)}" />\n'
            f"    <id>{esc(url)}</id>\n"
            f"    <published>{feed_iso(post['date'])}</published>\n"
            f"    <updated>{feed_iso(post['updated'])}</updated>\n"
            f"    <summary>{esc(post.get('description', ''))}</summary>\n"
            "  </entry>"
        )
    latest = max((post["updated"] for post in posts), default=date.today())
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="en">\n'
        "  <title>BerryUIKI Notes</title>\n"
        f'  <link rel="self" type="application/atom+xml" href="{SITE_URL}/atom.xml" />\n'
        f'  <link rel="alternate" type="text/html" href="{SITE_URL}/" />\n'
        f"  <id>{SITE_URL}/atom.xml</id>\n"
        f"  <updated>{feed_iso(latest)}</updated>\n"
        "  <author><name>BerryUIKI</name><uri>" + SITE_URL + "/</uri></author>\n"
        + "\n".join(entries)
        + "\n</feed>\n"
    )


def minify_css(css: str) -> str:
    """简单 CSS 压缩：去注释 + 折叠空白 + 精简标点周边空格"""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    css = re.sub(r"\s+", " ", css)
    css = re.sub(r"\s*([{}:;,>])\s*", r"\1", css)
    return css.strip()


def minify_js(js: str) -> str:
    """简单 JS 压缩：去行注释（均在行首）+ 折叠空白"""
    lines = [ln for ln in js.splitlines() if not ln.strip().startswith("//")]
    js = "\n".join(lines)
    js = re.sub(r"/\*.*?\*/", "", js, flags=re.S)
    js = re.sub(r"\s+", " ", js)
    return js.strip()


def build_sitemap(posts: list) -> str:
    urls = []
    for loc in LOCALES:
        code = loc["code"]
        urls.append(locale_path(code, "/"))
        urls.extend(locale_path(code, "/creations/" + route) for route in GALLERY_ROUTES)
        urls.extend(locale_path(code, f'/research/{project["slug"]}/') for project in RESEARCH_PROJECTS)
        if not any(post["lang"] == code for post in posts):
            continue
        urls.append(locale_path(code, "/blog/"))
        urls.extend(locale_path(code, f'/blog/{post["slug"]}/') for post in posts if post["lang"] == code)
    entries = "".join(f"  <url><loc>{SITE_URL}{path}</loc></url>\n" for path in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + '</urlset>\n'


NOT_FOUND_ART = """<svg class="not-found__art" viewBox="0 0 32 16" shape-rendering="crispEdges" role="img" aria-hidden="true" focusable="false">
  <rect x="1" y="1" width="4" height="14" fill="#FF5FA2"/><rect x="2" y="3" width="2" height="10" fill="#07080C"/>
  <rect x="8" y="1" width="4" height="4" fill="#49E0C2"/><rect x="8" y="11" width="4" height="4" fill="#49E0C2"/><rect x="8" y="6" width="4" height="4" fill="#49E0C2"/>
  <rect x="15" y="1" width="4" height="4" fill="#FF5FA2"/><rect x="15" y="11" width="4" height="4" fill="#FF5FA2"/><rect x="15" y="6" width="4" height="4" fill="#FF5FA2"/>
  <rect x="22" y="1" width="4" height="14" fill="#49E0C2"/><rect x="24" y="3" width="2" height="10" fill="#07080C"/>
  <rect x="28" y="7" width="2" height="2" fill="#FF5FA2"/><rect x="27" y="10" width="2" height="2" fill="#FF5FA2"/>
</svg>"""


def render_not_found() -> str:
    # 静态 7 语 404：像素画 + 每种语言都给出自己的标题与返回首页链接。
    items = "".join(
        f'<li lang="{esc_attr(loc["htmlLang"])}"><a href="{BASE}/{loc["path"]}/">'
        f'{esc(T[code]["notFound"]["title"])} {esc(T[code]["notFound"]["home"])} →</a></li>'
        for loc, code in ((loc, loc["code"]) for loc in LOCALES)
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<style>@media (prefers-reduced-motion: no-preference) {{ @view-transition {{ navigation: auto; }} }}</style>
<script>
(function () {{
  var d = document.documentElement;
  try {{
    var t = localStorage.getItem('berry-theme');
    if (t === 'light' || t === 'dark') d.setAttribute('data-theme', t);
  }} catch (e) {{}}
}})();
</script>
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>404 — BerryUIKI</title>
<meta name="robots" content="noindex,follow" />
<meta name="theme-color" content="#07080C" />
<link rel="icon" type="image/svg+xml" href="{BASE}/favicon.svg" />
<link rel="icon" href="{BASE}/favicon.ico" sizes="any" />
<link rel="apple-touch-icon" sizes="180x180" href="{BASE}/apple-touch-icon.png" />
<link rel="stylesheet" href="{BASE}/styles.css?v={CSS_V}" />
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<nav class="global-nav" aria-label="Primary navigation">
  <a class="global-nav__logo" href="{BASE}/">BerryUIKI</a>
</nav>
<main id="main-content"><section class="section page-intro"><div class="container not-found">
<p class="section-kicker">404 / NOT FOUND</p>
{NOT_FOUND_ART}
<h1>{esc(T[DEFAULT_LOCALE]["notFound"]["title"])}</h1>
<p>{esc(T[DEFAULT_LOCALE]["notFound"]["body"])}</p>
<p class="not-found__home"><a class="btn btn-primary" href="{BASE}/en/">{esc(T[DEFAULT_LOCALE]["notFound"]["home"])} <span class="arrow" aria-hidden="true">▸</span></a></p>
<ul class="not-found__langs">{items}</ul>
</div></section></main>
</body>
</html>"""


# ============================================================
# 构建入口
# ============================================================
def main():
    global CSS_V, JS_V
    DIST.mkdir(parents=True, exist_ok=True)

    # 静态资源（CSS/JS 压缩，图片仅发布 WebP）
    shutil.copytree(ROOT / "public", DIST, dirs_exist_ok=True)
    (DIST / "fonts" / "PressStart2P.ttf").unlink(missing_ok=True)
    css = minify_css((SRC / "styles" / "global.css").read_text(encoding="utf-8"))
    js = minify_js(
        SCRIPT_JS
        + "\n" + (SRC / "portrait.js").read_text(encoding="utf-8")
        + "\n" + (SRC / "motion.js").read_text(encoding="utf-8")
        + "\n" + (SRC / "gallery.js").read_text(encoding="utf-8")
        + "\n" + (SRC / "site.js").read_text(encoding="utf-8")
        + "\n" + (SRC / "berrymoo.js").read_text(encoding="utf-8")
    )
    (DIST / "styles.css").write_text(css, encoding="utf-8")
    (DIST / "script.js").write_text(js, encoding="utf-8")
    CSS_V = hashlib.md5(css.encode("utf-8")).hexdigest()[:8]
    JS_V = hashlib.md5(js.encode("utf-8")).hexdigest()[:8]
    assets = DIST / "assets"
    assets.mkdir(exist_ok=True)
    for f in ASSETS_SRC.iterdir():
        if f.suffix == ".webp":
            shutil.copy(f, assets / f.name)

    # 根路径：语言检测重定向（7 语）
    (DIST / "index.html").write_text(INDEX_REDIRECT, encoding="utf-8")
    mdir = DIST / "m"
    mdir.mkdir(exist_ok=True)
    (mdir / "index.html").write_text(INDEX_REDIRECT, encoding="utf-8")

    posts = load_posts()

    # 7 语主页 + 博客
    for loc in LOCALES:
        code = loc["code"]
        d = DIST / loc["path"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(render_home(code, posts), encoding="utf-8")

        for project in RESEARCH_PROJECTS:
            project_dir = d / "research" / project["slug"]
            project_dir.mkdir(parents=True, exist_ok=True)
            (project_dir / "index.html").write_text(render_research_project(code, project, posts), encoding="utf-8")

        for route in GALLERY_ROUTES:
            gallery_dir = d / "creations" / route
            gallery_dir.mkdir(parents=True, exist_ok=True)
            gallery = render_creations(code, active_anchors(posts, code), route)
            (gallery_dir / "index.html").write_text(gallery, encoding="utf-8")

        blog_dir = d / "blog"
        blog_dir.mkdir(exist_ok=True)
        (blog_dir / "index.html").write_text(render_blog_index(code, posts), encoding="utf-8")
        for post in [p for p in posts if p["lang"] == code]:
            pdir = blog_dir / post["slug"]
            pdir.mkdir(exist_ok=True)
            (pdir / "index.html").write_text(render_blog_post(code, post, posts), encoding="utf-8")

    for project in RESEARCH_PROJECTS:
        redirect_dir = DIST / "research" / project["slug"]
        redirect_dir.mkdir(parents=True, exist_ok=True)
        (redirect_dir / "index.html").write_text(render_locale_redirect("research/" + project["slug"], project["name"]), encoding="utf-8")

    (DIST / "creations" / "index.html").write_text(
        render_locale_redirect("creations", "Creations"), encoding="utf-8")
    (DIST / "sitemap.xml").write_text(build_sitemap(posts), encoding="utf-8")
    (DIST / "rss.xml").write_text(build_rss(posts), encoding="utf-8")
    (DIST / "atom.xml").write_text(build_atom(posts), encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(render_not_found(), encoding="utf-8")

    html_count = sum(1 for _ in DIST.rglob("*.html"))
    print(f"✓ 构建完成：{html_count} 个 HTML 页面，{len(LOCALES)} 种语言 → {DIST}")


if __name__ == "__main__":
    main()
