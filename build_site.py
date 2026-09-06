# -*- coding: utf-8 -*-
"""
THE BERRY — 微型静态站点生成器（纯 Python 标准库，无依赖）
- i18n: en/zh 双版本静态页 + 根路径客户端语言检测重定向（默认 en）
- 暗色模式: CSS 变量 + data-theme + 手动切换（localStorage）
- 博客: Markdown 预渲染为 HTML（content/posts/*.md）
- 复用设计稿 Apple 风格样式（src/styles/global.css）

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

# 资源版本号（内容哈希）—— CSS/JS 变更后 URL 自动变化，强制浏览器拉新，避免缓存旧版
CSS_V = ""
JS_V = ""

# 用户主页仓库模式：https://berryuiki.github.io/（根路径，无 base 前缀）
BASE = ""
SITE_URL = "https://berryuiki.github.io"

# ============================================================
# 双语内容与可复核的公开仓库快照（构建时不请求 GitHub）
# ============================================================
CONTENT = json.loads((SRC / "content" / "portfolio.json").read_text(encoding="utf-8"))
T = CONTENT["translations"]
CASES = CONTENT["cases"]
GITHUB_SNAPSHOT = json.loads((SRC / "content" / "github-public.json").read_text(encoding="utf-8"))
CONTRIBUTIONS = load_snapshot()

LANGS = ["en", "zh"]
DEFAULT_LANG = "en"

ANCHORS = ["about", "skills", "experience", "work", "contact"]


def esc(s: str) -> str:
    return html_mod.escape(str(s), quote=True)


def esc_attr(s: str) -> str:
    return html_mod.escape(str(s), quote=True)


# ============================================================
# 组件渲染
# ============================================================
def render_nav(locale: str, t: dict, locale_path: str = "/", locale_paths=None) -> str:
    section_links = "".join(
        f'<li><a href="{BASE}/{locale}/#{a}">{esc(t["nav"][a])}</a></li>' for a in ANCHORS
    )
    links = section_links + f'<li><a href="{BASE}/{locale}/blog/">{esc(t["nav"]["blog"])}</a></li>'
    mobile_links = "".join(
        f'<a href="{BASE}/{locale}/#{a}">{esc(t["nav"][a])}</a>' for a in ANCHORS
    ) + f'<a href="{BASE}/{locale}/blog/">{esc(t["nav"]["blog"])}</a>'
    lang_switch_parts = []
    for l in LANGS:
        current = ' aria-current="true"' if l == locale else ""
        label = "EN" if l == "en" else "中文"
        path = (locale_paths or {}).get(l, f"/{l}{locale_path}")
        lang_switch_parts.append(f'<a href="{BASE}{esc_attr(path)}" lang="{l}"{current}>{label}</a>')
    lang_switch = "".join(lang_switch_parts)
    menu_label = "打开导航菜单" if locale == "zh" else "Open navigation menu"
    menu_close_label = "关闭导航菜单" if locale == "zh" else "Close navigation menu"
    theme_label = "切换明暗主题" if locale == "zh" else "Toggle color theme"
    nav_label = "主导航" if locale == "zh" else "Primary navigation"
    return f"""
<nav class="global-nav" aria-label="{nav_label}">
  <div class="scroll-progress" aria-hidden="true"><span></span></div>
  <a class="global-nav__logo" href="{BASE}/{locale}/">THE BERRY</a>
  <ul class="global-nav__links">{links}</ul>
  <div class="global-nav__actions">
    <div class="lang-switch" role="group" aria-label="{'语言' if locale == 'zh' else 'Language'}">{lang_switch}</div>
    <button class="theme-toggle" id="theme-toggle" type="button" aria-label="{theme_label}" aria-pressed="false">
      <svg id="theme-icon-sun" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round">
        <circle cx="12" cy="12" r="5"/><path d="M12 1v3M12 20v3M1 12h3M20 12h3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>
      </svg>
      <svg id="theme-icon-moon" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" style="display:none">
        <path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"/>
      </svg>
    </button>
    <button class="nav-menu-toggle" id="nav-menu-toggle" type="button" aria-label="{menu_label}" data-open-label="{menu_label}" data-close-label="{menu_close_label}" aria-controls="mobile-nav" aria-expanded="false">
      <span></span><span></span>
    </button>
  </div>
  <div class="global-nav__mobile" id="mobile-nav">{mobile_links}</div>
</nav>"""


def render_hero(locale: str, t: dict) -> str:
    frame_left = "作品集 / 2026" if locale == "zh" else "PORTFOLIO / 2026"
    frame_right = "上海 — 北纬 31.2304°" if locale == "zh" else "SHANGHAI — 31.2304° N"
    return f"""
<section class="hero" id="top">
  <picture>
    <source media="(max-width: 640px)" srcset="{BASE}/assets/hero-mobile.webp" />
    <img class="hero__img" src="{BASE}/assets/hero.webp" alt="" width="1672" height="941" />
  </picture>
  <div class="hero__scrim" aria-hidden="true"></div>
  <div class="hero__frame" aria-hidden="true">
    <span>{frame_left}</span>
    <span>{frame_right}</span>
  </div>
  <div class="hero__content">
    <p class="hero__eyebrow">{esc(t["hero"]["eyebrow"])}</p>
    <p class="hero__badge">{esc(t["hero"]["badge"])}</p>
    <h1 class="hero__title">{esc(t["hero"]["title"])}</h1>
    <p class="hero__subtitle">{esc(t["hero"]["subtitle"])}</p>
    <div class="hero__ctas">
      <a class="btn btn-primary" href="{BASE}/{locale}/#work">{esc(t["hero"]["cta1"])}</a>
      <a class="btn btn-ghost-on-dark" href="{BASE}/{locale}/#contact">{esc(t["hero"]["cta2"])}</a>
    </div>
  </div>
  <a class="hero__scroll-hint" href="#about" aria-label="{esc_attr(t['hero']['scroll'])}">
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M6 9l6 6 6-6"/>
    </svg>
  </a>
