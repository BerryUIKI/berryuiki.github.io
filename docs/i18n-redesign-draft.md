# 个人网站改版 · 中英文案草案（7 语上线前先审）

> 面向同行 / 开源社区的个人介绍站；不再是接单页。
> 已去掉：可接单状态、合作流程、三项承诺、发需求按钮、旧项目（Taleno / Berry AI Studio / Axiara）及其案例页、旧博客文章。
> 保留并改写：关于我、研究方向（方向 + 自己的典型经验）、能力、在琢磨的问题、原则、联系入口。
> 头像：改用品牌海报里的方形头像，放大放在「关于我」。
> 技术结构：改为 7 语标准 i18n（`/en/` `/zh/` `/zh-hant/` `/ja/` `/ko/` `/de/` `/fr/`，独立 URL、自动检测 + 手动切换记忆，文案全部走语言键值）。
> 署名：中文页 `花雨琦 @BerryUIKI`；其余 6 种语言统一 `BerryUIKI`。

---

## 中文（zh-Hans）

**Meta**
- 标题：花雨琦 @BerryUIKI — 写作界面与 Agent 边界
- 描述：花雨琦（BerryUIKI）的个人网站。独立研究者与开发者，探索写作与人机协作界面，以及 Agent 的边界与可信度。

**导航**：方向 · 关于 · 能力 · 探索 · 笔记 · 联系

### 首屏
- 提示符：`$ whoami`
- 主标题：**写作界面，与 Agent 的边界。**
- 副行：花雨琦 @BerryUIKI。独立研究者与开发者，关注人机协作：界面能不能跟着注意力走，Agent 又该在哪一步停下来。
- 按钮：`看看研究方向 ▸`（→ 方向） · `联系我 ▸`（→ 联系）

### 01 方向｜研究方向
副标题：三个持续探索的方向，以及从做过的工具里攒下的典型经验。

**01 写作界面与注意力**
- 问题：界面能不能跟着注意力走？
- 说明：通读、起草和检查语法，需要的专注不一样。我想让这些切换仍然像在处理同一篇文档，而不是来回操作三套工具。
- 典型经验：做过一款本地优先的桌面写作工具：阅读、写作、源码三种视图共享同一份文档和未保存状态；保存时先把内容写进临时文件再替换，避免直接覆盖正文。留下的判断是：切换视图之后还能接着刚才的思路，比多一个模式按钮更重要。

**02 创作素材的回看与复用**
- 问题：同一组尝试，怎样回看与继续？
- 说明：一个提示词会产出一组尝试，而不是一张图。我想让这些相关的版本更容易被重新找到、连续比较，并记住哪些值得留下。
- 典型经验：做过一款管理 AI 生成图像的本地工作台：按提示词内容筛选，用网格或表格浏览，快速预览配合方向键连续切图，收藏与评分用来记录选择。留下的判断是：找到一张图只是起点，回到同一组尝试才是难点；筛选只是缩小范围，不等于自动分组。

**03 Agent 的边界与可信度**
- 问题：Agent 应该在哪一步停下来？
- 说明：收集信息、辅助报价是一回事，决定什么能成为正式价格是另一回事。我想把这条边界写清楚，也落实到数据权限里。
- 典型经验：做过一款面向成本查询与报价的 Agent 工作台：把正式底稿、历史资料和市场信息拆成三层，分别设定写入边界；Agent 可以参与收集与检查，但不能悄悄改写正式价格。留下的判断是：让结果可追溯、知道哪一步仍由人决定，比全自动更有价值。

### 02 关于｜关于我
副标题：住在上海。喜欢琢磨事情是怎么运转的，也想让它们变得更好用。

我是花雨琦（BerryUIKI），独立研究者与开发者。我喜欢做工具，因为一点小改进，就能改变做一件事的心情：少几次重复操作，更容易找到一个文件，让上次的想法能顺着继续——这些都值得认真做成一个产品。我也喜欢顺着一个想法往下走，从界面上的一个按钮，一直做到背后的代码。

我会对一些不起眼的细节较真：保存有没有明确反馈，快捷键会不会打断思路，AI 给出的结果能不能找到依据。最近在琢磨两件事：界面怎样跟着人的注意力走，以及 Agent 的行动边界应该画在哪里。

