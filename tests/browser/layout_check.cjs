// Optional browser layout check (not part of the Python unit test suite).
//
// Verifies that every locale page fits its viewport at the key breakpoints
// without clipping text or relying on overflow-x: hidden, and that the mobile
// navigation and language menus stay mutually exclusive and preserve the
// current section link when switching language.
//
// Usage (from the repository root, after `python build_site.py`):
//   npm i --no-save playwright-core
//   npx playwright-core install chromium
//   node tests/browser/layout_check.cjs
//   CHROMIUM_PATH=/path/to/chrome node tests/browser/layout_check.cjs

const path = require("path");
const { chromium } = require("playwright-core");

const ROOT = path.resolve(__dirname, "..", "..");
const DIST = path.join(ROOT, "dist");
const LOCALES = ["en", "zh", "zh-hant", "ja", "ko", "de", "fr"];
const WIDTHS = [320, 390, 768, 860, 861, 960, 961, 1024, 1440];

async function main() {
  const browser = await chromium.launch(
    process.env.CHROMIUM_PATH ? { executablePath: process.env.CHROMIUM_PATH } : {}
  );
  const page = await browser.newPage();
  const failures = [];
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (url.origin !== "http://localhost") return route.abort();
    let file = path.join(DIST, decodeURIComponent(url.pathname));
    if (url.pathname.endsWith("/")) file = path.join(file, "index.html");
    return route.fulfill({ path: file });
  });
  page.on("pageerror", (error) => failures.push(`pageerror: ${error.message}`));

  for (const lang of LOCALES) {
    for (const width of WIDTHS) {
      await page.setViewportSize({ width, height: 900 });
      await page.goto(`http://localhost/${lang}/`);
      const result = await page.evaluate(() => {
        const problems = [];
        const vw = innerWidth;
        // Measure layout after the introduction animation has settled.
        for (const animation of document.querySelector("#about").getAnimations({ subtree: true })) {
          if (animation.effect.getTiming().iterations === 1) animation.finish();
        }
        const about = document.querySelector(".about-grid").getBoundingClientRect();
        const copy = document.querySelector(".about-text").getBoundingClientRect();
        const portrait = document.querySelector(".about-portrait").getBoundingClientRect();
        const aboutTitle = document.querySelector("#about .section-title").getBoundingClientRect();
        if (vw > 960) {
          if (Math.abs(portrait.top - aboutTitle.top) > 2 || copy.right > portrait.left) {
            problems.push(`About portrait top does not align with About Me title (${Math.round(portrait.top)} vs ${Math.round(aboutTitle.top)})`);
          }
        } else if (portrait.top < copy.bottom || Math.abs(portrait.left + portrait.right - about.left - about.right) > 2) {
          problems.push("About portrait is not centered below the copy");
        }
        for (const el of document.querySelectorAll("body *")) {
          if (el.closest(".github-activity__scroll") || el.closest(".skip-link") || el.closest("[hidden]")) continue;
          const style = getComputedStyle(el);
          if (style.display === "none" || style.visibility === "hidden") continue;
          const rect = el.getBoundingClientRect();
          if (rect.width === 0 && rect.height === 0) continue;
          if (rect.right > vw + 1 || rect.left < -1) {
            problems.push(`${el.tagName.toLowerCase()}.${el.className} ${Math.round(rect.left)}..${Math.round(rect.right)}`);
          }
          if (
            el.children.length === 0 &&
            el.clientWidth > 0 &&
            el.scrollWidth > el.clientWidth + 2 &&
            style.overflowX === "visible"
          ) {
            problems.push(`${el.tagName.toLowerCase()}.${el.className} clips ${el.scrollWidth}/${el.clientWidth}`);
          }
        }
        if (vw <= 760) {
          for (const el of document.querySelectorAll("button, summary, .global-nav__logo")) {
            if (el.offsetWidth && (el.offsetHeight < 44 || el.offsetWidth < 44))
              problems.push("small control " + (el.className || el.textContent.slice(0, 18)));
          }
          for (const input of document.querySelectorAll("input, textarea")) {
            if (parseFloat(getComputedStyle(input).fontSize) < 16)
              problems.push("small input " + input.className);
          }
        }
        const doc = document.documentElement;
        return {
          scroll: doc.scrollWidth,
          client: doc.clientWidth,
          problems: [...new Set(problems)].slice(0, 8),
        };
      });
      if (result.scroll > result.client) result.problems.push(`document scrolls horizontally ${result.scroll}/${result.client}`);
      if (result.problems.length) failures.push(`${lang}@${width}: ${result.problems.join("; ")}`);
    }
  }

  // Mobile menu mutual exclusion, Escape focus restoration and fragment-preserving language links.
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("http://localhost/zh/");
  await page.click("#nav-menu-toggle");
  await page.click(".lang-switch summary");
  await page.waitForTimeout(150);
  const state = await page.evaluate(() => ({
    menuOpen: document.querySelector(".global-nav").classList.contains("is-menu-open"),
    langOpen: document.querySelector(".lang-switch").open,
  }));
  if (state.menuOpen || !state.langOpen) failures.push("mobile menu and language switch overlap");
  await page.keyboard.press("Escape");
  await page.waitForTimeout(50);
  const focused = await page.evaluate(() => document.activeElement && document.activeElement.tagName);
  if (focused !== "SUMMARY") failures.push(`Escape did not restore focus to the language button (${focused})`);

  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.click(".hero .btn-primary");
  await page.click('.prototype-links a[href="#demo-agent"]');
  for (const selector of [".project-proof", ".direction-card__notes"]) {
    const details = page.locator("#demo-agent " + selector);
    await details.locator("summary").click();
    if (!(await details.evaluate(el => el.open))) failures.push(selector + " did not open");
    await details.locator("summary").click();
  }
  await page.click("[data-agent-run]");
  await page.click("[data-agent-reject]");
  const trace = page.locator(".agent-trace");
  if (await trace.isVisible()) failures.push("rejected write displayed a commit");
  await page.click("[data-agent-run]");
  await page.waitForSelector("[data-agent-approve]:enabled");
  const before = await page.locator("[data-agent-approve]").boundingBox();
  await page.click("[data-agent-approve]");
  if (!(await trace.isVisible())) failures.push("missing approval trace");
  if (await trace.evaluate(el => el.getAnimations({ subtree: true }).length)) failures.push("trace ignored reduced motion");
  const after = await page.locator("[data-agent-approve]").boundingBox();
  if (Math.abs(before.y - after.y) > 1) failures.push("approval moved the controls");
  await page.click("#demo-agent [data-demo-reset]");
  if (await trace.isVisible()) failures.push("reset retained the approval trace");
  await page.click(".demo--evidence details:first-of-type summary");
  if (!await page.locator("#demo-evidence blockquote").first().isVisible()) failures.push("missing source");
  await page.goto("http://localhost/zh/#demo-writing");
  await page.locator("#demo-writing").waitFor({ state: "visible", timeout: 3000 });
  await page.goto("http://localhost/zh/#demo-agent");
  await page.waitForTimeout(150);
  const href = await page.evaluate(() => {
    const r = document.querySelector('.lang-switch a[data-lang="en"]');
    return r && r.getAttribute("href");
  });
  if (href !== "/en/#demo-agent") failures.push(`language switch lost the section fragment: ${href}`);
  await page.goto("http://localhost/zh/#notes");
  await page.waitForFunction(() => {
    const notes = document.querySelector("#notes");
    const hasEnglish = notes.dataset.locales.split(" ").includes("en");
    return document.querySelector('.lang-switch a[data-lang="en"]').hash === (hasEnglish ? "#notes" : "");
  }, null, { timeout: 3000 });

  // Language commands: /lang -zh from the terminal and /language -**English** from the palette.
  await page.goto("http://localhost/en/#about");
  await page.click("[data-open-terminal]");
  await page.fill("[data-terminal-input]", "/lang -zh");
  await page.press("[data-terminal-input]", "Enter");
  await page.waitForURL("http://localhost/zh/#about", { timeout: 4000 });
  await page.waitForLoadState("load");
  if (await page.evaluate(() => localStorage.getItem("berry-lang")) !== "zh") failures.push("terminal /lang did not save language");

  await page.keyboard.press("Control+K");
  await page.fill("[data-palette-input]", "/language -**English**");
  await page.press("[data-palette-input]", "Enter");
  await page.waitForURL("http://localhost/en/#about", { timeout: 4000 });
  await page.waitForLoadState("load");
  if (await page.evaluate(() => localStorage.getItem("berry-lang")) !== "en") failures.push("palette /language did not save language");

  if (process.argv.includes("--axe")) {
    const routes = [...LOCALES, "zh/blog/cowbot-agent-approval", "en/blog", "zh/research/indexa", "en/research/omera", "de/research/cowbot"];
    for (const theme of ["dark", "light"]) {
      await page.evaluate(value => localStorage.setItem("berry-theme", value), theme);
      for (const width of [390, 1440]) {
        await page.setViewportSize({ width, height: 844 });
        for (const route of routes) {
          await page.goto(`http://localhost/${route}/`);
          await page.evaluate(() => document.fonts.ready.then(() => true));
          await page.addScriptTag({ path: require.resolve("axe-core/axe.min.js") });
          const violations = await page.evaluate(async () => {
            const result = await axe.run();
            return result.violations.map(v => v.id + " " + v.nodes.map(n => n.target).join(", "));
          });
          for (const issue of violations) failures.push(`${route}@${width} ${theme}: ${issue}`);
        }
      }
    }
  }
  await browser.close();
  if (failures.length) {
    console.error(failures.join("\n"));
    process.exit(1);
  }
  console.log(`Layout check passed: ${LOCALES.length} locales × ${WIDTHS.length} widths.`);
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