</section>"""


def render_contributions(locale: str) -> str:
    days = CONTRIBUTIONS["days"]
    first = date.fromisoformat(days[0]["date"])
    last = date.fromisoformat(days[-1]["date"])
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    weeks = (last - start).days // 7 + 1
    total = sum(day["count"] for day in days)
    zh = locale == "zh"
    heading = "GitHub 贡献" if zh else "Building on GitHub"
    summary = f"过去一年 · {total:,} 次贡献" if zh else f"{total:,} contributions in the last year"
    source_label = "查看 GitHub" if zh else "View on GitHub"
    scrolling = "GitHub 贡献热力图，可横向滚动" if zh else "GitHub contribution calendar, scroll horizontally"
    hint = "左右滑动查看全年" if zh else "Scroll to explore the year"
    updated = CONTRIBUTIONS["updated_at"][:10]
    caption = f"同步于 {updated} UTC · 随网站发布更新" if zh else f"Synced {updated} UTC · Refreshed on publication"
    month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    labels, cells = [], []
    for day in days:
        current = date.fromisoformat(day["date"])
        week, weekday = divmod((current - start).days, 7)
        x, y = 36 + week * 16, 30 + weekday * 16
        if (current.day == 1 or (current == first and current.day < 15)) and week < weeks - 2:
            month = f"{current.month}月" if zh else month_names[current.month - 1]
            labels.append(f'<text x="{x}" y="15" aria-hidden="true">{month}</text>')
        noun = "contribution" if day["count"] == 1 else "contributions"
        label = f'{day["date"]} · {day["count"]} 次贡献' if zh else f'{day["date"]}: {day["count"]} {noun}'
        cells.append(f'<rect class="github-activity__day" data-date="{day["date"]}" data-level="{day["level"]}" x="{x}" y="{y}" width="12" height="12" rx="3"><title>{label}</title></rect>')
    for row, en, cn in ((1, "Mon", "一"), (3, "Wed", "三"), (5, "Fri", "五")):
        labels.append(f'<text x="0" y="{39 + row * 16}" aria-hidden="true">{cn if zh else en}</text>')
    legend = "".join(f'<span class="github-activity__level" data-level="{level}"></span>' for level in range(5))
    date_range = f'{first.isoformat()} — {last.isoformat()}'
    description = f'{date_range}，色阶表示每日贡献次数。' if zh else f'{date_range}. Color levels represent daily contributions.'
    return f'''
<figure class="github-activity" aria-labelledby="github-activity-heading">
  <div class="github-activity__header">
    <div><h3 id="github-activity-heading">{heading}</h3><p>{summary}</p></div>
    <a href="https://github.com/{CONTRIBUTIONS['username']}?tab=overview">{source_label} ↗</a>
  </div>
  <div class="github-activity__scroll" tabindex="0" role="region" aria-label="{scrolling}">
    <svg class="github-activity__chart" style="--calendar-width:{36 + weeks * 16}px" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {36 + weeks * 16} 146" role="img" aria-labelledby="github-chart-title github-chart-desc">
      <title id="github-chart-title">{summary}</title><desc id="github-chart-desc">{description}</desc>
      {''.join(labels)}{''.join(cells)}
    </svg>
  </div>
  <figcaption class="github-activity__footer">
    <span>{date_range}<br>{caption}</span>
    <span class="github-activity__legend" aria-hidden="true">{'少' if zh else 'Less'}{legend}{'多' if zh else 'More'}</span>
    <span class="github-activity__hint">{hint} →</span>
  </figcaption>
</figure>'''


def render_about(t: dict) -> str:
    section_label = "人物" if t is T["zh"] else "PROFILE"
    portrait_label = "另一面 / 02" if t is T["zh"] else "ALTER EGO / 02"
    repositories = GITHUB_SNAPSHOT["repositories"]
    forks = sum(repo["isFork"] for repo in repositories)
    values = (len(repositories), len(repositories) - forks, len(CASES))
    stats_note = t["about"]["statsNote"].format(date=GITHUB_SNAPSHOT["checked_on"], forks=forks)
    stats = "".join(
        f'<div><div class="about-stats__num">{esc(v)}</div><div class="about-stats__label">{esc(l)}</div></div>'
        for v, l in zip(values, t["about"]["statsLabels"])
    )
    chips = "".join(f'<span class="chip">{esc(c)}</span>' for c in t["about"]["chips"])
    return f"""
<section class="section section--parchment section--indexed" id="about" data-index="01" data-label="{section_label}">
  <div class="container">
    <div class="section-head">
      <h2 class="section-title">{esc(t["about"]["title"])}</h2>
      <p class="section-sub">{esc(t["about"]["subtitle"])}</p>
    </div>
    <div class="about-grid">
      <div class="about-text">
        <p>{esc(t["about"]["p1"])}</p>
        <p>{esc(t["about"]["p2"])}</p>
        <div class="about-stats">{stats}</div>
        <p class="content-status">{esc(stats_note)} <a href="{esc_attr(GITHUB_SNAPSHOT['source'])}">GitHub ↗</a></p>
        <div class="about-chips">{chips}</div>
      </div>
      <div class="about-portrait">
        <img src="{BASE}/assets/portrait.webp" alt="{esc(t["about"]["title"])}" width="1080" height="1080" loading="lazy" />
        <span class="about-portrait__label" aria-hidden="true">{portrait_label}</span>
      </div>
    </div>
    {render_contributions('zh' if t is T['zh'] else 'en')}
  </div>
