# 🏡 好生活實驗室 / Better Home Lab（上架就緒版）

一套**零程式碼、雙語（繁中 + 英文）、可安裝成 App（PWA）**的自動化內容與互動工具網站，透過 **Google AdSense 廣告**與**聯盟行銷**建立合法的長期被動收入資產。

## ✨ 已內建的上架就緒功能
- **12 篇原創起始文章**（繁中 6 篇 ＋ 英文 6 篇，涵蓋收納、清潔、家電、小宅四大分類）
- **免費互動居家工具 App**（`/{lang}/tools/`）：除濕機／清淨機坪數規格計算機 ＋ 30 天斷捨離互動打卡挑戰（本機自動存檔）
- **PWA 支援**：內建 `manifest.json`、離線 `sw.js`、192px/512px PNG App 圖示，手機可直接「加到主畫面」，也能用 PWABuilder 打包上 Google Play
- **完整 SEO & AdSense 合規**：`Article` / `BreadcrumbList` / `FAQPage` 結構化資料、RSS Feed、`sitemap.xml`、`robots.txt`、`ads.txt`、Cookie 同意條，以及**關於、聯絡、隱私權、使用條款、聯盟揭露**完整五頁
- **免寫程式本機後台**（雙擊 `開啟設定後台.bat`）：用瀏覽器填寫網址、信箱、AdSense、聯盟連結、一鍵打包上架 ZIP
- **全自動每日 AI 發文**：`.github/workflows/daily.yml` 搭配 `gemini-3.8-flash`（免費額度即可跑）

## 📦 兩個即用打包檔（在 `release/` 資料夾）
| 檔案 | 用途 |
|---|---|
| `release/website-deploy-only.zip` | **30 秒直接上架包**：解壓縮拖到 [Netlify Drop](https://app.netlify.com/drop) 或直接上傳 [Cloudflare Pages](https://dash.cloudflare.com) 立刻公開 |
| `release/passive-income-site-full.zip` | **完整自動化專案包**：上傳 GitHub 開啟每日自動寫文＋部署 |

👉 詳細圖文步驟請直接雙擊打開 **[上架操作指南.html](./上架操作指南.html)**。

## 🖱️ 常用捷徑（Windows 雙擊即用）
- `開啟設定後台.bat` — 打開瀏覽器管理設定、聯盟連結、測試 AI 寫文
- `preview.bat` — 本機預覽網站畫面
- `打包上架檔案.bat` — 重建網站並產生最新上架 ZIP 檔
- `generate.bat` — 命令列快速測試 AI 寫文
