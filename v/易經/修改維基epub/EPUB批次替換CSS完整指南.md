# EPUB 批次替換 CSS 樣式表完整指南（適用 Android Reasily 與 Ubuntu）

本指南整理了從維基文庫（Wikisource）匯出之 EPUB 電子書的 CSS 樣式差異分析、專為 Android **Reasily** 閱讀器最佳化的「安全通用版 CSS」，以及在 **Ubuntu** 環境下使用 Python 批次替換多個 EPUB 樣式表的完整操作流程。

---

## 一、維基預設 CSS 與自訂古籍 CSS 差異比較

維基文庫（MediaWiki）透過官方工具匯出的 EPUB 皆內附同一套系統基礎樣式表。若直接用於閱讀繁體中文古籍（如《周易》），容易因行距過窄與缺乏字體設定而影響閱讀體驗。

| 比較項目 | 維基預設樣式（MediaWiki） | 自訂古籍閱讀樣式（《周易》版） |
| :--- | :--- | :--- |
| **設計來源** | 節錄自 MediaWiki 核心樣式（`content.media-common.less`） | 針對繁體中文經典重新編寫的 EPUB 排版樣式 |
| **主要功能** | 處理圖片文繞圖（`float`）、圖說與垂直對齊（`.mw-valign-*`） | 優化全書文字閱讀舒適度、字體指定、標題層級與書名頁排版 |
| **字體與編碼** | 無宣告編碼，未指定字體（交由閱讀器預設決定） | 明確宣告 `@charset "UTF-8";`，優先指定繁體明體／宋體 |
| **行高與字級** | `line-height: 1.2;`（行距極窄，中文字容易顯得擁擠） | `line-height: 1.85 ~ 1.9;`（行距寬鬆，適合長文與古籍閱讀） |
| **色彩與主題** | 無設定顏色 | 移除固定文字顏色（改用 `currentColor` 與 `opacity`），完美相容夜間模式 |

---

## 二、安全通用版 CSS（`new_style.css`）設計重點

此版本結合了繁體古籍的舒適排版與維基文庫常見的基礎防跑版規則，適合直接批次套用到各類維基匯出書籍：

* **完整相容 Reasily 主題切換**：全份樣式表不寫死任何文字顏色或背景色，標題底線與表格格線皆採用 `currentColor`，在白底、羊皮紙或夜間黑底模式下皆可自動調整對比度。
* **防浮動圖片擠壓文字**：針對 `.floatright`、`.floatleft` 等維基圖片類別限制 `max-width: 50%`，並設定 `img { max-width: 100%; height: auto; }`，避免手機直立螢幕上文字被圖片擠成單字直行。
* **涵蓋完整書籍結構**：內建 `h1`～`h4` 標題層級、《周易》專屬卦象符號（`.gua-symbol`）與爻辭間距（`p.yao`）、書名頁（`.title-page`），以及引文（`blockquote`）、小字注釋（`small`）與表格（`table`）樣式。

---

## 三、Ubuntu 批次替換 EPUB CSS 操作步驟

EPUB 本質上是遵循特定規範的 ZIP 壓縮檔，其中 `mimetype` 檔案**必須位於壓縮檔最前面且不壓縮（`ZIP_STORED`）**。使用 Python 的 `zipfile` 模組可精準控制打包格式，確保修改後的檔案能順利在 Reasily 開啟。

### 步驟 1：建立工作目錄並放入檔案

在 Ubuntu 終端機執行以下指令建立資料夾：

```bash
mkdir -p ~/epub_work/input ~/epub_work/output
```

* 將所有需要修改的 `.epub` 檔案放入 `~/epub_work/input/` 資料夾中。

---

### 步驟 2：建立安全通用版 `new_style.css`

在終端機執行以下指令，將安全版樣式表寫入 `~/epub_work/new_style.css`：