</section>"""


def render_project_links(locale: str, projects: list) -> str:
    links = []
    for project in projects:
        href = project.get("url") or f'{BASE}/{locale}/work/{project["slug"]}/'
        links.append(f'<a href="{esc_attr(href)}">{esc(project["name"])} →</a>')
    return "".join(links)


def render_skills(locale: str, t: dict) -> str:
    section_label = "能力" if t is T["zh"] else "CAPABILITIES"
    cols = "".join(
        f'<div class="skills-card" data-spotlight><span class="skills-card__index">0{i + 1}</span><h3>{esc(col["title"])}</h3><ul>'
        + "".join(f"<li>{esc(item)}</li>" for item in col["items"])
        + f'</ul><div class="skills-card__projects">{render_project_links(locale, col["projects"])}</div></div>'
        for i, col in enumerate(t["skills"]["cols"])
    )
    return f"""
<section class="section section--dark section--indexed" id="skills" data-index="02" data-label="{section_label}">
  <div class="container">
    <div class="section-head">
      <h2 class="section-title">{esc(t["skills"]["title"])}</h2>
      <p class="section-sub">{esc(t["skills"]["subtitle"])}</p>
    </div>
    <div class="skills-grid">{cols}</div>
  </div>
</section>"""


def render_experience(locale: str, t: dict) -> str:
    # Keep the existing anchor so shared links to /#experience continue to work.
    section_label = "探索" if locale == "zh" else "EXPLORING"
    items = "".join(
        f'<div class="timeline__item"><span class="timeline__index">0{i + 1}</span><div class="timeline__period">{esc(item["area"])}</div>'
        f'<div><h3 class="timeline__role">{esc(item["title"])}</h3>'
        f'<a class="timeline__project" href="{BASE}/{locale}/work/{item["slug"]}/">{esc(item["project"])} →</a>'
        f'<p class="timeline__desc">{esc(item["description"])}</p></div></div>'
        for i, item in enumerate(t["experience"]["items"])
    )
    return f"""
<section class="section section--indexed" id="experience" data-index="03" data-label="{section_label}">
  <div class="container">
    <div class="section-head">
      <h2 class="section-title">{esc(t["experience"]["title"])}</h2>
      <p class="section-sub">{esc(t["experience"]["subtitle"])}</p>
    </div>
    <div class="timeline">{items}</div>
  </div>
</section>"""


def render_work(locale: str, t: dict) -> str:
    section_label = "精选作品" if t is T["zh"] else "SELECTED WORK"
    cards = ""
    for i, case in enumerate(CASES):
        copy = case[locale]
        href = f'{BASE}/{locale}/work/{case["slug"]}/'
        more = "读产品故事" if locale == "zh" else "Read the product story"
        cards += (
            f'<a class="work-card" data-tilt href="{href}" aria-label="{esc_attr(case["name"] + ": " + copy["summary"])}">'
            f'<span class="work-card__index">0{i + 1}</span>'
            f'<div class="work-card__cover work-card__cover--{esc_attr(case["tone"])}" aria-hidden="true">'
            f'<span>{esc(case["mark"])}</span><small>{esc(case["name"])}</small></div>'
            f'<h3>{esc(case["name"])}</h3><p>{esc(copy["summary"])}</p>'
            f'<div class="work-card__tags">{esc(case["stack"])}</div>'
            f'<span class="work-card__more">{more} →</span></a>'
        )
    return f"""
<section class="section section--parchment section--indexed" id="work" data-index="04" data-label="{section_label}">
  <div class="container">
    <div class="section-head">
      <h2 class="section-title">{esc(t["work"]["title"])}</h2>
      <p class="section-sub">{esc(t["work"]["subtitle"])}</p>
    </div>
    <div class="work-grid">{cards}</div>
  </div>
</section>"""


def render_principles(t: dict) -> str:
    section_label = "偏好" if t is T["zh"] else "PRINCIPLES"
    cards = "".join(
        f'<div class="principle-card"><span class="principle-card__index">0{i + 1}</span><h3>{esc(item["title"])}</h3><p>{esc(item["description"])}</p></div>'
        for i, item in enumerate(t["principles"]["items"])
    )
    return f"""
<section class="section section--dark section--indexed" id="testimonials" data-index="06" data-label="{section_label}">
  <div class="container">
    <div class="section-head">
      <h2 class="section-title">{esc(t["principles"]["title"])}</h2>
      <p class="section-sub">{esc(t["principles"]["subtitle"])}</p>
    </div>
    <div class="testi-grid">{cards}</div>
  </div>
</section>"""


def render_contact(t: dict) -> str:
    email = t["contact"]["email"]
    section_label = "联系" if t is T["zh"] else "CONTACT"
    marquee = "从一个小想法聊起 — 从一个小想法聊起 —" if t is T["zh"] else "START WITH A SMALL IDEA — START WITH A SMALL IDEA —"
    socials = (
        f'<a href="https://github.com/BerryUIKI">GitHub @BerryUIKI</a>'
        f'<a href="https://x.com/BerryUIKI">X @BerryUIKI</a>'
        f'<a href="mailto:{esc_attr(email)}">{"邮件" if t is T["zh"] else "Email"}</a>'
    )
    return f"""
<section class="contact section--indexed" id="contact" data-index="07" data-label="{section_label}">
  <div class="contact__marquee" aria-hidden="true"><span>{marquee}</span></div>
  <div class="container">
    <h2>{esc(t["contact"]["title"])}</h2>
    <p>{esc(t["contact"]["subtitle"])}</p>
    <a class="btn btn-primary" href="mailto:{esc_attr(email)}">{esc(email)}</a>
    <div class="contact__socials">{socials}</div>
  </div>
</section>"""


def render_footer(locale: str, t: dict) -> str:
    nav_links = "".join(
        f'<a href="{BASE}/{locale}/#{anchor}">{esc(t["nav"][anchor])}</a>' for anchor in ANCHORS
    )
    nav_links += f'<a href="{BASE}/{locale}/blog/">{esc(t["nav"]["blog"])}</a>'
    social = "".join(
        f'<a href="{url}">{esc(label)}</a>'
        for label, url in zip(t["footer"]["social"], ["https://github.com/BerryUIKI", "https://x.com/BerryUIKI"])
    )
    contact_col = "".join(
        f'<a href="mailto:{esc_attr(t["contact"]["email"])}">{esc(label)}</a>' if i == 0 else f'<span>{esc(label)}</span>'
        for i, label in enumerate(t["footer"]["contact"])
    )
    return f"""
