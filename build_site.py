# -*- coding: utf-8 -*-
"""
BerryUIKI — 个人网站静态生成器（纯 Python 标准库，无依赖）

- 7 语 i18n：locales.json + 每语言一个键值文件（src/i18n/<code>.json）
- 每种语言独立 URL / 独立页面与 hreflang；根路径按浏览器语言检测跳转
- 暗色 IDE + 像素字体；个人介绍站，面向同行与开源社区
- 博客：Markdown 预渲染为 HTML（src/content/posts/*.md 可留空）

用法: python build_site.py  （输出到 dist/）
"""
import hashlib
import html as html_mod
import json
import re
import shutil
from datetime import date, timedelta
from pathlib import Path
from github_contributions import load_snapshot

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
DIST = ROOT / "dist"
ASSETS_SRC = SRC / "assets"
POSTS_SRC = SRC / "content" / "posts"
I18N_SRC = SRC / "i18n"

# 资源版本号（内容哈希）—— CSS/JS 变更后 URL 自动变化
CSS_V = ""
JS_V = ""

BASE = ""
SITE_URL = "https://berryuiki.github.io"

# ============================================================
# i18n 配置与内容
# ============================================================
LOCALE_CONFIG = json.loads((I18N_SRC / "locales.json").read_text(encoding="utf-8"))
LOCALES = LOCALE_CONFIG["locales"]
LOCALE_CODES = [loc["code"] for loc in LOCALES]
LOCALE_BY_CODE = {loc["code"]: loc for loc in LOCALES}
DEFAULT_LOCALE = LOCALE_CONFIG["default"]

T = {code: json.loads((I18N_SRC / f"{code}.json").read_text(encoding="utf-8")) for code in LOCALE_CODES}

GITHUB_SNAPSHOT = json.loads((SRC / "content" / "github-public.json").read_text(encoding="utf-8"))
CONTRIBUTIONS = load_snapshot()

ANCHORS = ["directions", "about", "skills", "experience", "notes", "contact"]

# Brand guide chart standard: heatmap on a 24px pitch, square corners.
HEAT_X0, HEAT_Y0 = 36, 30
HEAT_PITCH, HEAT_CELL = 24, 18


def esc(s: str) -> str:
    return html_mod.escape(str(s), quote=True)


esc_attr = esc


def locale_path(code: str, suffix: str = "/") -> str:
    """Site-root-relative path for a locale page, e.g. /zh/blog/."""
    return f"/{LOCALE_BY_CODE[code]['path']}{suffix}"


def kicker(index: int, key: str, t: dict) -> str:
    """Section label like // 01 Directions, in the page's own language."""
    return f"// {index:02d} {t['nav'][key]}"


def switch_paths(suffix: str = "/") -> dict:
    return {code: locale_path(code, suffix) for code in LOCALE_CODES}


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
    return (
        f'<details class="lang-switch">'
        f'<summary aria-label="{esc_attr(t["nav"]["language"])}: {esc_attr(loc["label"])}">'
        f'<span class="lang-switch__full">{esc(loc["label"])}</span>'
        f'<span class="lang-switch__short" aria-hidden="true">{esc(loc["short"])}</span></summary>'
        f'<div class="lang-switch__menu" role="group" aria-label="{esc_attr(t["nav"]["language"])}">{"".join(links)}</div>'
        f"</details>"
    )


def render_nav(locale: str, locale_paths=None) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    locale_paths = locale_paths or switch_paths("/")
    section_links = "".join(
        f'<li><a href="{BASE}/{path}/#{a}">{esc(t["nav"][a])}</a></li>' for a in ANCHORS
    )
    mobile_links = "".join(
        f'<a href="{BASE}/{path}/#{a}">{esc(t["nav"][a])}</a>' for a in ANCHORS
    )
    return f"""
<nav class="global-nav" aria-label="{esc_attr(t["nav"]["primary"])}">
  <a class="global-nav__logo" href="{BASE}/{path}/" aria-label="BerryUIKI — {esc_attr(t["nav"]["home"])}">BerryUIKI</a>
  <ul class="global-nav__links">{section_links}</ul>
  <div class="global-nav__actions">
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
    path = LOCALE_BY_CODE[locale]["path"]
    return f"""
