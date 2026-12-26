#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
周易經傳 TXT 轉 EPUB 工具

功能：
    將純文字版《周易》經傳轉換為 EPUB 電子書。
    自動辨識卦名標題、十翼篇章（繫辭上下、說卦、序卦、雜卦），
    並將六爻經文（初九、六二、用九等）加粗顯示，
    傳文（彖曰、象曰、文言曰）以獨立段落呈現。

使用方法：
    python3 txt_to_epub.py <輸入txt檔> [-o 輸出epub檔] [--title 書名]

    參數說明：
        input_txt          必填，輸入的 UTF-8 純文字檔
        -o, --output       選填，輸出的 EPUB 檔名
                           預設為與輸入檔同名、副檔名改為 .epub，
                           並存放於同一資料夾，例如 a.txt → a.epub
        --title            選填，EPUB 中繼資料的書名（dc:title）
                           預設為輸入檔的檔名（不含副檔名）

    範例：
        python3 txt_to_epub.py a_中研院_阮本.txt
            → 輸出 a_中研院_阮本.epub，書名為 a_中研院_阮本

        python3 txt_to_epub.py 周易.txt -o 周易經傳.epub --title "周易經傳"
            → 輸出 周易經傳.epub，書名為「周易經傳」

    需求套件：
        pip install ebooklib

版本資訊：
    版本：1.0.0
    日期：2026-12-21
"""

import argparse
import html
import re
from pathlib import Path
from ebooklib import epub

# 腳本版本與日期（分開記錄）
__version__ = "1.0.0"
__date__ = "2026-12-21"

# 十翼篇章名稱，出現時會開啟新章節，並進入十翼模式
SECTION_TITLES = {"繫辭上", "繫辭下", "說卦", "序卦", "雜卦"}

# 卦名行的比對：卦序（1～2 位數字）、可選的卦符字元（Unicode 4DC0–4DFF，六十四卦符號）、卦名其餘文字
HEX_HEADER_RE = re.compile(r"^\s*(\d{1,2})\s*([\u4dc0-\u4dff]?)\s*(.*)$")

# 六爻經文的比對：初／二／三／四／五／上 加 九或六數字，或 用六／用九
YAO_PREFIX_RE = re.compile(
    r"^((?:初|六|九|上)[一二三四五六九]|用[六九])(.+)$"
)

# 傳文標記（彖曰、象曰、文言曰），用於拆分黏在爻辭後的傳文
SPLIT_COMMENT_RE = re.compile(r"(象曰|彖曰|文言曰)")


def line_to_html(line: str) -> str:
    """將單行文字轉為 HTML 段落，並套用加粗與拆段規則。"""

    # 獨立傳文行不加粗
    if line.startswith(("彖曰", "象曰", "文言曰")):
        return f"<p>{html.escape(line)}</p>"

    # 將黏在爻辭後面的傳文拆成兩段
    m_split = SPLIT_COMMENT_RE.search(line)
    if m_split and m_split.start() > 0:
        head = line[:m_split.start()].strip()
        tail = line[m_split.start():].strip()
        return f"{line_to_html(head)}\n<p>{html.escape(tail)}</p>"

    # 六爻經文加粗；排除「初九曰……何謂也」一類問答
    if "何謂也" not in line and YAO_PREFIX_RE.match(line):
        return f'<p><strong class="yao">{html.escape(line)}</strong></p>'

    return f"<p>{html.escape(line)}</p>"


def parse_yijing(text: str):
    """解析全文，回傳 [(章節標題, [行內容, ...]), ...]。"""
    chapters = []  # (title, lines)
    current_title = None
    current_lines = []
    in_ten_wings = False

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue

        # 遇到十翼篇名：結束前一章，開始新章，並標記進入十翼區段
        if line in SECTION_TITLES:
            if current_title is not None:
                chapters.append((current_title, current_lines))
            current_title = line
            current_lines = []
            in_ten_wings = True
            continue

        # 卦名行（僅在十翼之前有效）
        m = HEX_HEADER_RE.match(line)
        if not in_ten_wings and m and 1 <= int(m.group(1)) <= 64:
            if current_title is not None:
                chapters.append((current_title, current_lines))
            num = int(m.group(1))
            glyph = m.group(2) or ""
            rest = m.group(3).strip()
            current_title = f"{num:02d} {glyph} {rest}".strip()
            current_lines = []
            continue

        # 一般內容行；若尚未有章節，歸入「前言」
        if current_title is None:
            current_title = "前言"
            current_lines = []
        current_lines.append(line)

    if current_title is not None:
        chapters.append((current_title, current_lines))
    return chapters


def build_epub(txt_path: Path, out_path: Path, title: str):
    """讀取 TXT、解析章節並寫出 EPUB 檔案。"""
    text = txt_path.read_text(encoding="utf-8")
    chapters = parse_yijing(text)

    book = epub.EpubBook()
    book.set_identifier(f"yijing-{txt_path.stem}")
    book.set_title(title)  # 中繼資料書名（dc:title）
    book.set_language("zh-Hant")

    css = """
    body { font-family: "Noto Serif CJK TC", "Source Han Serif TC", serif; line-height: 1.8; margin: 1.2em; }
    h1 { font-size: 1.4em; border-bottom: 1px solid #ccc; padding-bottom: 0.3em; }
    p { text-indent: 2em; margin: 0.4em 0; }
    .glyph { font-family: "Segoe UI Symbol", "Noto Sans Symbols", sans-serif; }
    """
    nav_css = epub.EpubItem(uid="style_nav", file_name="style/nav.css", media_type="text/css", content=css)
    book.add_item(nav_css)

    epub_chapters = []
    for idx, (chap_title, lines) in enumerate(chapters, start=1):
        fname = f"chap_{idx:03d}.xhtml"
        c = epub.EpubHtml(title=chap_title, file_name=fname, lang="zh-Hant")
        body_html = [f"<h1>{html.escape(chap_title)}</h1>"]
        for ln in lines:
            body_html.append(line_to_html(ln))
        c.content = "\n".join(body_html)
        c.add_item(nav_css)
        book.add_item(c)
        epub_chapters.append(c)

    book.toc = tuple(epub_chapters)
    book.add_item(epub.EpubNcx())
    book.add_item(epub.EpubNav())
    book.spine = ["nav"] + epub_chapters

    epub.write_epub(str(out_path), book)


def main():
    """命令列入口：解析參數並執行轉換。"""
    ap = argparse.ArgumentParser(
        description=f"周易經傳 TXT 轉 EPUB（版本 {__version__}，日期 {__date__}）"
    )
    ap.add_argument("input_txt", type=Path,
                    help="輸入的 UTF-8 純文字檔")
    ap.add_argument("-o", "--output", type=Path, default=None,
                    help="輸出的 EPUB 檔名（預設：與輸入檔同名，副檔名為 .epub）")
    ap.add_argument("--title", default=None,
                    help="EPUB 中繼資料書名（預設：輸入檔名，不含副檔名）")
    ap.add_argument("--version", action="version",
                    version=f"%(prog)s {__version__} ({__date__})")
    args = ap.parse_args()

    # 未指定 -o 時，輸出檔與輸入檔同名，副檔名改為 .epub
    output = args.output if args.output else args.input_txt.with_suffix(".epub")

    # 未指定 --title 時，以輸入檔名（不含副檔名）作為書名
    title = args.title if args.title else args.input_txt.stem

    build_epub(args.input_txt, output, title)
    print(f"已輸出: {output}（書名：{title}）")


if __name__ == "__main__":
    main()

