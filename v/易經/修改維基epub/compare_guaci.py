#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compare_guaci.py — 《周易》六十四卦卦辭／彖傳：epub 與參照稿（王弼整理版）嚴格比對

版本：1.1.3
更新日期：2026-12-31

修正指南（changelog）
- v1.1.3 (2026-12-31) 異體字表加 眾/衆、顛/顚、慎/愼（殿本書影用字）
- v1.1.2 (2026-12-15) 卦名後接註記（如恒卦「恒〔註:一作「恆」〕」）也能抓到卦辭
- v1.1.1 (2026-12-15) epub 卦名改用底本字「恒」：ALIAS 恒→恆（對應參照稿），異體字表加 恆/恒
- v1.1.0 (2026-12-12) 新增彖傳比對（--section tuan）：
  * 彖傳來源可選 sec（檔首「彖」頁，各卦 ## 標題下）、page（各卦頁「彖曰」）、both
  * 新增異體字對照：說／説、揜／掩、瓶／甁、升／陞、穀／谷、佑／祐、逾／踰
  * 新增 --hide-variants：只隱藏「純異體字」差異，其他差異照列
  * 輸出 CSV／MD 新增「段落」欄；卦辭模式行為不變
- v1.0.3 (2026-12-11) 支援「卦名兼卦辭首字」（履、同人、否、艮）：參照稿不重複卦名時，自動去掉 epub 卦辭開頭的卦名再比對
- v1.0.2 (2026-12-11) 修正否卦抓取過頭（該頁爻辭標題用「，」而非「：」）；註記備註文字改為「epub 內註記」
- v1.0.1 (2026-12-11) 支援維基文庫 variant-tooltip 懸浮註記（含多個「一作」與自訂註記），註記不計入文字比對
- v1.0.0 (2026-12-11) 初版：
  * 輸入可為 epub（zip）或純文字轉出檔（- **易經：** 格式）
  * 文字比對不合併異體字（無／无、於／于、己／已／巳 皆列為差異並標類型）
  * 標點比對分「斷點位置」與「逗號／句號類別」兩層
  * 偵測參照稿內部不一致（第一版與第二版用字不同，如師、比）
  * epub 內「一作「…」」異文註記另列，不算差異

