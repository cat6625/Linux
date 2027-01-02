#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
patch_guaci.py — 對（已修復缺字的）維基文庫《周易》epub 套用校勘修正

版本：1.8.1
更新日期：2027-01-02

修正指南（changelog）
- v1.8.1 (2027-01-02) 依殿本《周易正義》書影：
  * 乾彖：改為「保合太和」（註一作「大」；周易正義一 第95頁），取代 v1.2.0 依仿宋相台本的「大和」；
    v1.8.0 以前已套用過的 epub 也會改回
  * 繫辭上：如響→如嚮、其孰能與此哉→其孰能與於此哉；繫辭下：不可揜→不可掩（困彖「剛揜」不動）
- v1.8.0 (2026-12-30) 依殿本《周易正義》書影（《周易校勘勘誤表》第七節）：
  * 蒺藜／蒺蔾（繫辭下、困小象）、困彖卦頁 掩→揜、序卦 穉→稺、坤卦頁 辨→辯
  * 大象：蒞→莅、辨→辯、修→脩、于→於；卦頁：考詳→考祥（註一作）、同人 無→无、逾→踰、
    賁 於→于、无妄 佑→祐、恒與豐彖 于→於、井 冽→洌；序卦「終遯」「終難」補「以」
  * 異體字 衆、顚、愼（含小象頁簡體 众、颠；須在 tradify_xiaoxiang.py 之前執行）
  * 「校詁版」之後一律不動
- v1.7.12 (2026-12-26) 依同治十年重刊本書影，均加「一作」註記：
  * 乾大象：自強不息→自强不息（周易正義一 第99頁）
  * 大畜九三：閑輿衛→閑輿衞（周易正義三 第30頁）
  * 離九三：大耋→大耊（周易正義三 第64頁）
  * 坎九五：祇既平→祗既平（周易正義三 第57頁；下方異文互換表同步改）
- v1.7.11 (2026-12-23) 噬嗑大象與卦頁象傳：明罰敕法→明罰勑法，加註「一作「敕」」
  （書影：周易正義二 第123頁；經文、鄭注作「勑」，音義「勑，恥力反」）
- v1.7.10 (2026-12-21) 卦頁小象與已確認書影對齊（依據見《書影紀錄與待補清單》）：
  * 夬九二：莫夜有戎→有戎勿恤（ctext 書影）
  * 復初九：以修身也→以脩身也（ctext 書影）
  * 大有九四：明辨晰也→明辯晢也（ctext 書影）
- v1.7.9 (2026-12-21) 依武英殿本《周易正義》書影（ctext，同治十年重刊本）新增：
  * 渙六四小象：渙其群→渙其羣（書影作「羣」；周易正義五 第80頁）
  * 損六五小象：自上佑也→自上祐也（書影作「祐」；周易正義四 第33頁）
- v1.7.8 (2026-12-18) 大有上九小象：自天佑也→自天祐也（書影作「祐」；周易正義二 第67頁）
- v1.7.7 (2026-12-18) 依武英殿本《周易正義》書影（ctext，同治十年重刊本）新增：
  * 困九二：利用亨祀→利用享祀（書影作「享」；音義「享，許兩反」；周易正義四 第85、86頁）
  * 剝大象：山附地上→山附於地（周易正義三 第3頁）
  * 乾文言：大哉乾元，剛健中正→大哉乾乎，剛健中正（周易正義一 第122頁）
  * 卦頁小象與書影對齊：蒙上九「利用禦寇」（一 第171頁）、節九二「不出門庭凶」（五 第85頁）、
    解六三「亦可醜也」（四 第22頁）、漸九三「離羣醜也」（五 第23頁）、睽上九「羣疑亡也」（四 第9頁）
  * 渙六四：渙其群→渙其羣（五 第79頁；小象尚未見書影）
- v1.7.6 (2026-12-17) 同人九五：先號啕→先號咷（書影作「咷」；周易正義二 第57頁，同治十年重刊頁）
- v1.7.5 (2026-12-17) 依武英殿本《周易正義》書影（ctext）新增：
  * 井九二：瓮敝漏→甕敝漏（書影作「甕」；周易正義四 第96、97頁）
  * 卦頁小象與書影／小象頁對齊：隨「系小子、系丈夫」→「係」、小過「密云不雨」→「密雲不雨」、
    中孚「可鼓或罷」→「或鼓或罷」（周易正義二 第96、97頁；五 第101、102頁；五 第91、92頁）
- v1.7.4 (2026-12-17) 依武英殿本《周易正義》書影（ctext）新增，並強化 v1.7.3：
  * 大畜九三：「利艱貞，吉。日閑輿衛」→「利艱貞。曰閑輿衛」（書影無「吉」，作「曰」）
  * 渙初六：「用拯馬壯，吉，悔亡」→「用拯馬壯，吉」（書影無「悔亡」）
  * 乾文言九三（卦頁）：「可與言幾也」→「可與幾也」（書影無「言」；校詁版不動）
  * 繫辭下：「蓋取諸周易/夬」→「蓋取諸夬」（維基連結殘留；書影作「夬」）
  * 豐上六：觌→覿，改成「只改文字節點」並以「觌」本身當簽名（不再依賴卦頁標記）
  * 卦頁小象：愿→願（渙九二、中孚九二、漸九五；與小象頁一致，渙、中孚書影作「願」）；坎六四小象 济→際
  * 目錄補乾卦：改成「複製雜卦那一筆再改字」，不依賴 navPoint 的 id 命名；順延後面的 playOrder
  * 損初九「已事遄往」經核對書影（音義「已音以」）維持「已」；ctext 文字稿作「巳」不採
- v1.7.3 (2026-12-16)
  * 彖傳乾「保合大和」：把 Wikisource 的 <small>〈一作太和〉</small> 改成滑鼠懸浮註記（variant-text）
  * 豐上六：觌→覿（簡體殘留）
  * 目錄（toc.ncx / nav.xhtml）：雜卦之後補上遺漏的乾卦 navPoint
