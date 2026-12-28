# 給 Claude Code 的開工說明

這個倉是「交通事故圖」(JTxct)：純前端單檔工具，畫台灣道路交通事故現場圖。跟使用者用繁體中文白話說話。

## 使用者只給一句話時怎麼做

| 他說 | 照哪份做 |
|---|---|
| 「畫 ○○市○○區 甲路與乙路口」（只有路名） | [road-from-ortho.md](road-from-ortho.md)，從航照描到出圖，一路做完再回覆 |
| 給手繪草圖，要正式現場圖 | [SKILL.md](SKILL.md) §10，規則見 [ai-guide.md](ai-guide.md) |
| 改工具本身的功能 | 改 `dev.html`／`style.css`／`script.js`，再跑 `bash build.sh` 產生 `index.html`，⛔ 直接改 `index.html` |

缺縣市或行政區時先問；其他能做的先做，不確定的列在回覆最後。

## 環境

- 要能連兩個網域：`overpass-api.de`（查路口位置）、`wmts.nlsc.gov.tw`（航照）。連不上就請使用者在雲端環境的網路設定把這兩個加進允許清單，再開新對話。⛔ 沒航照就憑印象畫。
- 需要 Python 3、pillow、playwright 和 Chromium。缺了腳本會說缺哪個：`pip install pillow playwright`、`playwright install chromium`。
- 畫面中文變方框，是缺中文字型：裝 `fonts-noto-cjk`。

## 規矩

- 產出放 `out/`（不進倉）。這是公開倉，⛔ 把真實案件、車牌、姓名、地址、現場照片或產出的圖 commit 進來。
- 沒有使用者當次的話，⛔ commit、⛔ push。
- 從航照估的長度都是估計值，⛔ 當成現場丈量數字標在圖上。
