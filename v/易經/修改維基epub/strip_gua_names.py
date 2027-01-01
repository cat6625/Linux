#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
strip_gua_names.py — 移除 AI 句讀稿多加的卦名，把卦辭接回「卦序 卦符」之後

版本：1.0.0
更新日期：2026-12-31

修正指南（changelog）
- v1.0.0 (2026-12-31) 初版：
  * 「01 ䷀ 乾／乾：元、亨…」→「01 ䷀ 乾：元、亨…」（卦名只留一次）
  * 「10 ䷉ 履／履：履虎尾…」→「10 ䷉ 履虎尾…」
  * --ref 原文：列出句讀稿被改動的字；加 --restore 則改回原文用字（保留標點）

用法：
  python3 strip_gua_names.py 句讀稿.txt                       # 輸出 句讀稿_nogua.txt
  python3 strip_gua_names.py 句讀稿.txt -o out.txt --ref 周易_阮本.txt
  python3 strip_gua_names.py 句讀稿.txt --ref 周易_阮本.txt --restore
"""
import argparse, difflib, re, sys
from pathlib import Path

VERSION = "1.0.0"
NAMES = ("乾 坤 屯 蒙 需 訟 師 比 小畜 履 泰 否 同人 大有 謙 豫 隨 蠱 臨 觀 噬嗑 賁 剝 復 无妄 無妄 大畜 頤 大過 習坎 坎 離 "
         "咸 恆 恒 遯 大壯 晉 明夷 家人 睽 蹇 解 損 益 夬 姤 萃 升 困 井 革 鼎 震 艮 漸 歸妹 豐 旅 巽 兌 渙 節 中孚 小過 既濟 未濟").split()
RE_HEAD = re.compile(r"^\s*(\d{1,2})\s*([\u4dc0-\u4dff])\s*(%s)\s*[：:。]?\s*$"
                     % "|".join(sorted(NAMES, key=len, reverse=True)))
RE_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0003ffff]")


def strip_names(text):
    lines, out, done, warns, i = text.splitlines(), [], 0, [], 0
    while i < len(lines):
        m = RE_HEAD.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        num, glyph, name = m.groups()
        j = i + 1
        while j < len(lines) and not lines[j].strip():
            j += 1
        body = lines[j].strip() if j < len(lines) else ""
        if not body.startswith((name, "習" + name)):
            warns.append(f"第 {i + 1} 行 {name}：下一行不是以卦名開頭，未處理")
            out.append(lines[i])
            i += 1
            continue
        label = re.match(re.escape(name) + r"[：:]\s*", body)
        if label and body[label.end():].startswith(name):
            body = body[label.end():]
        out.append(f"{num} {glyph} {body}")
        done += 1
        i = j + 1
    return "\n".join(out) + "\n", done, warns


def cjk_pos(s):
    pos = [k for k, c in enumerate(s) if RE_CJK.match(c)]
    return "".join(s[k] for k in pos), pos


def diff_ref(text, ref):
    a, _ = cjk_pos(ref)
    b, pos = cjk_pos(text)
    ops = [o for o in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes() if o[0] != "equal"]
    return a, b, pos, ops


def restore(text, ref):
    a, b, pos, ops = diff_ref(text, ref)
    chars = list(text)
    for _, i1, i2, j1, j2 in reversed(ops):          # 由後往前改，前面的位置不受影響
        at = pos[j1] if j1 < len(pos) else len(chars)
        for k in reversed(pos[j1:j2]):
            del chars[k]
        chars[at:at] = list(a[i1:i2])
    return "".join(chars)


def main():
    ap = argparse.ArgumentParser(description=f"移除句讀稿多加的卦名 v{VERSION}")
    ap.add_argument("src", type=Path)
    ap.add_argument("-o", "--output", type=Path)
    ap.add_argument("--ref", type=Path, help="未加句讀的原文，用來核對用字")
    ap.add_argument("--restore", action="store_true", help="依 --ref 改回原文用字")
    a = ap.parse_args()
    if a.restore and not a.ref:
        ap.error("--restore 需要搭配 --ref")
    try:
        text = a.src.read_text(encoding="utf-8-sig")
        ref = a.ref.read_text(encoding="utf-8-sig") if a.ref else None
    except (OSError, UnicodeError) as e:
        sys.exit(f"讀檔失敗：{e}")
    out, done, warns = strip_names(text)
    print(f"strip_gua_names v{VERSION}：處理 {done}/64 卦")
    for w in warns:
        print("  !", w)
    if ref is not None:
        x, y, _, ops = diff_ref(out, ref)
        print(f"與原文用字不同：{len(ops)} 處" + ("（將改回）" if a.restore and ops else ""))
        for _, i1, i2, j1, j2 in ops:
            print(f"  …{x[max(0, i1 - 6):i1]}【原：{x[i1:i2] or '無'}／稿：{y[j1:j2] or '無'}】{x[i2:i2 + 6]}…")
        if a.restore:
            out = restore(out, ref)
            print("改回後用字一致：", cjk_pos(out)[0] == x)
    dst = a.output or a.src.with_name(a.src.stem + "_nogua.txt")
    if dst.resolve() == a.src.resolve():
        sys.exit("輸出檔不可與輸入檔相同")
    dst.write_text(out, encoding="utf-8")
    print("輸出：", dst)


if __name__ == "__main__":
    main()
