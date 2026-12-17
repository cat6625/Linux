## fix_wikisource_epub.py 1.1.0

以下把你提供的 CSS 整合進 `fix_wikisource_epub.py`。執行時，腳本會在 epub 內的 `main.css` 最底部附加這段樣式，並用標記避免重複附加。版本升為 1.1.0。

## 修改重點

- 新增 `EXTRA_CSS` 常數，內容即你提供的閱讀舒適度樣式。
- 新增 `--no-css` 參數，需要時可以只做缺字修復、不改樣式。
- 若 `main.css` 已含標記，就不會重複附加，多次執行結果一致。
- 報告會記錄 `main.css` 是否已附加。

注意：卦名表格的 `li` 設了 `white-space: nowrap`，若某個項目文字很長，可能會超出螢幕寬度。若發生這種情況，可以刪掉該行，或改用 `white-space: normal`。

## 完整腳本

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_wikisource_epub.py — 修復維基文庫匯出 epub 的 mw:LanguageVariant 缺字，
並在 main.css 末尾附加閱讀舒適度樣式（Android）

版本：1.1.0
更新日期：2026-12-18

修正指南（changelog）
- v1.1.0 (2026-12-18)
  * 整合閱讀舒適度 CSS：執行時附加至 Styles/OPS/main.css 末尾
  * 以標記避免重複附加；新增 --no-css 選項可略過樣式
- v1.0.0 (2026-12-11) 初版：
  * 不依賴屬性順序、不依賴自閉合標籤，容錯解析 data-mw-variant
  * 支援 disabled / twoway / oneway / filter / name 等 JSON 形式
  * <meta>/<link> 類 LanguageVariant 標記直接移除
  * 輸出報告（CSV）與未解決清單，不修改的檔案原樣複製

用法：
  python fix_wikisource_epub.py 周易.epub                # 輸出 周易_fixed.epub
  python fix_wikisource_epub.py 周易.epub out.epub --lang zh-hant
  python fix_wikisource_epub.py 周易.epub --dry-run      # 只報告不輸出
  python fix_wikisource_epub.py 周易.epub --no-css       # 不附加閱讀樣式
"""
import argparse, csv, html, json, os, re, sys, zipfile
from collections import Counter

VERSION = "1.1.0"
DATE = "2026-12-18"

# 雙向轉換（twoway）時的語言偏好順序
LANG_PREF = ["zh-hant", "zh-tw", "zh-hk", "zh-mo", "zh-hans", "zh-cn", "zh-sg", "zh-my"]

# 附加至 main.css 的閱讀舒適度樣式；標記用於避免重複附加
CSS_MARKER = "/* ===== 閱讀舒適度（Android）===== */"
EXTRA_CSS = r"""
/* ===== 閱讀舒適度（Android）===== */
body {
  line-height: 1.9;          /* 中文 1.8–2.0 較不壓迫 */
  letter-spacing: 0.04em;    /* 字距；0.02–0.06em 自行微調 */
  margin: 0 3%;              /* 左右留白，避免字貼邊 */
  text-align: justify;
  overflow-wrap: anywhere;
}

p, li { margin: 0.5em 0; }
ol, ul { padding-left: 1.6em; }
h1, h2, h3, h4 {
  line-height: 1.4;
  margin: 1.3em 0 0.6em;
  letter-spacing: 0.06em;
}

/* 卦名表格：保留編號，並讓每個項目獨立成行 */
.wikitable td ol {
  list-style-type: decimal;
  padding-left: 2.2em;
  margin: 0.5em 0;
}

.wikitable td ol li {
  display: list-item;
  list-style-position: outside;
  text-align: left;
  text-align-last: left;
  letter-spacing: 0.02em;
  margin: 0 0 1.0em;
  line-height: 1.8;
  white-space: nowrap;
}

.wikitable td ol li a {
  display: inline-block;
  padding: 0.1em 0;
}