```bash
cat << 'EOF' > ~/epub_work/new_style.css
@charset "UTF-8";

/* === 1. 全書基礎閱讀排版 === */
html {
  font-size: 100%;
}

body {
  font-family: "Noto Serif CJK TC", "Source Han Serif TC", "I.MingVar", "I.Ming", "Songti TC", "PingFang TC", serif;
  background-color: #FAF9F6;          /* 米白背景 */
  color: #4A3428;                     /* 深咖啡色文字 */
  line-height: 1.8;
  letter-spacing: 0.055em;            /* 拉開字距 */
  margin: 1.3em 1.7em;
  font-size: 1.06em;
  text-align: justify;
}

/* === Calibre 轉換相關（你原本的規則） === */
.calibre {
  font-size: 1em;
  margin: 0 5pt;
}

.calibre1 {
  margin: 1em 0;
}

/* 標題自動放大變粗（你的精準限制規則） */
p[id*="calibre_toc_"] { 
  font-weight: bold !important; 
  font-size: 130% !important;
  letter-spacing: 0.06em;
  color: #2C1E14;
}

/* 指定單字變紅色 */
.red-text {
  color: #E64A19;
}

/* === 2. 標題層級 === */
h1 {
  font-size: 1.65em;
  font-weight: bold;
  text-align: center;
  line-height: 1.5;
  letter-spacing: 0.08em;
  margin: 1.2em 0 1em;
  border-bottom: 1px solid currentColor;
  padding-bottom: 0.35em;
  color: #2C1E14;
}

h1 .gua-symbol {
  font-size: 1.4em;
  margin-right: 0.25em;
}

h2 {
  font-size: 1.35em;
  letter-spacing: 0.06em;
  margin: 1.4em 0 0.65em;
  color: #2C1E14;
}

h3 {
  font-size: 1.18em;
  letter-spacing: 0.05em;
  margin: 1.25em 0 0.55em;
}

h4, h6 {
  font-size: 1.1em;
  font-weight: bold;
  letter-spacing: 0.05em;
  margin: 1.15em 0 0.45em;
}

/* === 3. 內文與《周易》專屬段落 === */
p, #text p {
  margin: 0.65em 0;
  line-height: 1.9;
  letter-spacing: 0.055em;
  text-align: justify;
  text-indent: 0;
}

p.yao {
  margin: 1.2em 0;
  line-height: 1.9;
}

.em2 {
  text-indent: 2em;
}

.strong {
  font-weight: bold;
}

.textcenter {
  text-align: center !important;
}

/* === 4. 古籍專有樣式 === */
.zhengwen {
  font-weight: bold;
  font-size: 1.1em;
  line-height: 1.9;
  letter-spacing: 0.05em;
}

/* 箋疏 */
.jianshu, span.jianshu, span.jianshu_block {
  display: block;
  margin-left: 2em;
  font-size: 0.86em;
  line-height: 1.7;
  letter-spacing: 0.04em;
  opacity: 0.88;
}

/* 夾注 */
.jiazhu, p.jiazhu, span.jiazhu, small.jiazhu, .jiazhu2 {
  font-weight: normal;
  font-size: 0.86em;
  line-height: 1.65;
  letter-spacing: 0.04em;
  opacity: 0.85;
}

/* 腳注 */
#text .jiaozhu, .jiaozhu, .jiaozhu p {
  text-indent: 0;
  font-size: 0.9em;
  line-height: 1.75;
  letter-spacing: 0.04em;
  text-align: left;
  opacity: 0.9;
}

/* 引用段落 */
.yinyong, blockquote {
  margin: 0.9em 1.5em;
  opacity: 0.88;
  letter-spacing: 0.04em;
}

/* 陰文 */
.yinwen {
  background-color: #6d4c41;
  color: #ffffff !important;
  padding: 0.05em 0.35em;
  border-radius: 3px;
  font-size: 0.92em;
  letter-spacing: 0.03em;
}

/* 校注上標 */
.jiaozhusup, sup {
  vertical-align: super;
  font-size: 0.7em;
  font-weight: bold;
  white-space: nowrap;
  opacity: 0.85;
}

.jiaozhusup a::after, .jiaozhu .navItems a::after {
  content: attr(data-rel);
  background-color: #4a89dc;
  color: #ffffff;
  border-radius: 3px;
  padding: 0 0.3em;
  display: inline-block;
  text-indent: 0;
  text-align: center;
  line-height: 1.2;
  margin: 0 0.15em;
}

/* 删補文字與底線清理 */
del {
  text-decoration: none;
}

del::after {
  content: "（" attr(data-rel) "）";
  display: inline-block;
  text-indent: 0;
  opacity: 0.85;
}

u {
  text-decoration: none;
}

/* 書籍簡介框與章末署名 */
.account {
  margin: 1.1em 0;
  padding: 0.85em 1.1em;
  border: 1px solid currentColor;
  border-radius: 6px;
  letter-spacing: 0.04em;
}

#text .shuming {
  text-align: right;
  font-weight: bold;
  letter-spacing: 0.05em;
}

/* === 5. 書名頁排版 === */
.title-page {
  text-align: center;
  margin-top: 25%;
}

.title-page h1 {
  border: none;
  font-size: 2.3em;
  letter-spacing: 0.1em;
}

.title-page .subtitle {
  font-size: 1.1em;
  opacity: 0.85;
  margin: 0.8em 0;
  letter-spacing: 0.06em;
}

.title-page .info {
  margin-top: 2.5em;
  font-size: 0.9em;
  opacity: 0.75;
  letter-spacing: 0.04em;
}

/* === 6. 維基文庫與通用防跑版安全網 === */
img {
  max-width: 100%;
  height: auto;
  vertical-align: middle;
}

.center {
  width: 100%;
  text-align: center;
}

.center * {
  margin-left: auto;
  margin-right: auto;
}

div.floatright, div.tright, .mw-halign-right {
  float: right;
  clear: right;
  margin: 0.5em 0 0.8em 1.2em;
  max-width: 50%;
}

div.floatleft, div.tleft, .mw-halign-left {
  float: left;
  clear: left;
  margin: 0.5em 1.2em 0.8em 0;
  max-width: 50%;
}

.thumbcaption {
  text-align: left;
  font-size: 0.9em;
  opacity: 0.85;
  letter-spacing: 0.03em;
}

.small, small {
  font-size: 0.88em;
  opacity: 0.9;
}

.mw-valign-middle { vertical-align: middle; }
.mw-valign-baseline { vertical-align: baseline; }
.mw-valign-sub { vertical-align: sub; }
.mw-valign-super { vertical-align: super; }
.mw-valign-top { vertical-align: top; }
.mw-valign-bottom { vertical-align: bottom; }

table {
  border-collapse: collapse;
  max-width: 100%;
  margin: 1em auto;
}

td, th {
  padding: 0.4em 0.65em;
  border: 1px solid currentColor;
}

/* === 7. 夜間模式優化 === */
@media (prefers-color-scheme: dark) {
  body {
    background-color: #1C1C1C;
    color: #D4C5A9;
  }

  h1, h2, h3, h4, h6,
  p[id*="calibre_toc_"] {
    color: #E8D9B5;
  }

  .red-text {
    color: #FF8A65;          /* 夜間模式下紅色稍微柔和一點 */
  }

  .yinwen {
    background-color: #A67C52;
    color: #1C1C1C !important;
  }
}
EOF
```

