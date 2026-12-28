# 交通事故圖

純前端、單檔、無需安裝的交通事故現場繪圖工具，專為台灣警察勤務設計。

直接用瀏覽器開啟 `index.html` 即可使用，不需伺服器或網路連線。

---

## 功能

**車輛與機車**
- 小客車、貨車、公車、半拖車、全拖車、機車
- 車輛命名（A–F 或自訂）、車長車寬標記、定位標記

**路面標線**
- 實線、虛線、雙黃線、斑馬線、轉彎道、導引島、網格線
- 機車待轉區、停車格、箭頭（直行、轉向、三向）、分隔島

**量測工具**
- 基準點 + 基準線（距離量測）
- 尺寸線（自動偵測障礙物）
- 車輛定位標記、間距線

**其他**
- 自由文字框、路面標字、路段方向標示
- 消防栓、指北針、比例尺、紅綠燈、電線杆
- 手繪箭頭、圖片嵌入
- 自由元件：把 AI 或自己畫的 SVG 圖形放進畫板，可移動、等比縮放、旋轉
- 事故資訊印章、車牌清單印章

**操作**
- 多圖層管理
- 復原／重做（最多 100 步）
- 縮放（0.1×–4×）+ 平移
- 格式刷（複製文字排版）
- 列印輸出（A4 橫向）
- 專案儲存至 localStorage，匯出／匯入 JSON

---

## 使用方式

下載 `index.html`，用任何現代瀏覽器開啟即可。

---

## 快速鍵

| 按鍵 | 動作 |
|------|------|
| V | 選取工具 |
| H | 手形平移 |
| B | 筆刷 |
| E | 橡皮擦 |
| C | 車輛 |
| M | 機車 |
| L | 路面標線 |
| T | 自由文字 |
| Ctrl+Z | 復原 |
| Ctrl+Y | 重做 |
| Ctrl+S | 儲存 |
| Ctrl+C/X/V | 複製／剪下／貼上 |
| Delete | 刪除選取物件 |
| Escape | 取消目前操作 |

---

## 開發

原始碼分三個檔案，建置後合併為單一 `index.html`：

```
dev.html    ← HTML 結構
style.css   ← 樣式
script.js   ← 邏輯（約 9,800 行）
```

建置指令：

```bash
bash build.sh
```

詳細技術文件見 [`技術文件.md`](技術文件.md)。

---

## 比例尺

預設 1:100，A4 畫布（1123×794 px）對應實際 11.23m × 7.94m。
可調整比例尺範圍：1:50 至 1:500，切換時所有物件等比縮放。

---

## 給 AI 畫圖

**用 Claude Code 一句話畫路口**：在 Claude Code 網頁版選這個倉，環境的網路設定允許 `overpass-api.de` 和 `wmts.nlsc.gov.tw`，然後輸入：

```
畫 臺中市西屯區 市政北一路與惠中路一段口
```

它會自己抓航照、描出路口、交 PNG 和可編輯的檔案。步驟見 [road-from-ortho.md](road-from-ortho.md)，成品範例 [examples/road-from-ortho.png](examples/road-from-ortho.png)。尺寸是照航照估的，不是現場丈量。

- [ai-guide.md](ai-guide.md)：給 AI 的規則與可直接貼上的提問（資料不齊先用虛擬資料填滿、交可匯入的 JSON＋預覽圖）。
- [SKILL.md](SKILL.md)：畫法、座標、圖層規矩與各元件參數。
- 虛擬範例（資料全為虛構，可用工具「匯入檔案」開啟），三張合起來用到大部分元件：
  - [example.json](example.json)／[example.png](example.png)：十字路口（圓弧路緣、雙黃線、斑馬線、停止線、機車停等區、待轉區、黃網格、基準點）
  - [example2.json](example2.json)／[example2.png](example2.png)：直路機車倒地（虛線車道、箭頭、路面「慢」字、停車格、消防栓、電線桿、側視倒地機車車輪定位、小客車四角定位與車長車寬、自述行向箭頭、尺寸線、路段方向標示）
  - [example3.json](example3.json)／[example3.png](example3.png)：T 字路口多車種（分隔島、轉向／直行轉向／三向箭頭、「停」字、公車停靠區、紅綠燈、小貨車、公車、大貨車、俯視機車、「靜止」註記、直式路段方向標示）
- 可編輯範例（雙擊即載入整張圖）：[example-可編輯.html](example-可編輯.html)、[example2-可編輯.html](example2-可編輯.html)、[example3-可編輯.html](example3-可編輯.html)；合成腳本 [scripts/make_editable.py](scripts/make_editable.py)
- 線上版工具：https://atticusjzr.github.io/JTxct/