.wikitable li.mw-empty-elt {
  display: none;
}
"""

RE_SPAN = re.compile(
    r'<span\b(?P<attrs>[^>]*?\btypeof\s*=\s*["\'][^"\']*mw:LanguageVariant[^"\']*["\'][^>]*?)'
    r'(?:/>|>(?P<inner>(?:(?!<span\b).)*?)</span>)', re.S)
RE_META = re.compile(
    r'<(?:meta|link)\b[^>]*?\btypeof\s*=\s*["\'][^"\']*mw:LanguageVariant[^"\']*["\'][^>]*?/?>', re.S)
RE_DATA = re.compile(r'data-mw-variant\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', re.S)
RE_TAGS = re.compile(r'<[^>]+>')


def pick_text(obj, lang):
    """從 data-mw-variant 的 JSON 取出應顯示的文字；取不到回傳 None。"""
    if not isinstance(obj, dict):
        return None
    d = obj.get("disabled")
    if isinstance(d, dict) and d.get("t") is not None:
        return d["t"]
    for key in ("twoway", "oneway"):
        items = obj.get(key)
        if isinstance(items, list) and items:
            by_lang = {}
            for it in items:
                if isinstance(it, dict):
                    by_lang[str(it.get("l", it.get("f", ""))).lower()] = it.get("t")
            for l in [lang.lower()] + LANG_PREF:
                if by_lang.get(l) is not None:
                    return by_lang[l]
            for it in items:
                if isinstance(it, dict) and it.get("t") is not None:
                    return it["t"]
    f = obj.get("filter")
    if isinstance(f, dict) and f.get("t") is not None:
        return f["t"]
    if "name" in obj or "error" in obj:
        return ""
    return None


def fix_text(s, fname, lang, log):
    def repl_span(m):
        attrs, inner = m.group("attrs") or "", m.group("inner")
        dm = RE_DATA.search(attrs)
        raw = (dm.group(1) if dm and dm.group(1) is not None else (dm.group(2) if dm else None))
        text, kind = None, "nodata"
        if raw is not None:
            try:
                obj = json.loads(html.unescape(raw))
                kind = next((k for k in ("disabled", "twoway", "oneway", "filter", "name", "error")
                             if k in obj), "other")
                text = pick_text(obj, lang)
            except Exception:
                kind = "badjson"
        if text is None and inner:                      # 無 JSON 時退而保留內文
            text, kind = RE_TAGS.sub("", inner), kind + "+inner"
        if text is None:
            log.append((fname, kind, "UNRESOLVED", m.group(0)[:200]))
            return m.group(0)
        log.append((fname, kind, "OK", text))
        return html.escape(text, quote=False)

    s2 = RE_SPAN.sub(repl_span, s)

    def repl_meta(m):
        log.append((fname, "meta", "REMOVED", m.group(0)[:200]))
        return ""
    return RE_META.sub(repl_meta, s2)


def patch_css(css_text, fname, log):
    """在 main.css 末尾附加閱讀樣式；已存在標記則不重複附加。"""
    if CSS_MARKER in css_text:
        log.append((fname, "css", "SKIPPED", "已存在閱讀樣式標記"))
        return css_text
    log.append((fname, "css", "APPENDED", "閱讀舒適度樣式"))
    return css_text.rstrip() + "\n\n" + EXTRA_CSS


def main():
    ap = argparse.ArgumentParser(description="修復維基文庫 epub 的 LanguageVariant 缺字並調整閱讀樣式")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--lang", default="zh-hant", help="twoway 時優先採用的語言（預設 zh-hant）")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-css", action="store_true", help="不附加閱讀舒適度樣式")
    a = ap.parse_args()
    dst = a.dst or os.path.splitext(a.src)[0] + "_fixed.epub"
    log = []
    try:
        zin = zipfile.ZipFile(a.src)
    except Exception as e:
        sys.exit(f"無法開啟 epub：{e}")
    out = None if a.dry_run else zipfile.ZipFile(dst, "w")
    names = zin.namelist()
    for n in sorted(names, key=lambda x: (x != "mimetype", names.index(x))):   # mimetype 必須第一個
        data = zin.read(n)
        base = os.path.basename(n)
        if n.lower().endswith((".xhtml", ".html", ".htm", ".opf", ".ncx")):
            try:
                s = data.decode("utf-8")
                data = fix_text(s, n, a.lang, log).encode("utf-8")
            except Exception as e:
                log.append((n, "file", "ERROR", str(e)))
        elif base == "main.css" and not a.no_css:
            try:
                css = data.decode("utf-8")
                data = patch_css(css, n, log).encode("utf-8")
            except Exception as e:
                log.append((n, "css", "ERROR", str(e)))
        if out:
            comp = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
            out.writestr(zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time), data, compress_type=comp)
    if out:
        out.close()

    c = Counter((k, st) for _, k, st, _ in log)
    print(f"fix_wikisource_epub v{VERSION} ({DATE})")
    for (k, st), v in sorted(c.items()):
        print(f"  {st:<10}{k:<14}{v}")
    chars = Counter(t for _, _, st, t in log if st == "OK")
    print("  還原內容統計：", dict(chars.most_common(12)))
    bad = [r for r in log if r[2] in ("UNRESOLVED", "ERROR")]
    rep = os.path.splitext(dst)[0] + "_report.csv"
    with open(rep, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([("file", "kind", "status", "text/snippet")] + log)
    print(f"報告：{rep}；未解決 {len(bad)} 處")
    for r in bad[:20]:
        print("  !", r[0], r[3][:120])
    if not a.dry_run:
        print("輸出：", dst)


if __name__ == "__main__":
    main()
```

## 使用方式

直接執行 `python fix_wikisource_epub.py 周易.epub` 即可同時完成缺字修復與樣式附加。若只想要樣式、不想動內文，可以保留 `main.css` 的處理，並另外只針對 CSS 做測試。執行後請在 Android 閱讀器中確認字距與行距是否合適，因為 `line-height: 1.9` 和 `letter-spacing` 的最佳值會依裝置與字級而不同。


---

## fix_wikisource_epub.py  1.0.0

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
fix_wikisource_epub.py — 修復維基文庫匯出 epub 的 mw:LanguageVariant 缺字

版本：1.0.0
更新日期：2026-12-11

修正指南（changelog）
- v1.0.0 (2026-12-11) 初版：
  * 不依賴屬性順序、不依賴自閉合標籤，容錯解析 data-mw-variant
  * 支援 disabled / twoway / oneway / filter / name 等 JSON 形式
  * <meta>/<link> 類 LanguageVariant 標記直接移除
  * 輸出報告（CSV）與未解決清單，不修改的檔案原樣複製

用法：
  python fix_wikisource_epub.py 周易.epub                # 輸出 周易_fixed.epub
  python fix_wikisource_epub.py 周易.epub out.epub --lang zh-hant
  python fix_wikisource_epub.py 周易.epub --dry-run      # 只報告不輸出
"""
import argparse, csv, html, json, os, re, sys, zipfile
from collections import Counter

