#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tradify_xiaoxiang.py — 維基文庫 epub 《小象》：簡→繁、依書影修正、重建結構、列出與維基不同處

版本：1.3.7
更新日期：2026-12-21

修正指南（changelog）
- v1.3.7 (2026-12-21) 依武英殿本《周易正義》書影：渙六四小象「渙其群元吉」→「渙其羣元吉」（周易正義五 第80頁）；
  姤初六「繫于金柅」（四 第63頁）、巽上九「巽在牀下」（五 第59頁）的依據升級為書影（內容不變）
- v1.3.6 (2026-12-18) 校正表依據由「易學網／各卦頁／同字推定」升級為書影（內容不變）：隨九五（周易正義二 第99頁）、
  大畜六四（三 第31頁）、小過初六（五 第98頁）、既濟上六（五 第111頁）、剝六四（三 第6頁）
- v1.3.5 (2026-12-18) 依武英殿本《周易正義》書影：睽上九小象「群疑亡也」→「羣疑亡也」（周易正義四 第9頁）、
  漸九三小象「離群醜也」→「離羣醜也」（周易正義五 第23頁）；渙六四小象的「群」仍待書影
- v1.3.4 (2026-12-17) 依武英殿本《周易正義》書影（周易正義二 第48頁）：否六二小象「不亂群也」→「不亂羣也」；
  其餘「群」（睽上九、漸九三、渙六四）尚待書影，暫維持
- v1.3.3 (2026-12-15) 底本用字「恒」：簡→繁對照刪掉「恒→恆」，卦序表的「恆」改「恒」（patch_guaci v1.6.0 已把全書恆→恒）
- v1.3.2 (2026-12-15) 依 ctext《周易正義》書影，剝初六、六二小象作「牀」：撤回 v1.2.0 的「床不轉牀」，
  新增 剝（初六、六二、六四）、巽上九 小象 床→牀（六四、巽上九未見書影，依同字推定）
- v1.3.1 (2026-12-14) 以 ctext《周易正義》書影更正（ctext 文字版與原書常有差異，書影優先）：
  * 渙九二「得願也」、中孚九二「中心願也」書影作「願」，撤回先前依 ctext 文字改「愿」
  * 觀六二小象書影作「闚觀」（ctext 文字版作「窺觀」）
  * 復初九書影作「以脩身也」；井六四書影作「修井也」；明夷九三書影作「乃大得也」（維持）
  * 待查清單清空
- v1.3.0 (2026-12-13) 以專案內《易學網-自製易經64卦.txt》（2011 年版）逐爻交叉核對後新增：
  * 隨九五「孚于嘉吉」、大畜六四「六四元吉」、小過初六「飛鳥以凶」（原誤倒為「鳥飛」）、
    既濟上六「濡其首厲」、困六三「蒺蔾」；各處另加已轉換過的寫法，重跑也能修
  * 待查改為：復初九與井六四脩／修、明夷九三大得／得大、觀六二窺／闚、渙與中孚愿／願
  * 說明：--ref 參照檔小象傳.xhtml 其實是 Grok 校正、再經 DeepSeek 與 Gemini 核對的版本，不是易學網
- v1.2.1 (2026-12-13) 依 ctext《周易正義》書影：離上九小象只有「王用出征，以正邦也」（「獲匪其醜，大有功也」是王弼注，刪除）；
  大壯九四「羸」、咸九五「志末也」已由書影確認，移出待查
- v1.2.0 (2026-12-13) 依識典與 ctext《周易》／《周易正義》書影與全文搜尋：
  * 補缺句：小畜上九「君子征凶，有所疑也」、同人九三「三歲不興，安行也」
  * 噬嗑九四「得當也」改「未光也」；大有九四「明辯晢也」；革六二維持「巳日」；訟六三「從上吉」、師上六「小人勿用」改為書影依據
  * 床不再轉「牀」（ctext 搜尋「牀」0 筆、「床」9 筆）；乾九三維持「反復」（「反覆」0 筆）
  * 豐上六小象「闚其戶」；觀六二小象維持「窺觀」；姤初六小象「繫于金柅」；渙九二、中孚九二「愿」
  * 醜、机、窺／闚的取捨已有 ctext 佐證，移除 --variants 選項
