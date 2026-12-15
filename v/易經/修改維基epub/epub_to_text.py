#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
epub_to_text.py — 把 epub 轉成可上傳的純文字檔（專案不能上傳 .epub / .zip 時使用）

版本：1.0.0
更新日期：2026-12-16

修正指南（changelog）
- v1.0.0 (2026-12-16) 初版：
  * 依 content.opf 的 spine 順序輸出（讀不到就用 zip 內順序）；只靠標準庫
  * 維基文庫 variant-tooltip 異文註記轉成「〔註:…〕」，與 compare_guaci.py 的內部格式相同，
    所以產出的 .txt 可直接餵給 compare_guaci.py（不必再給 epub）
  * 行內標籤不換行、區塊標籤才換行，保留「易經：卦名：卦辭」同一行的結構
  * 每個 xhtml 以「## 檔案：路徑」分段；--split 可改為每個 xhtml 一個小檔
  * 容錯：單一檔案解碼或解析失敗只記錄警告，不中斷

用法：
  python epub_to_text.py 周易_fixed_patched_trad.epub                 # 輸出 同名.txt
  python epub_to_text.py book.epub out.txt
  python epub_to_text.py book.epub --split 拆檔目錄                    # 每頁一個 txt
  python compare_guaci.py out.txt 王弼卦辭整理_Claude版.md             # 比對工具可直接讀 txt
"""
import argparse, os, re, sys, zipfile
from html.parser import HTMLParser
from posixpath import dirname, join, normpath

VERSION = "1.0.0"
DATE = "2026-12-16"

BLOCK = {"p", "div", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "br", "tr", "table",
         "section", "blockquote", "dl", "dt", "dd", "header", "footer", "nav", "article"}
SKIP = {"style", "script", "head", "title"}
CJK = "\u3000-\u9fff\uff00-\uffef\U00020000-\U0002ffff"
RE_CJK_GAP = re.compile(f"(?<=[{CJK}])[ \t]+(?=[{CJK}])")


class Conv(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.skip, self.tip = [], 0, 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in SKIP:
            self.skip += 1
        elif "variant-tooltip" in (a.get("class") or ""):
            self.tip += 1
            self.out.append("〔註:")
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag in BLOCK and tag not in SKIP:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag == "span" and self.tip:
            self.tip -= 1
            self.out.append("〕")
        elif tag in BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(re.sub(r"\s+", " ", data))

    def text(self):
        s = "".join(self.out)
        lines = [RE_CJK_GAP.sub("", l).strip() for l in s.splitlines()]
        return "\n".join(l for l in lines if l)


def html_to_text(raw):
    c = Conv()
    c.feed(raw)
    c.close()
    return c.text()


def spine_order(z):
    """依 content.opf 的 spine 取得 xhtml 順序；失敗回傳 None。"""
    try:
        cont = z.read("META-INF/container.xml").decode("utf-8", "replace")
        opf = re.search(r'full-path\s*=\s*["\']([^"\']+)["\']', cont).group(1)
        s = z.read(opf).decode("utf-8", "replace")
        manifest = {}
        for m in re.finditer(r"<item\b[^>]*>", s):
            t = m.group(0)
            i = re.search(r'\bid\s*=\s*["\']([^"\']+)', t)
            h = re.search(r'\bhref\s*=\s*["\']([^"\']+)', t)
            if i and h:
                manifest[i.group(1)] = normpath(join(dirname(opf), h.group(1).split("#")[0]))
        order = []
        for m in re.finditer(r'<itemref\b[^>]*\bidref\s*=\s*["\']([^"\']+)', s):
            p = manifest.get(m.group(1))
            if p and p in z.namelist():
                order.append(p)
        return order or None
    except Exception:
        return None


def main():
    ap = argparse.ArgumentParser(description="epub → 純文字（可上傳、可供 compare_guaci.py 讀取）")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--split", metavar="DIR", help="每個 xhtml 輸出一個 txt 到此目錄")
    a = ap.parse_args()
    try:
        z = zipfile.ZipFile(a.src)
    except Exception as e:
        sys.exit(f"無法開啟 epub：{e}")
    names = [n for n in z.namelist() if n.lower().endswith((".xhtml", ".html", ".htm"))]
    order = spine_order(z) or names
    order += [n for n in names if n not in order]          # spine 沒列到的也補上
    pages, warn = [], 0
    for n in order:
        try:
            pages.append((n, html_to_text(z.read(n).decode("utf-8", "replace"))))
        except Exception as e:
            warn += 1
            print(f"  ! {n}: {e}", file=sys.stderr)
    if a.split:
        os.makedirs(a.split, exist_ok=True)
        for i, (n, t) in enumerate(pages, 1):
            fn = os.path.join(a.split, f"{i:03d}_{os.path.splitext(os.path.basename(n))[0]}.txt")
            with open(fn, "w", encoding="utf-8") as f:
                f.write(f"## 檔案：{n}\n{t}\n")
        dst = a.split
    else:
        dst = a.dst or os.path.splitext(a.src)[0] + ".txt"
        with open(dst, "w", encoding="utf-8") as f:
            for n, t in pages:
                f.write(f"\n{'=' * 40}\n## 檔案：{n}\n{'=' * 40}\n{t}\n")
    chars = sum(len(t) for _, t in pages)
    print(f"epub_to_text v{VERSION} ({DATE})：{len(pages)} 頁、{chars} 字、警告 {warn}")
    print("輸出：", dst)


if __name__ == "__main__":
    main()