<section class="hero" id="top">
  <div class="container">
    <div class="hero__main">
      <div class="hero__copy">
        <p class="hero__eyebrow">{esc(hero["eyebrow"])}<span class="cursor" aria-hidden="true"></span></p>
        <h1 class="hero__title"><span>{esc(hero["title1"])}</span><br><span class="hero__title-line">{esc(hero["title2"])}</span></h1>
        <p class="hero__subtitle">{esc(hero["subtitle"])}</p>
        <div class="hero__ctas">
          <a class="btn btn-primary" href="{BASE}/{path}/#directions">{esc(hero["cta1"])}</a>
          <a class="btn btn-secondary" href="{BASE}/{path}/#contact">{esc(hero["cta2"])}</a>
        </div>
      </div>
      <figure class="hero__portrait">
        <img src="{BASE}/assets/avatar.webp" alt="{esc_attr(T[locale]["about"]["portraitAlt"])}" width="720" height="720" decoding="async" />
      </figure>
    </div>
  </div>
</section>"""


def render_contributions(locale: str) -> str:
    t = T[locale]["heatmap"]
    days = CONTRIBUTIONS["days"]
    first = date.fromisoformat(days[0]["date"])
    last = date.fromisoformat(days[-1]["date"])
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks = (last - start).days // 7 + 1
    total = sum(day["count"] for day in days)
    updated = CONTRIBUTIONS["updated_at"][:10]
    labels, cells = [], []
    for day in days:
        current = date.fromisoformat(day["date"])
        week, weekday = divmod((current - start).days, 7)
        x, y = HEAT_X0 + week * HEAT_PITCH, HEAT_Y0 + weekday * HEAT_PITCH
        if (current.day == 1 or (current == first and current.day < 15)) and week < weeks - 2:
            labels.append(f'<text x="{x}" y="15" aria-hidden="true">{esc(t["months"][current.month - 1])}</text>')
        label = t["dayLabel"].format(date=day["date"], count=day["count"])
        cells.append(
            f'<rect class="github-activity__day" data-date="{day["date"]}" data-level="{day["level"]}" '
            f'x="{x}" y="{y}" width="{HEAT_CELL}" height="{HEAT_CELL}"><title>{esc(label)}</title></rect>'
        )
    for i, row in enumerate((1, 3, 5)):
        labels.append(f'<text x="0" y="{HEAT_Y0 + 9 + row * HEAT_PITCH}" aria-hidden="true">{esc(t["weekdays"][i])}</text>')
    legend = "".join(f'<span class="github-activity__level" data-level="{level}"></span>' for level in range(5))
    date_range = f"{first.isoformat()} — {last.isoformat()}"
    chart_width = HEAT_X0 + weeks * HEAT_PITCH
    chart_height = HEAT_Y0 + 7 * HEAT_PITCH + 8
    summary = t["summary"].format(total=f"{total:,}")
    return f'''
<figure class="github-activity" aria-labelledby="github-activity-heading">
  <div class="github-activity__header">
    <div><h3 id="github-activity-heading">{esc(t["heading"])}</h3><p>{esc(summary)}</p></div>
    <a href="https://github.com/{CONTRIBUTIONS['username']}?tab=overview">{esc(t["source"])} ↗</a>
  </div>
  <div class="github-activity__scroll" tabindex="0" role="region" aria-label="{esc_attr(t["scrollAria"])}">
    <svg class="github-activity__chart" style="--calendar-width:{chart_width}px" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {chart_width} {chart_height}" role="img" aria-labelledby="github-chart-title github-chart-desc">
      <title id="github-chart-title">{esc(summary)}</title><desc id="github-chart-desc">{esc(t["chartDesc"].format(range=date_range))}</desc>
      {"".join(labels)}{"".join(cells)}
    </svg>
  </div>
  <figcaption class="github-activity__footer">
    <span>{date_range}<br>{esc(t["synced"].format(date=updated))}</span>
    <span class="github-activity__legend" aria-hidden="true">{esc(t["less"])}{legend}{esc(t["more"])}</span>
    <span class="github-activity__hint">{esc(t["hint"])} →</span>
  </figcaption>
</figure>'''


def render_directions(locale: str) -> str:
    t = T[locale]
    d = t["directions"]
    cards = "".join(
        f'<article class="direction-card">'
        f'<span class="direction-card__n">{esc(item["n"])}</span>'
        f'<h3 class="direction-card__title">{esc(item["title"])}</h3>'
        f'<p class="direction-card__desc">{esc(item["desc"])}</p>'
        f'<div class="direction-card__notes"><p class="direction-card__label">{esc(item["notesLabel"])}</p>'
        f'<p class="direction-card__note">{esc(item["notes"])}</p></div>'
        f"</article>"
        for item in d["items"]
    )
    return f"""
