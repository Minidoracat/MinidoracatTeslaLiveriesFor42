# Changelog

<!-- 撰寫規則摘要（完整版見 ../pz-family-docs/conventions.md「CHANGELOG（雙受眾）」）：
  - bullet 寫給玩家，會整段照貼 Workshop 更新說明：粗體寫遇到什麼，第一句寫現在
    怎樣、要不要做什麼；遊戲內名詞，禁檔名/函式名/行號/引擎術語；影響版本誠實寫清楚
  - 不寫原因；要留就在條目底下縮排寫「> 原因：」。每行 150 字內，多件事拆子項
    （release_train.py ready 會擋）
  - 「> 技術要點：」（選用）只放管理員/modder 需要的行為事實；單次變更的完整
    技術原因寫在 commit message 本文（綁 diff、可 git log 搜尋、永不公開）
  - 紅線：不寫攻擊配方（安全修正只寫「強化了驗證」）、不寫玩家名/座標/Steam ID、
    不寫主機名/路徑/IP -->

所有重要的變更都會記錄在此檔案中。

格式基於 [Keep a Changelog](https://keepachangelog.com/zh-TW/1.1.0/)，版本號遵循 `{PZ版本}-{主版本}.{次版本}.{修訂}` 格式。

## [Unreleased]

### 修正

- **Armor Plated 和 Cybertruck 車斗架**：Tesla Collection 0.23.0 起，Armor Plated 裝上車頂架的「車斗架」時，車斗後段的架子和兩支天線會藏起來，拆下就回來；不會再和車斗架疊在一起。鋼管籃、平台兩款車頂架照舊同時顯示

## [42.22.2-0.1.0] - 2026-12-10

### 新增

- **初始版本**：Tesla Collection 的官方外觀包：警用、軍用、公務與名車共 31 款特殊外觀
- **沙盒設定**：警車、軍用風、公務與載客、官方特別塗裝四類外觀各有一個生成倍率（0～10，0 是不生成），改完重開伺服器或重新讀檔後生效；要逐款、逐區調整，推薦搭配 Vehicle Spawn Control