VERSION = "1.0.0"
DATE = "2026-12-11"

# 雙向轉換（twoway）時的語言偏好順序
LANG_PREF = ["zh-hant", "zh-tw", "zh-hk", "zh-mo", "zh-hans", "zh-cn", "zh-sg", "zh-my"]

RE_SPAN = re.compile(
    r'<span\b(?P<attrs>[^>]*?\btypeof\s*=\s*["\'][^"\']*mw:LanguageVariant[^"\']*["\'][^>]*?)'
    r'(?:/>|>(?P<inner>(?:(?!<span\b).)*?)</span>)', re.S)
RE_META = re.compile(
    r'<(?:meta|link)\b[^>]*?\btypeof\s*=\s*["\'][^"\']*mw:LanguageVariant[^"\']*["\'][^>]*?/?>', re.S)
RE_DATA = re.compile(r'data-mw-variant\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', re.S)
RE_TAGS = re.compile(r'<[^>]+>')


def pick_text(obj, lang):
    """從 data-mw-variant 的 JSON 取出應顯示的文字；取不到回傳 None。"""
    if not isinstance(obj, dict):
        return None
    d = obj.get("disabled")
    if isinstance(d, dict) and d.get("t") is not None:
        return d["t"]
    for key in ("twoway", "oneway"):
        items = obj.get(key)
        if isinstance(items, list) and items:
            by_lang = {}
            for it in items:
                if isinstance(it, dict):
                    by_lang[str(it.get("l", it.get("f", ""))).lower()] = it.get("t")
            for l in [lang.lower()] + LANG_PREF:
                if by_lang.get(l) is not None:
                    return by_lang[l]
            for it in items:
                if isinstance(it, dict) and it.get("t") is not None:
                    return it["t"]
    f = obj.get("filter")
    if isinstance(f, dict) and f.get("t") is not None:
        return f["t"]
    if "name" in obj or "error" in obj:
        return ""
    return None


