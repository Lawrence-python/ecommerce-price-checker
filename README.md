# 電商價格查核工具

逐筆查詢 MOMO、PChome 24h、蝦皮，進入商品頁核對型號與指定規格，輸出固定四欄 Excel。

## 重要架構結論

靜態 HTML 無法可靠直接抓三個電商網站：瀏覽器會受 CORS 限制，平台也會使用動態渲染與反機器人機制。因此本專案分為：

- `web/`：可直接開啟的 HTML/CSS/JS，適合部署 Vercel。
- `app/`：Python FastAPI＋Playwright 查價 API，適合 Render、Railway、Fly.io、Cloud Run 或自有 Docker 主機。
- 同一份專案在本機執行時，FastAPI 也會直接提供前端頁面。

## 為何選 Python＋Playwright

| 方案 | 適合度 | 判斷 |
|---|---:|---|
| Python＋Playwright | 最佳 | 自動等待、瀏覽器 Context 隔離、動態頁與錯誤處理較完整 |
| Python＋Selenium | 可用 | 生態成熟，但等待、分頁與 driver 維護較繁瑣 |
| 純 Python requests | 不建議 | 三站多為動態頁，且頁面與反爬策略變更時脆弱 |
| 純 HTML/JS | 不可作正式查價 | CORS、IP、Cookie、動態頁及祕密資訊無法安全處理 |

## 查詢流程

1. 驗證每筆至少有品名、型號。
2. 每筆商品建立全新的無痕 Browser Context。
3. 各平台重新組合 `品牌＋品名＋型號` 搜尋字串。
4. 只取當次搜尋結果，先排除福利品、二手、整新、展示、拆封商品。
5. 候選標題必須包含完整型號 token，才進入商品頁。
6. 商品頁再次比對品牌、型號、規格、容量、顏色、版本、組合內容。
7. 讀取一般售價欄位，不解析折價券、會員或信用卡回饋區塊。
8. 判斷可購買、目前缺貨、查無此型號或無法確認。
9. 關閉該商品 Context，清除頁面、Cookie、快取與候選資料，再處理下一筆。

## 本機執行

需要 Python 3.11+：

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
uvicorn app.main:app --reload
```

開啟 `http://localhost:8000`。本機同源使用時「查價 API 網址」留空即可。

也可使用 Docker：

```bash
docker build -t price-checker .
docker run --rm -p 8000:8000 -e ALLOWED_ORIGINS=http://localhost:8000 price-checker
```

## 部署到 GitHub、Vercel 與 Render

### 1. GitHub

```bash
git init
git add .
git commit -m "feat: ecommerce price checker"
git branch -M main
git remote add origin https://github.com/YOUR_ACCOUNT/ecommerce-price-checker.git
git push -u origin main
```

### 2. 後端部署 Render

1. Render 建立 Web Service，連接 GitHub repository。
2. Runtime 選 Docker；健康檢查 `/api/health`。
3. 設環境變數 `ALLOWED_ORIGINS=https://你的專案.vercel.app`。
4. 部署後記下網址，例如 `https://price-checker-api.onrender.com`。

Playwright 使用完整 Chromium，Render 免費方案可能休眠或資源不足，正式批量查價建議 Starter 以上方案。

### 3. 前端部署 Vercel

1. Vercel 匯入同一 GitHub repository。
2. Framework Preset 選 `Other`，Root Directory 選 `web`。
3. 部署完成後，打開頁面，在「查價 API 網址」填 Render 後端網址。
4. 回 Render 把 Vercel 網域加入 `ALLOWED_ORIGINS` 後重新部署。

`web/` 內是直接可執行 HTML；也可先雙擊 `web/index.html` 預覽介面，但實際查價仍需 API。

## 三平台策略與維護

- MOMO：站內搜尋 → `GoodsDetail.jsp` 商品頁 → 一般商品售價節點。
- PChome 24h：站內搜尋 → `/prod/` 商品頁 → 商品主價格節點。
- 蝦皮：站內搜尋 → `-i.` 商品頁 → PDP 主售價節點。蝦皮反自動化較強，可能回「無法確認」。

平台會改版，CSS selector 應集中維護於 `app/platforms/*.py`。正式使用前以實際採購樣本做驗收；若平台出現 CAPTCHA 或封鎖，工具不繞過驗證，直接回「無法確認」。應遵守各平台服務條款、robots 政策及合理查詢頻率。

## 型號與規格判斷

- Unicode、大小寫、空白與常見標點先正規化。
- 型號拆成英數 token，所有 token 均須出現在商品資訊。
- 使用者有填的品牌、規格、容量、顏色、版本、組合內容，全部都必須在頁面明載。
- 同型號但指定顏色或組合不符，不視為完全一致，回「無法確認」。
- 搜尋結果完全沒有相同型號，回「查無此型號」。動態搜尋頁會等待網路完成並捲動載入商品卡。

## 錯誤與狀態規則

| 情況 | 輸出 |
|---|---|
| 完全一致且一般售價可確認 | `NT$價格＋商品頁網址` |
| 完全一致但頁面顯示缺貨 | `目前缺貨＋商品頁網址` |
| 搜尋結果無相同型號 | `查無此型號` |
| 逾時、CAPTCHA、版面改動、規格不足以證明一致 | `無法確認` |

批次中單筆失敗不會中止其他商品；結果順序與輸入順序一致。預設最多同時處理兩筆，單一商品內三平台依序查詢，以降低被封鎖與資料交錯風險。

## 測試

```bash
pytest -q
```

注意：平台頁面 selector 會隨網站改版變動。正式環境應另建每日 smoke test，用固定型號檢查三平台是否仍能讀取標題與主價格；失敗時告警，而不是默默輸出錯誤價格。
