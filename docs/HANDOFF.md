# BerryUIKI 个人网站 Handoff

## 2026-12-31 · Cuevell

首页研究区第四项为独立项目 Cuevell（各语言首页的 `#cuevell`）。第五项 Taleno 仍在更多项目中。维护入口为 `build_site.py` 的 `render_cuevell`、七份 `src/i18n/*.json` 和 `public/cuevell/`。本次依据公开产品仓库 f7006e1 的愿景、PRD 和路线图，使用品牌仓库 2acc8d5 的蓝色原版标志。桌面新版按规划展示。变更阶段前先核实新版发布证据。

七篇 Omera 笔记已指向新项目。仓库聚合拒绝旧名，部署缓存升级至 v2。旧版设计草案留作历史记录。合并 main 将自动构建、测试并发布 Pages。

## 历史交接 · 2026-12-18
仓库：`D:\dev\berryuiki.github.io`
生产地址：https://berryuiki.com/
当前分支：`main`
最新功能提交：`7693e08`（`feat: refine about alignment and add language commands`）
Handoff 文档：`docs/HANDOFF.md`，随后一次 docs commit 提交到 `main`

## 1. 当前交付状态

- 业务代码、内容与配置已 commit 并 push；Handoff 文档也提交至 `main`。
- 所有网站改动均已 commit 并 push 到 GitHub。
- 功能提交 `7693e08` 的 GitHub Pages 部署已成功（Handoff 文档提交不改变站点产物）：
  - Run: https://github.com/BerryUIKI/berryuiki.github.io/actions/runs/50290266871
  - Commit: `7693e08f9c43e55bbbd4ebd0d013db622816cb5a`
- 站点仓库当前没有 Open PR。
- 构建结果：48 个 HTML 页面，7 种语言。
- 验证结果：47 项 Python 测试通过；7 种语言 × 9 个宽度的浏览器布局与 axe 检查通过。

## 2. 本次已完成的工作

### 2.1 核心研究内容

新增 3 组中英双语研究笔记，共 6 篇文章：

- CowBot 审批、工作树与审计：`src/content/posts/cowbot-agent-approval-{en,zh}.md`
- Indexa 引用锚点与 Claim–Evidence：`src/content/posts/indexa-claim-evidence-{en,zh}.md`
- Omera 本地图像归档与工作流：`src/content/posts/omera-local-image-workflow-{en,zh}.md`

原有中文文章 `agent-approval.md` 仍保留。

英文与简体中文 Notes 板块已启用，首页显示最新 3 篇，`/en/blog/`、`/zh/blog/` 已进入 sitemap。

### 2.2 研究项目详情页

CowBot、Indexa、Omera 均已生成全部 7 种语言的详情页：

- `/<locale>/research/cowbot/`
- `/<locale>/research/indexa/`
- `/<locale>/research/omera/`

根路径 `/research/cowbot/`、`/research/indexa/`、`/research/omera/` 会根据语言设置自动跳转到对应语言页面。

每个详情页包含：

- 当前真实项目状态
- 项目证据图与说明
- ASCII 系统架构图
- 技术栈
- 已实现 / 仍在探索列表
- GitHub、README、架构/限制/性能文档链接
- 相关研究笔记与项目切换导航
- 明确的交互概念声明：本地模拟不代表产品线上能力

证据图片遵循事实边界：

- Omera：使用真实 1.0 应用截图，已转换为 `src/assets/research-omera-studio.webp`
- CowBot：使用仓库中的概念图，并保留“设计概念、非真实应用截图”的说明
- Indexa：尚无产品 UI，因此使用架构图并明确标注没有产品界面截图

数据源位于 `src/content/research/`：

- `ui.json`：7 种语言的共享 UI 标签
- `cowbot.json`
- `indexa.json`
- `omera.json`

### 2.3 实体信息与发布能力

- GitHub 仓库元数据已更新：
  - CowBot：补充 `react`、`typescript` Topics；保留项目官网 `https://cowbot.top/`
  - Indexa：更新 Description、Homepage、Topics
  - Omera：更新 Description、Homepage、Topics
- 三个项目 README 已链接回个人网站及研究页：
  - CowBot PR #379 已合并，merge commit `4c0bf2599c095c8e2b536243e13725195c18a801`
  - Omera PR #496 已合并，merge commit `a1768ae18f1878aeaaf81561aa5ce93643226649`
  - Indexa main commit：`7b59102e42b5d70579b694c9327d11003487bbb2`
- Person JSON-LD 的 `sameAs` 统一为真实账号：
  - GitHub：https://github.com/BerryUIKI
  - X：https://x.com/BerryUIKI
- 文章与项目页的作者 Schema 也包含同一组 `sameAs`。
- 为全部 7 篇文章生成独立 1200×630 Open Graph 图片，并为 3 个项目页生成独立项目分享图。
- 已发布：
  - RSS：https://berryuiki.com/rss.xml
  - Atom：https://berryuiki.com/atom.xml
- 所有页面 `<head>` 均包含 RSS / Atom 发现链接，博客页提供可见订阅入口。

### 2.4 About 区域与个人标签

- 桌面端头像顶部与 **About Me** 大字标题行对齐。
- 窄屏 / 移动端头像仍在正文下方居中堆叠。
- 7 种语言的 About 大字标题统一为 **About Me**；导航仍保留各语言本地化。
- 原有个人标签已完整恢复，并与研究方向标签并存：
  - 中文：`白羊座`、`ENFP · 快乐小狗`、`温柔受`
  - 英文：`Aries`、`ENFP · Happy Pup`、`Gentle Bottom`
  - 其余语言也使用原有本地化对应标签