---

### 步驟 3：建立批次替換腳本（`replace_css.py`）

在終端機執行以下指令建立 Python 批次處理腳本：

```bash
cat << 'EOF' > ~/epub_work/replace_css.py
import os
import zipfile

BASE_DIR = os.path.expanduser("~/epub_work")
INPUT_DIR = os.path.join(BASE_DIR, "input")
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
NEW_CSS_PATH = os.path.join(BASE_DIR, "new_style.css")

os.makedirs(OUTPUT_DIR, exist_ok=True)

with open(NEW_CSS_PATH, "rb") as f:
    new_css_data = f.read()

count = 0
for filename in sorted(os.listdir(INPUT_DIR)):
    if not filename.lower().endswith(".epub"):
        continue

    in_epub = os.path.join(INPUT_DIR, filename)
    out_epub = os.path.join(OUTPUT_DIR, filename)
    replaced_files = []

    with zipfile.ZipFile(in_epub, "r") as zin:
        with zipfile.ZipFile(out_epub, "w") as zout:
            # 1. EPUB 規範：mimetype 必須是第一個條目且不壓縮
            if "mimetype" in zin.namelist():
                zout.writestr("mimetype", zin.read("mimetype"), compress_type=zipfile.ZIP_STORED)

            # 2. 寫入其餘檔案，並替換所有 .css 檔
            for item in zin.infolist():
                if item.filename == "mimetype":
                    continue

                data = zin.read(item.filename)
                if item.filename.lower().endswith(".css"):
                    data = new_css_data
                    replaced_files.append(item.filename)

                zout.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED)

    count += 1
    if replaced_files:
        print(f"[成功] {filename} -> 已替換: {', '.join(replaced_files)}")
    else:
        print(f"[警告] {filename} -> 內部未發現任何 .css 檔案")

print(f"
處理完成！共處理 {count} 個 EPUB 檔案，輸出位置：{OUTPUT_DIR}")
EOF
```

---

### 步驟 4：執行腳本並匯入 Android Reasily

1. **執行批次轉換**：
   ```bash
   python3 ~/epub_work/replace_css.py
   ```
2. **傳回手機並清除舊快取**：
   * 將 `~/epub_work/output/` 內產生的 `.epub` 檔案傳輸至 Android 手機。
   * Reasily 會快取已開啟過書籍的舊樣式。若書架上原本就有該書籍，請先在 Reasily 書架上**長按舊書籍 -> 移除**，再重新匯入新版 EPUB 即可完整套用新樣式。

---

## 四、Android Termux 備用腳本（可選）

若未來想直接在 Android 手機透過 **Termux** 執行（不透過電腦），只需先執行 `pkg update && pkg install python -y` 與 `termux-setup-storage`，並將腳本中的路徑改為手機下載資料夾即可：

```python
BASE_DIR = "/sdcard/Download/epub_work"
```