<section class="section" id="directions">
  <div class="container">
    <div class="section-head">
      <p class="section-kicker">{esc(kicker(1, "directions", t))}</p>
      <h2 class="section-title">{esc(d["title"])}</h2>
      <p class="section-sub">{esc(d["subtitle"])}</p>
    </div>
    <div class="directions-grid">{cards}</div>
  </div>
</section>"""


def render_about(locale: str) -> str:
    t = T[locale]
    a = t["about"]
    repositories = GITHUB_SNAPSHOT["repositories"]
    forks = sum(repo["isFork"] for repo in repositories)
    contributions = sum(day["count"] for day in CONTRIBUTIONS["days"])
    values = (len(repositories), len(repositories) - forks, f"{contributions:,}")
    stats_note = a["statsNote"].format(date=GITHUB_SNAPSHOT["checked_on"], forks=forks)
    stats = "".join(
        f'<div><div class="about-stats__num">{esc(v)}</div><div class="about-stats__label">{esc(l)}</div></div>'
        for v, l in zip(values, a["statsLabels"])
    )
    chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in a["chips"])
    return f"""
<section class="section" id="about">
  <div class="container">
    <div class="section-head">
      <p class="section-kicker">{esc(kicker(2, "about", t))}</p>
      <h2 class="section-title">{esc(a["title"])}</h2>
      <p class="section-sub">{esc(a["subtitle"])}</p>
    </div>
    <div class="about-grid">
      <div class="about-text">
        <p>{esc(a["p1"])}</p>
        <p>{esc(a["p2"])}</p>
        <div class="about-stats">{stats}</div>
        <p class="content-status">{esc(stats_note)} <a href="{esc_attr(GITHUB_SNAPSHOT['source'])}">GitHub ↗</a></p>
        <div class="about-chips">{chips}</div>
      </div>
      <figure class="about-portrait">
        <div class="portrait-stage">
          <img src="{BASE}/assets/portrait.webp" alt="{esc_attr(a["portraitAlt"])}" width="960" height="1200" loading="lazy" />
          <img src="{BASE}/assets/illustration.webp" alt="{esc_attr(a["avatarAlt"])}" width="960" height="1280" loading="lazy" hidden />
          <canvas aria-hidden="true" hidden></canvas>
        </div>
        <figcaption hidden>
          <button type="button" aria-pressed="true">{esc(a["portraitLabel"])}</button>
          <button type="button" aria-pressed="false">{esc(a["avatarLabel"])}</button>
        </figcaption>
      </figure>
    </div>
    {render_contributions(locale)}
  </div>
</section>"""


def render_skills(locale: str) -> str:
    t = T[locale]
    s = t["skills"]
    cols = "".join(
        f'<div class="skills-card"><span class="skills-card__index">0{i + 1}</span>'
        f'<h3>{esc(col["title"])}</h3><ul>'
        + "".join(f"<li>{esc(item)}</li>" for item in col["items"])
        + "</ul></div>"
        for i, col in enumerate(s["cols"])
    )
    return f"""
<section class="section" id="skills">
  <div class="container">
    <div class="section-head">
      <p class="section-kicker">{esc(kicker(3, "skills", t))}</p>
      <h2 class="section-title">{esc(s["title"])}</h2>
      <p class="section-sub">{esc(s["subtitle"])}</p>
    </div>
    <div class="skills-grid">{cols}</div>
  </div>