<footer class="footer">
  <div class="container">
    <div class="footer__top">
      <div class="footer__brand"><div class="logo">THE BERRY</div><p>{esc(t["footer"]["tagline"])}</p></div>
      <div class="footer__cols">
        <div class="footer__col"><h4>{esc(t["footer"]["navTitle"])}</h4>{nav_links}</div>
        <div class="footer__col"><h4>{esc(t["footer"]["socialTitle"])}</h4>{social}</div>
        <div class="footer__col"><h4>{esc(t["footer"]["contactTitle"])}</h4>{contact_col}</div>
      </div>
    </div>
    <div class="footer__bottom"><span>{esc(t["footer"]["copyright"])}</span><span>EN | 中文</span></div>
  </div>
</footer>"""


# ============================================================
# 页面壳 + 交互脚本
# ============================================================
SCRIPT_JS = """// THE BERRY — 交互脚本
// 主题初始化（localStorage 优先，跟随系统，默认 light）
(function () {
  try {
    var saved = localStorage.getItem('berry-theme');
    var theme = saved || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    document.documentElement.setAttribute('data-theme', theme);
  } catch (e) { document.documentElement.setAttribute('data-theme', 'light'); }
})();

// 主题切换按钮
document.addEventListener('DOMContentLoaded', function () {
  var toggle = document.getElementById('theme-toggle');
  var root = document.documentElement;
  var nav = document.querySelector('.global-nav');
  var progress = document.querySelector('.scroll-progress span');
  var menuToggle = document.getElementById('nav-menu-toggle');
  var mobileNav = document.getElementById('mobile-nav');

  function closeMenu() {
    if (!nav || !menuToggle) return;
    nav.classList.remove('is-menu-open');
    menuToggle.setAttribute('aria-expanded', 'false');
    menuToggle.setAttribute('aria-label', menuToggle.getAttribute('data-open-label'));
  }
  if (menuToggle && nav) {
    menuToggle.addEventListener('click', function () {
      var open = !nav.classList.contains('is-menu-open');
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
      if (event.target.closest('a')) closeMenu();
    });
  }
  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape') {
      closeMenu();
      if (menuToggle) menuToggle.focus();
    }
  });
  function syncIcon() {
    var dark = root.getAttribute('data-theme') === 'dark';
    var sun = document.getElementById('theme-icon-sun');
    var moon = document.getElementById('theme-icon-moon');
    if (sun) sun.style.display = dark ? 'none' : '';
    if (moon) moon.style.display = dark ? '' : 'none';
    if (toggle) toggle.setAttribute('aria-pressed', dark ? 'true' : 'false');
  }
  syncIcon();
  if (toggle) {
    toggle.addEventListener('click', function () {
      var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      var applyTheme = function () {
        root.setAttribute('data-theme', next);
        try { localStorage.setItem('berry-theme', next); } catch (e) {}
        syncIcon();
      };
      var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      if (document.startViewTransition && !reduce) {
        var rect = toggle.getBoundingClientRect();
        root.style.setProperty('--theme-x', (rect.left + rect.width / 2) + 'px');
        root.style.setProperty('--theme-y', (rect.top + rect.height / 2) + 'px');
        document.startViewTransition(applyTheme);
      } else {
        applyTheme();
      }
    });
  }

  // On small screens start the contribution calendar at the most recent weeks.
  var contributionScroll = document.querySelector('.github-activity__scroll');
  if (contributionScroll) {
    contributionScroll.scrollLeft = contributionScroll.scrollWidth - contributionScroll.clientWidth;
  }

  // 语言切换持久化：点击语言链接时记住选择，下次访问直接用
  var langLinks = document.querySelectorAll('.lang-switch a');
  for (var li = 0; li < langLinks.length; li++) {
    langLinks[li].addEventListener('click', function () {
      try { localStorage.setItem('berry-lang', this.getAttribute('lang')); } catch (e) {}
    });
  }

  // Hero 滚动缩小（Apple 产品页式 scroll-shrink，加强版）
  var hero = document.querySelector('.hero');
  var img = hero ? hero.querySelector('.hero__img') : null;
  var scrim = hero ? hero.querySelector('.hero__scrim') : null;
  var heroContent = hero ? hero.querySelector('.hero__content') : null;
  var heroFrame = hero ? hero.querySelector('.hero__frame') : null;
  function updateHero() {
    if (!hero || !img) return;
    var y = window.scrollY;
    var max = Math.max(hero.offsetHeight, 1);
    var p = Math.min(y / max, 1);
    hero.style.setProperty('--hero-progress', String(p));
    img.style.transform = 'scale(' + (1 - 0.45 * p) + ') translateY(' + (120 * p) + 'px)';
    img.style.opacity = String(1 - 0.6 * p);
    // 下滑时底部两角渐变圆角（全屏直角 → 卡片圆角）
    var br = Math.round(28 * p);
    img.style.borderRadius = '0 0 ' + br + 'px ' + br + 'px';
    // scrim 随滚动淡出，露出纯色主题背景（亮色=白 / 暗色=黑）
    if (scrim) scrim.style.opacity = String(1 - 0.92 * p);
    if (heroContent) heroContent.style.opacity = String(Math.max(0, 1 - 2.1 * p));
    if (heroFrame) heroFrame.style.opacity = String(Math.max(0, 1 - 1.35 * p));
    if (nav) nav.classList.toggle('is-scrolled', y > 24);
    if (progress) {
      var doc = document.documentElement;
      var total = Math.max(doc.scrollHeight - window.innerHeight, 1);
      progress.style.transform = 'scaleX(' + Math.min(y / total, 1) + ')';
    }
  }
  var ticking = false;
  function onScroll() {
    if (!ticking) {
      ticking = true;
      requestAnimationFrame(function () {
        updateHero();
        ticking = false;
      });
    }
  }
  window.addEventListener('scroll', onScroll, { passive: true });
  updateHero();

  // Section reveals + active navigation
  var sections = document.querySelectorAll('main > section');
  if ('IntersectionObserver' in window) {
    document.body.classList.add('reveal-ready');
    var revealObserver = new IntersectionObserver(function (entries) {
      for (var r = 0; r < entries.length; r++) {
        if (entries[r].isIntersecting) entries[r].target.classList.add('is-visible');
      }
    }, { threshold: 0.14 });
    for (var s = 0; s < sections.length; s++) revealObserver.observe(sections[s]);

    var navLinks = document.querySelectorAll('.global-nav__links a');
    var activeObserver = new IntersectionObserver(function (entries) {
      for (var a = 0; a < entries.length; a++) {
        if (!entries[a].isIntersecting || !entries[a].target.id) continue;
        for (var n = 0; n < navLinks.length; n++) {
          var active = navLinks[n].getAttribute('href').indexOf('#' + entries[a].target.id) !== -1;
          if (active) navLinks[n].setAttribute('aria-current', 'location');
          else navLinks[n].removeAttribute('aria-current');
        }
      }
    }, { rootMargin: '-42% 0px -52% 0px' });
    for (var o = 0; o < sections.length; o++) activeObserver.observe(sections[o]);
  }

  // Pointer spotlight and restrained 3D tilt
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  if (finePointer) {
    var spotlights = document.querySelectorAll('[data-spotlight]');
    for (var sp = 0; sp < spotlights.length; sp++) {
      spotlights[sp].addEventListener('pointermove', function (event) {
        var rect = this.getBoundingClientRect();
        this.style.setProperty('--spot-x', (event.clientX - rect.left) + 'px');
        this.style.setProperty('--spot-y', (event.clientY - rect.top) + 'px');
      });
    }
  }
  if (finePointer && !window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
    var tilts = document.querySelectorAll('[data-tilt]');
    for (var ti = 0; ti < tilts.length; ti++) {
      tilts[ti].addEventListener('pointermove', function (event) {
        var rect = this.getBoundingClientRect();
        var x = (event.clientX - rect.left) / Math.max(rect.width, 1) - 0.5;
        var y = (event.clientY - rect.top) / Math.max(rect.height, 1) - 0.5;
        this.style.setProperty('--tilt-x', (-y * 5).toFixed(2) + 'deg');
        this.style.setProperty('--tilt-y', (x * 7).toFixed(2) + 'deg');
        this.style.setProperty('--image-x', (x * 12).toFixed(2) + 'px');
        this.style.setProperty('--image-y', (y * 12).toFixed(2) + 'px');
      });
      tilts[ti].addEventListener('pointerleave', function () {
        this.style.setProperty('--tilt-x', '0deg');
        this.style.setProperty('--tilt-y', '0deg');
        this.style.setProperty('--image-x', '0px');
        this.style.setProperty('--image-y', '0px');
      });
    }
  }
});
"""

INDEX_REDIRECT = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>THE BERRY — Berry Wahlberg / 花雨琦</title>
<script>
(function () {{
  // 统一响应式页面 → 语言检测重定向（默认英语优先）
  var SUPPORTED = ['en', 'zh'];
  var DEFAULT = 'en';
  var lang = DEFAULT;
  try {{
    var saved = localStorage.getItem('berry-lang');
    if (saved && SUPPORTED.indexOf(saved) !== -1) {{
      lang = saved;
    }} else {{
      var list = (navigator.languages && navigator.languages.length)
        ? navigator.languages
        : [navigator.language || DEFAULT];
      var hasZh = false;
      for (var i = 0; i < list.length; i++) {{
        var code = String(list[i]).toLowerCase().split('-')[0];
        if (code === 'en') {{ lang = 'en'; break; }}
        if (code === 'zh') {{ hasZh = true; }}
      }}
      if (lang === DEFAULT && hasZh) {{ lang = 'zh'; }}
    }}
  }} catch (e) {{ lang = DEFAULT; }}
  location.replace('{BASE}/' + lang + '/');
}})();
</script>
</head>
<body style="font-family:system-ui;padding:24px;color:#666">
<p>Redirecting to your language… / 正在为你切换语言…</p>
</body>
</html>"""


