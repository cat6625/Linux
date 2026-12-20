
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
============================================================
diff_yijing.py
《周易》雙版本文字校勘與字數統計工具
============================================================

版本：V2.0
日期：2026-12-20

【主要功能】

1. 統計兩份《周易》文本的總字數。
2. 排除六十四卦行首阿拉伯數字編號。
3. 可選擇是否計入卦符（䷀-䷿）。
4. 可選擇是否排除篇名。
5. 統計六十四卦及五篇《易傳》的 CJK 字數。
6. 比對兩份文本的增文、刪文、衍文及漏句。
7. 正規化常見異體字，減少假異文。
8. 預設排除標點符號，避免標點差異干擾文字比對。
9. 可用 --keep-punct 保留標點進行完整比對。

【使用注意】

本程式的 CJK 統計範圍為 U+4E00-U+9FFF。
部分罕用字及 Unicode 擴展區漢字不在此範圍。

異體字對照表 VARIANT_MAP 僅用於差異比對，
不會修改原始文本，也不會影響原始字數統計。

【使用方式】

第一次，嚴格核對原始文字：
python3 diff_yijing.py a.txt b.txt

第二次，排除指定異體字：
python3 diff_yijing.py a.txt b.txt --normalize-variants

第三次，檢查標點差異：
python3 diff_yijing.py a.txt b.txt --keep-punct

第四次，同時保留標點並正規化異體字：
python3 diff_yijing.py a.txt b.txt --keep-punct --normalize-variants


