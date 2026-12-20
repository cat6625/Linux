#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import argparse
import html
import re
from pathlib import Path
from ebooklib import epub

SECTION_TITLES = {"繫辭上", "繫辭下", "說卦", "序卦", "雜卦"}
HEX_HEADER_RE = re.compile(r"^\s*(\d{1,2})\s*([\u4dc0-\u4dff]?)\s*(.*)$")

YAO_PREFIX_RE = re.compile(
    r"^((?:初|六|九|上)[一二三四五六九]|用[六九])(.+)$"
)
SPLIT_COMMENT_RE = re.compile(r"(象曰|彖曰|文言曰)")


def line_to_html(line: str) -> str:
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
    chapters = []  # (title, lines)
    current_title = None
    current_lines = []
    in_ten_wings = False

    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue

        if line in SECTION_TITLES:
            if current_title is not None:
                chapters.append((current_title, current_lines))
            current_title = line
            current_lines = []
            in_ten_wings = True
            continue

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

        if current_title is None:
            current_title = "前言"
            current_lines = []
        current_lines.append(line)

    if current_title is not None:
        chapters.append((current_title, current_lines))
    return chapters


def build_epub(txt_path: Path, out_path: Path, title: str):
    text = txt_path.read_text(encoding="utf-8")
    chapters = parse_yijing(text)

    book = epub.EpubBook()
    book.set_identifier(f"yijing-{txt_path.stem}")
    book.set_title(title)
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
    ap = argparse.ArgumentParser()
    ap.add_argument("input_txt", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=Path("yijing.epub"))
    ap.add_argument("--title", default="周易（校勘本）")
    args = ap.parse_args()
    build_epub(args.input_txt, args.output, args.title)
    print(f"已輸出: {args.output}")


if __name__ == "__main__":
    main()