</section>"""


def render_experience(locale: str) -> str:
    t = T[locale]
    e = t["experience"]
    items = "".join(
        f'<div class="timeline__item"><span class="timeline__index">0{i + 1}</span>'
        f'<div class="timeline__period">{esc(item["area"])}</div>'
        f'<div><h3 class="timeline__role">{esc(item["title"])}</h3>'
        f'<p class="timeline__desc">{esc(item["desc"])}</p></div></div>'
        for i, item in enumerate(e["items"])
    )
    return f"""
<section class="section" id="experience">
  <div class="container">
    <div class="section-head">
      <p class="section-kicker">{esc(kicker(4, "experience", t))}</p>
      <h2 class="section-title">{esc(e["title"])}</h2>
      <p class="section-sub">{esc(e["subtitle"])}</p>
    </div>
    <div class="timeline">{items}</div>
  </div>
</section>"""


def render_principles(locale: str) -> str:
    t = T[locale]
    p = t["principles"]
    cards = "".join(
        f'<div class="principle-card"><span class="principle-card__index">0{i + 1}</span>'
        f'<h3>{esc(item["title"])}</h3><p>{esc(item["desc"])}</p></div>'
        for i, item in enumerate(p["items"])
    )
    return f"""
<section class="section" id="principles">
  <div class="container">
    <div class="section-head">
      <p class="section-kicker">{esc(p["kicker"])}</p>
      <h2 class="section-title">{esc(p["title"])}</h2>
      <p class="section-sub">{esc(p["subtitle"])}</p>
    </div>
    <div class="testi-grid">{cards}</div>
  </div>
</section>"""


def render_blog_teaser(locale: str, posts: list) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    mine = [p for p in posts if p["lang"] == locale][:3]
    cards = ""
    for post in mine:
        cards += (
            f'<article class="blog-teaser__card"><div class="post-date">{render_post_date(post)}</div>'
            f'<h3><a href="{BASE}/{path}/blog/{post["slug"]}/">{esc(post["title"])}</a></h3>'
            f'<p>{esc(post["description"])}</p><a class="blog-teaser__read" href="{BASE}/{path}/blog/{post["slug"]}/">'
            f'{esc(t["blog"]["read"])} →</a></article>'
        )
    content = f'<div class="blog-teaser__grid">{cards}</div>' if cards else f'<p class="empty-state">{esc(t["blog"]["empty"])}</p>'
    return f"""
<section class="section blog-teaser" id="notes">
  <div class="container">
    <div class="section-head"><p class="section-kicker">{esc(kicker(6, "notes", t))}</p><h2 class="section-title">{esc(t["blog"]["latest"])}</h2><p class="section-sub">{esc(t["blog"]["sub"])}</p></div>
    {content}
    <a class="blog-teaser__all" href="{BASE}/{path}/blog/">{esc(t["blog"]["all"])} →</a>
  </div>
</section>"""


def render_contact(locale: str) -> str:
    t = T[locale]
    c = t["contact"]
    return f"""
<section class="section contact" id="contact">
  <div class="container">
    <div class="section-head">
      <p class="section-kicker">{esc(kicker(7, "contact", t))}</p>
      <h2 class="section-title">{esc(c["title"])}</h2>
      <p class="section-sub">{esc(c["subtitle"])}</p>
    </div>
    <a class="btn btn-primary" href="mailto:{esc_attr(c["email"])}">{esc(c["cta"])}</a>
    <div class="contact__socials">
      <a href="https://github.com/BerryUIKI">GitHub @BerryUIKI</a>
      <a href="https://x.com/BerryUIKI">X @BerryUIKI</a>
      <a href="mailto:{esc_attr(c["email"])}">{esc(c["emailLabel"])}</a>
    </div>
  </div>