============================================================
"""

import argparse
import difflib
import re
from pathlib import Path


# ============================================================
# 一、基本設定
# ============================================================

VERSION = "2.1"
VERSION_DATE = "2026-12-20"

# 易經卦符範圍
HEXAGRAM_GLYPHS_RE = re.compile(r"[\u4dc0-\u4dff]")

# 常見中文及 ASCII 標點符號
# 用於字數統計及文字差異比對
PUNCT_RE = re.compile(
    r"[，。、；：？！「」『』《》〈〉【】〔〕（）"
    r"［］｛｝—－…·‧・～／＼｜"
    r",.;:?!'\"()\[\]{}<>/\\|_-~`"
    r"]+"
)

# 需要識別的篇名
SECTION_TITLES = {
    "繫辭上",
    "繫辭下",
    "說卦",
    "序卦",
    "雜卦",
}

# 六十四卦行首標題
HEADER_PREFIX_RE = re.compile(
    r"^\s*\d+\s*[\u4dc0-\u4dff]?\s*"
)


# ============================================================
# 二、異體字正規化表
# ============================================================

# 僅用於增刪、衍文、漏句比對。
#
# 不會修改原始文本。
# 不會影響原始字數統計。
#
# 注意：此表屬於人工設定的比對規則，
# 不代表所有字例都可以無條件視為相同。
#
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


# ============================================================
# 三、標點處理
# ============================================================

def strip_punct(text: str) -> str:
    """
    移除常見中英文標點。

    用途：
    1. 字數統計時排除標點。
    2. 文字差異比對時排除標點。

    注意：
    不會移除漢字、數字或一般英文字母。
    """
    return PUNCT_RE.sub("", text)


# ============================================================
# 四、清理文本及排除編號
# ============================================================

def strip_numbers_and_meta(
    text: str,
    drop_glyphs: bool = True,
    drop_titles: bool = False,
) -> str:
    """
    清理文本：

    1. 移除空白行。
    2. 移除六十四卦行首阿拉伯數字編號。
    3. 移除內嵌的卦序數字。
    4. 可選擇移除卦符。
    5. 可選擇移除篇名。

    原始文本不會被修改。
    """

    lines = []

    for raw_line in text.splitlines():

        line = raw_line.strip()

        if not line:
            continue

        if drop_titles and line in SECTION_TITLES:
            continue

        # 移除行首卦序數字，例如：
        # 1 ䷀ 乾為天
        # 1 乾為天
        if re.match(r"^\d+\s*[\u4dc0-\u4dff]?", line):
            line = re.sub(r"^\d+\s*", "", line)

        # 移除內嵌卦序數字，例如：
        # 1䷀、2䷁
        line = re.sub(
            r"(?<!\d)\d{1,2}(?=[\u4dc0-\u4dff])",
            "",
            line,
        )

        if drop_glyphs:
            line = HEXAGRAM_GLYPHS_RE.sub("", line)

        lines.append(line)

    return "\n".join(lines)


# ============================================================
# 五、字數統計
# ============================================================

def count_cjk_and_all(
    text: str,
    drop_punct: bool = False,
) -> tuple[int, int]:
    """
    回傳兩個數值：

    CJK：
        U+4E00-U+9FFF 漢字數量。

    非空白字元：
        包含漢字、英文字母、數字、標點及其他非空白字元。

    drop_punct=True：
        先移除標點，再計算非空白字元。

    注意：
        CJK 統計本身不包含標點，
        因此有無 drop_punct 不影響 CJK 數量。
    """

    target = strip_punct(text) if drop_punct else text

    cjk_chars = re.findall(
        r"[\u4e00-\u9fff]",
        target,
    )

    non_ws = re.findall(r"\S", target)

    return len(cjk_chars), len(non_ws)


# ============================================================
# 六、區塊切分
# ============================================================

def split_blocks(text: str) -> dict[str, str]:
    """
    將文本分成：

    第01卦 ～ 第64卦
    繫辭上
    繫辭下
    說卦
    序卦
    雜卦

    用於逐卦及逐篇統計字數。

    注意：
    區塊統計會移除卦符，但保留原始文字。
    """

    blocks: dict[str, str] = {}

    current_key = "前言"
    buf: list[str] = []

    hex_header = re.compile(
        r"^(\d{1,2})\s*[\u4dc0-\u4dff]?\s*(.*)$"
    )

    for raw_line in text.splitlines():

        line = raw_line.strip()

        if not line:
            continue

        # 遇到《易傳》篇名
        if line in SECTION_TITLES:

            if buf:
                blocks[current_key] = "\n".join(buf)
                buf = []

            current_key = line
            continue

        # 遇到六十四卦標題
        m = hex_header.match(line)

        if (
            m
            and 1 <= int(m.group(1)) <= 64
            and current_key not in SECTION_TITLES
        ):

            if buf:
                blocks[current_key] = "\n".join(buf)
                buf = []

            current_key = f"第{int(m.group(1)):02d}卦"

            rest = HEXAGRAM_GLYPHS_RE.sub(
                "",
                m.group(2),
            ).strip()

            if rest:
                buf.append(rest)

            continue

        buf.append(
            HEXAGRAM_GLYPHS_RE.sub("", line)
        )

    if buf:
        blocks[current_key] = "\n".join(buf)

    return blocks


# ============================================================
# 七、文字差異正規化
# ============================================================

def normalize_for_diff(
    s: str,
    drop_punct: bool = True,
    normalize_variants: bool = False,
) -> str:
    """
    文字差異正規化。

    處理順序：

    1. 移除空白。
    2. 移除卦符。
    3. 可選擇移除標點。
    4. 可選擇套用異體字正規化表。

    normalize_variants=False：
        保留原始用字，預設模式。

    normalize_variants=True：
        套用 VARIANT_MAP。
    """

    s = re.sub(r"\s+", "", s)
    s = HEXAGRAM_GLYPHS_RE.sub("", s)

    if drop_punct:
        s = strip_punct(s)

    if normalize_variants:
        s = s.translate(VARIANT_MAP)

    return s

# ============================================================
# 八、主程式
# ============================================================

def main() -> None:

    parser = argparse.ArgumentParser(
        description="《周易》雙版本文字校勘與字數統計工具"
    )

    parser.add_argument(
    "--normalize-variants",
    action="store_true",
    help="啟用異體字正規化（預設關閉）",
    )
    
    parser.add_argument(
        "a",
        type=Path,
        help="第一份文本 a.txt",
    )

    parser.add_argument(
        "b",
        type=Path,
        help="第二份文本 b.txt",
    )

    parser.add_argument(
        "--keep-glyphs",
        action="store_true",
        help="保留 ䷀-䷿ 卦符計數",
    )

    parser.add_argument(
        "--drop-titles",
        action="store_true",
        help="排除繫辭上/下、說卦、序卦、雜卦篇名",
    )

    parser.add_argument(
        "--keep-punct",
        action="store_true",
        help="保留標點進行字數及文字差異比對",
    )

    parser.add_argument(
        "--max-diff-items",
        type=int,
        default=120,
        help="最多顯示幾筆文字差異，預設120",
    )

    args = parser.parse_args()

    # --------------------------------------------------------
    # 讀取檔案
    # --------------------------------------------------------

    try:

        text_a = args.a.read_text(
            encoding="utf-8"
        )

        text_b = args.b.read_text(
            encoding="utf-8"
        )

    except FileNotFoundError as e:

        parser.error(f"找不到檔案：{e.filename}")

    except UnicodeDecodeError:

        parser.error(
            "檔案不是有效的 UTF-8 編碼，請先檢查文字檔編碼。"
        )

    # 預設排除標點
    drop_punct = not args.keep_punct

    # --------------------------------------------------------
    # 總字數統計
    # --------------------------------------------------------

    clean_a = strip_numbers_and_meta(
        text_a,
        drop_glyphs=not args.keep_glyphs,
        drop_titles=args.drop_titles,
    )

    clean_b = strip_numbers_and_meta(
        text_b,
        drop_glyphs=not args.keep_glyphs,
        drop_titles=args.drop_titles,
    )

    cjk_a, nonws_a = count_cjk_and_all(
        clean_a,
        drop_punct=drop_punct,
    )

    cjk_b, nonws_b = count_cjk_and_all(
        clean_b,
        drop_punct=drop_punct,
    )

    print("=" * 65)
    print(f"《周易》文本校勘工具 V{VERSION}")
    print(f"版本日期：{VERSION_DATE}")
    print("=" * 65)

    print("\n=== 總字數統計 ===")

    print(
        f"標點處理："
        f"{'保留標點' if args.keep_punct else '排除標點'}"
    )

    print(
        f"卦符處理："
        f"{'保留卦符' if args.keep_glyphs else '排除卦符'}"
    )

    print(
        f"篇名處理："
        f"{'排除篇名' if args.drop_titles else '保留篇名'}"
    )

    print(
    f"{args.a.name}: CJK={cjk_a}, "
    f"非空白字元={nonws_a}"
    )

    print(
    f"{args.b.name}: CJK={cjk_b}, "
    f"非空白字元={nonws_b}"
    )

    print(
    f"差值 ({args.a.name} - {args.b.name}): "
    f"CJK={cjk_a - cjk_b:+d}, "
    f"非空白={nonws_a - nonws_b:+d}"
    )

    # --------------------------------------------------------
    # 各區塊字數統計
    # --------------------------------------------------------

    blocks_a = split_blocks(text_a)
    blocks_b = split_blocks(text_b)

    all_keys = list(
        dict.fromkeys(
            list(blocks_a.keys())
            + list(blocks_b.keys())
        )
    )

    print("\n=== 各區塊 CJK 字數差 (a - b) ===")

    any_block_diff = False

    for k in all_keys:

        ca, _ = count_cjk_and_all(
            blocks_a.get(k, ""),
            drop_punct=drop_punct,
        )

        cb, _ = count_cjk_and_all(
            blocks_b.get(k, ""),
            drop_punct=drop_punct,
        )

        if ca != cb:

            any_block_diff = True

            print(
                f"  {k:8s}: "
                f"a={ca:4d}, "
                f"b={cb:4d}, "
                f"diff={ca - cb:+d}"
            )

    if not any_block_diff:

        print("  （各區塊 CJK 字數皆相同）")


    # --------------------------------------------------------
    # 文字差異比對
    # --------------------------------------------------------

    norm_a = normalize_for_diff(
    text_a,
    drop_punct=drop_punct,
    normalize_variants=args.normalize_variants,
    )

    norm_b = normalize_for_diff(
    text_b,
    drop_punct=drop_punct,
    normalize_variants=args.normalize_variants,
    )

    matcher = difflib.SequenceMatcher(
        None,
        norm_a,
        norm_b,
        autojunk=False,
    )

    print("\n=== 正規化後增刪／衍文／漏句比對 ===")
    
    print(
    f"異體字正規化："
    f"{'啟用' if args.normalize_variants else '關閉'}"
    )

    print(
        f"比較模式："
        f"{'保留標點' if args.keep_punct else '排除標點'}"
    )

    print(
        f"最多顯示：{args.max_diff_items} 筆"
    )

    shown = 0

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():

        if tag == "equal":
            continue

        ctx_a = norm_a[
            max(0, i1 - 8):
            min(len(norm_a), i2 + 8)
        ]

        ctx_b = norm_b[
            max(0, j1 - 8):
            min(len(norm_b), j2 + 8)
        ]

        print(
            f"\n  [{tag:7s}] "
            f"a[{i1}:{i2}]='{norm_a[i1:i2]}' "
            f"(ctx:{ctx_a})"
            f"\n  {'':10s}"
            f"b[{j1}:{j2}]='{norm_b[j1:j2]}' "
            f"(ctx:{ctx_b})"
        )

        shown += 1

        if shown >= args.max_diff_items:

            print(
                "\n  ...（已達顯示上限，"
                "可用 --max-diff-items 調整）"
            )

            break

    if shown == 0:

        print("  （正規化後沒有發現文字差異）")

    print("\n" + "=" * 65)
    print("比對完成。")
    print("=" * 65)


# ============================================================
# 九、程式入口
# ============================================================

if __name__ == "__main__":
    main()

