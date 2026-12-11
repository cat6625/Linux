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