- v1.7.2 (2026-12-15) 繫辭下「辨物，正言」（原文有逗號）→「辯物，正言」
- v1.7.1 (2026-12-15) 書影確認 繫辭下用字，併入預設；修正兩個簽名：
  * 斲→斵、槨→椁、偶→耦、辨物正言→辯物正言 由 --wangbi-chars 移入預設（書影確認）
  * 刪除「井以辯義→辨義」（書影作「辯」，維基原本正確）
  * 同人庸→墉、否包→苞：卦名後無「：」，簽名改為不要求冒號
- v1.7.0 (2026-12-15) 書影補齊，--base-chars 的 30 處全部確認，併入預設套用（刪除 --base-chars 選項）：
  * 新增確認：離九三 差→嗟、大畜六四 告→牿、坎九五 禔→祇（祇／祗字形中等信心，保留「祗」於註記）
  * 習坎六四 主字改為維基註記的寫法「樽酒簋貳，用缶，納約自牖」
  * 序卦：補「動必止之」、旅而無→无、禮儀→禮義、刪「比必有所畜也」的「也」
  * 說卦：潔齊→絜齊、為鱉→為鼈（書影）；駁馬維持「駁」
- v1.6.0 (2026-12-15) 改成底本（武英殿《周易正義》）用字：
  * 恆→恒（全書文字節點；序卦、彖、象、繫辭、卦名…）；恒卦卦辭的卦名加註「一作「恆」」；
    撤回 v1.4.0 繫辭下的「恒→恆」
  * 異文互換（書影確認，預設套用）：大有九四 尫→彭（一作「尫」）、小畜上九 得→德（一作「得」）、
    恒上六 震→振（一作「震」）
  * 新增 --base-chars：其餘「一作」註記改成底本用字（依易學網，尚無書影，共 30 處）
  * 序卦：「受之既濟」補「以」（書影）
  * 繫辭下：慚→慙、殊途→殊塗、德之辨→德之辯、辨是與非→辯是與非 改為預設套用（書影確認）
- v1.5.0 (2026-12-15) 繫辭上依王弼注疏本重排，並依 ctext《周易正義》書影修正用字：
  * 繫辭上：章節重排為注疏本 12 章（天一地二移到第十章、大衍之數與「天數五」對調、
    「子曰：知變化之道者」併入第九章、「自天祐之」移入第十一章…）；有字元數自我檢查，不符就不動
  * 繫辭下：刪朱熹增補的「其遇不同」（書影無）；三材→三才（書影）
  * 說卦：補「為作足」、敷→旉、大涂→大塗（書影）
  * 序卦：而后→而後（書影）；雜卦：小人道消→小人道憂（書影）
  * 睽上九：負涂→負塗（書影）
  * 撤回：--wangbi-chars 的「牀→床」（剝、巽）。書影剝初六、六二經文與小象都作「牀」
- v1.4.0 (2026-12-14) 繫辭傳用字修正（依 ctext《周易正義》書影與易學網）：
  * 預設套用的錯字：繫辭上 相荡→相盪、遂成天下之文→天地之文、聦明→聰明、補「繫辭焉以盡其言」的「焉」；
    繫辭下 見耶→見邪、履校→屨校、不利近者→不利遠者、其要無咎→无咎、恒→恆、不没→不設
  * --wangbi-chars 追加（易學網註明的注疏本寫法）：斲→斵、槨→椁、陰卦偶→耦、殊途→殊塗、慚→慙，
    以及辨／辯四處（辯物正言、德之辯、以辨義、辯是與非）
  * 觀六二：經文與象傳都改「闚觀」（書影「闚」，音義「本亦作窺」）
- v1.3.0 (2026-12-13) 新增選用 --wangbi-chars（依 ctext《周易》全文搜尋，經文傳文用字）：
  * 剝、巽：牀 → 床（ctext 搜尋「牀」0 筆、「床」9 筆）
  * 觀六二：窺觀 → 闚觀（象傳「窺觀女貞」維持窺）
  * 豐上六：窺其戶 → 闚其戶（經文與象傳）
  * 姤初六：系于金柅 → 繫于金柅（經文與象傳）
- v1.2.0 (2026-12-12) 依書影（識典嘉靖刻本、ctext 仿宋相台本）新增：
  * 彖傳(檔首) 乾：保合太和 → 保合大和（加註記「一作「太」」）
  * 彖傳(檔首／卦頁) 賁：刪「剛柔交錯，」（書影、易學網皆無）
- v1.1.0 (2026-12-12) 新增彖傳修正：
  * 檔首彖傳頁：乾補「首出庶物，萬國咸寧」、屯「宜尋建侯」→「宜建侯」、離補「亨」、
    困「因而」→「困而」、震刪「不喪匕鬯」、革「已日」→「巳日」（加註記）
  * 各卦頁彖傳對齊檔首版：履刪「利貞」、坎「坎之時用」→「險之時用」、解／革刪「義」、
    革「信也」→「信之」、小過刪多餘的「有」
  * 新增 --unify-chars（預設關閉）：統一用字（無→无、説→說、徵→征、陞→升、撓→橈、掩→揜、
    甁→瓶、百谷→百穀，以及同人／臨／夬／訟彖傳引經處的於→于）
  * 每項修正獨立計數，找不到目標會警告
- v1.0.0 (2026-12-11) 初版：萃卦補起首「亨」；革卦「已日」→「巳日」＋註記

註記沿用維基文庫原有的 variant-text / variant-tooltip 標記（如未濟「國／一作「邦」」）。
可重複執行（已修正者不會重複套用）。

用法：
  python patch_guaci.py 周易_fixed.epub                  # 輸出 周易_fixed_patched.epub
  python patch_guaci.py 周易_fixed.epub out.epub --dry-run
  python patch_guaci.py 周易_fixed.epub --unify-chars    # 另外統一用字
  python patch_guaci.py 周易_fixed.epub --wangbi-chars   # 依 ctext 套用床、闚、繫