- 当前研究标签保留：多智能体系统、人机协作、知识系统、计算创造力。

### 2.5 语言选择器与语言命令

- 右上角语言选择器改为：**小地球图标 + 当前语言缩写**。
- 展开菜单仍显示完整语言名称。
- 终端和命令面板均支持切换语言：
  - `/lang -en`
  - `/language -en`
  - `/language -English`
  - `/language -**English**`
  - 支持代码、缩写和本地化名称，例如 `-zh`、`-zh-hant`、`-简中`、`-繁體中文`、`-日本語`、`-한국어`、`-Deutsch`、`-Français`
  - 大小写不敏感
  - 切换后会保存 `berry-lang` 到 `localStorage`
  - 首页切换时保留当前 `#section` 锚点
  - `/lang` 无参数时显示当前语言和用法
  - 在命令面板选择 `/lang` 或 `/language` 会打开右上角语言菜单
  - 未知语言会在终端或命令面板中显示错误信息

## 3. 关键文件索引

- `build_site.py`：静态站点生成器；负责页面、sitemap、RSS/Atom、研究页、Schema、资源版本与内联脚本。
- `src/i18n/*.json`：7 种语言文案；包含 About 标签、语言命令文案和终端 help。
- `src/site.js`：主题、终端、命令面板、语言命令、语言别名解析与页面切换。
- `src/styles/global.css`：About 对齐、地球语言按钮、研究详情页样式。
- `src/content/posts/`：Markdown 文章；支持 frontmatter `slug`、`translation`、`demo`、`og_image`。
- `src/content/research/`：三项目本地化数据与详情页 UI 标签。
- `public/og/`：文章与项目 Open Graph 图片。
- `public/research/`：CowBot 概念图、Indexa 系统图。
- `tests/test_site.py`：内容、i18n、metadata、研究页、feed、OG、语言命令钩子测试。
- `tests/browser/layout_check.cjs`：可选 Playwright 布局检查；当前还覆盖 About 对齐、`/lang -zh` 与 `/language -**English**`。

## 4. 常用操作

### 构建与测试

```powershell
$env:PYTHONUTF8=1
npm run build
npm test
```

等价 Python 命令：

```powershell
python build_site.py
python -m unittest discover -s tests -v
```

### 浏览器布局与 axe 检查

需要 `playwright-core`、`axe-core` 和 Chromium：

```powershell
node tests/browser/layout_check.cjs --axe
```

如果使用现有本机 Chrome：

```powershell
$env:CHROMIUM_PATH='C:\Program Files\Google\Chrome\Application\chrome.exe'
node tests/browser/layout_check.cjs --axe
```

### 发布

```powershell
git add <files>
git commit -m "..."
git push origin main
```

推送到 `main` 会触发 GitHub Pages 部署工作流。

## 5. 后续修改指南

### 新增文章

在 `src/content/posts/` 添加 Markdown 文件，frontmatter 示例：

```markdown
---
title: 'Post title'
slug: 'shared-topic-key'
date: 2026-12-18
lang: 'en'
translation: 'shared-topic-key'
description: 'A short summary for metadata.'
---

## A heading
```

- `slug` 可选；若省略则使用文件名。
- 翻译版本使用相同 `translation` 和相同 `slug`，文件名可加语言后缀。
- 需要社交分享图时，放置 `public/og/<slug>-<lang>.png`，建议 1200×630，或使用 frontmatter `og_image`。

### 修改项目状态

更新 `src/content/research/<project>.json` 对应语言的：

- `status`
- `summary`
- `implemented`
- `exploring`
- `mediaLabel` / `mediaCaption`

每个项目的 `locales` 必须保留全部 7 种语言。

### 修改语言命令别名

语言命令的核心逻辑在 `src/site.js`：

- `normalizeLanguageToken`
- `findLocale`
- `switchLocale`
- `executeLanguageCommand`

新增语言或别名时同时更新 `src/i18n/locales.json`、`src/site.js` 中的 `languageAliases` 以及对应 i18n 文件。

## 6. 已知边界与建议下一步

1. **GitHub Profile 的 Website 字段仍指向 X**
   当前 `gh` token 缺少 `user` scope，无法通过 API 修改。可在 GitHub 个人资料网页中手动将 Website 改为 `https://berryuiki.com/`。

2. **搜索与增长测量尚未配置**
   建议接入 Google Search Console、Bing Webmaster Tools，并确认 sitemap 提交与索引状态；之后可评估隐私友好的统计工具。

3. **研究笔记目前只有英文和简体中文**
   项目详情页已经覆盖 7 种语言，但博客文章目前只有 EN / ZH。若后续需要完整多语言内容，可优先翻译三篇核心笔记。

4. **Indexa 尚无产品 UI 截图**
   当前使用架构图是刻意保持事实准确。等 G4 及后续界面出现后，再替换为真实截图并更新 caption。

5. **浏览器布局测试目前是可选检查**
   `tests/browser/layout_check.cjs` 尚未接入 CI；建议把 `--axe` 检查加入发布前流水线或独立工作流。

6. **OG 图片为静态生成资源**
   当前图片已提交到仓库；新增文章时需要手动准备 1200×630 PNG，避免把 Pillow 引入生产构建依赖。

## 7. 交付结论

当前网站内容、项目详情页、SEO/GEO 元数据、RSS/Atom、个人标签、About 布局、语言选择器和 `/lang` / `/language` 命令均已完成并发布。仓库工作区干净，无未提交改动，最新代码与线上 GitHub Pages 一致。
