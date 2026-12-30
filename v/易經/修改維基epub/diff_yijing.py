#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
diff_yijing.py V2.7
《周易》兩版本文字比較、統計及校勘清單工具。

更新日期：2026-12-30

V2.7 修正（2026-12-30）：
- --normalize-variants 增加：衆愼（顚原已收）。

V2.6 修正（2026-12-23）：
- 卦序標題行的「習坎」歸入坎、「恒」歸入恆（原本坎卦差異被算進大過）。
- --normalize-variants 增加：强溼衞撓耊顚鱉駮斲莅。

V2.5 修正：
1. 卦名辨識支援「1䷀ 乾」、「1 ䷀ 乾」、「1. 乾」等標題。
2. 全文統計、區塊統計、差異比對共用同一套字元清理與位置映射。
3. 篇章定位依原始行辨識，修正卦文被歸入「未分類」的問題。
4. 區塊報告同時列出 CJK 字數、非空白字元數及差異項目數。
5. 人工核對紀錄改用穩定識別碼；仍可讀取舊版數字鍵，但會提示其不穩定。
6. UTF-8 解碼採嚴格模式，避免錯誤位元組被靜默替換成 U+FFFD。
7. Markdown 報告包含完整統計、差異索引及逐條內容。

注意：
- 比對時會移除空白；標點、卦符、篇名依參數處理。
- 原始文本不會被改寫。
- 分類僅供人工檢視，不判定版本正誤。
- 穩定識別碼仍可能因上下文或比對參數改變而改變；核對紀錄應定期檢查。

用法：
  python3 diff_yijing.py A.txt B.txt
  python3 diff_yijing.py A.txt B.txt --report report.md
  python3 diff_yijing.py A.txt B.txt --all-blocks --report report.md
  python3 diff_yijing.py A.txt B.txt --keep-glyphs --keep-punct
  python3 diff_yijing.py A.txt B.txt --drop-titles
  python3 diff_yijing.py A.txt B.txt --normalize-variants
  python3 diff_yijing.py A.txt B.txt --review review.json

人工紀錄 JSON 範例：
{
  "a1b2c3d4e5f6": {
    "status": "已核對",
    "category": "電子文本舊版錯誤",
    "note": "回查修正版，兩本均有該字。"
  }
}
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from difflib import SequenceMatcher
from collections import Counter, defaultdict

VERSION = "2.7"

HEXAGRAM_GLYPHS_RE = re.compile(r"[\u4dc0-\u4dff]")
CJK_RE = re.compile(
    r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002ebef]"
)
PUNCT_RE = re.compile(
    r"[，。、；：？！「」『』《》〈〉【】〔〕（）［］｛｝"
    r"—－…·‧・～／＼｜,.;:?!'\"()\[\]{}<>/\\|_-~`]+"
)

HEXAGRAM_TITLES = [
    "乾", "坤", "屯", "蒙", "需", "訟", "師", "比",
    "小畜", "履", "泰", "否", "同人", "大有", "謙", "豫",
    "隨", "蠱", "臨", "觀", "噬嗑", "賁", "剝", "復",
    "无妄", "大畜", "頤", "大過", "坎", "離", "咸", "恆",
    "遯", "大壯", "晉", "明夷", "家人", "睽", "蹇", "解",
    "損", "益", "夬", "姤", "萃", "升", "困", "井",
    "革", "鼎", "震", "艮", "漸", "歸妹", "豐", "旅",
    "巽", "兌", "渙", "節", "中孚", "小過", "既濟", "未濟",
]
HEXAGRAM_ALIASES = {"恒": "恆", "習坎": "坎"}
SECTION_TITLES = ["繫辭上", "繫辭下", "說卦", "序卦", "雜卦"]
SORTED_HEXAGRAMS = sorted(HEXAGRAM_TITLES + list(HEXAGRAM_ALIASES), key=len, reverse=True)

# 僅供選擇性正規化；預設關閉，原文永遠保留。
VARIANT_MAP = str.maketrans({
    "恒": "恆", "羣": "群", "脩": "修", "牀": "床", "聦": "聰",
    "椁": "槨", "慙": "慚", "稺": "稚", "穉": "稚",
    "喆": "哲", "晢": "哲", "勑": "敕",
    "衆": "眾", "愼": "慎",
    "强": "強", "溼": "濕", "衞": "衛", "撓": "橈", "耊": "耋", "顚": "顛",
    "鱉": "鼈", "駮": "駁", "斲": "斵", "莅": "蒞",
})