參照稿格式：整理版 Markdown，三個 ``` 區塊依序為 第一版(無標點)/第二版/第三版，
每行如「1. 乾 元亨利貞」或「1. 乾：元亨利貞。」。

用法：
  python compare_guaci.py 周易_fixed.epub 王弼卦辭整理_Claude版.md
  python compare_guaci.py 周易_fixed.epub 王弼卦辭整理_Claude版.md --punct-block 3 --out 比對結果
  python compare_guaci.py 周易_fixed.epub 王弼彖傳整理_Claude版.md --section tuan
  python compare_guaci.py 周易_fixed.epub 王弼彖傳整理_Claude版.md --section tuan --tuan-source both --hide-variants
"""
import argparse, csv, difflib, html, os, re, sys, zipfile

VERSION = "1.1.3"
DATE = "2026-12-31"

SHARED = ("履", "同人", "否", "艮")                      # 卦名兼作卦辭首字
ALIAS = {"習坎": "坎", "妄": "无妄", "恒": "恆"}                      # epub 卦名 → 參照稿卦名
VARIANT = {frozenset("恆恒"): "恆/恒", frozenset("无無"): "无/無", frozenset("于於"): "于/於",
           frozenset("己已"): "己/已", frozenset("已巳"): "已/巳", frozenset("己巳"): "己/巳",
           frozenset("瓶甁"): "瓶/甁", frozenset("橈撓"): "橈/撓", frozenset("征徵"): "征/徵",
           frozenset("說説"): "說/説", frozenset("揜掩"): "揜/掩", frozenset("升陞"): "升/陞",
           frozenset("穀谷"): "穀/谷", frozenset("佑祐"): "佑/祐", frozenset("逾踰"): "逾/踰",
           frozenset("眾衆"): "眾/衆", frozenset("顛顚"): "顛/顚", frozenset("慎愼"): "慎/愼"}
RE_PUNCT = re.compile(r"[，。；：、？！「」『』“”‘’（）()\s·\-]")
RE_NOTE = re.compile(r"〔註:([^〕]*)〕|〈[^〉]*〉|一作(?:[「『][^」』]*[」』][、，或]*)+")
RE_STOP = re.compile(r"^(初[六九]|[六九][二三四五]|上[六九]|用[六九])[：，:,]")
RE_REFLINE = re.compile(r"^\s*(\d+)\.\s*([^\s：:]+)\s*[：:]?\s*(.+?)\s*$")


def cls(ch):
    return "," if ch in "，、；" else "." if ch in "。？！" else None


def parse_ref(path):
    txt = open(path, encoding="utf-8").read()
    blocks = re.findall(r"```[a-z]*\n(.*?)```", txt, re.S) or [txt]
    out = []
    for b in blocks:
        d = {}
        for line in b.splitlines():
            m = RE_REFLINE.match(line)
            if m:
                d[m.group(2)] = m.group(3)
        if d:
            out.append(d)
    return out


def clean_lines(raw):
    raw = re.sub(r'<span\b[^>]*variant-tooltip[^>]*>(.*?)</span>', r'〔註:\1〕', raw, flags=re.S)
    s = re.sub(r"<(?:br|/li|/p|/div|/ul|/ol|/tr|/h\d)\b[^>]*>", "\n", raw, flags=re.I)
    s = re.sub(r"<(?:li|p|div|ul|ol|tr|h\d)\b[^>]*>", "\n", s, flags=re.I)
    s = html.unescape(re.sub(r"<[^>]+>", "", s)).replace("**", "")
    return [re.sub(r"^[\s\-]+", "", l).strip() for l in s.splitlines() if l.strip()]


def scan_gua(lines, names):
    """從行清單找出每卦卦辭 → [(行號, 卦名, 卦辭)]"""
    out = []
    for i, l in enumerate(lines):
        if "易經：" not in l:
            continue
        rest = re.sub(r"^[\s\-]+", "", l.split("易經：", 1)[1])
        buf = [rest] if rest else []
        for nl in lines[i + 1:]:
            if RE_STOP.match(nl):
                break
            buf.append(nl)
        body = " ".join(buf).strip()
        m = re.match(r"^([^：〔]{1,3})(〔註:[^〕]*〕)?：(.*)$", body)
        if m:
            name, body = m.group(1), (m.group(2) or "") + m.group(3)
        else:
            name = next((k for k in sorted(names, key=len, reverse=True) if body.startswith(k)), None)
        if name:
            name = ALIAS.get(name, name)
            body = body.strip()
            if name in SHARED and body.startswith(name):
                body = body[len(name):]
            out.append((i, name, body))
    return out


def extract(lines, names):
    """卦辭 → {卦名: 卦辭字串}"""
    return {n: b for _, n, b in scan_gua(lines, names)}


RE_HEAD = re.compile(r"^[#\s]*(\S{1,4}?)（卦[一二三四五六七八九十百零〇]+）\s*$")
RE_SECSTOP = re.compile(r"^[#\s]*(大象|小象|文言|繫辭|說卦|序卦|雜卦|校詁版)")


def extract_tuan_page(lines, names):
    """各卦頁「彖曰：」→ {卦名: 彖傳}"""
    ent = scan_gua(lines, names)
    res = {}
    for j, l in enumerate(lines):
        m = re.match(r"^彖曰[：:]\s*(.*)$", l)
        prior = [e for e in ent if e[0] < j]
        if not m or not prior:
            continue
        buf = [m.group(1)]
        for nl in lines[j + 1:]:
            if re.match(r"^(象曰|文言曰)[：:]", nl) or "易經：" in nl:
                break
            buf.append(nl)
        res[prior[-1][1]] = " ".join(buf).strip()
    return res


def extract_tuan_sec(lines, names):
    """檔首彖頁（「乾（卦一）」標題下）→ {卦名: 彖傳}"""
    res, cur, buf = {}, None, []
    for l in lines + ["## END"]:
        m = RE_HEAD.match(l)
        if m or RE_SECSTOP.match(l) or l.startswith("#"):
            if cur and buf:
                res[cur] = " ".join(buf).strip()
            cur, buf = None, []
            if m:
                nm = m.group(1).replace("無妄", "无妄")
                cur = ALIAS.get(nm, nm)
        elif cur:
            buf.append(l)
    return res


def load_epub(path, names, section="gua", source="sec"):
    """section=gua 取卦辭；section=tuan 依 source(sec/page) 取彖傳"""
    fn = {"gua": extract, "sec": extract_tuan_sec, "page": extract_tuan_page}[section if section == "gua" else source]
    try:
        if zipfile.is_zipfile(path):
            z = zipfile.ZipFile(path)
            res = {}
            for n in z.namelist():
                if n.lower().endswith((".xhtml", ".html")):
                    try:
                        res.update(fn(clean_lines(z.read(n).decode("utf-8", "replace")), names))
                    except Exception as e:
                        print(f"  ! {n}: {e}", file=sys.stderr)
            return res
        return fn(clean_lines(open(path, encoding="utf-8").read()), names)
    except Exception as e:
        sys.exit(f"無法讀取 {path}：{e}")


def strip_p(s):
    return RE_PUNCT.sub("", s)


def breaks(s):
    """回傳 {去標點後的字位置: 類別}"""
    pos, out = 0, {}
    for ch in s:
        c = cls(ch)
        if c:
            out[pos] = c
        elif not RE_PUNCT.match(ch):
            pos += 1
    return out


def text_diff(ref, ep):
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ref, ep).get_opcodes():
        if tag == "equal":
            continue
        a, b = ref[i1:i2], ep[j1:j2]
        kind = "epub缺" if tag == "delete" else "epub多" if tag == "insert" else "異字"
        if tag == "replace" and len(a) == len(b):
            vs = {VARIANT.get(frozenset(x + y), "") for x, y in zip(a, b)}
            if "" not in vs:
                kind = "異體/形近 " + ",".join(sorted(vs))
        out.append((kind, a, b, i1))
    return out


def compare(tb, pb, ep, label, a):
    rows, cnt = [], {"text": 0, "punct": 0, "ref_inconsistent": 0, "missing": 0}
    for name in tb:
        e = ep.get(name)
        if e is None:
            rows.append((name, "找不到", "", "", "", label)); cnt["missing"] += 1; continue
        notes = [m.group(0) for m in RE_NOTE.finditer(e)]
        e_clean = RE_NOTE.sub("", e)
        rt, et = strip_p(tb[name]), strip_p(e_clean)
        if notes:
            rows.append((name, "異文註記", "、".join(notes), "", "epub 內註記，不計差異", label))
        pt = strip_p(pb.get(name, ""))
        if pt and pt != rt:
            cnt["ref_inconsistent"] += 1
            for k, x, y, _ in text_diff(rt, pt):
                rows.append((name, "參照稿內部不一致", f"區塊{a.text_block}:{x}", f"區塊{a.punct_block}:{y}", k, label))
        td = text_diff(rt, et)
        if a.hide_variants:
            td = [t for t in td if not t[0].startswith("異體")]
        for k, x, y, pos in td:
            rows.append((name, "文字:" + k, x, y, f"第{pos+1}字附近", label))
        if td:
            cnt["text"] += 1
            continue                                    # 文字不同則略過標點位置比對
        if rt != et and not a.hide_variants:
            continue                                    # 僅異體字差異時，字位置仍對得上，繼續比標點
        rb, eb = breaks(pb.get(name, "")), breaks(e_clean)
        diff = False
        for p in sorted(set(rb) | set(eb)):
            r, c = rb.get(p), eb.get(p)
            if r == c:
                continue
            diff = True
            ctx = et[max(0, p - 3):p] + "｜" + et[p:p + 3]
            kind = "僅epub斷" if r is None else "僅參照斷" if c is None else "逗/句不同"
            rows.append((name, "標點:" + kind, r or "-", c or "-", ctx, label))
        cnt["punct"] += diff
    return rows, cnt


def main():
    ap = argparse.ArgumentParser(description="卦辭／彖傳嚴格比對")
    ap.add_argument("epub")
    ap.add_argument("ref")
    ap.add_argument("--section", choices=["gua", "tuan"], default="gua", help="gua=卦辭（預設）, tuan=彖傳")
    ap.add_argument("--tuan-source", choices=["sec", "page", "both"], default="sec",
                    help="彖傳來源：sec=檔首彖頁（預設）, page=各卦頁, both=兩份都比")
    ap.add_argument("--text-block", type=int, default=1, help="文字比對用參照區塊（預設 1=第一版）")
    ap.add_argument("--punct-block", type=int, default=2, help="標點比對用參照區塊（預設 2=第二版）")
    ap.add_argument("--hide-variants", action="store_true", help="隱藏純異體字差異（無/无、於/于 等）")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    a.out = a.out or ("彖傳比對" if a.section == "tuan" else "卦辭比對")

    blocks = parse_ref(a.ref)
    if not blocks:
        sys.exit("參照稿解析不到任何「N. 卦名 …」行")
    tb = blocks[min(a.text_block, len(blocks)) - 1]
    pb = blocks[min(a.punct_block, len(blocks)) - 1]

    jobs = [("卦辭", "gua", None)] if a.section == "gua" else \
        [(f"彖傳({'節本' if s == 'sec' else '頁本'})", "tuan", s) for s in (["sec", "page"] if a.tuan_source == "both" else [a.tuan_source])]
    rows, summ = [], []
    for label, sec, src in jobs:
        ep = load_epub(a.epub, tb.keys(), sec, src or "sec")
        r, cnt = compare(tb, pb, ep, label, a)
        rows += r
        summ.append(f"  [{label}] epub 抓到 {len(ep)}/{len(tb)} 卦；文字差異卦數 {cnt['text']}；標點差異卦數 {cnt['punct']}；"
                    f"參照稿內部不一致 {cnt['ref_inconsistent']}；找不到 {cnt['missing']}")

    with open(a.out + ".csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["卦", "類型", "參照/區塊A", "epub/區塊B", "備註", "段落"])
        w.writerows(rows)
    with open(a.out + ".md", "w", encoding="utf-8") as f:
        f.write(f"# 比對結果（compare_guaci v{VERSION}，{DATE}）\n\n| 卦 | 類型 | 參照 | epub | 備註 | 段落 |\n|---|---|---|---|---|---|\n")
        for r in rows:
            f.write("| " + " | ".join(str(x) for x in r) + " |\n")
    print(f"compare_guaci v{VERSION} ({DATE})")
    print("\n".join(summ))
    for r in rows:
        if r[1].startswith(("文字", "參照稿", "找不到", "異文")):
            print("  ", r)
    print(f"輸出：{a.out}.csv / {a.out}.md")


if __name__ == "__main__":
    main()