"""
import argparse, html, os, re, sys, zipfile
from collections import Counter

VERSION = "1.8.1"
DATE = "2027-01-02"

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


def sub(pat, repl, s, count=0):
    return re.subn(pat, repl, s, count=count)


# ── 卦辭／爻辭 ──
def patch_cui(s):
    pat = re.compile(r"(<b>\s*萃\s*</b>\s*：\s*)(王假有廟)")
    if not pat.search(s):
        return s, 0
    s, about = ensure_style(s)
    return pat.subn(lambda m: m.group(1) + tip("亨", "維基文庫缺，據王弼注本補", about) + "。" + m.group(2), s, count=1)


def patch_ge(s):
    s, about = ensure_style(s)
    return re.subn(r"已日", lambda m: tip("巳", "一作「已」、「己」", about) + "日", s)


# ── 彖傳：檔首彖頁 ──
def t_qian(s):
    return sub(r"(保合[太大]和(?:〈[^〉]*〉)?，乃利貞。)(?!首出庶物)", r"\1首出庶物，萬國咸寧。", s, 1)


def t_taihe(s):
    """乾彖依殿本書影作「保合太（一作「大」）和」。
    來源可能是：<small>〈一作太和〉</small>、純「保合太和／大和」、v1.8.0 以前的「大（一作太）」註記。"""
    pats = [
        r'保合<span\b[^>]*\bvariant-text\b[^>]*>大<span\b[^>]*\bvariant-tooltip\b[^>]*>一作「太」</span></span>和',
        r'保合[太大]和<small\b[^>]*>.*?</small>',
        r'保合[太大]和(?:〈一作[太大]和〉)?',
    ]
    if not any(re.search(p, s, re.S) for p in pats):
        return s, 0
    s, about = ensure_style(s)
    n = 0
    for p in pats:
        s, c = re.subn(p, lambda m: "保合" + tip("太", "一作「大」", about) + "和", s, flags=re.S)
        n += c
    return s, n


def t_bi(s):
    s, c1 = sub("[。，]剛柔交錯，天文也", "，天文也", s)      # 連同前面的標點，改接為「…有攸往，天文也」
    s, c2 = sub("剛柔交錯，天文也", "天文也", s)
    return s, c1 + c2


def t_tun(s):
    return sub("宜尋建侯", "宜建侯", s)


def t_li(s):
    return sub("故，是以", "故亨，是以", s)


def t_kun(s):
    return sub("因而不失其所", "困而不失其所", s)


def t_zhen(s):
    return sub(r"[“「]不喪匕鬯[”」]，", "", s)


def t_ge(s):
    s, about = ensure_style(s)
    return re.subn(r"已日", lambda m: tip("巳", "一作「已」、「己」", about) + "日", s)


# ── 彖傳：各卦頁（對齊檔首版）──
def p_lv(s):    return sub(r"(不咥人，亨)，利貞(。剛中正)", r"\1\2", s)
def p_kan(s):   return sub("坎之時用大矣哉", "險之時用大矣哉", s)
def p_jie(s):   return sub("解之時義大矣哉", "解之時大矣哉", s)
def p_ge2(s):
    s, c1 = sub("革之時義大矣哉", "革之時大矣哉", s)
    s, c2 = sub(r"(革而信)也", r"\1之", s)
    return s, c1 + c2
def p_xg(s):    return sub("有飛鳥之象焉，有飛鳥遺之音", "有飛鳥之象焉，飛鳥遺之音", s)


# ── 選用：統一用字（--unify-chars）──
def w_guan(s):
    return sub("窺觀", "闚觀", s)


def w_feng(s):
    return sub("窺其戶", "闚其戶", s)


def w_gou(s):
    return sub("系于金柅", "繫于金柅", s)


def x_up(s):
    n = 0
    for a, b in [("相荡", "相盪"), ("遂成天下之文", "遂成天地之文"), ("聦明", "聰明"), ("繫辭以盡其言", "繫辭焉以盡其言")]:
        s, c = re.subn(a, b, s)
        n += c
    return s, n


def x_down(s):
    n = 0
    for a, b in [("見耶", "見邪"), ("履校滅趾", "屨校滅趾"), ("不利近者", "不利遠者"), ("其要無咎", "其要无咎"),
                 ("不没", "不設")]:
        s, c = re.subn(a, b, s)
        n += c
    return s, n


def x_down_conf(s):
    n = 0
    for a, b in [("殊途", "殊塗"), ("辭慚", "辭慙"), ("德之辨也", "德之辯也"), ("辨是與非", "辯是與非"),
                 ("斲木", "斵木"), ("棺槨", "棺椁"), ("陰卦偶", "陰卦耦"),
                 ("辨物，正言", "辯物，正言"), ("辨物正言", "辯物正言")]:
        s, c = re.subn(a, b, s)
        n += c
    return s, n


def u_chars(s):
    n = 0
    for a, b in [("無", "无"), ("説", "說"), ("徵", "征"), ("陞", "升"), ("撓", "橈"), ("掩", "揜"),
                 ("甁", "瓶"), ("百谷", "百穀"), ("入於淵", "入于淵"), ("至於八月", "至于八月"),
                 ("同人於野", "同人于野"), ("揚於王庭", "揚于王庭")]:
        s, c = re.subn(a, b, s)
        n += c
    return s, n


# ── 繫辭上：依王弼注疏本重排（12 章）──
RE_HN = re.compile(r"<h([1-6])\b[^>]*>(.*?)</h\1>", re.S)
RE_PN = re.compile(r"<p\b[^>]*>(.*?)</p>", re.S)
RE_TG = re.compile(r"<[^>]+>")
CN = "一二三四五六七八九十"
KUAI = "子曰：「知變化之道者，其知神之所為乎！」"


def _t(inner):
    return re.sub(r"^[「『“\s]+", "", html.unescape(RE_TG.sub("", inner)))


def _tn(x):
    """去標點後的段首文字，比對錨點用（不受標點差異影響）"""
    return re.sub(r"[，、：；。！？「」『』“”]", "", _t(x))


def _cn(n):
    return CN[n - 1] if n <= 10 else "十" + CN[n - 11]


# 要切開的位置（在段落內、該字串之前切）
SPLITS = ["精氣為物，遊魂為變", "顯諸仁，藏諸用", "天數五，地數五", "大衍之數五十，", "是故易有太極"]
# 注疏本每章第一段的開頭
CH_START = ["天尊地卑", "聖人設卦觀象", "彖者言乎象者", "精氣為物", "顯諸仁", "聖人有以見天下之賾",
            "初六", "大衍之數", "子曰：「知變化", "天一地二", "是故易有太極", "子曰：「書不盡言"]


def x_up_order(s):
    heads = [m for m in RE_HN.finditer(s) if re.fullmatch(r"第[一二三四五六七八九十]+章", _t(m.group(2)).strip())]
    if len(heads) != 12:
        return s, 0
    body_start = heads[0].start()
    paras = list(RE_PN.finditer(s, body_start))
    if not paras:
        return s, 0
    body_end = paras[-1].end()
    orig = [m.group(1) for m in paras]
    inner = list(orig)
    ptag = re.match(r"<p\b[^>]*>", paras[0].group(0)).group(0)
    # 1. 依錨點切段
    for a in SPLITS:
        for i, x in enumerate(inner):
            k = x.find(a)
            if k > 0:
                inner[i:i + 1] = [x[:k], x[k:]]
                break
    # 2. 「子曰：知變化之道者」搬到「易有聖人之道四焉」段首；引號補在「尚其占。」後
    for i, x in enumerate(inner):
        if x.rstrip().endswith(KUAI):
            inner[i] = x.rstrip()[: -len(KUAI)]
            break
    else:
        return s, 0
    for i, x in enumerate(inner):
        if _tn(x).startswith("易有聖人之道四焉以言者") and "以卜筮者尚其占。" in x:
            inner[i] = KUAI[:-1] + x.replace("以卜筮者尚其占。", "以卜筮者尚其占。」", 1)
            break
    else:
        return s, 0
    # 3. 重排：「大衍之數」「天數五」放到「天一地二」前面；「天一地二」移到第九章（易有聖人之道…）之後
    def find(prefix):
        r = [i for i, x in enumerate(inner) if _tn(x).startswith(_tn(prefix))]
        return r[0] if len(r) == 1 else None
    a1, a2, a3, a4 = find("天一地二"), find("天數五"), find("大衍之數"), find("乾之策")
    j0, k1 = find("子曰：「知變化"), find("子曰：「夫易，何為者也")
    if None in (a1, a2, a3, a4, j0, k1) or not (a1 < a2 < a3 < a4 < j0 < k1):
        return s, 0
    seq = list(range(len(inner)))
    order = [i for i in seq if i < a1] + [a3, a2, a4] + [i for i in seq if j0 <= i < k1] + [a1] + [i for i in seq if i >= k1]
    if sorted(order) != seq:
        return s, 0
    new = [inner[i] for i in order]
    # 4. 依 CH_START 分章
    op = re.match(r"<h[1-6]\b[^>]*>", heads[0].group(0)).group(0)
    cl = "</h" + heads[0].group(1) + ">"
    out, nxt = [], 0
    for x in new:
        if nxt < 12 and _tn(x).startswith(_tn(CH_START[nxt])):
            nxt += 1
            title = "第" + _cn(nxt) + "章"
            out.append(re.sub(r'\bid="[^"]*"', f'id="{title}"', op) + title + cl)
        if nxt == 0:
            return s, 0
        out.append(ptag + x + "</p>")
    if nxt != 12:
        return s, 0
    # 5. 自我檢查：字元（不含空白）必須與原本完全相同
    def chars(lst):
        return Counter(re.sub(r"\s", "", _t_all("".join(lst))))
    if chars(orig) != chars(new):
        return s, 0
    return s[:body_start] + "\n".join(out) + s[body_end:], 1


def _t_all(x):
    return html.unescape(RE_TG.sub("", x))


def x_down_yu(s):
    return re.subn(r"其遇不同[：:，]?", "", s)


def x_down_cai(s):
    return re.subn("三材", "三才", s)


def x_shuo(s):
    n = 0
    s, c = re.subn(r"為馵足([，、])為的顙", r"為馵足\1為作足\1為的顙", s); n += c
    s, c = re.subn("為敷", "為旉", s); n += c
    s, c = re.subn("大涂", "大塗", s); n += c
    s, c = re.subn("萬物之潔齊也", "萬物之絜齊也", s); n += c
    s, c = re.subn("為鱉", "為鼈", s); n += c
    return s, n


def x_xu(s):
    return re.subn("而后", "而後", s)


def x_za(s):
    return re.subn(r"(君子道長，小人道)消(也)", r"\1憂\2", s, count=1)


def p_kui(s):
    return re.subn("見豕負涂", "見豕負塗", s)


def _node_sub(s, pairs):
    """只改文字節點（> … <），不動標籤與屬性；回傳 (新字串, 取代次數)。"""
    n = [0]

    def f(m):
        t = m.group(1)
        for x, y in pairs:
            c = t.count(x)
            if c:
                t = t.replace(x, y)
                n[0] += c
        return ">" + t + "<"
    return re.sub(r">([^<>]*)<", f, s), n[0]


def p_feng_di(s):
    """豐上六：簡體「觌」→「覿」（書影作覿）"""
    return _node_sub(s, [("觌", "覿")])


def p_dachu(s):
    """大畜九三：書影作「利艱貞曰閑輿衛」，無「吉」，「曰」非「日」"""
    return _node_sub(s, [("利艱貞，吉。日閑輿衛", "利艱貞。曰閑輿衛")])


def p_huan(s):
    """渙初六：書影作「用拯馬壯吉」，無「悔亡」"""
    return _node_sub(s, [("用拯馬壯，吉，悔亡", "用拯馬壯，吉")])


def p_qian_yan(s):
    """乾文言九三：書影作「可與幾也」，無「言」；「校詁版」(另一版本) 之後不動"""
    k = s.find("校詁版")
    head, tail = (s, "") if k < 0 else (s[:k], s[k:])
    head, n = _node_sub(head, [("可與言幾也", "可與幾也")])
    return head + tail, n


def p_kun_xiang(s):
    """困九二：書影作「利用享祀」（維基作「亨」）"""
    return _node_sub(s, [("利用亨祀", "利用享祀")])


def p_bo_daxiang(s):
    """剝大象：書影作「山附於地」"""
    return _node_sub(s, [("山附地上", "山附於地")])


def p_qian_hu(s):
    """乾文言：書影作「大哉乾乎」；「校詁版」之後不動"""
    k = s.find("校詁版")
    head, tail = (s, "") if k < 0 else (s[:k], s[k:])
    head, n = _node_sub(head, [("大哉乾元，剛健中正", "大哉乾乎，剛健中正")])
    return head + tail, n


def p_meng(s):
    """蒙上九小象：書影作「利用禦寇」"""
    return _node_sub(s, [("利禦寇，上下順也", "利用禦寇，上下順也")])


def p_jie2(s):
    """節九二小象：書影作「不出門庭凶，失時極也」"""
    return _node_sub(s, [("不出門庭，失時極也", "不出門庭凶，失時極也")])


def p_jie_chou(s):
    """解六三小象：書影作「亦可醜也」"""
    return _node_sub(s, [("亦可丑也", "亦可醜也")])


def p_jian_qun(s):
    """漸九三小象：書影作「離羣醜也」"""
    return _node_sub(s, [("離群丑也", "離羣醜也")])


def p_kui_qun(s):
    """睽上九小象：書影作「羣疑亡也」"""
    return _node_sub(s, [("群疑亡也", "羣疑亡也")])


def p_huan_qun(s):
    """渙六四：書影作「渙其羣」（經文與小象）"""
    return _node_sub(s, [("渙其群，元吉。渙有丘", "渙其羣，元吉。渙有丘"), ("渙其群，元吉；光大也", "渙其羣，元吉；光大也")])


def p_dayou_xiang(s):
    """大有上九、損六五小象：書影作「自天祐也」「自上祐也」"""
    return _node_sub(s, [("自天佑也", "自天祐也"), ("自上佑也", "自上祐也")])


def p_guai_xiang(s):
    """夬九二小象：書影作「有戎勿恤，得中道也」"""
    return _node_sub(s, [("莫夜有戎，得中道也", "有戎勿恤，得中道也")])


def p_fu_xiang(s):
    """復初九小象：書影作「以脩身也」"""
    return _node_sub(s, [("以修身也", "以脩身也")])


def p_dayou4_xiang(s):
    """大有九四小象：書影作「明辯晢也」"""
    return _node_sub(s, [("明辨晰也", "明辯晢也")])


def p_tongren(s):
    """同人九五：書影作「先號咷而後笑」（維基作「啕」）"""
    return _node_sub(s, [("先號啕", "先號咷")])


def _glyph(old, new, before, after):
    """把 before+old+after 的 old 換成書影字 new，並加「一作」註記"""
    def fn(s):
        pat = re.compile(re.escape(before) + old + re.escape(after))
        if not pat.search(s):
            return s, 0
        s, about = ensure_style(s)
        return pat.subn(lambda m: before + tip(new, "一作「" + old + "」", about) + after, s)
    return fn


def p_chi(s):
    """噬嗑大象：書影作「勑」"""
    if "明罰敕法" not in s:
        return s, 0
    s, about = ensure_style(s)
    return re.subn("明罰敕法", lambda m: "明罰" + tip("勑", "一作「敕」", about) + "法", s)


def p_jing_weng(s):
    """井九二：書影作「甕敝漏」"""
    return _node_sub(s, [("瓮敝漏", "甕敝漏")])


def p_sui_xi(s):
    """隨 小象：書影作「係小子」「係丈夫」"""
    return _node_sub(s, [("系小子，弗兼與也", "係小子，弗兼與也"), ("系丈夫，志舍下也", "係丈夫，志舍下也")])


def p_guo_yun(s):
    """小過六五小象：書影作「密雲不雨」"""
    return _node_sub(s, [("密云不雨，已上也", "密雲不雨，已上也")])


def p_zhong_huo(s):
    """中孚六三小象：書影作「或鼓或罷」"""
    return _node_sub(s, [("可鼓或罷，位不當也", "或鼓或罷，位不當也")])


def x_down_xia(s):
    """繫辭下：維基連結殘留「周易/夬」→「夬」"""
    return _node_sub(s, [("周易/夬", "夬")])


def p_yuan(s):
    """卦頁小象 愿→願（與小象頁一致）"""
    return _node_sub(s, [("愿", "願")])


def p_kan_ji(s):
    """坎六四小象 济→際（簡體殘留）"""
    return _node_sub(s, [("剛柔济也", "剛柔際也")])


def fix_toc_qian(s):
    """目錄在雜卦之後補上遺漏的乾卦：複製「雜卦」那一筆再改字（NCX 與 EPUB3 nav 皆可）。"""
    if re.search(r'c10_zhou_yi_qian\.xhtml', s):
        return s, 0
    # NCX（假設 navPoint 不巢狀）
    nps = list(re.finditer(r'<navPoint\b.*?</navPoint>', s, re.S))
    if nps:
        idx = next((i for i, m in enumerate(nps) if 'c9_zhou_yi_za_gua.xhtml' in m.group(0)), None)
        if idx is None or nps[idx].group(0).count('<navPoint') != 1:
            return s, 0
        tpl = nps[idx].group(0)
        m_po = re.search(r'playOrder="(\d+)"', tpl)
        po = int(m_po.group(1)) + 1 if m_po else None
        new = re.sub(r'(<text>)[^<]*(</text>)', r'\g<1>乾\g<2>', tpl, count=1)
        new = new.replace('c9_zhou_yi_za_gua.xhtml', 'c10_zhou_yi_qian.xhtml')
        new = re.sub(r'\bid="[^"]*"', 'id="navPoint-qian"', new, count=1)
        if po is not None:
            new = re.sub(r'playOrder="\d+"', f'playOrder="{po}"', new, count=1)
        end = nps[idx].end()
        tail = s[end:]
        if po is not None:
            tail = re.sub(r'playOrder="(\d+)"',
                          lambda mo: f'playOrder="{int(mo.group(1)) + 1}"' if int(mo.group(1)) >= po else mo.group(0), tail)
        return s[:end] + "\n" + new + tail, 1
    # EPUB3 nav.xhtml
    m = re.search(r'<li\b(?:(?!</li>).)*?c9_zhou_yi_za_gua\.xhtml(?:(?!</li>).)*?</li>', s, re.S)
    if m:
        tpl = m.group(0)
        new = tpl.replace('c9_zhou_yi_za_gua.xhtml', 'c10_zhou_yi_qian.xhtml')
        new = re.sub(r'(<a\b[^>]*>)[^<]*(</a>)', r'\g<1>乾\g<2>', new, count=1)
        new = re.sub(r'\s+id="[^"]*"', '', new)
        return s[:m.end()] + "\n" + new + s[m.end():], 1
    return s, 0


# ── 恆→恒、異文互換 ──
def g_heng(s):
    keep = "一作「恆」"
    s = s.replace(keep, "\x00")
    n = [0]

    def f(m):
        n[0] += m.group(1).count("恆")
        return ">" + m.group(1).replace("恆", "恒") + "<"
    s = re.sub(r">([^<>]*)<", f, s)
    return s.replace("\x00", keep), n[0]


def t_heng(s):
    pat = re.compile(r"(<b>\s*)恒(\s*</b>\s*：)")
    if not pat.search(s):
        return s, 0
    s, about = ensure_style(s)
    return pat.subn(lambda m: m.group(1) + tip("恒", "一作「恆」", about) + m.group(2), s, count=1)


def swap(old, oldnote, new, newnote):
    """把「old＋一作「oldnote」」換成「new＋一作「newnote」」（只動註記結構）"""
    pat = re.compile(r'(<span\b[^>]*\bvariant-text\b[^>]*>)' + re.escape(old)
                     + r'(\s*<span\b[^>]*\bvariant-tooltip\b[^>]*>)一作「' + re.escape(oldnote) + r'」')
    return lambda s: pat.subn(lambda m: m.group(1) + new + m.group(2) + "一作「" + newnote + "」", s)


def x_xu_conf(s):
    n = 0
    for a, b in [("終動，止之", "終動，動必止之"), ("旅而無所容", "旅而无所容"),
                 ("禮儀有所錯", "禮義有所錯"), ("比必有所畜也", "比必有所畜")]:
        s, c = re.subn(a, b, s)
        n += c
    return s, n


def x_xu_yi(s):
    return re.subn(r"受之((?:<[^>]+>)*既濟)", r"受之以\1", s)


# 書影全部確認（預設套用）
SWAP_CONF = [
    ("大有", "尫", "彭", "彭", "尫"), ("小畜", "得", "德", "德", "得"), ("恒", "震", "振", "振", "震"),
    ("大有", "轝", "車", "車", "轝"), ("大有", "佑", "右", "祐", "佑、右"),
    ("大壯", "轝", "輿", "輿", "轝"), ("大壯", "腹", "輹", "輹", "腹"),
    ("小畜", "車", "輿", "輿", "車"), ("小畜", "輹", "輻", "輻", "輹"),
    ("大畜", "告", "牿", "牿", "告"), ("睽", "𧤊", "掣", "掣", "𧤊"),
    ("中孚", "既", "几、幾", "幾", "既、几"), ("損", "祀", "已", "已", "祀"),
    ("同人", "庸", "墉", "墉", "庸"), ("離", "差", "嗟", "嗟", "差"),
    ("噬嗑", "昔", "臘", "腊", "昔、臘"), ("鼎", "刑", "形", "形", "刑"),
    ("升", "享", "亨", "亨", "享"), ("困", "荼荼", "徐徐", "徐徐", "荼荼"),
    ("困", "轝", "車", "車", "轝"), ("解", "惟", "維", "維", "惟"),
    ("習坎", "禔", "祗", "祗", "禔、祇"),
    ("習坎", "尊酒簋，貳用缶。内約自牖", "樽酒簋貳，用缶，納約自牖", "樽酒簋貳，用缶，納約自牖", "尊酒簋，貳用缶。内約自牖"),
    ("旅", "僮", "童", "童", "僮"), ("艮", "裂", "列", "列", "裂"), ("艮", "閽", "薰", "薰", "閽"),
    ("艮", "孚", "序", "序", "孚"), ("否", "包", "苞", "苞", "包"), ("萃", "資", "咨", "咨", "資"),
    ("晉", "矢", "失", "失", "矢"), ("豫", "戠", "簪", "簪", "戠"), ("比", "敺", "驅", "驅", "敺"),
    ("剝", "德車", "得輿", "得輿", "德車"),
]
SWAP_BASE = []  # 已全部確認，併入 SWAP_CONF

SIG_XU = re.compile(r"(?s)^(?=.*天尊地卑)(?=.*大衍之數)")                    # 繫辭上
SIG_XD = re.compile(r"(?s)^(?=.*八卦成列)(?=.*憧憧往來)")                     # 繫辭下
SIG_TUAN = re.compile(r"(?s)^(?=.*大哉乾元)(?=.*湯武革命)")        # 檔首彖頁
SIG_SG = re.compile(r"(?s)^(?=.*天地定位，山澤通氣)(?=.*帝出乎震)")                  # 說卦
SIG_XUG = re.compile(r"(?s)^(?=.*盈天地之間者，唯萬物)(?=.*夫婦之道，不可以不久也)")  # 序卦
SIG_ZA = re.compile(r"(?s)^(?=.*或與或求)(?=.*君子道長)")                           # 雜卦
def _b(name): return re.compile(r"<b>\s*" + name + r"\s*</b>\s*：")

# (名稱, 判斷頁面的簽名, 修正函式, 是否選用)
PATCHES = [
    ("萃：補起首「亨」", _b("萃"), patch_cui, ""),
    ("革：已日→巳日＋註記（卦頁）", _b("革"), patch_ge, ""),
    ("彖傳(檔首) 乾：補「首出庶物，萬國咸寧」", SIG_TUAN, t_qian, ""),
    ("彖傳 乾：保合太和＋註記「一作大」（書影）", re.compile("保合"), t_taihe, ""),
    ("豐上六：觌→覿（書影；簡體殘留）", re.compile("觌"), p_feng_di, ""),
    ("大畜九三：吉日→曰（書影）", _b("大畜"), p_dachu, ""),
    ("渙初六：刪「悔亡」（書影）", _b("渙"), p_huan, ""),
    ("乾文言九三：刪「言」（書影）", re.compile("可與言幾也"), p_qian_yan, ""),
    ("繫辭下：周易/夬→夬（書影）", SIG_XD, x_down_xia, ""),
    ("卦頁小象：愿→願", re.compile("愿"), p_yuan, ""),
    ("坎六四小象：济→際", _b("習坎"), p_kan_ji, ""),
    ("困九二：亨祀→享祀（書影）", re.compile("利用亨祀"), p_kun_xiang, ""),
    ("剝大象：山附地上→山附於地（書影）", re.compile("山附地上"), p_bo_daxiang, ""),
    ("乾文言：大哉乾元→大哉乾乎（書影）", re.compile("大哉乾元，剛健中正"), p_qian_hu, ""),
    ("蒙上九小象：利禦寇→利用禦寇（書影）", re.compile("利禦寇，上下順也"), p_meng, ""),
    ("節九二小象：補「凶」（書影）", re.compile("不出門庭，失時極也"), p_jie2, ""),
    ("解六三小象：丑→醜（書影）", re.compile("亦可丑也"), p_jie_chou, ""),
    ("漸九三小象：離群丑→離羣醜（書影）", re.compile("離群丑也"), p_jian_qun, ""),
    ("睽上九小象：群→羣（書影）", re.compile("群疑亡也"), p_kui_qun, ""),
    ("渙六四經文與小象：群→羣（書影）", re.compile("渙其群，元吉。渙有丘|渙其群，元吉；光大也"), p_huan_qun, ""),
    ("大有上九、損六五小象：佑→祐（書影）", re.compile("自天佑也|自上佑也"), p_dayou_xiang, ""),
    ("夬九二小象：莫夜有戎→有戎勿恤（書影）", re.compile("莫夜有戎，得中道也"), p_guai_xiang, ""),
    ("復初九小象：修身→脩身（書影）", re.compile("以修身也"), p_fu_xiang, ""),
    ("大有九四小象：明辨晰→明辯晢（書影）", re.compile("明辨晰也"), p_dayou4_xiang, ""),
    ("同人九五：啕→咷（書影）", re.compile("先號啕"), p_tongren, ""),
    ("噬嗑大象：敕→勑＋註記（書影）", re.compile("明罰敕法"), p_chi, ""),
    ("乾大象：強→强（書影）", re.compile("自強不息"), _glyph("強", "强", "自", "不息"), ""),
    ("大畜九三：衛→衞（書影）", re.compile("閑輿衛"), _glyph("衛", "衞", "閑輿", ""), ""),
    ("離九三：耋→耊（書影）", re.compile("大耋"), _glyph("耋", "耊", "大", ""), ""),
    ("井九二：瓮→甕（書影）", re.compile("瓮敝漏"), p_jing_weng, ""),
    ("隨小象：系→係（書影）", re.compile("系小子，弗兼與也|系丈夫，志舍下也"), p_sui_xi, ""),
    ("小過六五小象：云→雲（書影）", re.compile("密云不雨，已上也"), p_guo_yun, ""),
    ("中孚六三小象：可鼓→或鼓（書影）", re.compile("可鼓或罷，位不當也"), p_zhong_huo, ""),
    ("目錄：雜卦後補乾卦", re.compile(r"c9_zhou_yi_za_gua"), fix_toc_qian, ""),
    ("彖傳(檔首) 賁：刪「剛柔交錯」", SIG_TUAN, t_bi, ""),
    ("彖傳(檔首) 屯：宜尋建侯→宜建侯", SIG_TUAN, t_tun, ""),
    ("彖傳(檔首) 離：補「亨」", SIG_TUAN, t_li, ""),
    ("彖傳(檔首) 困：因而→困而", SIG_TUAN, t_kun, ""),
    ("彖傳(檔首) 震：刪「不喪匕鬯」", SIG_TUAN, t_zhen, ""),
    ("彖傳(檔首) 革：已日→巳日＋註記", SIG_TUAN, t_ge, ""),
    ("彖傳(卦頁) 履：刪「利貞」", re.compile(r"(?s)^(?=.*<b>\s*履\s*</b>)(?=.*是以履虎尾)"), p_lv, ""),
    ("彖傳(卦頁) 坎：坎之時用→險之時用", _b("習坎"), p_kan, ""),
    ("彖傳(卦頁) 解：刪「義」", _b("解"), p_jie, ""),
    ("彖傳(卦頁) 革：刪「義」、信也→信之", _b("革"), p_ge2, ""),
    ("彖傳(卦頁) 小過：刪多餘「有」", _b("小過"), p_xg, ""),
    ("彖傳(卦頁) 賁：刪「剛柔交錯」", _b("賁"), t_bi, ""),
    ("選用：統一用字（檔首彖頁）", SIG_TUAN, u_chars, "unify"),
    ("繫辭上：荡→盪、天地之文、聰明、補焉", SIG_XU, x_up, ""),
    ("繫辭下：邪、屨校、遠者、无咎、恆、設", SIG_XD, x_down, ""),
    ("繫辭上：依王弼注疏本重排為 12 章", SIG_XU, x_up_order, ""),
    ("繫辭下：刪朱熹增補「其遇不同」", SIG_XD, x_down_yu, ""),
    ("繫辭下：三材→三才（書影）", SIG_XD, x_down_cai, ""),
    ("說卦：補「為作足」、敷→旉、大涂→大塗、絜齊、鼈（書影）", SIG_SG, x_shuo, ""),
    ("序卦：而后→而後（書影）", SIG_XUG, x_xu, ""),
    ("雜卦：小人道消→小人道憂（書影）", SIG_ZA, x_za, ""),
    ("睽上九：負涂→負塗（書影）", _b("睽"), p_kui, ""),
    ("全書：恆→恒", re.compile(""), g_heng, ""),
    ("恒卦卦辭：卦名加註「一作「恆」」", _b("恒"), t_heng, ""),
    ("序卦：受之既濟→受之以既濟（書影）", SIG_XUG, x_xu_yi, ""),
    ("序卦：動必止之、无所容、禮義、刪也（書影）", SIG_XUG, x_xu_conf, ""),
    ("繫辭下：殊塗、慙、德之辯、辯是與非（書影）", SIG_XD, x_down_conf, ""),
    ("選用 觀六二：窺觀→闚觀（經文與象傳）", _b("觀"), w_guan, "wangbi"),
    ("選用 豐上六：窺其戶→闚其戶", _b("豐"), w_feng, "wangbi"),
    ("選用 姤初六：系于→繫于", _b("姤"), w_gou, "wangbi"),
]


# ── v1.8.0：依殿本書影（「校詁版」之後不動）──
def _before_jiao(pairs):
    def fn(s):
        k = s.find("校詁版")
        head, tail = (s, "") if k < 0 else (s[:k], s[k:])
        head, n = _node_sub(head, pairs)
        return head + tail, n
    return fn


# (名稱, 頁面簽名；None 表示以要取代的字串為簽名, [(原, 改), …])
V18 = [
    ("繫辭下：蒺蔾→蒺藜", SIG_XD, [("據于蒺蔾", "據于蒺藜")]),
    ("困小象(卦頁)：蒺藜→蒺蔾", None, [("蒺藜，乘剛也", "蒺蔾，乘剛也")]),
    ("困彖(卦頁)：掩→揜", None, [("剛掩也", "剛揜也")]),
    ("序卦：穉→稺", SIG_XUG, [("穉", "稺")]),
    ("坤卦頁文言：辨→辯", None, [("由辨之不早辨也", "由辯之不早辯也")]),
    ("明夷大象：蒞→莅", None, [("以蒞眾", "以莅眾")]),
    ("履大象：辨→辯", None, [("以辨上下", "以辯上下")]),
    ("震大象：修→脩", None, [("恐懼修省", "恐懼脩省")]),
    ("蹇大象：修→脩", None, [("反身修德", "反身脩德")]),
    ("同人爻辭：無→无", None, [("同人于門，無咎", "同人于門，无咎"), ("同人于郊，無悔", "同人于郊，无悔")]),
    ("謙彖：逾→踰", None, [("不可逾", "不可踰")]),
    ("賁六五：於→于", None, [("賁於丘園", "賁于丘園")]),
    ("无妄彖：佑→祐", None, [("天命不佑", "天命不祐")]),
    ("恒彖(卦頁)：于→於", None, [("久于其道", "久於其道")]),
    ("夬大象：于→於", None, [("澤上于天", "澤上於天")]),
    ("萃大象：于→於", None, [("澤上于地", "澤上於地")]),
    ("豐彖(卦頁)：于→於", None, [("況于人乎", "況於人乎"), ("況于鬼神乎", "況於鬼神乎")]),
    ("井九五：冽→洌", None, [("井冽，寒泉", "井洌，寒泉")]),
    ("序卦：終遯、終難補「以」", SIG_XUG, [("物不可終遯", "物不可以終遯"), ("物不可終難", "物不可以終難")]),
    # v1.8.1
    ("繫辭上：如響→如嚮", SIG_XU, [("如響", "如嚮")]),
    ("繫辭上：與此哉→與於此哉", SIG_XU, [("其孰能與此哉", "其孰能與於此哉")]),
    ("繫辭下：不可揜→不可掩", SIG_XD, [("不可揜", "不可掩")]),
]


_SIG = {"恒": re.compile("第三十二卦"),
        "同人": re.compile(r"<b>\s*同人\s*</b>"),
        "否": re.compile(r"<b>\s*否\s*</b>")}
for _nm, _o, _on, _nw, _nn in SWAP_CONF:
    PATCHES.append((f"異文互換 {_nm}：{_o}→{_nw}（書影）", _SIG.get(_nm) or _b(_nm), swap(_o, _on, _nw, _nn), ""))
for _nm, _sig, _pairs in V18:
    PATCHES.append((f"{_nm}（書影）", _sig or re.compile("|".join(re.escape(a) for a, _ in _pairs)),
                    _before_jiao(_pairs), ""))
PATCHES.append(("履上九：考詳→考祥＋註記（書影）", re.compile("視履考詳"), _glyph("詳", "祥", "視履考", ""), ""))
# 異體字放最後，前面的規則仍以通行字比對
PATCHES.append(("全書異體字：衆、顚、愼（書影）", re.compile("[眾众顛颠慎]"),
                _before_jiao([("眾", "衆"), ("众", "衆"), ("顛", "顚"), ("颠", "顚"), ("慎", "愼")]), ""))


def main():
    ap = argparse.ArgumentParser(description="套用周易 epub 校勘修正")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--unify-chars", action="store_true", help="另外統一用字（預設關閉）")
    ap.add_argument("--wangbi-chars", action="store_true", help="依 ctext 套用經傳用字：床、闚、繫（預設關閉）")
    a = ap.parse_args()
    dst = a.dst or os.path.splitext(a.src)[0] + "_patched.epub"
    try:
        zin = zipfile.ZipFile(a.src)
    except Exception as e:
        sys.exit(f"無法開啟 epub：{e}")
    active = [p for p in PATCHES if not p[3] or (p[3] == "unify" and a.unify_chars) or (p[3] == "wangbi" and a.wangbi_chars)]
    hits = {p[0]: 0 for p in active}
    out = None if a.dry_run else zipfile.ZipFile(dst, "w")
    names = zin.namelist()
    for n in sorted(names, key=lambda x: (x != "mimetype", names.index(x))):
        data = zin.read(n)
        if n.lower().endswith((".xhtml", ".html", ".ncx")):
            try:
                s = data.decode("utf-8")
                for name, sig, fn, _ in active:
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