def canonical_hexagram(name):
    return HEXAGRAM_ALIASES.get(name, name)


def heading_from_line(line):
    """
    回傳 (區塊名, 標題內容, 標題序號/卦符前綴結束位置)。
    支援：1䷀ 乾、1 ䷀ 乾、1. 乾、乾，以及十翼篇名。
    """
    s = line.strip()
    if not s:
        return None

    for title in SECTION_TITLES:
        if s == title or (s.startswith(title) and len(s) > len(title)
                          and s[len(title)].isspace()):
            return title, s, 0

    # 先讀數字序號，再容許中間有空白、卦符、空白。
    m = re.match(r"^(\s*)(\d{1,2})\s*[.、．]?\s*", line)
    if m and 1 <= int(m.group(2)) <= 64:
        rest_start = m.end()
        rest = line[rest_start:]
        glyph_match = re.match(r"[\u4dc0-\u4dff]\s*", rest)
        if glyph_match:
            rest_start += glyph_match.end()
            rest = line[rest_start:]
        for title in SORTED_HEXAGRAMS:
            if rest.startswith(title):
                return canonical_hexagram(title), line[rest_start:], rest_start

    # 無序號的獨立卦名標題。
    if s in HEXAGRAM_TITLES or s in HEXAGRAM_ALIASES:
        return canonical_hexagram(s), s, 0
    return None


def prefix_to_skip(line):
    """若行首是可辨識的卦序標題，回傳序號及緊鄰卦符前綴的結束位置。"""
    h = heading_from_line(line)
    if not h or h[0] not in HEXAGRAM_TITLES:
        return 0
    # 不刪卦名，只刪行首數字、分隔符、空白及緊鄰的卦符。
    m = re.match(r"^(\s*)(\d{1,2})\s*[.、．]?\s*", line)
    if not m:
        return 0
    # 只移除數字序號及其分隔空白；卦符交由 keep_glyphs 控制。
    return m.end()


def section_lines(text):
    """回傳每行 (行內容, 原文起點, 原文含換行長度, 當前篇章)。"""
    current = "未分類"
    offset = 0
    result = []
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        h = heading_from_line(body)
        if h:
            current = h[0]
        result.append((body, offset, len(line), current, h))
        offset += len(line)
    # 空檔案或沒有尾端換行仍可正常處理；splitlines 對最後一行有內容會回傳。
    return result


def normalize_with_positions(text, drop_punct=True, normalize_variants=False,
                             keep_glyphs=False, drop_titles=False):
    """
    產生正規化文字、每字原文位置及每字所屬篇章。
    全文統計、區塊統計及差異比對均使用此結果，確保清理規則一致。
    """
    chars, positions, sections = [], [], []
    for body, offset, raw_len, section, heading in section_lines(text):
        if drop_titles and body.strip() in SECTION_TITLES:
            continue
        skip_until = prefix_to_skip(body)
        for idx, ch in enumerate(body):
            if idx < skip_until or ch.isspace():
                continue
            if not keep_glyphs and HEXAGRAM_GLYPHS_RE.fullmatch(ch):
                continue
            if drop_punct and PUNCT_RE.fullmatch(ch):
                continue
            out = ch.translate(VARIANT_MAP) if normalize_variants else ch
            for out_ch in out:
                chars.append(out_ch)
                positions.append(offset + idx)
                sections.append(section)
    return "".join(chars), positions, sections


def count_cjk_and_all(text):
    nonws = re.sub(r"\s+", "", text)
    return len(CJK_RE.findall(nonws)), len(nonws)


def build_block_stats(norm, sections):
    stats = defaultdict(lambda: {"cjk": 0, "nonws": 0})
    for ch, section in zip(norm, sections):
        stats[section]["nonws"] += 1
        if CJK_RE.fullmatch(ch):
            stats[section]["cjk"] += 1
    return dict(stats)


def ordered_sections(names):
    ordered = [canonical_hexagram(x) for x in HEXAGRAM_TITLES]
    ordered += SECTION_TITLES + ["未分類"]
    ordered = list(dict.fromkeys(ordered))
    ordered += sorted(set(names) - set(ordered))
    return ordered


def line_col(text, pos):
    pos = max(0, min(pos, len(text)))
    line_no = text.count("\n", 0, pos) + 1
    last_nl = text.rfind("\n", 0, pos)
    return line_no, pos - last_nl