def page_shell(locale: str, t: dict, title: str, desc: str, body: str, canonical_path: str,
               has_alternates: bool = True, schema=None,
               og_type: str = "website", og_image: str = "/og.png",
               robots: str = "index,follow,max-image-preview:large", alternate_paths=None) -> str:
    meta = t["meta"]
    full_title = f"{title} — {meta['title']}" if title else meta["title"]
    canonical_url = f"{SITE_URL}{canonical_path}"
    alternate_links = ""
    if alternate_paths:
        for lang, path in alternate_paths.items():
            hreflang = "zh-Hans" if lang == "zh" else lang
            alternate_links += f'<link rel="alternate" hreflang="{hreflang}" href="{SITE_URL}{esc_attr(path)}" />\n'
        if "en" in alternate_paths:
            alternate_links += f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}{esc_attr(alternate_paths["en"])}" />'
    elif has_alternates:
        locale_prefix = f"/{locale}"
        suffix = canonical_path[len(locale_prefix):] if canonical_path.startswith(locale_prefix) else "/"
        alternate_links = (
            f'<link rel="alternate" hreflang="en" href="{SITE_URL}/en{suffix}" />\n'
            f'<link rel="alternate" hreflang="zh-Hans" href="{SITE_URL}/zh{suffix}" />\n'
            f'<link rel="alternate" hreflang="x-default" href="{SITE_URL}/en{suffix}" />'
        )
    person_schema = {
        "@context": "https://schema.org",
        "@type": "Person",
        "name": "Berry Wahlberg",
        "alternateName": "花雨琦",
        "url": SITE_URL,
        "email": "mailto:berrywahlberg@gmail.com",
        "sameAs": ["https://github.com/BerryUIKI", "https://x.com/BerryUIKI"],
        "jobTitle": "Product Designer & Developer",
    }
    structured_data = json.dumps(schema or person_schema, ensure_ascii=False, separators=(",", ":"))
    skip_label = "跳到主要内容" if locale == "zh" else "Skip to main content"
    return f"""<!doctype html>
<html lang="{locale}" data-theme="light">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc or meta['description'])}" />
<meta name="author" content="Berry Wahlberg / 花雨琦" />
<meta name="robots" content="{esc_attr(robots)}" />
<meta property="og:title" content="{esc(full_title)}" />
<meta property="og:description" content="{esc(desc or meta['description'])}" />
<meta property="og:type" content="{esc_attr(og_type)}" />
<meta property="og:site_name" content="THE BERRY" />
<meta property="og:locale" content="{'zh_CN' if locale == 'zh' else 'en_US'}" />
<meta property="og:url" content="{canonical_url}" />
<meta property="og:image" content="{SITE_URL}{og_image}" />
<meta property="og:image:alt" content="THE BERRY — Berry Wahlberg / 花雨琦" />
<meta property="og:image:width" content="1200" />
<meta property="og:image:height" content="630" />
<meta name="twitter:card" content="summary_large_image" />
<meta name="twitter:title" content="{esc(full_title)}" />
<meta name="twitter:description" content="{esc(desc or meta['description'])}" />
<meta name="twitter:image" content="{SITE_URL}{og_image}" />
<meta name="twitter:creator" content="@BerryUIKI" />
<meta name="theme-color" content="#08080a" />
<link rel="canonical" href="{canonical_url}" />
{alternate_links}
  <link rel="icon" type="image/svg+xml" href="{BASE}/favicon.svg" />
  <link rel="manifest" href="{BASE}/site.webmanifest" />
  <link rel="stylesheet" href="{BASE}/styles.css?v={CSS_V}" />
  <script type="application/ld+json">{structured_data}</script>
</head>
<body>
<a class="skip-link" href="#main-content">{skip_label}</a>
{body}
<script src="{BASE}/script.js?v={JS_V}"></script>
</body>
</html>"""


