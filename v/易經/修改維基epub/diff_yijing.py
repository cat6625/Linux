#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
比對兩份《周易》文本 (a.txt, b.txt)：
1. 統計字數（排除 64 卦阿拉伯數字編號；可選排除卦符與篇名/標目）
2. 以區塊（1~64 卦、繫辭上、繫辭下、說卦、序卦、雜卦）計算字數差
3. 透過字形正規化（處理常見通假/異體字）抓出真正的增刪、衍文與漏句
4. 列出非純異體字的用字差異

使用方式
python3 diff_yijing.py a.txt b.txt
# 若想對照 wordcounter.cc 是否受卦符影響：
python3 diff_yijing.py a.txt b.txt --keep-glyphs
"""

import argparse
import difflib
import re
from pathlib import Path

HEXAGRAM_GLYPHS_RE = re.compile(r"[\u4dc0-\u4dff]")
SECTION_TITLES = {"繫辭上", "繫辭下", "說卦", "序卦", "雜卦"}
HEADER_PREFIX_RE = re.compile(r"^\s*\d+\s*[\u4dc0-\u4dff]?\s*")

# 僅用於「抓漏句/衍文」時的正規化對照（不影響原始用字差異輸出）
VARIANT_MAP = str.maketrans({
    "恆": "恒",
    "羣": "群",
    "脩": "修",
    "牀": "床",
    "巳": "已",
    "於": "于",
    "聦": "聰",
    "椁": "槨",
    "慙": "慚",
    "材": "才",
    "稺": "稚",
    "喆": "哲",
    "晢": "哲",
    "勑": "敕",
})


def strip_numbers_and_meta(text: str, drop_glyphs: bool = True, drop_titles: bool = False) -> str:
    lines = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if drop_titles and line in SECTION_TITLES:
            continue
        # 去掉行首的 64 卦阿拉伯數字編號（保留卦符與卦名，除非 drop_glyphs=True）
        if re.match(r"^\d+\s*[\u4dc0-\u4dff]?", line):
            line = re.sub(r"^\d+\s*", "", line)
        # 去掉內嵌的「1䷀」式編號（若有）
        line = re.sub(r"(?<!\d)\d{1,2}(?=[\u4dc0-\u4dff])", "", line)
        if drop_glyphs:
            line = HEXAGRAM_GLYPHS_RE.sub("", line)
        lines.append(line)
    return "\n".join(lines)


def count_cjk_and_all(text: str) -> tuple[int, int]:
    cjk_chars = re.findall(r"[\u4e00-\u9fff]", text)
    non_ws = re.findall(r"\S", text)
    return len(cjk_chars), len(non_ws)


def split_blocks(text: str) -> dict[str, str]:
    blocks: dict[str, str] = {}
    current_key = "前言"
    buf: list[str] = []

    hex_header = re.compile(r"^(\d{1,2})\s*[\u4dc0-\u4dff]?\s*(.*)$")
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line in SECTION_TITLES:
            if buf:
                blocks[current_key] = "\n".join(buf)
                buf = []
            current_key = line
            continue
        m = hex_header.match(line)
        if m and 1 <= int(m.group(1)) <= 64 and current_key not in SECTION_TITLES:
            if buf:
                blocks[current_key] = "\n".join(buf)
                buf = []
            current_key = f"第{int(m.group(1)):02d}卦"
            rest = HEXAGRAM_GLYPHS_RE.sub("", m.group(2)).strip()
            if rest:
                buf.append(rest)
            continue
        buf.append(HEXAGRAM_GLYPHS_RE.sub("", line))

    if buf:
        blocks[current_key] = "\n".join(buf)
    return blocks


def normalize_for_diff(s: str) -> str:
    s = re.sub(r"\s+", "", s)
    s = HEXAGRAM_GLYPHS_RE.sub("", s)
    return s.translate(VARIANT_MAP)


def main() -> None:
    parser = argparse.ArgumentParser(description="核對兩份周易文本字數與差異")
    parser.add_argument("a", type=Path, help="a.txt 路徑")
    parser.add_argument("b", type=Path, help="b.txt 路徑")
    parser.add_argument("--keep-glyphs", action="store_true", help="保留 ䷀-䷿ 卦符計數")
    parser.add_argument("--drop-titles", action="store_true", help="排除 繫辭上/下、說卦、序卦、雜卦 篇名")
    parser.add_argument("--max-diff-items", type=int, default=120, help="最多顯示幾筆字元級差異")
    args = parser.parse_args()

    text_a = args.a.read_text(encoding="utf-8")
    text_b = args.b.read_text(encoding="utf-8")

    clean_a = strip_numbers_and_meta(text_a, drop_glyphs=not args.keep_glyphs, drop_titles=args.drop_titles)
    clean_b = strip_numbers_and_meta(text_b, drop_glyphs=not args.keep_glyphs, drop_titles=args.drop_titles)

    cjk_a, nonws_a = count_cjk_and_all(clean_a)
    cjk_b, nonws_b = count_cjk_and_all(clean_b)

    print("=== 總字數統計（已排除 64 卦阿拉伯數字編號）===")
    print(f"a.txt: CJK={cjk_a}, 非空白字元(含卦符/標目)={nonws_a}")
    print(f"b.txt: CJK={cjk_b}, 非空白字元(含卦符/標目)={nonws_b}")
    print(f"差值 (a - b): CJK={cjk_a - cjk_b:+d}, 非空白={nonws_a - nonws_b:+d}\n")

    blocks_a = split_blocks(text_a)
    blocks_b = split_blocks(text_b)
    all_keys = list(dict.fromkeys(list(blocks_a.keys()) + list(blocks_b.keys())))

    print("=== 各區塊字數差 (a - b, 僅列非 0) ===")
    any_block_diff = False
    for k in all_keys:
        ca, _ = count_cjk_and_all(blocks_a.get(k, ""))
        cb, _ = count_cjk_and_all(blocks_b.get(k, ""))
        if ca != cb:
            any_block_diff = True
            print(f"  {k:8s}: a={ca:4d}, b={cb:4d}, diff={ca - cb:+d}")
    if not any_block_diff:
        print("  （各區塊 CJK 字數皆相同）")

    norm_a = normalize_for_diff(text_a)
    norm_b = normalize_for_diff(text_b)
    matcher = difflib.SequenceMatcher(None, norm_a, norm_b, autojunk=False)

    print(f"\n=== 正規化後增刪／衍文／漏句比對（最多 {args.max_diff_items} 筆）===")
    shown = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        ctx_a = norm_a[max(0, i1 - 8):min(len(norm_a), i2 + 8)]
        ctx_b = norm_b[max(0, j1 - 8):min(len(norm_b), j2 + 8)]
        print(f"  [{tag:7s}] a[{i1}:{i2}]='{norm_a[i1:i2]}' (ctx:{ctx_a})  <->  b[{j1}:{j2}]='{norm_b[j1:j2]}' (ctx:{ctx_b})")
        shown += 1
        if shown >= args.max_diff_items:
            print("  ...（已達顯示上限，可用 --max-diff-items 調整）")
            break


if __name__ == "__main__":
    main()