def section_at(text, pos):
    current = "未分類"
    for body, offset, raw_len, section, heading in section_lines(text):
        if offset <= pos < offset + raw_len:
            return section
        if pos == len(text) and offset + raw_len == len(text):
            return section
    return current


def context_at(text, start, end, width):
    left = max(0, start - width)
    right = min(len(text), max(end, start) + width)
    return text[left:right].replace("\r\n", "↵").replace("\n", "↵").replace("\r", "↵")


def classify_difference(old, new):
    if old and new:
        if Counter(old) == Counter(new) and old != new:
            return "疑似詞序調換"
        return "文字替換"
    if old:
        return "第一本有、第二本無（疑似脫文）"
    if new:
        return "第二本有、第一本無（疑似增文）"
    return "未知"


def stable_id(section, old, new, norm, start, end):
    left = norm[max(0, start - 24):start]
    right = norm[end:min(len(norm), end + 24)]
    raw = "\x1f".join((section, old, new, left, right))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def make_differences(text_a, text_b, norm_a, norm_b, map_a, map_b,
                     sec_a, sec_b, context=16):
    matcher = SequenceMatcher(None, norm_a, norm_b, autojunk=False)
    diffs = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        old, new = norm_a[i1:i2], norm_b[j1:j2]
        pa = map_a[i1] if i1 < len(map_a) else len(text_a)
        pb = map_b[j1] if j1 < len(map_b) else len(text_b)
        enda = map_a[i2 - 1] + 1 if i2 > i1 else pa
        endb = map_b[j2 - 1] + 1 if j2 > j1 else pb
        la, ca = line_col(text_a, pa)
        lb, cb = line_col(text_b, pb)
        section_a = sec_a[i1] if i1 < len(sec_a) else section_at(text_a, pa)
        section_b = sec_b[j1] if j1 < len(sec_b) else section_at(text_b, pb)
        diffs.append({
            "tag": tag, "old": old, "new": new,
            "classification": classify_difference(old, new),
            "a_pos": pa, "b_pos": pb, "a_end": enda, "b_end": endb,
            "a_line": la, "a_col": ca, "b_line": lb, "b_col": cb,
            "a_section": section_a, "b_section": section_b,
            "a_context": context_at(text_a, pa, enda, context),
            "b_context": context_at(text_b, pb, endb, context),
            "id": stable_id(section_a + "|" + section_b, old, new,
                            norm_a, i1, i2),
        })
    # 同一識別碼可能因重複句段碰撞；以原始位置追加短雜湊，避免覆蓋紀錄。
    seen = Counter(d["id"] for d in diffs)
    if any(n > 1 for n in seen.values()):
        for d in diffs:
            if seen[d["id"]] > 1:
                suffix = f"{d['a_pos']}|{d['b_pos']}"
                d["id"] = hashlib.sha256((d["id"] + suffix).encode()).hexdigest()[:12]
    return diffs


def load_reviews(path):
    if not path:
        return {}
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"找不到人工確認紀錄：{p}")
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"讀取人工確認紀錄失敗：{exc}")
    if not isinstance(data, dict):
        raise ValueError("人工確認紀錄最外層必須是 JSON 物件")
    return data