def format_post_date(locale: str, value: date) -> str:
    if locale == "zh":
        return f"{value.year}年{value.month}月{value.day}日"
    return value.strftime("%B %d, %Y")


def render_post_date(locale: str, post: dict, include_published: bool = False) -> str:
    published = f'<time datetime="{post["date"].isoformat()}">{esc(format_post_date(locale, post["date"]))}</time>'
    if post["updated"] == post["date"]:
        return published
    updated_label = "更新于" if locale == "zh" else "Updated"
    updated = f'{updated_label} <time datetime="{post["updated"].isoformat()}">{esc(format_post_date(locale, post["updated"]))}</time>'
    if include_published:
        published_label = "发布于" if locale == "zh" else "Published"
        return f'{published_label} {published}<span aria-hidden="true"> · </span>{updated}'
    return updated


def render_blog_teaser(locale: str, t: dict) -> str:
    posts = [p for p in load_posts() if p["lang"] == locale][:3]
    cards = ""
    for post in posts:
        cards += (
            f'<article class="blog-teaser__card"><div class="post-date">{render_post_date(locale, post)}</div>'
            f'<h3><a href="{BASE}/{locale}/blog/{post["slug"]}/">{esc(post["title"])}</a></h3>'
            f'<p>{esc(post["description"])}</p><a class="blog-teaser__read" href="{BASE}/{locale}/blog/{post["slug"]}/">'
            f'{"阅读文章" if locale == "zh" else "Read note"} →</a></article>'
        )
    return f"""
<section class="section section--indexed blog-teaser" id="notes" data-index="05" data-label="{'最新文章' if locale == 'zh' else 'LATEST NOTES'}">
  <div class="container">
    <div class="section-head"><h2 class="section-title">{esc(t["blog"]["latest"])}</h2><p class="section-sub">{esc(t["blog"]["sub"])}</p></div>
    <div class="blog-teaser__grid">{cards}</div>
    <a class="blog-teaser__all" href="{BASE}/{locale}/blog/">{esc(t["blog"]["all"])} →</a>
  </div>
</section>"""


def render_home(locale: str) -> str:
    t = T[locale]
    body = (
        render_nav(locale, t)
        + '<main id="main-content">'
        + render_hero(locale, t)
        + render_about(t)
        + render_skills(locale, t)
        + render_experience(locale, t)
        + render_work(locale, t)
        + render_blog_teaser(locale, t)
        + render_principles(t)
        + render_contact(t)
        + '</main>'
        + render_footer(locale, t)
    )
    return page_shell(locale, t, "", "", body, f"/{locale}/")


