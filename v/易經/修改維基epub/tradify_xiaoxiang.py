#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
tradify_xiaoxiang.py — 將維基文庫 epub 的《小象》(簡體) 轉為繁體經書用字

版本：1.0.0
更新日期：2026-12-12

修正指南（changelog）
- v1.0.0 (2026-12-12) 初版：
  * 逐字簡→繁對照表（僅針對《小象》實際用字，不套通用轉換，避免 干→乾、后→後、于→於 誤轉）
  * 依各卦頁繁體「象曰」逐段比對得出的錯字校正表（想想→愬愬、夬履、遯 等）
  * 只處理文字節點，不動標籤與屬性（href、class、id 不受影響）
  * ASCII 標點（, : "）轉全形；「《象》日」改「《象》曰」
  * 轉換後檢查是否仍有簡體字；有安裝 OpenCC 時再多做一次檢查
  * 校正表中沒套用到的項目會列出，方便人工確認

用法：
  python tradify_xiaoxiang.py 周易_fixed.epub                  # 輸出 周易_fixed_trad.epub
  python tradify_xiaoxiang.py 周易_fixed.epub out.epub --dry-run
  （目標檔自動找檔名含 xiao_xiang 的 xhtml；找不到時用內容特徵「潜龙勿用」判斷）
"""
import argparse, csv, os, re, sys, zipfile
from collections import Counter

VERSION = "1.0.0"
DATE = "2026-12-12"

# ── 一、簡→繁對照（僅《小象》用字；多義字依經書慣例固定一種，個別例外在 FIXES）──
_PAIRS = ("潜潛 龙龍 阳陽 见見 终終 复復 跃躍 渊淵 进進 飞飛 为為 坚堅 阴陰 驯馴 动動 习習 贞貞 时時 从從 "
 "黄黃 战戰 穷窮 虽雖 贵貴 贱賤 难難 刚剛 涟漣 长長 顺順 独獨 远遠 实實 恒恆 灾災 败敗 听聽 来來 当當 讼訟 "
 "辩辯 归歸 窜竄 旧舊 师師 宠寵 锡錫 怀懷 万萬 舆輿 帅帥 乱亂 内內 伤傷 贤賢 显顯 诫誡 义義 牵牽 挛攣 处處 "
 "愿願 视視 与與 厉厲 庆慶 际際 则則 倾傾 门門 谁誰 载載 积積 发發 备備 谦謙 鸣鳴 违違 国國 随隨 获獲 系係 "
 "蛊蠱 誉譽 临臨 忧憂 谓謂 观觀 丑醜 宾賓 屦屨 灭滅 肤膚 艰艱 聪聰 车車 须須 兴興 贲賁 剥剝 床牀 宫宮 庐廬 "
 "频頻 药藥 试試 说說 颐頤 类類 颠顛 过過 栋棟 桡橈 辅輔 杨楊 华華 妇婦 贰貳 岁歲 错錯 颊頰 惫憊 壮壯 决決 "
 "赢羸 丧喪 详詳 晋晉 兹茲 众眾 维維 后後 闲閑 变變 爱愛 恶惡 连連 硕碩 负負 损損 问問 辞辭 击擊 胜勝 闻聞 "
 "号號 鱼魚 陨隕 虚虛 阶階 据據 鲋鮒 恻惻 巩鞏 铉鉉 哑啞 苏蘇 邻鄰 诸諸 饮飲 饱飽 御禦 仪儀 户戶 阒闃 琐瑣 "
 "仆僕 资資 纷紛 兑兌 涣渙 极極 罢罷 马馬 绝絕 轮輪 东東 杀殺 济濟 晖暉 节節 离離 丰豐 鸟鳥 敌敵 执執 "
 "赍齎 馆館 阙闕 干幹 离離 离離")
MAP = {p[0]: p[1:] for p in _PAIRS.split()}

# ── 二、錯字／用字校正（轉成繁體後再套用；依各卦頁繁體「象曰」核對）──
FIXES = [
    ("「外比」于賢", "「外比」於賢", "比六四"), ("「外比」 于賢", "「外比」 於賢", "比六四"), ("外比于賢", "外比於賢", "比六四"),
    ("喹人", "咥人", "履六三"), ("想想", "愬愬", "履九四"), ("央履", "夬履", "履九五"),
    ("辯皙", "辨晰", "大有九四：明辨晰也"), ("老謙", "勞謙", "謙九三"),
    ("利執謙", "利撝謙", "謙六四"), ("志伟得", "志未得", "謙上六"), ("嗝嗝", "嗃嗃", "家人九三"),
    ("打得志", "大得志", "損上九、益九五"), ("夫夫", "夬夬", "夬九三"), ("金坭", "金柅", "姤初六"), ("金 坭", "金柅", "姤初六"),
    ("涕漠", "涕洟", "萃上六"), ("威臨", "咸臨", "臨初九"), ("闕觀", "窺觀", "觀六二"), ("闕其戶", "窺其戶", "豐上六"),
    ("不耕獲", "不耕穫", "无妄六二：穫"), ("說複", "說輹", "大畜九二"),
    ("習坎人坎", "習坎入坎", "坎初六"), ("剝刖", "劓刖", "困九五"), ("葛矗", "葛藟", "困上六"),
    ("震來就就", "震來虩虩", "震初九"), ("覆公館", "覆公餗", "鼎九四"), ("飲食行行", "飲食衎衎", "漸六二"),
    ("井卺", "井甃", "井六四"), ("井 卺", "井甃", "井六四"), ("跖鼠", "鼫鼠", "晉九四"), ("奥曳", "輿曳", "睽六三"),
    ("人于左腹", "入于左腹", "明夷六四"), ("後人于地", "後入于地", "明夷上六"),
    ("人于幽谷", "入于幽谷", "困初六"), ("人于其宮", "入于其宮", "困六三"),
    ("遜尾", "遯尾", "遯初六"), ("係遜", "係遯", "遯九三"), ("好遜", "好遯", "遯九四"),
    ("嘉遜", "嘉遯", "遯九五"), ("肥逐", "肥遯", "遯上九"), ("千父用譽", "幹父用譽", "蠱六五"),
    ("咸其胸", "咸其脢", "咸九五：依經文用字"), ("志未也", "志末也", "咸九五"),
    ("危熏心", "危薰心", "艮九三"), ("「熏心」", "「薰心」", "艮九三"),
    ("《象》日", "《象》曰", "標記文字「日」誤為「曰」"),
]
# 單獨一行／標題的特例（整段文字節點完全相等時才改）
NODE_FIXES = {"逐": "遯", "明夷卦": "明夷"}

ASCII_PUNCT = {",": "，", ":": "：", ";": "；", "?": "？", "!": "！"}
RE_TEXT = re.compile(r"(>)([^<>]+)(<)")


def convert_text(s, stats, fixhits):
    s = NODE_FIXES.get(s.strip(), s) if s.strip() in NODE_FIXES else s
    out = []
    for ch in s:
        t = MAP.get(ch)
        if t:
            stats[ch] += 1
            out.append(t)
        else:
            out.append(ch)
    s = "".join(out)
    for a, b, _ in FIXES:
        if a in s:
            fixhits[a] += s.count(a)
            s = s.replace(a, b)
    for a, b in ASCII_PUNCT.items():
        if a in s:
            stats["punct" + a] += s.count(a)
            s = s.replace(a, b)
    return s


def find_target(z):
    cand = [n for n in z.namelist() if n.lower().endswith((".xhtml", ".html")) and "xiao_xiang" in n.lower()]
    if cand:
        return cand[0]
    for n in z.namelist():
        if n.lower().endswith((".xhtml", ".html")):
            if "潜龙勿用" in z.read(n).decode("utf-8", "replace"):
                return n
    return None


def main():
    ap = argparse.ArgumentParser(description="《小象》簡體→繁體經書用字")
    ap.add_argument("src")
    ap.add_argument("dst", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    dst = a.dst or os.path.splitext(a.src)[0] + "_trad.epub"
    try:
        zin = zipfile.ZipFile(a.src)
    except Exception as e:
        sys.exit(f"無法開啟 epub：{e}")
    target = find_target(zin)
    if not target:
        sys.exit("找不到小象檔（檔名含 xiao_xiang，或內容含「潜龙勿用」）")
    stats, fixhits = Counter(), Counter()
    raw = zin.read(target).decode("utf-8")
    new = RE_TEXT.sub(lambda m: m.group(1) + convert_text(m.group(2), stats, fixhits) + m.group(3), raw)
    # 殘留簡體檢查
    body = re.sub(r"<[^>]+>", "", new)
    left = sorted({c for c in body if c in MAP})
    extra = []
    try:                                              # 有 OpenCC 時多檢查一次
        import opencc
        cc = opencc.OpenCC("s2t")
        extra = sorted({c for c in body if "\u4e00" <= c <= "\u9fff" and cc.convert(c) != c})
    except Exception:
        pass
    print(f"tradify_xiaoxiang v{VERSION} ({DATE})  目標：{target}")
    print(f"  簡→繁轉換 {sum(v for k, v in stats.items() if not k.startswith('punct'))} 字（{len([k for k in stats if not k.startswith('punct')])} 種）")
    print(f"  標點轉全形 {sum(v for k, v in stats.items() if k.startswith('punct'))} 處")
    print(f"  錯字校正套用 {sum(fixhits.values())} 處")
    grp = Counter()                                   # 同一處的多種寫法（有無空格、引號）合併判斷
    for a_, _, c in FIXES:
        grp[c] += fixhits[a_]
    miss = sorted({c for c, n in grp.items() if n == 0})
    if miss:
        print("  ⚠ 校正表中整組沒套用到（可能已正確或被標籤切開）：", "、".join(miss))
    print("  殘留簡體（對照表內）：", "".join(left) or "無")
    if extra:
        print("  OpenCC 認為仍需轉換：", "".join(extra))
    rep = os.path.splitext(dst)[0] + "_report.csv"
    with open(rep, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["類型", "原", "改", "次數/備註"])
        for k, v in sorted(stats.items(), key=lambda x: -x[1]):
            if not k.startswith("punct"):
                w.writerow(["簡→繁", k, MAP[k], v])
        for a_, b, c in FIXES:
            w.writerow(["校正", a_, b, f"{fixhits[a_]}；{c}"])
    print("  報告：", rep)
    if a.dry_run:
        return
    with zipfile.ZipFile(dst, "w") as out:
        names = zin.namelist()
        for n in sorted(names, key=lambda x: (x != "mimetype", names.index(x))):
            data = new.encode("utf-8") if n == target else zin.read(n)
            comp = zipfile.ZIP_STORED if n == "mimetype" else zipfile.ZIP_DEFLATED
            out.writestr(zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time), data, compress_type=comp)
    print("  輸出：", dst)


if __name__ == "__main__":
    main()
