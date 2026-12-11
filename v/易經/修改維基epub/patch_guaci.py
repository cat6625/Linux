#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_guaci.py — 對（已修復缺字的）維基文庫《周易》epub 套用校勘修正

版本：1.0.0
更新日期：2026-12-11

修正指南（changelog）
- v1.0.0 (2026-12-11) 初版：
  * 萃卦卦辭補起首「亨」（維基文庫缺漏；ctext／易學網／易學藏王弼注本皆有），加懸浮註記
  * 革卦「已日」→「巳日」（依阮元校刻書影），加懸浮註記「一作「已」、「己」」
  * 註記沿用維基文庫原有的 variant-text / variant-tooltip 標記（如未濟「國／一作「邦」」）
  * 找不到目標時明確警告；可重複執行（已修正者不會重複套用）

用法：
  python patch_guaci.py 周易_fixed.epub              # 輸出 周易_fixed_patched.epub
  python patch_guaci.py 周易_fixed.epub out.epub --dry-run
"""
import argparse, os, re, sys, zipfile

VERSION = "1.0.0"
DATE = "2026-12-11"

# 與維基文庫原頁相同的懸浮註記 CSS（頁面 <head> 沒有時才補入）
STYLE_FALLBACK = (
    '<style typeof="mw:Extension/templatestyles mw:Transclusion" about="{about}"><![CDATA['
    '.mw-parser-output .variant-text{{color:light-dark(black,white);border-bottom:1px dotted red;'
    'background:light-dark(linen,#311);cursor:pointer;position:relative}}'
    '.mw-parser-output .variant-tooltip{{display:none;position:absolute;bottom:100%;left:50%;'
    'transform:translateX(-50%);background:#333;color:#fff;padding:3px 8px;border-radius:4px;'
    'white-space:nowrap;font-size:0.9em;z-index:100}}'
    '.mw-parser-output .variant-text:hover .variant-tooltip,.mw-parser-output .variant-text:focus '
    '.variant-tooltip,.mw-parser-output .variant-text:active .variant-tooltip{{display:block}}]]></style>')
RE_STYLE = re.compile(r'<style\b[^>]*\babout="(#[^"]+)"[^>]*>(?:(?!</style>).)*?variant-tooltip', re.S)


def tip(ch, note, about):
    return (f'<span class="variant-text" tabindex="0" about="{about}">{ch}'
            f'<span class="variant-tooltip">{note}</span></span>')


def ensure_style(s):
    """回傳 (s, about)：確保頁面有 variant 註記 CSS，並取得其 about 值。"""
    m = RE_STYLE.search(s)
    if m:
        return s, m.group(1)
    about = "#mwt-guaci"
    if "</head>" in s:
        s = s.replace("</head>", STYLE_FALLBACK.format(about=about) + "</head>", 1)
    return s, about


def patch_cui(s):
    pat = re.compile(r"(<b>\s*萃\s*</b>\s*：\s*)(王假有廟)")
    if not pat.search(s):
        return s, 0
    s, about = ensure_style(s)
    return pat.subn(lambda m: m.group(1) + tip("亨", "維基文庫缺，據王弼注本補", about) + "。" + m.group(2), s, count=1)


def patch_ge(s):
    s, about = ensure_style(s)
    return re.subn(r"已日", lambda m: tip("巳", "一作「已」、「己」", about) + "日", s)


PATCHES = [  # (名稱, 判斷是否為該卦頁面的簽名, 修正函式)
    ("萃：補起首「亨」", re.compile(r"<b>\s*萃\s*</b>\s*："), patch_cui),
    ("革：已日→巳日＋註記", re.compile(r"<b>\s*革\s*</b>\s*："), patch_ge),
]


def main():
    ap = argparse.ArgumentParser(description="套用周易 epub 校勘修正")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    dst = a.dst or os.path.splitext(a.src)[0] + "_patched.epub"
    try:
        zin = zipfile.ZipFile(a.src)
    except Exception as e:
        sys.exit(f"無法開啟 epub：{e}")
    hits = {n: 0 for n, _, _ in PATCHES}
    out = None if a.dry_run else zipfile.ZipFile(dst, "w")
    names = zin.namelist()
    for n in sorted(names, key=lambda x: (x != "mimetype", names.index(x))):
        data = zin.read(n)
        if n.lower().endswith((".xhtml", ".html")):
            try:
                s = data.decode("utf-8")
                for name, sig, fn in PATCHES:
                    if sig.search(s):
                        s, c = fn(s)
                        hits[name] += c
                data = s.encode("utf-8")
            except Exception as e:
                print(f"  ! {n}: {e}", file=sys.stderr)
        if out:
            comp = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
            out.writestr(zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time), data, compress_type=comp)
    if out:
        out.close()
    print(f"patch_guaci v{VERSION} ({DATE})")
    for name, c in hits.items():
        print(f"  {name}：套用 {c} 處" + ("" if c else "  ← 警告：沒找到（已修正過或結構不同）"))
    if not a.dry_run:
        print("輸出：", dst)


if __name__ == "__main__":
    main()