def render_case_page(locale: str, case: dict) -> str:
    t = T[locale]
    copy = case[locale]
    labels = {
        "en": {"work": "Selected work", "sources": "Explore the details", "checked": "Technical references checked", "note": "Read the related note", "repo": "View on GitHub", "live": "Visit project website", "more": "More product stories"},
        "zh": {"work": "精选作品", "sources": "继续了解", "checked": "技术资料核对于", "note": "阅读相关笔记", "repo": "在 GitHub 查看", "live": "打开项目网站", "more": "更多产品故事"},
    }[locale]
    sections = []
    for i, section in enumerate(copy["story"], 1):
        paragraphs = "".join(f'<p>{esc(p)}</p>' for p in section["paragraphs"])
        points = ""
        if section.get("points"):
            points = '<ul>' + "".join(f'<li>{esc(point)}</li>' for point in section["points"]) + '</ul>'
        sections.append(
            f'<section><p class="case-section__label">{i:02d}</p><h2>{esc(section["title"])}</h2>'
            f'<div class="case-section__copy">{paragraphs}{points}</div></section>'
        )
    story = "".join(sections)
    sources = "".join(f'<li><a href="{esc_attr(source["url"])}">{esc(source[locale])} ↗</a></li>' for source in case["sources"])
    note = f'<a class="case-related-note" href="{BASE}/{locale}/blog/{copy["post"]}/">{labels["note"]} →</a>'
    live = f'<a class="btn btn-ghost" href="{case["live"]}">{labels["live"]} ↗</a>' if case["live"] else ""
    more = "".join(
        f'<a href="{BASE}/{locale}/work/{other["slug"]}/"><span>{esc(other["name"])}</span><small>{esc(other[locale]["summary"])}</small></a>'
        for other in CASES if other["slug"] != case["slug"]
    )
    body = (
        render_nav(locale, t, f'/work/{case["slug"]}/')
        + f'''<main id="main-content" class="case-page">
<article>
  <header class="case-hero case-hero--{esc_attr(case["tone"])}">
    <div class="container">
      <a class="case-back" href="{BASE}/{locale}/#work">← {labels["work"]}</a>
      <div class="case-hero__mark" aria-hidden="true">{esc(case["mark"])}</div>
      <p class="case-kicker">{esc(copy["status"])}</p>
      <h1>{esc(case["name"])}</h1>
      <p class="case-summary">{esc(copy["summary"])}</p>
      <p class="case-stack">{esc(case["stack"])}</p>
      <div class="case-actions"><a class="btn btn-primary" href="{case["repo"]}">{labels["repo"]} ↗</a>{live}</div>
    </div>
  </header>
  <div class="case-body container">
    {story}
    <section class="case-sources"><p class="case-section__label">{len(sections) + 1:02d}</p><h2>{labels["sources"]}</h2>
      <div class="case-section__copy">{note}<ul>{sources}</ul><p class="content-status">{labels["checked"]} <time datetime="{case["checked_on"]}">{case["checked_on"]}</time>.</p></div>
    </section>
    <aside class="case-more"><h2>{labels["more"]}</h2><div>{more}</div></aside>
  </div>
</article>
</main>'''
        + render_footer(locale, t)
    )
    schema = {
        "@context": "https://schema.org", "@type": "SoftwareSourceCode",
        "name": case["name"], "description": copy["summary"],
        "url": f'{SITE_URL}/{locale}/work/{case["slug"]}/',
        "codeRepository": case["repo"], "inLanguage": locale,
        "author": {"@type": "Person", "name": "Berry Wahlberg", "url": SITE_URL},
    }
    return page_shell(locale, t, case["name"], copy["summary"], body,
                      f'/{locale}/work/{case["slug"]}/', schema=schema)


def render_case_redirect(locale: str, case: dict) -> str:
    path = f'{BASE}/{locale}/work/{case["slug"]}/'
    message = "项目已更名，前往产品故事" if locale == "zh" else "This project has a new name. Read the product story"
    return f'''<!doctype html>
<html lang="{locale}"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{esc(case["name"])}</title><meta name="robots" content="noindex,follow">
<link rel="canonical" href="{SITE_URL}{path}"><meta http-equiv="refresh" content="0;url={path}">
</head><body><p><a href="{path}">{message}: {esc(case["name"])}</a></p></body></html>'''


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
            lang = meta.get("lang", "en")
            title = meta.get("title", f.stem)
            if lang not in LANGS:
                raise ValueError(f"Unsupported post language in {f}: {lang}")
            d = date.fromisoformat(meta["date"])
            updated = date.fromisoformat(meta.get("updated", meta["date"]))
            if updated < d:
                raise ValueError(f"Post updated date precedes publication: {f}")
            posts.append({
                "slug": f.stem,
                "lang": lang,
                "title": title,
                "date": d,
                "updated": updated,
                "translation": meta.get("translation", ""),
                "description": meta.get("description", ""),
                "body": parsed["body"],
            })
    posts.sort(key=lambda p: (p["updated"], p["date"], p["slug"]), reverse=True)
    return posts


def render_blog_index(locale: str) -> str:
    t = T[locale]
    posts = [p for p in load_posts() if p["lang"] == locale]
    items = ""
    for p in posts:
        items += (
            f'<article class="blog-list__item"><h2><a href="{BASE}/{locale}/blog/{p["slug"]}/">{esc(p["title"])}</a></h2>'
            f'<div class="post-date">{render_post_date(locale, p)}</div><p>{esc(p["description"])}</p>'
            f'<a class="blog-list__read" href="{BASE}/{locale}/blog/{p["slug"]}/">{"阅读文章" if locale == "zh" else "Read note"} →</a></article>'
        )
    if not items:
        items = f'<p style="color:var(--ink-muted-48)">{esc(t["blog"]["empty"])}</p>'
    body = (
        render_nav(locale, t, "/blog/")
        + '<main id="main-content"><section class="section page-intro"><div class="container"><div class="section-head">'
        + f'<h1 class="section-title">{esc(t["blog"]["title"])}</h1>'
        + f'<p class="section-sub">{esc(t["blog"]["sub"])}</p></div>'
        + f'<div class="blog-list">{items}</div></div></section></main>'
        + render_footer(locale, t)
    )
    schema = {"@context": "https://schema.org", "@type": "Blog", "name": t["blog"]["title"],
              "description": t["blog"]["sub"], "url": f"{SITE_URL}/{locale}/blog/"}
    return page_shell(locale, t, t["blog"]["title"], t["blog"]["sub"], body, f"/{locale}/blog/", schema=schema)