def fix_text(s, fname, lang, log):
    def repl_span(m):
        attrs, inner = m.group("attrs") or "", m.group("inner")
        dm = RE_DATA.search(attrs)
        raw = (dm.group(1) if dm and dm.group(1) is not None else (dm.group(2) if dm else None))
        text, kind = None, "nodata"
        if raw is not None:
            try:
                obj = json.loads(html.unescape(raw))
                kind = next((k for k in ("disabled", "twoway", "oneway", "filter", "name", "error")
                             if k in obj), "other")
                text = pick_text(obj, lang)
            except Exception:
                kind = "badjson"
        if text is None and inner:                      # 無 JSON 時退而保留內文
            text, kind = RE_TAGS.sub("", inner), kind + "+inner"
        if text is None:
            log.append((fname, kind, "UNRESOLVED", m.group(0)[:200]))
            return m.group(0)
        log.append((fname, kind, "OK", text))
        return html.escape(text, quote=False)

    s2 = RE_SPAN.sub(repl_span, s)

    def repl_meta(m):
        log.append((fname, "meta", "REMOVED", m.group(0)[:200]))
        return ""
    return RE_META.sub(repl_meta, s2)


def main():
    ap = argparse.ArgumentParser(description="修復維基文庫 epub 的 LanguageVariant 缺字")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--lang", default="zh-hant", help="twoway 時優先採用的語言（預設 zh-hant）")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    dst = a.dst or os.path.splitext(a.src)[0] + "_fixed.epub"
    log = []
    try:
        zin = zipfile.ZipFile(a.src)
    except Exception as e:
        sys.exit(f"無法開啟 epub：{e}")
    out = None if a.dry_run else zipfile.ZipFile(dst, "w")
    names = zin.namelist()
    for n in sorted(names, key=lambda x: (x != "mimetype", names.index(x))):   # mimetype 必須第一個
        data = zin.read(n)
        if n.lower().endswith((".xhtml", ".html", ".htm", ".opf", ".ncx")):
            try:
                s = data.decode("utf-8")
                data = fix_text(s, n, a.lang, log).encode("utf-8")
            except Exception as e:
                log.append((n, "file", "ERROR", str(e)))
        if out:
            comp = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
            out.writestr(zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time), data, compress_type=comp)
    if out:
        out.close()

    c = Counter((k, st) for _, k, st, _ in log)
    print(f"fix_wikisource_epub v{VERSION} ({DATE})")
    for (k, st), v in sorted(c.items()):
        print(f"  {st:<10}{k:<14}{v}")
    chars = Counter(t for _, _, st, t in log if st == "OK")
    print("  還原內容統計：", dict(chars.most_common(12)))
    bad = [r for r in log if r[2] in ("UNRESOLVED", "ERROR")]
    rep = os.path.splitext(dst)[0] + "_report.csv"
    with open(rep, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows([("file", "kind", "status", "text/snippet")] + log)
    print(f"報告：{rep}；未解決 {len(bad)} 處")
    for r in bad[:20]:
        print("  !", r[0], r[3][:120])
    if not a.dry_run:
        print("輸出：", dst)


if __name__ == "__main__":
    main()
```