- v1.1.0 (2026-12-13)
  * 清除沒有對應開引號的「」」與結尾多餘的、；遯九四補引號
  * 新增結構修復：把夾在正文的「九四《象》曰：」「六二《象》曰：」拆回條目；歸妹六三去掉「《象》曰：」；
    晉卦底下的「明夷」補成獨立卦；遯的標題 id 由 zhu 改為 dun；每卦條數驗證（乾坤 7、其餘 6）
  * 簡→繁補字：渐→漸、云→雲
  * 依 ctext《周易正義》與識典嘉靖刻本書影新增校正：坤六三「以時發也」、革九四「改命之吉」、
    師六四「左次无咎」、大壯九三「君子罔也」、比九五與巽九五「位正中也」、益九五「勿問之矣」、
    旅九三「亦以傷矣」，以及訟九二「不克訟」、訟六三「從上吉」、師上六「小人勿用」
  * 校正表改為「依卦限定」，避免誤改別卦同字；每筆校正都有依據說明
  * ASCII 引號、多餘空白、「。.」等雜訊清除；全形標點統一
  * 輸出「與維基不同處」報告（純簡繁轉換以外的修改）、「待查」清單
  * 新增 --ref：與你自製的《小象傳.xhtml》逐條比對
- v1.0.0 (2026-12-12) 初版：逐字簡→繁、錯字校正、標點轉全形

用法：
  python tradify_xiaoxiang.py 周易_fixed.epub --dry-run
  python tradify_xiaoxiang.py 周易_fixed.epub                         # 輸出 周易_fixed_trad.epub
  python tradify_xiaoxiang.py 周易_fixed.epub --ref 小象傳.xhtml        # 另輸出與參照檔的差異
