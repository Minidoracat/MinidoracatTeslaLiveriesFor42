# Minidoracat Tesla Liveries

Tesla Collection 的官方外觀包：警用、軍用、公務與名車共 31 款特殊外觀。

Project Zomboid Build 42 MOD，需要 [Minidoracat Tesla Collection](https://steamcommunity.com/sharedfiles/filedetails/?id=3829501237)（有外觀包功能的版本）。

## 功能

- 每款外觀是一台新的車，沿用 Tesla Collection 的車身：開車、充電、上鎖、手機 App 都和原廠車一樣，只有車漆和少數款自帶的裝飾（車頂 LED 燈條、太空人假人、賽車尾翼與前鏟、外掛保桿與輪拱板）不同。Semi 的 53 呎拖車也有外觀。
- 警車帶原版警車的警示燈與警笛；消防車的燈罩兩邊都是紅色，救護車兩邊都是藍色。
- 沙盒設定有四個生成倍率（警用、軍用風、公務與載客、官方特別塗裝），0 是不生成；要逐款、逐區調整，推薦搭配 [Minidoracat Vehicle Spawn Control](https://steamcommunity.com/sharedfiles/filedetails/?id=3812410742)。
- 格式照 Tesla Collection 的外觀包指南（[`docs/livery/README_ZH.md`](https://github.com/Minidoracat/MinidoracatTeslaFor42/blob/main/docs/livery/README_ZH.md)），貼圖、車輛腳本與登記檔都由它的工具產生。

## 安裝

- Steam Workshop：[Minidoracat Tesla Liveries](https://steamcommunity.com/sharedfiles/filedetails/?id=3853850244)（Workshop ID `3853850244`）
- 手動安裝：把 `MOD/MinidoracatTeslaLiveriesFor42/Contents/mods/MinidoracatTeslaLiveriesFor42` 複製到 `%USERPROFILE%\Zomboid\mods\`

**不要從進行中的存檔移除本 MOD**：外觀包的車會被遊戲換成隨機的原版車，前車廂的東西會不見，之後裝回也變不回來。

## 開發

- `link_workshop.bat`：手動同步、唯讀狀態與歸檔卸載；MOD 以實體副本放入 `Zomboid\Workshop\` 與 `Zomboid\mods\`，不使用目錄連結
- `PZ_Test.bat`：暗色點選視窗，啟動前增量同步目前 MOD 與家族依賴；首次預設 no-Steam，之後記住各專案的選擇。需要換檔但遊戲仍在執行時拒絕同步與新啟動，不停止既有遊戲；完整驗證與資料邊界見 `../pz-family-docs/tools.md`
- `Publish_Workshop.bat`：發布到 Steam Workshop（需 Steam 用戶端已登入；可選擇只更新內容／封面／簡介；首發仍走遊戲內上傳器）

## 授權

程式碼是 MIT（`LICENSE`）；貼圖與圖片的條款見 `LICENSE-ASSETS.md`，車身來源的署名在外觀包內的 `README.txt`。

## 版本

版本號格式：`{PZ 版本}-{mod 版本}`（例 `42.22.2-0.1.0`），詳見 [CHANGELOG.md](CHANGELOG.md)。

## 作者

Minidoracat — [Discord](https://discord.gg/Gur2V67) | [Twitch](https://www.twitch.tv/minidoracat)