</section>"""


def render_footer(locale: str) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    nav_links = "".join(f'<a href="{BASE}/{path}/#{a}">{esc(t["nav"][a])}</a>' for a in ANCHORS)
    contact_col = (
        f'<a href="mailto:{esc_attr(t["contact"]["email"])}">{esc(t["contact"]["email"])}</a>'
        f'<span>{esc(t["contact"]["location"])}</span>'
    )
    return f"""
<footer class="footer">
  <div class="container">
    <div class="footer__top">
      <div class="footer__brand"><div class="logo">BerryUIKI</div><p>{esc(t["footer"]["tagline"])}</p></div>
      <div class="footer__cols">
        <div class="footer__col"><h4>{esc(t["footer"]["navTitle"])}</h4>{nav_links}</div>
        <div class="footer__col"><h4>{esc(t["footer"]["socialTitle"])}</h4><a href="https://github.com/BerryUIKI">GitHub</a><a href="https://x.com/BerryUIKI">X</a></div>
        <div class="footer__col"><h4>{esc(t["footer"]["contactTitle"])}</h4>{contact_col}</div>
      </div>
    </div>
    <div class="footer__bottom"><span>{esc(t["footer"]["copyright"])}</span><span>{esc(t["footer"]["signature"])}</span></div>
  </div>