def render_markdown(path, diffs, name_a, name_b, stats, block_a, block_b,
                    settings, reviews):
    lines = [
        "# 《周易》文本差異校勘清單", "",
        f"- 程式版本：V{VERSION}",
        f"- 第一份文本：`{name_a}`",
        f"- 第二份文本：`{name_b}`",
        f"- 差異項目：{len(diffs)}", "",
        "## 全文統計", "",
        f"- {name_a}：CJK {stats['a_cjk']}；非空白字元 {stats['a_nonws']}",
        f"- {name_b}：CJK {stats['b_cjk']}；非空白字元 {stats['b_nonws']}",
        f"- CJK 差值（A-B）：{stats['a_cjk']-stats['b_cjk']:+d}",
        f"- 非空白字元差值（A-B）：{stats['a_nonws']-stats['b_nonws']:+d}", "",
        "## 比對設定", "",
    ]
    lines.extend(f"- {k}：{v}" for k, v in settings.items())
    lines += ["", "## 篇章統計", "",
              "| 篇章 | A CJK | B CJK | CJK差值 | A非空白 | B非空白 | 差異項目 |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    by_section = defaultdict(int)
    for d in diffs:
        by_section[d["a_section"]] += 1
    for name in ordered_sections(set(block_a) | set(block_b)):
        a = block_a.get(name, {"cjk": 0, "nonws": 0})
        b = block_b.get(name, {"cjk": 0, "nonws": 0})
        if a["cjk"] or b["cjk"] or a["nonws"] or b["nonws"]:
            lines.append(f"| {name} | {a['cjk']} | {b['cjk']} | {a['cjk']-b['cjk']:+d} | {a['nonws']} | {b['nonws']} | {by_section.get(name, 0)} |")
    lines += ["", "> 注意：電子文本差異不等同古籍版本異文。分類僅供人工核對，不能據此判定正誤。"
              "位置為原始檔案行、欄；欄以 Python 字元計。", "", "## 逐條差異", ""]
    for i, d in enumerate(diffs, 1):
        review = reviews.get(d["id"], {})
        legacy = reviews.get(str(i), {})
        if not review and isinstance(legacy, dict):
            review = legacy
        if not isinstance(review, dict):
            review = {}
        lines += [
            f"### 差異 {i}（ID `{d['id']}`）：{d['classification']}", "",
            f"- 篇章定位：A「{d['a_section']}」；B「{d['b_section']}」",
            f"- 原始位置：A 第 {d['a_line']} 行第 {d['a_col']} 欄；B 第 {d['b_line']} 行第 {d['b_col']} 欄",
            f"- A（{name_a}）：`{d['old'] or '（無）'}`",
            f"- B（{name_b}）：`{d['new'] or '（無）'}`",
            f"- A 上下文：`{d['a_context']}`",
            f"- B 上下文：`{d['b_context']}`",
        ]
        if review:
            lines += [f"- 人工狀態：{review.get('status', '')}",
                      f"- 人工分類：{review.get('category', '')}",
                      f"- 人工備註：{review.get('note', '')}"]
        lines.append("")
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="《周易》兩版本文字比較、統計及校勘清單工具 V" + VERSION)
    parser.add_argument("a", type=Path, help="第一份文本")
    parser.add_argument("b", type=Path, help="第二份文本")
    parser.add_argument("--keep-glyphs", action="store_true", help="保留卦符")
    parser.add_argument("--drop-titles", action="store_true", help="排除獨立成行的十翼篇名")
    parser.add_argument("--keep-punct", action="store_true", help="保留標點")
    parser.add_argument("--normalize-variants", action="store_true", help="啟用人工設定的異體字正規化")
    parser.add_argument("--max-diff-items", type=int, default=100, help="最多顯示差異項目數，預設 100")
    parser.add_argument("--all-blocks", action="store_true", help="顯示所有篇章")
    parser.add_argument("--report", type=Path, help="輸出 Markdown 校勘報告")
    parser.add_argument("--review", type=Path, help="載入人工確認紀錄 JSON")
    parser.add_argument("--context", type=int, default=16, help="差異上下文寬度，預設 16")
    args = parser.parse_args()

    if not args.a.is_file():
        sys.exit(f"找不到檔案：{args.a}")
    if not args.b.is_file():
        sys.exit(f"找不到檔案：{args.b}")
    if args.max_diff_items < 1 or args.context < 0:
        sys.exit("--max-diff-items 必須大於 0，--context 不可小於 0")

    try:
        # 嚴格解碼：拒絕靜默替換錯誤位元組。
        text_a = args.a.read_text(encoding="utf-8-sig", errors="strict")
        text_b = args.b.read_text(encoding="utf-8-sig", errors="strict")
        reviews = load_reviews(args.review)
    except UnicodeDecodeError as exc:
        sys.exit(f"文本不是有效 UTF-8，請先確認編碼：{exc}")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))

    drop_punct = not args.keep_punct
    norm_a, map_a, sec_a = normalize_with_positions(
        text_a, drop_punct, args.normalize_variants, args.keep_glyphs, args.drop_titles)
    norm_b, map_b, sec_b = normalize_with_positions(
        text_b, drop_punct, args.normalize_variants, args.keep_glyphs, args.drop_titles)

    cjk_a, nonws_a = count_cjk_and_all(norm_a)
    cjk_b, nonws_b = count_cjk_and_all(norm_b)
    blocks_a = build_block_stats(norm_a, sec_a)
    blocks_b = build_block_stats(norm_b, sec_b)
    total_a = sum(x["cjk"] for x in blocks_a.values())
    total_b = sum(x["cjk"] for x in blocks_b.values())

    print("\n" + "=" * 78)
    print(f"diff_yijing.py V{VERSION}")
    print("=" * 78)
    print(f"第一份檔案：{args.a.name}")
    print(f"第二份檔案：{args.b.name}\n")
    print(f"{args.a.name}: CJK={cjk_a}, 非空白字元={nonws_a}")
    print(f"{args.b.name}: CJK={cjk_b}, 非空白字元={nonws_b}")
    print(f"差值 (A-B): CJK={cjk_a-cjk_b:+d}, 非空白={nonws_a-nonws_b:+d}")
    print("\n" + "-" * 78)
    print("卦符：" + ("保留" if args.keep_glyphs else "排除"))
    print("十翼篇名：" + ("排除" if args.drop_titles else "保留"))
    print("標點：" + ("保留" if args.keep_punct else "排除"))
    print("異體字正規化：" + ("啟用" if args.normalize_variants else "關閉"))

    print("\n" + "=" * 78)
    print("各篇章統計（CJK／非空白字元／差異項目）")
    print("=" * 78)
    print(f"{'篇章':<12}{'A CJK':>10}{'B CJK':>10}{'差值':>9}{'A非空白':>10}{'B非空白':>10}")
    print("-" * 78)
    diffs = make_differences(text_a, text_b, norm_a, norm_b, map_a, map_b,
                             sec_a, sec_b, args.context)
    diff_counts = Counter(d["a_section"] for d in diffs)
    for name in ordered_sections(set(blocks_a) | set(blocks_b)):
        a = blocks_a.get(name, {"cjk": 0, "nonws": 0})
        b = blocks_b.get(name, {"cjk": 0, "nonws": 0})
        if args.all_blocks or a["cjk"] != b["cjk"] or diff_counts.get(name, 0):
            print(f"{name:<12}{a['cjk']:>10}{b['cjk']:>10}{a['cjk']-b['cjk']:>+9}{a['nonws']:>10}{b['nonws']:>10}")
    print("-" * 78)
    print(f"{'區塊加總':<12}{total_a:>10}{total_b:>10}{total_a-total_b:>+9}{nonws_a:>10}{nonws_b:>10}")

    print("\n" + "=" * 78)
    print("統計一致性檢查")
    print("=" * 78)
    for name, full, subtotal in ((args.a.name, cjk_a, total_a), (args.b.name, cjk_b, total_b)):
        print(f"{name} 全文 CJK：{full}")
        print(f"{name} 區塊加總：{subtotal}")
        print(f"{name}：" + ("一致" if full == subtotal else f"不一致，差值 {full-subtotal:+d}") + "\n")

    print("=" * 78)
    print("文字差異（位置及上下文回查原始檔案）")
    print("=" * 78)
    for idx, d in enumerate(diffs[:args.max_diff_items], 1):
        review = reviews.get(d["id"], {})
        if not review:
            review = reviews.get(str(idx), {})
        print(f"\n[差異 {idx}] ID={d['id']}｜{d['classification']}")
        print(f"  篇章：A={d['a_section']}；B={d['b_section']}")
        print(f"  位置：A 第 {d['a_line']} 行第 {d['a_col']} 欄；B 第 {d['b_line']} 行第 {d['b_col']} 欄")
        print(f"  {args.a.name}: {d['old'] or '（無）'}")
        print(f"  {args.b.name}: {d['new'] or '（無）'}")
        print(f"  A 上下文：{d['a_context']}")
        print(f"  B 上下文：{d['b_context']}")
        if isinstance(review, dict) and review:
            print(f"  人工紀錄：{review.get('status', '')} / {review.get('category', '')} / {review.get('note', '')}")

    print(f"\n差異項目總數：{len(diffs)}")
    if len(diffs) > args.max_diff_items:
        print(f"只顯示前 {args.max_diff_items} 項。")

    if args.report:
        settings = {
            "卦符": "保留" if args.keep_glyphs else "排除",
            "十翼篇名": "排除" if args.drop_titles else "保留",
            "標點": "保留" if args.keep_punct else "排除",
            "異體字正規化": "啟用" if args.normalize_variants else "關閉",
        }
        render_markdown(args.report, diffs, args.a.name, args.b.name,
                        {"a_cjk": cjk_a, "a_nonws": nonws_a,
                         "b_cjk": cjk_b, "b_nonws": nonws_b},
                        blocks_a, blocks_b, settings, reviews)
        print(f"\nMarkdown 報告已輸出：{args.report}")

    print("\n" + "=" * 78)
    print("比對完成")
    print("=" * 78)


if __name__ == "__main__":
    main()
