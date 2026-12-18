---
title: '读者能验证每一条结论吗？'
slug: 'indexa-claim-evidence'
date: 2026-12-18
lang: 'zh'
translation: 'indexa-claim-evidence'
demo: 'evidence'
description: '为什么 Indexa 在构建检索之前，先区分文件身份、解析、索引、引用锚点与结论来源。'
---

一条引用看起来很有说服力，但它仍然可能是脆弱的。如果答案声称某个观点由一份文档支持，读者应该能够打开精确的原文位置、看到上下文，并知道这句话来自来源本身还是模型的推断。Indexa 是我正在做的本地优先 AI 知识工作空间，它从验证问题开始，而不是从聊天框开始。

Indexa 目前处在工程基础阶段：数据模型、本地服务边界和评估工具已经存在，检索与面向用户的研究功能将在后续阶段建设。这篇笔记记录的是必须在精致答案界面出现之前确定下来的设计决策。

## 为什么 chunk ID 不是可靠的引用锚点

典型检索流程会把文档切成 chunk、生成嵌入，然后把 chunk ID 放在生成句子旁边。但当 chunk 大小改变、嵌入模型被替换、解析器升级，或者原文件被重命名和修改时，这套引用就会失效。chunk 边界是派生的，页码也依赖解析器版本。建立在这两者之上的引用，指向的是临时处理产物，而不是来源。

Indexa 改用指向不可变 extraction 的稳定锚点。`Chunk` 只作为检索单元存在；任何证据、结论或产物版本都不允许直接引用 chunk ID。

## 架构：身份、解析与证据彼此分离

```text
Tauri desktop shell
        | loopback HTTP + token
Python core / local API
        |
  identity chain + parser + index generation
        |
  SQLite metadata / outbox --- vector collection per KB
        |
  Claim -> EvidenceLink -> EvidenceSpan
             |
      ArtifactVersion
```

桌面壳监督一个本地 Python 核心，并通过带有启动与认证契约的 loopback API 通信。核心负责不变量：文件身份、schema 迁移、知识库隔离、索引一致性和证据模型。向量搜索是元数据存储旁边的适配器，而不是系统的真实记录源。

知识库是主要的数据与安全边界。MVP 每次安装使用一个 SQLite 数据库，通过 schema 与复合外键强制 `kb_id`，并在启动时做 schema 审计和隔离金丝雀测试。向量按知识库 collection 隔离。SQLite 本身没有行级安全，因此在服务器版本提供更强租户控制之前，存储层与测试必须承担这层约束。

## 三项分离，避免错误引用

第一项分离发生在身份、解析与索引之间。链条是 `Source -> Location -> ContentVersion -> Extraction -> IndexGeneration`。重命名与移动检测先使用原生文件身份，再回退到内容哈希；路径只是线索。内容改变会生成新的内容版本，重新解析会为同一版本生成新的 extraction，更换嵌入模型或分块器会生成新的索引代次。这些事件都不能悄悄改写旧引用。

第二项分离发生在证据锚点与检索 chunk 之间。证据范围记录不可变的 `extraction_id`、Unicode 码点偏移、精确引文的哈希，以及可选的页码和章节元数据。如果 extraction 缺失或损坏，引用会被标记为无效，而不是自动跳到更新后的文本。被引用的 extraction 不能在没有影响分析和明确确认的情况下删除。

第三项分离发生在来源陈述与系统推断之间。每条 Claim 都有不可变来源：source、AI 或 user。支持、反驳、限定、引用和提及等关系都是带类型的链接，并记录依据、强度、置信度和方法版本。多跳 AI 结论必须包含显式推理步骤，生成的 Claim 不能显示成来源 Claim。一条引用必须带有验证记录，才能作为支持证据出现。

这套模型显然比行内脚注编号更重。它让引用准确性变得可以测试，也保留了三个经常被压成一个置信度分数的问题之间的区别：解析器是否读对了原文，关系判断是否可靠，以及这个命题本身是否可能为真。

## 当前已经实现的部分

当前仓库包含 schema v1、迁移、schema 与隔离审计、本地 HTTP API，以及监督 Python 核心的 Tauri 壳。评估工具还包含 50 篇文档的语料：30 篇合成文档和 20 个公开切片。manifest 校验会检查每个提交文档的摘要，以及每个 gold span 是否匹配其文档和引文哈希。

检索、重排、带引用的单轮回答以及完整 claim graph 都没有被当作已完成功能来宣传。它们属于下一阶段的实现门槛。claim-evidence ADR 是已经接受的架构决策，不代表一个完整的研究助手已经可用。

## 仍待回答的问题

以下决定还需要证据：

- 来源 Claim 应该在入库时为所有文档抽取，还是只在文档进入研究流程时按需抽取？入库时抽取有利于跨文档比较，但会增加成本和延迟。
- 发布支持关系时应采用哪种语义验证方式：NLI 模型、LLM 裁判，还是组合方案？引用精确率的最低阈值是多少？
- 什么时候引入 `ClaimCluster` 来组织跨文档的等价结论，同时又不破坏原始归属？
- 第一版研究界面应该暴露多少证据图？只展示引用更简单，可展开的证据面板则更容易暴露矛盾与不确定性。
- 在存储受限时，旧 extraction、快照和受影响的产物版本应保留多久？

## 设计结论

可信的引用不是装饰性脚注，而是一个能够跨解析、索引和来源变更保持稳定的版本化数据结构；它还必须保留来源陈述与 AI 推断之间的区别。检索质量很重要，但真正决定研究可用性的，是验证质量。

[体验证据引用原型](/zh/#demo-evidence)，查看 [Indexa 仓库](https://github.com/BerryUIKI/Indexa)、[架构评审](https://github.com/BerryUIKI/Indexa/blob/main/docs/architecture-review-2026-11-29.md)、[引用锚点 ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0006-citation-anchors.md)、[Claim–Evidence ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0007-claim-evidence-model.md) 和 [schema v1](https://github.com/BerryUIKI/Indexa/blob/main/docs/schema-v1.md)。