- 统计：公开仓库 · 非 Fork 仓库 · 过去一年贡献
- 标签：白羊座 · ENFP · 快乐小狗 · 温柔受（沿用现有）
- GitHub 贡献热力图（沿用，日更快照口径不变）

### 03 能力｜在用什么做
副标题：不只列工具名，也说清楚它们用在哪里。

- 桌面与本地文件：Tauri 2 · Rust；原子写入与本地文件保存；SQLite 本地索引
- 编辑与交互：SolidJS · Milkdown / ProseMirror；Vue 3 · 虚拟网格；阅读、写作与源码视图
- Agent 与服务：Python · FastAPI · LangGraph；数据分层与写入权限；工作流编排与检查
- 轻量网页工具：HTML · CSS · JavaScript；Canvas · 坐标与标注；JSON 与 SVG 导出

### 04 探索｜最近在琢磨什么
副标题：几个还没有标准答案的问题，也是上面三个方向的来源。

1. 写作｜界面能不能跟着注意力走？
   通读、起草和检查语法，需要的专注不太一样。我想让这些切换仍然像在处理同一篇文档，而不是来回操作三套工具。
2. 创作｜同一组尝试，怎样回看？
   一个提示词可以产出很多张图。我想让这些相关的尝试更容易被重新找到，方便连续查看不同版本，也能记住哪些值得接着往下做。
3. 人机协作｜Agent 应该在哪一步停下来？
   收集信息、辅助报价是一回事，决定什么能成为正式价格是另一回事。我在探索怎样把这条边界写清楚，也落实到工具权限里。

### 05 原则｜做工具时，我在意这些
（沿用现有三条）
1. 东西用得顺手，也要带得走。
2. 小交互，不该被随便对待。
3. 简单，但保留往深处走的路。

### 06 笔记
副标题：偶尔写下关于界面、工具和 Agent 边界的思考。
- 旧文章已全部移除，目前为空。建议首页显示一句「还没写下新笔记。」并保留 `/blog/` 空列表页，有新文章再填。

### 07 联系｜联系我
副标题：欢迎交流研究方向、开源协作，或者只是打个招呼。
- 按钮：`写邮件 ▸`（mailto:berrywahlberg@gmail.com）
- 链接：GitHub @BerryUIKI · X @BerryUIKI · 邮箱

### 页脚
- 标语：研究写作界面与 Agent 边界，也做一些工具。
- 底栏：© 2026 花雨琦 · BerryUIKI　｜　花雨琦 @BerryUIKI

---

## English (en)

**Meta**
- Title: BerryUIKI — Writing interfaces and agent boundaries
- Description: Personal site of BerryUIKI, an independent researcher and developer exploring writing and human–AI collaboration interfaces, and where agents should stop.

**Nav**: Directions · About · Capabilities · Questions · Notes · Contact

### First screen
- Prompt: `$ whoami`
- Headline: **Writing interfaces, and agent boundaries.**
- Lede: BerryUIKI. Independent researcher and developer exploring human–AI collaboration: interfaces that follow attention, and where an agent should stop.
- Buttons: `Research directions ▸` (→ Directions) · `Get in touch ▸` (→ Contact)

### 01 Directions｜Research directions
Subtitle: Three directions I keep returning to, and the practical lessons from tools I have built along the way.

**01 Writing interfaces & attention**
- Question: Can an interface follow your attention?
- Copy: Reading through, drafting, and checking syntax each ask for a different kind of focus. I want those shifts to feel like working on one document, not operating three separate tools.
- Field notes: I built a local-first desktop writing tool where reading, writing, and source views shared one document and one unsaved state; saving wrote to a temporary file before replacing the original. The lesson: getting back to your sentence after switching views matters more than another mode button.

**02 Revisiting creative attempts**
- Question: How do you return to a set of attempts?
- Copy: One prompt produces a set of attempts, not a single image. I want related variations to be easy to find again, compare, and keep track of.
- Field notes: I built a local workspace for reviewing AI-generated images: filter by prompt content, browse in a grid or table, use Quick Look with arrow-key navigation, and record choices with favorites and ratings. The lesson: finding one image is the starting point; getting back to the set of attempts is the hard part. Filtering narrows a collection — it is not automatic grouping.