</footer>"""


# ============================================================
# 页面壳 + 交互脚本
# ============================================================
SCRIPT_JS = """// BerryUIKI — 交互脚本
// 唯一允许的动效是 CSS 里的光标闪烁；脚本不做入场动画、视差或滚动效果。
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

  if (menuToggle && nav) {
    menuToggle.addEventListener('click', function () {
      var open = !nav.classList.contains('is-menu-open');
      if (open) closeLang(false);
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
      if (!hash || !document.querySelector('.hero')) return;
      for (var j = 0; j < langLinks.length; j++) {
        var href = (langLinks[j].getAttribute('href') || '').split('#')[0];
        if (href.charAt(href.length - 1) === '/') langLinks[j].setAttribute('href', href + hash);
      }
    }
    syncLangHash();
    window.addEventListener('hashchange', syncLangHash);

    langSwitch.addEventListener('toggle', function () {
      if (langSwitch.open) {
        closeMenu(false);
        syncLangHash();
      }
    });
    for (var i = 0; i < langLinks.length; i++) {
      langLinks[i].addEventListener('click', function (event) {
        try { localStorage.setItem('berry-lang', this.getAttribute('data-lang')); } catch (e) {}
        syncLangHash();
        if (location.hash && document.querySelector('.hero')) {
          var href = this.getAttribute('href');
          if (href && href.charAt(href.length - 1) === '/' && href.indexOf('#') === -1) {
            event.preventDefault();
            location.href = href + location.hash;
          }
        }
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


def page_shell(locale: str, title: str, desc: str, body: str, suffix: str = "/",
               alternate_paths=None, schema=None, og_type: str = "website",
               robots: str = "index,follow,max-image-preview:large") -> str:
    loc = LOCALE_BY_CODE[locale]
    t = T[locale]
    meta = t["meta"]
    full_title = f"{title} — {meta['title']}" if title else meta["title"]
    description = desc or meta["description"]
    canonical_path = locale_path(locale, suffix)
    canonical_url = f"{SITE_URL}{canonical_path}"

    alternates = alternate_paths if alternate_paths is not None else switch_paths(suffix)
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
            f'href="{SITE_URL}{esc_attr(alternates[DEFAULT_LOCALE])}" />'
        )

    person_schema = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "BerryUIKI",
        "alternateName": "花雨琦",
        "url": SITE_URL,
        "email": "mailto:berrywahlberg@gmail.com",
        "sameAs": ["https://github.com/BerryUIKI", "https://x.com/BerryUIKI"],
        "jobTitle": "Independent Researcher & Developer",
    }
    structured_data = json.dumps(schema or person_schema, ensure_ascii=False, separators=(",", ":"))

    return f"""<!doctype html>
<html lang="{esc_attr(loc["htmlLang"])}">
<head>
<meta charset="UTF-8" />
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
<meta property="og:image" content="{SITE_URL}/og.png" />
<meta property="og:image:alt" content="BerryUIKI" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(full_title)}" />
<meta name="twitter:description" content="{esc(description)}" />
<meta name="twitter:image" content="{SITE_URL}/og.png" />
<meta name="twitter:creator" content="@BerryUIKI" />
<meta name="theme-color" content="#07080C" />
<link rel="canonical" href="{canonical_url}" />
{alternate_links}
  <link rel="icon" type="image/svg+xml" href="{BASE}/favicon.svg" />
  <link rel="manifest" href="{BASE}/site.webmanifest" />
  <link rel="preload" href="{BASE}/fonts/PressStart2P.ttf" as="font" type="font/ttf" crossorigin />
  <link rel="stylesheet" href="{BASE}/styles.css?v={CSS_V}" />
  <script type="application/ld+json">{structured_data}</script>
</head>
<body>
<a class="skip-link" href="#main-content">{esc(t["nav"]["skip"])}</a>
{body}
<script src="{BASE}/script.js?v={JS_V}"></script>
</body>
</html>"""


def render_home(locale: str, posts: list) -> str:
    body = (
        render_nav(locale)
        + '<main id="main-content">'
        + render_hero(locale)
        + render_directions(locale)
        + render_about(locale)
        + render_skills(locale)
        + render_experience(locale)
        + render_principles(locale)
        + render_blog_teaser(locale, posts)
        + render_contact(locale)
        + "</main>"
        + render_footer(locale)
    )
    return page_shell(locale, "", "", body, "/")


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
            out.append("<pre><code>" + esc("\n".join(code)) + "</code></pre>")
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
    if POSTS_SRC.exists():
        for f in POSTS_SRC.glob("*.md"):
            parsed = parse_md(f.read_text(encoding="utf-8"))
            meta = parsed["meta"]
            lang = meta.get("lang", DEFAULT_LOCALE)
            if lang not in LOCALE_CODES:
                raise ValueError(f"Unsupported post language in {f}: {lang}")
            d = date.fromisoformat(meta["date"])
            updated = date.fromisoformat(meta.get("updated", meta["date"]))
            if updated < d:
                raise ValueError(f"Post updated date precedes publication: {f}")
            posts.append({
                "slug": f.stem,
                "lang": lang,
                "title": meta.get("title", f.stem),
                "date": d,
                "updated": updated,
                "translation": meta.get("translation", ""),
                "description": meta.get("description", ""),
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
    mine = [p for p in posts if p["lang"] == locale]
    items = ""
    for p in mine:
        items += (
            f'<article class="blog-list__item"><h2><a href="{BASE}/{path}/blog/{p["slug"]}/">{esc(p["title"])}</a></h2>'
            f'<div class="post-date">{render_post_date(p)}</div><p>{esc(p["description"])}</p>'
            f'<a class="blog-list__read" href="{BASE}/{path}/blog/{p["slug"]}/">{esc(t["blog"]["read"])} →</a></article>'
        )
    if not items:
        items = f'<p class="empty-state">{esc(t["blog"]["empty"])}</p>'
    body = (
        render_nav(locale, switch_paths("/blog/"))
        + '<main id="main-content"><section class="section page-intro"><div class="container"><div class="section-head">'
        + f'<p class="section-kicker">{esc(t["nav"]["notes"])}</p>'
        + f'<h1 class="section-title">{esc(t["blog"]["title"])}</h1>'
        + f'<p class="section-sub">{esc(t["blog"]["sub"])}</p></div>'
        + f'<div class="blog-list">{items}</div></div></section></main>'
        + render_footer(locale)
    )
    schema = {"@context": "https://schema.org", "@type": "Blog", "name": t["blog"]["title"],
              "description": t["blog"]["sub"], "url": f"{SITE_URL}{locale_path(locale, '/blog/')}"}
    return page_shell(locale, t["blog"]["title"], t["blog"]["sub"], body, "/blog/", schema=schema)


def render_blog_post(locale: str, post: dict, posts: list) -> str:
    t = T[locale]
    path = LOCALE_BY_CODE[locale]["path"]
    translations = {
        p["lang"]: locale_path(p["lang"], f'/blog/{p["slug"]}/')
        for p in posts
        if post["translation"] and p["translation"] == post["translation"]
    }
    translations[locale] = locale_path(locale, f'/blog/{post["slug"]}/')
    body = (
        render_nav(locale, translations)
        + '<main id="main-content"><section class="section page-intro"><div class="container">'
        + f'<div style="margin-bottom:16px"><a href="{BASE}/{path}/blog/" style="font-size:14px">← {esc(t["blog"]["back"])}</a></div>'
        + '<article class="blog-post">'
        + f'<h1>{esc(post["title"])}</h1>'
        + f'<div class="post-date">{render_post_date(post, include_published=True)}</div>'
        + f'<div class="blog-post__body">{post["body"]}</div></article>'
        + "</div></section></main>"
        + render_footer(locale)
    )
    post_url = f"{SITE_URL}{locale_path(locale, '/blog/' + post['slug'] + '/')}"
    schema = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"],
        "description": post.get("description", ""), "datePublished": post["date"].isoformat(),
        "dateModified": post["updated"].isoformat(),
        "inLanguage": LOCALE_BY_CODE[locale]["htmlLang"],
        "url": post_url,
        "author": {"@type": "Person", "name": "BerryUIKI", "url": SITE_URL},
    }
    return page_shell(locale, post["title"], post.get("description", ""), body,
                      f'/blog/{post["slug"]}/', alternate_paths=translations,
                      schema=schema, og_type="article")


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
        urls.extend([locale_path(code, "/"), locale_path(code, "/blog/")])
        urls.extend(locale_path(code, f'/blog/{post["slug"]}/') for post in posts if post["lang"] == code)
    entries = "".join(f"  <url><loc>{SITE_URL}{path}</loc></url>\n" for path in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + '</urlset>\n'


def render_not_found() -> str:
    # 静态 7 语 404：每种语言都给出自己的标题与返回首页链接。
    items = "".join(
        f'<li lang="{esc_attr(loc["htmlLang"])}"><a href="{BASE}/{loc["path"]}/">'
        f'{esc(T[code]["notFound"]["title"])} {esc(T[code]["notFound"]["home"])} →</a></li>'
        for loc, code in ((loc, loc["code"]) for loc in LOCALES)
    )
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>404 — BerryUIKI</title>
<meta name="robots" content="noindex,follow" />
<meta name="theme-color" content="#07080C" />
<link rel="icon" type="image/svg+xml" href="{BASE}/favicon.svg" />
<link rel="stylesheet" href="{BASE}/styles.css?v={CSS_V}" />
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<nav class="global-nav" aria-label="Primary navigation">
  <a class="global-nav__logo" href="{BASE}/">BerryUIKI</a>
</nav>
<main id="main-content"><section class="section page-intro"><div class="container not-found">
<p class="section-kicker">404 / NOT FOUND</p>
<h1>{esc(T[DEFAULT_LOCALE]["notFound"]["title"])}</h1>
<p>{esc(T[DEFAULT_LOCALE]["notFound"]["body"])}</p>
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
    css = minify_css((SRC / "styles" / "global.css").read_text(encoding="utf-8"))
    js = minify_js(SCRIPT_JS + "\n" + (SRC / "portrait.js").read_text(encoding="utf-8"))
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

        blog_dir = d / "blog"
        blog_dir.mkdir(exist_ok=True)
        (blog_dir / "index.html").write_text(render_blog_index(code, posts), encoding="utf-8")
        for post in [p for p in posts if p["lang"] == code]:
            pdir = blog_dir / post["slug"]
            pdir.mkdir(exist_ok=True)
            (pdir / "index.html").write_text(render_blog_post(code, post, posts), encoding="utf-8")

    (DIST / "sitemap.xml").write_text(build_sitemap(posts), encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(render_not_found(), encoding="utf-8")

    html_count = sum(1 for _ in DIST.rglob("*.html"))
    print(f"✓ 构建完成：{html_count} 个 HTML 页面，{len(LOCALES)} 种语言 → {DIST}")


if __name__ == "__main__":
    main()