"""
import argparse, csv, difflib, html, os, re, sys, zipfile
from collections import Counter

VERSION = "1.3.7"
DATE = "2026-12-21"

# ── 一、簡→繁對照（只含《小象》實際用字；不用通用轉換，避免 干→乾、于→於 誤轉）──
_PAIRS = ("潜潛 龙龍 阳陽 见見 终終 复復 跃躍 渊淵 进進 飞飛 为為 坚堅 阴陰 驯馴 动動 习習 贞貞 时時 从從 "
 "黄黃 战戰 穷窮 虽雖 贵貴 贱賤 难難 刚剛 涟漣 长長 顺順 独獨 远遠 实實 灾災 败敗 听聽 来來 当當 讼訟 "
 "辩辯 归歸 窜竄 旧舊 师師 宠寵 锡錫 怀懷 万萬 舆輿 帅帥 乱亂 内內 伤傷 贤賢 显顯 诫誡 义義 牵牽 挛攣 处處 "
 "愿願 视視 与與 厉厲 庆慶 际際 则則 倾傾 门門 谁誰 载載 积積 发發 备備 谦謙 鸣鳴 违違 国國 随隨 获獲 系係 "
 "蛊蠱 誉譽 临臨 忧憂 谓謂 观觀 丑醜 宾賓 屦屨 灭滅 肤膚 艰艱 聪聰 车車 须須 兴興 贲賁 剥剝 宫宮 庐廬 "
 "频頻 药藥 试試 说說 颐頤 类類 颠顛 过過 栋棟 桡橈 辅輔 杨楊 华華 妇婦 贰貳 岁歲 错錯 颊頰 惫憊 壮壯 决決 "
 "赢羸 丧喪 详詳 晋晉 兹茲 众眾 维維 后後 闲閑 变變 爱愛 恶惡 连連 硕碩 负負 损損 问問 辞辭 击擊 胜勝 闻聞 "
 "号號 鱼魚 陨隕 虚虛 阶階 据據 鲋鮒 恻惻 巩鞏 铉鉉 哑啞 苏蘇 邻鄰 诸諸 饮飲 饱飽 御禦 仪儀 户戶 阒闃 琐瑣 "
 "仆僕 资資 纷紛 兑兌 涣渙 极極 罢罷 马馬 绝絕 轮輪 东東 杀殺 济濟 晖暉 节節 离離 丰豐 鸟鳥 敌敵 执執 "
 "赍齎 馆館 阙闕 干幹 渐漸 云雲")
MAP = {p[0]: p[1:] for p in _PAIRS.split()}

ORDER = ("乾 坤 屯 蒙 需 訟 師 比 小畜 履 泰 否 同人 大有 謙 豫 隨 蠱 臨 觀 噬嗑 賁 剝 復 无妄 大畜 頤 大過 坎 離 "
         "咸 恒 遯 大壯 晉 明夷 家人 睽 蹇 解 損 益 夬 姤 萃 升 困 井 革 鼎 震 艮 漸 歸妹 豐 旅 巽 兌 渙 節 中孚 小過 既濟 未濟").split()
YAO = ["初", "二", "三", "四", "五", "上"]

# ── 二、校正表：(卦, 原, 改, 依據)；只在該卦的條目內套用 ──
_E = "ctext《周易正義》書影"; _S = "識典嘉靖刻本書影"; _P = "各卦頁繁體「象曰」"; _J = "對照經文"
FIXES = [
    ("坤", "以時成也", "以時發也", _E + "（六三）"),
    ("訟", "不可訟", "不克訟", _P + "、" + _J + "（九二）"),
    ("訟", "以上「吉」", "從上「吉」", _E + "（六三）"),
    ("師", "「師左次」", "「左次无咎」", _E + "（六四）"),
    ("師", "小人物用", "小人勿用", _E + "（上六）"),
    ("比", "「外比」于賢", "「外比」於賢", _S + "（六四）"),
    ("比", "位中也", "位正中也", _S + "（九五）"),
    ("履", "喹人", "咥人", _P + "（六三）"), ("履", "想想", "愬愬", _P + "（九四）"), ("履", "央履", "夬履", _P + "（九五）"),
    ("大有", "明辯皙也", "明辯晢也", _E + "（九四）"),
    ("謙", "老謙", "勞謙", _P + "（九三）"), ("謙", "利執謙", "利撝謙", _P + "（六四）"), ("謙", "志伟得", "志未得", _P + "（上六）"),
    ("家人", "嗝嗝", "嗃嗃", _P + "（九三）"),
    ("損", "打得志", "大得志", _P + "（上九）"), ("益", "打得志", "大得志", _P + "（九五）"),
    ("益", "勿問之也", "勿問之矣", _S + "（九五）"),
    ("夬", "夫夫", "夬夬", _P + "（九三）"), ("姤", "金坭", "金柅", _P + "（初六）"), ("萃", "涕漠", "涕洟", _P + "（上六）"),
    ("臨", "威臨", "咸臨", _P + "（初九）"), ("觀", "闕觀", "闚觀", _E + "（六二）：音義「闚，本亦作窺」"), ("觀", "窺觀", "闚觀", _E + "（六二）：已轉換過的寫法"),
    ("復", "以修身也", "以脩身也", _E + "（初九）"), ("豐", "闕其戶", "闚其戶", "ctext《周易》象傳（上六）"),
    ("无妄", "不耕獲", "不耕穫", _P + "（六二）"), ("大畜", "說複", "說輹", _P + "（九二）"),
    ("坎", "習坎人坎", "習坎入坎", _P + "（初六）"),
    ("困", "剝刖", "劓刖", _P + "（九五）"), ("困", "葛矗", "葛藟", _P + "（上六）"),
    ("困", "人于幽谷", "入于幽谷", _P + "（初六）"), ("困", "人于其宮", "入于其宮", _P + "（六三）"),
    ("震", "震來就就", "震來虩虩", _P + "（初九）"), ("鼎", "覆公館", "覆公餗", _P + "（九四）"),
    ("漸", "飲食行行", "飲食衎衎", _P + "（六二）"), ("井", "井卺", "井甃", _P + "（六四）"),
    ("晉", "跖鼠", "鼫鼠", _P + "（九四）"), ("睽", "奥曳", "輿曳", _P + "（六三）"),
    ("明夷", "人于左腹", "入于左腹", _P + "（六四）"), ("明夷", "後人于地", "後入于地", _P + "（上六）"),
    ("遯", "遜尾", "遯尾", _P), ("遯", "係遜", "係遯", _P), ("遯", "好遜", "好遯", _P),
    ("遯", "嘉遜", "嘉遯", _P), ("遯", "肥逐", "肥遯", _P),
    ("遯", "「君子好遯，小人否也", "「君子好遯」，小人否也", "補漏掉的引號（九四）"),
    ("蠱", "千父用譽", "幹父用譽", _P + "（六五）"),
    ("咸", "咸其胸", "咸其脢", _J + "（九五）"), ("咸", "志未也", "志末也", _E + "（九五）；參照檔作「未」"),
    ("艮", "「熏心」", "「薰心」", _P + "（九三）"),
    ("革", "「改革」之「吉」", "「改命」之「吉」", _E + "（九四）"),
    ("大壯", "君子用罔", "君子罔", _E + "（九三）"),
    ("巽", "位中正也", "位正中也", _E + "（九五）"),
    ("旅", "亦以傷也", "亦以傷矣", _S + "（九三）"),
    ("隨", "「孚于嘉」，位正中也", "「孚于嘉吉」，位正中也", _E + "（九五）：書影作「孚于嘉吉」（周易正義二 第99頁）"),
    ("大畜", "「童牛之牿」，有喜也", "「六四元吉」，有喜也", _E + "（六四）：書影作「六四元吉」（周易正義三 第31頁）"),
    ("小過", "「鳥飛以凶」", "「飛鳥以凶」", _E + "（初六）：書影作「飛鳥以凶」（周易正義五 第98頁）；原文顛倒"),
    ("既濟", "「濡其首」，何可久也", "「濡其首厲」，何可久也", _E + "（上六）：書影作「濡其首厲」（周易正義五 第111頁）"),
    ("困", "蒺藜", "蒺蔾", "對照本 epub 經文與繫辭用字（六三）"),
    ("大有", "明辨晰也", "明辯晢也", _E + "（九四）：已轉換過的寫法"),
    ("大有", "明辯皙也", "明辯晢也", _E + "（九四）"),
    ("豐", "窺其戶", "闚其戶", "ctext《周易》象傳（上六）：已轉換過的寫法"),
    ("離", "「獲匪其醜」，大有功也。", "", _E + "（上九）：這句是王弼注，不是小象，刪除"),
    ("噬嗑", "「利艱貞吉」，得當也", "「利艱貞吉」，未光也", _S + "（九四）"),
    ("小畜", "積「載」也。", "積「載」也。「君子征凶」，有所疑也。", _S + "（上九）：補缺句"),
    ("同人", "敵剛也。", "敵剛也。「三歲不興」，安行也。", _E + "、" + _S + "（九三）：補缺句"),
    ("姤", "「係于金柅」", "「繫于金柅」", _E + "（初六）：書影作「繫于金柅」（周易正義四 第63頁）"),
    ("剝", "剝床以足", "剝牀以足", _E + "（初六）"),
    ("剝", "剝床以辨", "剝牀以辨", _E + "（六二）"),
    ("剝", "剝床以膚", "剝牀以膚", _E + "（六四）：書影作「牀」（周易正義三 第6頁）"),
    ("巽", "巽在床下", "巽在牀下", _E + "（上九）：書影作「牀」（周易正義五 第59頁）"),
    ("渙", "渙其群元吉", "渙其羣元吉", _E + "（六四）：書影作「羣」（周易正義五 第80頁）"),
    ("睽", "群疑亡也", "羣疑亡也", _E + "（上九）：書影作「羣」（周易正義四 第9頁）"),
    ("漸", "離群醜也", "離羣醜也", _E + "（九三）：書影作「羣」（周易正義五 第23頁）"),
    ("否", "不亂群也", "不亂羣也", _E + "（六二）：書影作「羣」（周易正義二 第48頁）"),
]

# 已知「待查」（本腳本不自動改，因為手上的書影沒有涵蓋）
REVIEW = [
    # 目前沒有待查項目；之後有新疑點再加在這裡：(卦, 爻位, 說明)
]

# 已知的異體字配對（只用來在差異報告中標示類型）
VARIANT_PAIRS = {("牀", "床"), ("窺", "闚"), ("机", "機"), ("復", "覆"), ("醜", "丑"), ("係", "繫"), ("愿", "願")}

NODE_FIXES = {"逐": "遯", "明夷卦": "明夷"}
ID_FIXES = {"zhu": "dun"}
ASCII_PUNCT = {",": "，", ":": "：", ";": "；", "?": "？", "!": "！"}
RE_SEC = re.compile(r'<section\b[^>]*data-mw-section-id="(\d+)"[^>]*?(?:/>|>(.*?)</section>)', re.S)
RE_H3 = re.compile(r"<h3\b[^>]*>.*?</h3>", re.S)
RE_ENTRY = re.compile(r"<li\b[^>]*>(.*?)</li>|<p\b[^>]*>(.*?)</p>", re.S)
RE_MARK = re.compile(r"(?:(?:初|上)[六九]|[六九][二三四五])?《象》[曰日][：:]?")
RE_TAGS = re.compile(r"<[^>]+>")


def plain(s):
    return html.unescape(RE_TAGS.sub("", s))


def to_trad(s, counter=None):
    s = re.sub(r"\s+", "", s)
    out = []
    for ch in s:
        t = MAP.get(ch)
        if t:
            if counter is not None:
                counter[ch] += 1
            out.append(t)
        else:
            out.append(ch)
    s = "".join(out)
    for a, b in ASCII_PUNCT.items():
        s = s.replace(a, b)
    return s


def fix_quotes(t, counter):
    out, depth = [], 0
    for ch in t:
        if ch == "「":
            depth += 1; out.append(ch)
        elif ch == "」":
            if depth == 0:
                counter["多餘引號"] += 1          # 沒有對應開引號的「」」
            else:
                depth -= 1; out.append(ch)
        elif ch in '"”“':
            counter["引號"] += 1
            if depth > 0:
                out.append("」"); depth -= 1
        elif ch in "’‘'":
            counter["引號"] += 1
        else:
            out.append(ch)
    t = "".join(out)
    t2 = re.sub(r"。\.+", "。", t).replace(".", "")
    t2 = re.sub(r"[、，]+$", "", t2)
    if t2 != t:
        counter["多餘句點"] += 1
    return t2


def parse_sections(raw, conv):
    """回傳 (前綴, [卦 dict], 後綴)。卦 dict：name, h3, items[(label, text, raw)]"""
    secs = list(RE_SEC.finditer(raw))
    if not secs:
        raise ValueError("找不到 <section>")
    first = next((m for m in secs if m.group(1) != "0"), secs[0])
    prefix = raw[:first.start()]
    suffix = raw[secs[-1].end():]
    hexes, cur, notes = [], None, Counter()
    for m in secs:
        if m.group(1) == "0":
            continue
        body = m.group(2) or ""
        h = RE_H3.search(body)
        if not h:
            continue
        cur = {"h3": h.group(0), "name": to_trad(plain(h.group(0)), conv), "items": []}
        cur["name"] = NODE_FIXES.get(cur["name"], cur["name"])
        hexes.append(cur)
        for e in RE_ENTRY.finditer(body[h.end():]):
            li, p = e.group(1), e.group(2)
            text = to_trad(plain(li if li is not None else p), conv)
            if li is None and NODE_FIXES.get(text, text) in ORDER:        # 夾在正文的卦名（明夷）
                cur = {"h3": None, "name": NODE_FIXES.get(text, text), "items": []}
                hexes.append(cur); notes["補卦標題"] += 1
                continue
            parts = RE_MARK.split(text)
            marks = RE_MARK.findall(text)
            if len(parts) > 1:
                notes["拆出夾帶條目"] += len(marks)
            for i, seg in enumerate(parts):
                if seg.strip():
                    cur["items"].append((marks[i - 1] if i > 0 and marks[i - 1] else "", seg, text if i == 0 else ""))
    return prefix, hexes, suffix, notes


def build_final(hexes, counter, fixrep, adopt=None):
    for hx in hexes:
        name = hx["name"]
        final = []
        for i, (mark, seg, _) in enumerate(hx["items"]):
            t = fix_quotes(seg, counter)
            base = t
            applied = []
            for hn, a, b, why in FIXES:
                if hn == name and a in t:
                    t = t.replace(a, b)
                    applied.append(why)
                    counter["校正"] += 1
                    counter[("fix", hn, a)] += 1
            label = ("用九" if name == "乾" else "用六") if i == 6 and name in ("乾", "坤") else (YAO[i] if i < 6 else str(i + 1))
            final.append(t)
            if applied or mark:
                fixrep.append((name, label, base, t, "；".join(applied) + ("；自夾帶條目拆出" if mark else "")))
        hx["final"] = final


def render(prefix, hexes, suffix):
    out = [prefix]
    for n, hx in enumerate(hexes, 1):
        out.append(f'<section data-mw-section-id="{n}">')
        if hx["h3"]:
            h3 = hx["h3"]
            h3 = re.sub(r">([^<>]+)<", lambda m: ">" + NODE_FIXES.get(to_trad(m.group(1)), to_trad(m.group(1))) + "<", h3)
            for a, b in ID_FIXES.items():
                h3 = h3.replace(f'id="{a}"', f'id="{b}"')
        else:
            h3 = f'<h3 data-mw-wikitext="" id="ming_yi">{hx["name"]}</h3>'
        out.append(h3 + "\n<ol>" + "\n".join("<li>" + html.escape(t, quote=False) + "</li>" for t in hx["final"]) + "</ol>\n</section>")
    out.append(suffix)
    return "".join(out)


def parse_ref(path):
    s = open(path, encoding="utf-8").read()
    res = {}
    for m in RE_SEC.finditer(s):
        body = m.group(2) or ""
        h = RE_H3.search(body)
        if h:
            res[plain(h.group(0)).strip()] = [plain(x).strip() for x in re.findall(r"<li[^>]*>(.*?)</li>", body[h.end():], re.S)]
    return res


def ref_compare(hexes, ref, fixrep=()):
    ev = {(r[0], r[1]): r[4] for r in fixrep}
    rows = []
    for hx in hexes:
        rl = ref.get(hx["name"])
        if rl is None:
            rows.append((hx["name"], "", "", "", "參照檔無此卦")); continue
        for i, t in enumerate(hx["final"]):
            if i >= len(rl):
                rows.append((hx["name"], YAO[i] if i < 6 else str(i + 1), t, "", "參照檔缺此條")); continue
            r = rl[i]
            if t == r:
                continue
            sm = difflib.SequenceMatcher(None, t, r, autojunk=False)
            new, kinds = [], []
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                a, b = t[i1:i2], r[j1:j2]
                if tag == "equal":
                    new.append(a); continue
                if tag == "replace" and len(a) == len(b) == 1 and (a, b) in VARIANT_PAIRS:
                    kinds.append(f"異體字 {a}/{b}")
                    new.append(a)
                elif a.strip("「」，。；：") == "" and b.strip("「」，。；：") == "":
                    kinds.append("標點"); new.append(a)
                else:
                    kinds.append(f"內容 {a or '∅'}→{b or '∅'}"); new.append(a)
            lab = YAO[i] if i < 6 else ("用九" if hx["name"] == "乾" else "用六")
            note = ev.get((hx["name"], lab), "")
            if "書影" in note:
                kinds.append("【已依書影，參照檔不同】")
            rows.append((hx["name"], lab, t, r, "；".join(kinds)))
    return rows


def find_target(z):
    cand = [n for n in z.namelist() if n.lower().endswith((".xhtml", ".html")) and "xiao_xiang" in n.lower()]
    if cand:
        return cand[0]
    for n in z.namelist():
        if n.lower().endswith((".xhtml", ".html")):
            t = z.read(n).decode("utf-8", "replace")
            if "潜龙勿用" in t or "潛龍勿用" in t:
                return n
    return None


def main():
    ap = argparse.ArgumentParser(description="《小象》簡→繁、修正、重建結構")
    ap.add_argument("src", help="epub，或單獨的小象 xhtml")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--ref", help="參照檔（例如你自製的 小象傳.xhtml），逐條比對")
    a = ap.parse_args()
    is_zip = zipfile.is_zipfile(a.src)
    if is_zip:
        zin = zipfile.ZipFile(a.src)
        target = find_target(zin)
        if not target:
            sys.exit("找不到小象檔（檔名含 xiao_xiang，或內容含「潜龙勿用」）")
        raw = zin.read(target).decode("utf-8")
    else:
        target, raw = os.path.basename(a.src), open(a.src, encoding="utf-8").read()
    dst = a.dst or (os.path.splitext(a.src)[0] + ("_trad.epub" if is_zip else "_trad.xhtml"))

    conv, counter, fixrep = Counter(), Counter(), []
    prefix, hexes, suffix, notes = parse_sections(raw, conv)
    build_final(hexes, counter, fixrep)
    refrows = []
    if a.ref:
        refrows = ref_compare(hexes, parse_ref(a.ref), fixrep)

    # 驗證
    bad = []
    for hx in hexes:
        exp = 7 if hx["name"] in ("乾", "坤") else 6
        if len(hx["final"]) != exp:
            bad.append(f'{hx["name"]}（{len(hx["final"])}/{exp}）')
    names = [h["name"] for h in hexes]
    miss = [n for n in ORDER if n not in names]
    left = sorted({c for hx in hexes for t in hx["final"] for c in t if c in MAP})
    unused = [f"{h}「{x}」" for h, x, _, _ in FIXES if counter[("fix", h, x)] == 0]

    print(f"tradify_xiaoxiang v{VERSION} ({DATE})  目標：{target}")
    print(f"  卦數 {len(hexes)}/64；條目 {sum(len(h['final']) for h in hexes)}（應為 386）")
    print(f"  簡→繁 {sum(conv.values())} 字（{len(conv)} 種）；校正 {counter['校正']} 處；引號雜訊 {counter['引號']}；多餘句點 {counter['多餘句點']}")
    print(f"  結構修復：拆出夾帶條目 {notes['拆出夾帶條目']}、補卦標題 {notes['補卦標題']}")
    print("  條數不符：", "、".join(bad) or "無", "｜缺卦：", "、".join(miss) or "無", "｜殘留簡體：", "".join(left) or "無")
    if unused:
        print("  ⚠ 校正表中沒套用到（已正確或找不到）：", "、".join(unused))
    print("  待查（不自動修改）：")
    for h, y, why in REVIEW:
        print(f"    {h}{y}：{why}")
    stem = os.path.splitext(dst)[0]
    with open(stem + "_與維基不同處.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f); w.writerow(["卦", "爻位", "純簡繁轉換結果（維基）", "最終", "依據"]); w.writerows(fixrep)
    print(f"  與維基不同處（簡繁轉換以外）：{len(fixrep)} 筆 → {stem}_與維基不同處.csv")
    if a.ref:
        with open(stem + "_與參照檔差異.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f); w.writerow(["卦", "爻位", "最終", "參照檔", "差異"]); w.writerows(refrows)
        kinds = Counter("異體字" if "異體字" in r[4] else "內容" if "內容" in r[4] else "標點" if "標點" in r[4] else "其他" for r in refrows)
        print(f"  與參照檔差異 {len(refrows)} 條（{dict(kinds)}）→ {stem}_與參照檔差異.csv")
    if a.dry_run:
        return
    new = render(prefix, hexes, suffix)
    if is_zip:
        with zipfile.ZipFile(dst, "w") as out:
            names_ = zin.namelist()
            for n in sorted(names_, key=lambda x: (x != "mimetype", names_.index(x))):
                data = new.encode("utf-8") if n == target else zin.read(n)
                comp = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
                out.writestr(zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time), data, compress_type=comp)
    else:
        open(dst, "w", encoding="utf-8").write(new)
    print("  輸出：", dst)


if __name__ == "__main__":
    main()
