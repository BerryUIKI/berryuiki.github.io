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

  await page.goto("http://localhost/zh/#directions");
  await page.waitForTimeout(150);
  const href = await page.evaluate(() => {
    const r = document.querySelector('.lang-switch a[data-lang="en"]');
    return r && r.getAttribute("href");
  });
  if (href !== "/en/#directions") failures.push(`language switch lost the section fragment: ${href}`);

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