def render_blog_post(locale: str, post: dict) -> str:
    t = T[locale]
    translations = {
        p["lang"]: f'/{p["lang"]}/blog/{p["slug"]}/'
        for p in load_posts()
        if post["translation"] and p["translation"] == post["translation"]
    }
    body = (
        render_nav(locale, t, "/blog/", locale_paths=translations)
        + '<main id="main-content"><section class="section page-intro"><div class="container">'
        + f'<div style="margin-bottom:16px"><a href="{BASE}/{locale}/blog/" style="font-size:14px">← {esc(t["blog"]["back"])}</a></div>'
        + '<article class="blog-post">'
        + f'<h1>{esc(post["title"])}</h1>'
        + f'<div class="post-date">{render_post_date(locale, post, include_published=True)}</div>'
        + f'<div class="blog-post__body">{post["body"]}</div></article>'
        + "</div></section></main>"
        + render_footer(locale, t)
    )
    schema = {
        "@context": "https://schema.org", "@type": "BlogPosting", "headline": post["title"],
        "description": post.get("description", ""), "datePublished": post["date"].isoformat(),
        "dateModified": post["updated"].isoformat(),
        "inLanguage": locale, "url": f"{SITE_URL}/{locale}/blog/{post['slug']}/",
        "author": {"@type": "Person", "name": "Berry Wahlberg", "url": SITE_URL},
    }
    return page_shell(locale, t, post["title"], post.get("description", ""), body,
                      f"/{locale}/blog/{post['slug']}/", has_alternates=False,
                      schema=schema, og_type="article", alternate_paths=translations)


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
    for locale in LANGS:
        urls.extend([f"/{locale}/", f"/{locale}/blog/"])
        urls.extend(f'/{locale}/work/{case["slug"]}/' for case in CASES)
        urls.extend(f'/{locale}/blog/{post["slug"]}/' for post in posts if post["lang"] == locale)
    entries = "".join(f"  <url><loc>{SITE_URL}{path}</loc></url>\n" for path in urls)
    return '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + entries + '</urlset>\n'


def render_not_found() -> str:
    t = T["en"]
    body = (
        render_nav("en", t)
        + '<main id="main-content"><section class="section page-intro"><div class="container not-found">'
        + '<p class="case-kicker">404 / NOT FOUND</p><h1>That page wandered off.</h1>'
        + '<p>Return to the portfolio, or switch to the Chinese version.</p>'
        + f'<div class="case-actions"><a class="btn btn-primary" href="{BASE}/en/">Back home</a>'
        + f'<a class="btn btn-ghost" href="{BASE}/zh/">中文主页</a></div></div></section></main>'
        + render_footer("en", t)
    )
    return page_shell("en", t, "Page not found", "The requested page could not be found.", body,
                      "/404.html", has_alternates=False, robots="noindex,follow")


# ============================================================
# 构建入口
# ============================================================
def main():
    # 沙箱环境禁用文件删除（回收站不可用），采用覆盖写入方式构建
    global CSS_V, JS_V
    DIST.mkdir(parents=True, exist_ok=True)

    # 静态资源（CSS/JS 压缩，图片仅发布 WebP）
    for public_file in (ROOT / "public").iterdir():
        if public_file.is_file():
            shutil.copy(public_file, DIST / public_file.name)
    css = minify_css((SRC / "styles" / "global.css").read_text(encoding="utf-8"))
    js = minify_js(SCRIPT_JS)
    (DIST / "styles.css").write_text(css, encoding="utf-8")
    (DIST / "script.js").write_text(js, encoding="utf-8")
    CSS_V = hashlib.md5(css.encode("utf-8")).hexdigest()[:8]
    JS_V = hashlib.md5(js.encode("utf-8")).hexdigest()[:8]
    assets = DIST / "assets"
    assets.mkdir(exist_ok=True)
    for f in ASSETS_SRC.iterdir():
        if f.suffix == ".webp":
            shutil.copy(f, assets / f.name)

    # 根路径：语言检测重定向
    (DIST / "index.html").write_text(INDEX_REDIRECT, encoding="utf-8")

    # 旧 /m/ 路径保留兼容重定向；生产站统一使用同一套响应式模板。
    for obsolete in (DIST / "mobile.css", DIST / "mobile.js"):
        if obsolete.exists():
            obsolete.unlink()
    mdir = DIST / "m"
    mdir.mkdir(exist_ok=True)
    (mdir / "index.html").write_text(INDEX_REDIRECT, encoding="utf-8")

    # 双语言主页
    for locale in LANGS:
        d = DIST / locale
        d.mkdir(exist_ok=True)
        (d / "index.html").write_text(render_home(locale), encoding="utf-8")

        for case in CASES:
            case_dir = d / "work" / case["slug"]
            case_dir.mkdir(parents=True, exist_ok=True)
            (case_dir / "index.html").write_text(render_case_page(locale, case), encoding="utf-8")
            for alias in case.get("aliases", []):
                alias_dir = d / "work" / alias
                alias_dir.mkdir(parents=True, exist_ok=True)
                (alias_dir / "index.html").write_text(render_case_redirect(locale, case), encoding="utf-8")

    # 博客
    posts = load_posts()
    for locale in LANGS:
        blog_dir = DIST / locale / "blog"
        blog_dir.mkdir(parents=True, exist_ok=True)
        (blog_dir / "index.html").write_text(render_blog_index(locale), encoding="utf-8")
        for post in [p for p in posts if p["lang"] == locale]:
            pdir = blog_dir / post["slug"]
            pdir.mkdir(exist_ok=True)
            (pdir / "index.html").write_text(render_blog_post(locale, post), encoding="utf-8")

    (DIST / "sitemap.xml").write_text(build_sitemap(posts), encoding="utf-8")
    (DIST / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DIST / "404.html").write_text(render_not_found(), encoding="utf-8")

    # 统计
    html_count = sum(1 for _ in DIST.rglob("*.html"))
    print(f"✓ 构建完成：{html_count} 个 HTML 页面 → {DIST}")


if __name__ == "__main__":
    main()
