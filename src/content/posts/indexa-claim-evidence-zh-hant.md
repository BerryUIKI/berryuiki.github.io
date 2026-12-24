---
title: '讀者能驗證每一條結論嗎？'
slug: 'indexa-claim-evidence'
date: 2026-12-18
lang: 'zh-hant'
translation: 'indexa-claim-evidence'
demo: 'evidence'
description: '為什麼 Indexa 在建立檢索之前，先區分檔案身分、解析、索引、引用錨點與結論來源。'
---

一條引用看起來很有說服力，但它仍然可能是脆弱的。如果答案聲稱某個觀點由一份文件支持，讀者應該能夠開啟精確的原文位置、看到上下文，並知道這句話來自來源本身還是模型的推論。Indexa 是我正在做的本機優先 AI 知識工作空間，它從驗證問題開始，而不是從聊天框開始。

Indexa 目前處在工程基礎階段：資料模型、本機服務邊界和評估工具已經存在，檢索與面向使用者的研究功能將在後續階段建設。這篇筆記記錄的是必須在精緻答案介面出現之前確定下來的設計決策。

## 為什麼 chunk ID 不是可靠的引用錨點

典型檢索流程會把文件切成 chunk、產生嵌入，然後把 chunk ID 放在生成句子旁邊。但當 chunk 大小改變、嵌入模型被替換、解析器升級，或者原檔案被重新命名和修改時，這套引用就會失效。chunk 邊界是衍生的，頁碼也依賴解析器版本。建立在兩者之上的引用，指向的是暫存處理產物，而不是來源。

Indexa 改用指向不可變 extraction 的穩定錨點。`Chunk` 只作為檢索單元存在；任何證據、結論或產物版本都不允許直接引用 chunk ID。

## 架構：身分、解析與證據彼此分離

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

桌面殼監督一個本機 Python 核心，並透過帶有啟動與認證契約的 loopback API 通訊。核心負責不變量：檔案身分、schema 遷移、知識庫隔離、索引一致性和證據模型。向量搜尋是中繼資料儲存旁邊的轉接器，而不是系統的真實記錄來源。

知識庫是主要的資料與安全邊界。MVP 每次安裝使用一個 SQLite 資料庫，透過 schema 與複合外鍵強制 `kb_id`，並在啟動時做 schema 稽核和隔離金絲雀測試。向量按知識庫 collection 隔離。SQLite 本身沒有資料列層級安全，因此在伺服器版本提供更強租戶控制之前，儲存層與測試必須承擔這層約束。

## 三項分離，避免錯誤引用

第一項分離發生在身分、解析與索引之間。鏈條是 `Source -> Location -> ContentVersion -> Extraction -> IndexGeneration`。重新命名與移動偵測先使用原生檔案身分，再退回內容雜湊；路徑只是線索。內容改變會產生新的內容版本，重新解析會為同一版本產生新的 extraction，更換嵌入模型或分塊器會產生新的索引世代。這些事件都不能悄悄改寫舊引用。

第二項分離發生在證據錨點與檢索 chunk 之間。證據範圍記錄不可變的 `extraction_id`、Unicode 碼點位移、精確引文的雜湊，以及可選的頁碼和章節中繼資料。如果 extraction 缺失或損壞，引用會被標記為無效，而不是自動跳到更新後的文字。被引用的 extraction 不能在沒有影響分析和明確確認的情況下刪除。

第三項分離發生在來源陳述與系統推論之間。每條 Claim 都有不可變來源：source、AI 或 user。支持、反駁、限定、引用和提及等關係都是帶類型的連結，並記錄依據、強度、信心度和方法版本。多跳 AI 結論必須包含明確的推理步驟，生成的 Claim 不能顯示成來源 Claim。一條引用必須帶有驗證記錄，才能作為支持證據出現。

這套模型顯然比行內腳註編號更重。它讓引用準確性變得可以測試，也保留了三個經常被壓成一個信心分數的問題之間的區別：解析器是否讀對了原文，關係判斷是否可靠，以及這個命題本身是否可能為真。

## 目前已實作的部分

目前的儲存庫包含 schema v1、遷移、schema 與隔離稽核、本機 HTTP API，以及監督 Python 核心的 Tauri 殼。評估工具還包含 50 份文件的語料：30 份合成文件和 20 個公開切片。manifest 驗證會檢查每份提交文件的摘要，以及每個 gold span 是否比對其文件與引文雜湊。

檢索、重排、帶引用的單輪回答以及完整 claim graph 都沒有被當作已完成功能來宣傳。它們屬於下一階段的實作門檻。claim-evidence ADR 是已經接受的架構決策，不代表一個完整的研究助手已經可用。

## 仍待回答的問題

以下決定還需要證據：

- 來源 Claim 應該在入庫時為所有文件擷取，還是只在文件進入研究流程時按需擷取？入庫時擷取有利於跨文件比較，但會增加成本和延遲。
- 發布支持關係時應採用哪種語意驗證方式：NLI 模型、LLM 裁判，還是組合方案？引用精確率的最低門檻是多少？
- 什麼時候引入 `ClaimCluster` 來組織跨文件的等價結論，同時又不破壞原始歸屬？
- 第一版研究介面應該揭露多少證據圖？只展示引用更簡單，可展開的證據面板則更容易暴露矛盾與不確定性。
- 在儲存受限時，舊 extraction、快照和受影響的產物版本應保留多久？

## 設計結論

可信的引用不是裝飾性腳註，而是一個能夠跨解析、索引和來源變更保持穩定的版本化資料結構；它還必須保留來源陳述與 AI 推論之間的區別。檢索品質很重要，但真正決定研究可用性的，是驗證品質。

[體驗證據引用原型](/zh-hant/#demo-evidence)，查看 [Indexa 儲存庫](https://github.com/BerryUIKI/Indexa)、[架構評審](https://github.com/BerryUIKI/Indexa/blob/main/docs/architecture-review-2026-11-29.md)、[引用錨點 ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0006-citation-anchors.md)、[Claim–Evidence ADR](https://github.com/BerryUIKI/Indexa/blob/main/docs/adr/0007-claim-evidence-model.md) 和 [schema v1](https://github.com/BerryUIKI/Indexa/blob/main/docs/schema-v1.md)。