**03 Agent boundaries & trust**
- Question: Where should an agent stop?
- Copy: Gathering information and helping with a quote is one job; deciding what counts as an official price is another. I want that boundary written down and enforced in data permissions.
- Field notes: I built an agent workspace for costing and quotations that separated official baselines, historical references, and market information into three layers with distinct write permissions. The agent can gather and check; it cannot silently rewrite an official price. The lesson: traceable results and a clear human decision point are worth more than full automation.

### 02 About｜About
Subtitle: Based in Shanghai. Curious about how things work, and how they could work better.

I'm BerryUIKI, an independent researcher and developer. I like making tools because a small improvement can change the feel of an entire task: fewer repeated steps, a file that is easy to find, an idea you can pick up again. I also like following an idea all the way down, from a button on the interface to the code underneath.

I get particular about quiet details: whether a save feels certain, whether a shortcut keeps your train of thought, and whether an AI result shows where it came from. Lately I keep coming back to two questions: how an interface can follow a person's attention, and where an agent's room to act should end.

- Stats: Public repositories · Non-fork repositories · Contributions in the last year
- Chips: Aries · ENFP · Happy Pup · Gentle Bottom (unchanged)
- GitHub contribution heatmap (unchanged snapshot rules)

### 03 Capabilities
Subtitle: The tools I reach for, and what I use them for.

- Desktop & local files: Tauri 2 · Rust; Atomic writes and local file storage; SQLite local indexes
- Editing & interaction: SolidJS · Milkdown / ProseMirror; Vue 3 · virtualized grids; Reading, writing, and source views
- Agents & services: Python · FastAPI · LangGraph; Data layers and write permissions; Workflow orchestration and checks
- Small web utilities: HTML · CSS · JavaScript; Canvas · coordinates and annotations; JSON and SVG exports

### 04 Questions｜What I'm exploring
Subtitle: A few questions without settled answers — and the source of the directions above.

1. Writing｜Can the interface follow your attention?
   Reading, drafting, and checking syntax need different kinds of focus. I'm interested in making those transitions feel like working on one document, not operating three separate tools.
2. Creating｜How do you revisit a set of attempts?
   One prompt can produce many images. I want to make it easier to return to related attempts, look through the different versions, and keep track of the ones worth continuing.
3. Working with AI｜Where should an agent stop?
   Gathering information and helping prepare a quote is one thing; deciding what counts as an official price is another. I'm exploring how to make that boundary explicit, and enforce it in tool permissions.

### 05 Principles｜The details I care about
(unchanged)
1. Your work should stay yours.
2. Small interactions deserve care.
3. Keep the depth. Clear the path.

### 06 Notes
Subtitle: Occasional notes on interfaces, tools, and agent boundaries.
- Old posts are removed; currently empty. Suggest showing "No notes yet." on the home page and keeping an empty `/blog/` index until new posts arrive.

### 07 Contact｜Get in touch
Subtitle: Happy to talk about research directions, open-source collaboration, or just say hello.
- Button: `Send an email ▸` (mailto:berrywahlberg@gmail.com)
- Links: GitHub @BerryUIKI · X @BerryUIKI · Email

### Footer
- Tagline: Exploring writing interfaces and agent boundaries, and building tools along the way.
- Bottom: © 2026 BerryUIKI · Built with pixels & caffeine.　｜　BerryUIKI

---

## 待你确认的几点
1. 上面的中英文案（尤其「关于我」和三个方向的「典型经验」脱敏写法）是否 OK？哪里需要改？
2. 旧文章全部移除后，笔记栏先用空状态（首页一行「还没写下新笔记。」+ 空的 `/blog/`）可以吗？还是先不显示笔记入口？
3. 7 语翻译确认：你选定的是 简体中文、繁體中文、English、日本語、한국어、Deutsch、Français。除中文页署名 `花雨琦 @BerryUIKI` 外，其余语言统一署 `BerryUIKI`。
4. 视觉沿用现有暗色像素系统，只把首屏从接单版换成个人介绍版，并把海报头像放大放进「关于我」。
