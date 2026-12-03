#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
battery_extract.py - 從 dumpsys batterystats 擷取精華並遮蔽識別資訊，方便分享給 AI 分析
版本：v2.3.4
日期：2026-12-03

【修正指南／改版檢查表】每次改版請同步改這四處（verify_battery_pipeline.py 會檢查是否一致）：
  1) 本檔頭「版本」「日期」  2) 下方變更紀錄最上面一筆  3) __version__  4) __date__

v2.3.4（2026-12-03）：第 7 節修正——dump 在充電中擷取時，原本把充電後的電量當放電終點（例如 L57→L71 的「下降」為負而不顯示，
  或把充電段混進速率視窗）；現在放電終點取 charge 最低的取樣並註明「之後轉為充電」。
  同版另外新增第 8 節「Battery History 精簡原文」——只保留 Battery History 標題行、RESET:TIME（安全模式遮蔽時間）
  與每筆 charge= 取樣的「時間偏移、電量級距、charge」，格式與原始 dump 相同，battery.py -f xxx_extract.txt 就能直接算出
  Battery History／容量對照，不必再手動 grep raw 後 cat 合併。已丟棄其他欄位（status／wake_reason／+top 等），
  超過 --hist-lines（預設 3000）筆時等距抽樣並保留第一筆、最後一筆與 charge 最低點；--hist-lines 0 可關閉

v2.3.3：charge= 步進改由資料推算（M12 為 5 mAh、M14 約 4.5），不再寫死 4.5

v2.3.2：第 7 節視窗標籤改為「起始級距→結束級距」（視窗依約 1% mAh 切分，不一定落在級距邊界，原標籤會出現重複 L71）

v2.3.1：
- 第 7 節：charge= 是整數 mAh、真實步進約 4.5，單筆 Δ（4／5）會讓 mAh/h 出現 240／300／480／600 的階梯假象；
  改為合併到約 1% 級距再算速率，並註明量化誤差
- 第 7 節：下降 < 5% 時不換算「每 1% / 隱含滿電」（受級距邊界影響）

v2.3.0：
- 耗電排名固定保留系統列（Idle / Screen / Wifi / Over-counted / Unaccounted ...），不再因排名被省略
- 新增 Amount discharged 上下限、Cellular 摘要（第 1 節）
- 新增第 6 節喚醒原因（All wakeup reasons）、第 7 節 Battery History 的電量級距與 charge counter
- 遮蔽：來源檔名的 IP:port、*sync*/*job* 的帳號類型（如 Telegram）、已被遮蔽的 s***w@x.com、殘留的 com.
- 截斷（缺少時間與次數）的 wakelock 行不列入；省略統計改為分項

v2.2.0：新增第 5 節 Wi‑Fi 統計（Wifi Statistics：kernel active / Rx / Tx / 流量 / 封包 / 狀態 / RSSI）

用法：
    python battery_extract.py m12.txt                 # 讀檔，安全分享模式
    python battery_extract.py m12.txt -o m12_safe.txt # 輸出到檔案
    python battery_extract.py                         # 無檔案時改用 adb 直接讀取
    python battery_extract.py m12.txt --raw           # 不遮蔽（僅自己看）
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

__version__ = "v2.3.4"
__date__ = "2026-12-03"

STATS_HEADER = "Statistics since last charge:"
STATS_END_MARKERS = ("Statistics since last unplugged:",)

# 第 1 節要保留的欄位（以冒號前的完整標籤比對，每個標籤只取第一筆）
SUMMARY_LABELS = (
    "System starts",
    "Estimated battery capacity",
    "Last learned battery capacity",
    "Min learned battery capacity",
    "Max learned battery capacity",
    "Time on battery",
    "Time on battery screen off",
    "Time on battery screen doze",
    "Total run time",
    "Battery time remaining",
    "Discharge",
    "Screen off discharge",
    "Screen doze discharge",
    "Screen on discharge",
    "Device light doze discharge",
    "Device deep doze discharge",
    "Start clock time",
    "Screen on",
    "Screen brightnesses",
    "Screen refresh rate",
    "Device light idling",
    "Idle mode light time",
    "Device full idling",
    "Device deep idling",
    "Idle mode full time",
    "Connectivity changes",
    "Total full wakelock time",
    "Total partial wakelock time",
    "Total WiFi Multicast wakelock Count",
    "Total WiFi Multicast wakelock time",
    "Amount discharged (lower bound)",
    "Amount discharged (upper bound)",
    "Amount discharged while screen on",
    "Amount discharged while screen off",
    "Amount discharged while screen doze",
    "Cellular kernel active time",
    "Cellular Sleep time",
    "Cellular Idle time",
    "Cellular Rx time",
)
BLOCK_LABELS = {"Screen brightnesses", "Screen refresh rate"}  # 後面縮排更深的子行一併保留

POWER_HEADER_RE = re.compile(r"^\s*Estimated power use\s*(?:\(mAh\))?\s*:\s*$", re.IGNORECASE)
PARTIAL_HEADER_RE = re.compile(r"^\s*All partial wake locks?:\s*$", re.IGNORECASE)
KERNEL_HEADER_RE = re.compile(r"^\s*All kernel wake locks?:\s*$", re.IGNORECASE)
PARTIAL_LINE_RE = re.compile(r"^\s*Wake lock\s", re.IGNORECASE)
KERNEL_LINE_RE = re.compile(r"^\s*Kernel Wake lock\b", re.IGNORECASE)
OTHER_SECTION_RE = re.compile(
    r"^\s*(?:All (?:kernel|partial) wake locks?|Per-app |Battery History|All wakeup reasons)",
    re.IGNORECASE,
)


# ---------------------------------------------------------------- 遮蔽 ----

class Masker:
    """依序遮蔽 account -> email -> timestamp -> package，並統計替換次數。"""

    ACCOUNT_RE = re.compile(r"@[^\s/@:]+@(?=[A-Za-z0-9_.]+)")
    EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+*-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
    TIMESTAMP_RE = re.compile(
        r"\b\d{4}-\d{2}-\d{2}(?:[-\sT]\d{2}[-:]\d{2}(?:[-:]\d{2})?(?:\.\d+)?)?\b"
    )
    # 至少兩個點的 Java 風格識別字（com.foo.bar），前面不能是 [ . 或字元
    PKG_RE = re.compile(r"(?<!\w)(?:[A-Za-z_]\w*\.){2,}[A-Za-z_][\w$]*")

    # *job* / *sync* 名稱第三段（帳號類型，如 Telegram）；須在 pkg 遮蔽後執行
    ACCT_RE = re.compile(r"(?<=\[PKG\]/\[PKG\]/)(?!\[)[^\s:]+")

    def __init__(self, enabled: bool = True) -> None:
        self.enabled = enabled
        self.counts: Counter[str] = Counter()

    def _sub(self, key: str, pattern: re.Pattern, repl: str, text: str) -> str:
        text, n = pattern.subn(repl, text)
        self.counts[key] += n
        return text

    def __call__(self, text: str) -> str:
        if not self.enabled:
            return text
        text = self._sub("account", self.ACCOUNT_RE, "[ACCOUNT]@", text)
        text = self._sub("email", self.EMAIL_RE, "[EMAIL]", text)
        text = self._sub("timestamp", self.TIMESTAMP_RE, "[TIMESTAMP]", text)
        text = self._sub("pkg", self.PKG_RE, "[PKG]", text)
        text = self._sub("acct", self.ACCT_RE, "[ACCT]", text)
        return text


HOST_RE = re.compile(r"\d{1,3}(?:[_.]\d{1,3}){3}(?:[_:]\d{2,5})?")


def mask_source(name: str) -> str:
    """來源檔名常含區網 IP 與無線偵錯 port，分享前一律遮蔽。"""
    return HOST_RE.sub("[HOST]", name)


# ---------------------------------------------------------------- 讀取 ----

def read_input(path: str | None) -> tuple[str, str]:
    if path:
        p = Path(path)
        if not p.is_file():
            sys.exit(f"找不到檔案：{path}")
        text = p.read_text(encoding="utf-8", errors="replace")
        return text.replace("\r", ""), p.name
    try:
        res = subprocess.run(
            ["adb", "shell", "dumpsys", "batterystats"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=60, check=True,
        )
    except FileNotFoundError:
        sys.exit("找不到 adb；請指定檔案，或先安裝 android-tools。")
    except subprocess.TimeoutExpired:
        sys.exit("adb 讀取逾時。")
    except subprocess.CalledProcessError as e:
        sys.exit(f"adb 讀取失敗：{(e.stderr or '').strip() or e}")
    return res.stdout.replace("\r", ""), "adb:dumpsys batterystats"


def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip())


def get_region(text: str) -> str:
    """取 'Statistics since last charge:' 起算的區段；沒有則回傳全文。"""
    start = text.find(STATS_HEADER)
    if start == -1:
        return text
    region = text[start:]
    for marker in STATS_END_MARKERS:
        idx = region.find(marker, len(STATS_HEADER))
        if idx != -1:
            region = region[:idx]
    return region


# ---------------------------------------------------------------- 各節 ----

def extract_summary(lines: list[str]) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    i = 0
    while i < len(lines):
        line = lines[i]
        m = re.match(r"^\s*([^:]+?):", line)
        label = m.group(1).strip() if m else None
        if label in SUMMARY_LABELS and label not in seen:
            seen.add(label)
            out.append("  " + line.strip())
            if label in BLOCK_LABELS:
                base = indent_of(line)
                j = i + 1
                while j < len(lines) and (not lines[j].strip() or indent_of(lines[j]) > base):
                    if lines[j].strip():
                        out.append("    " + lines[j].strip())
                    j += 1
                i = j
                continue
        i += 1
    return out


POWER_ITEM_RE = re.compile(
    r"^\s*(?:UID|Uid)\s+\S+:|^\s*(?:Capacity|Global)\b|^\s*[A-Za-z][\w ./-]*:\s*-?[\d.]+"
)
POWER_GLOBAL_ROW_RE = re.compile(r"\bapps:\s*-?[\d.]+")
SYSTEM_ROW_RE = re.compile(
    r"^(?:Idle|Screen|Over-counted|Unaccounted|Wifi|Cell standby|Phone calls|Bluetooth|Flashlight|Camera|Ambient display|Memory)\b",
    re.IGNORECASE,
)


def extract_power(lines: list[str], top_n: int) -> tuple[list[str], int, int]:
    """回傳 (輸出行, 省略項目數, 省略行數)。

    不依賴標題縮排（部分輸出的 UID 行與標題同縮排）：
    - 符合 POWER_ITEM_RE 且縮排不深於上一個項目 -> 新項目
    - 縮排比上一個項目深 -> 該項目的延續行
    - 其他 -> 區塊結束
    Capacity / Global / Global 底下的 'xxx: n apps: n' 為標題，不計入 top_n。
    """
    idx = next((i for i, l in enumerate(lines) if POWER_HEADER_RE.match(l)), None)
    if idx is None:
        return [], 0, 0

    items: list[list[str]] = []
    last_indent = -1
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if OTHER_SECTION_RE.match(l):
            break
        ind = indent_of(l)
        if items and ind > last_indent:
            items[-1].append(l)
        elif POWER_ITEM_RE.match(l):
            items.append([l])
            last_indent = ind
        else:
            break
    if not items:
        return [], 0, 0

    out: list[str] = []
    counted = 0
    omitted_items = omitted_lines = 0
    for it in items:
        first = it[0].strip()
        is_header = (
            first.lower().startswith("capacity:")
            or first.lower() == "global"
            or bool(POWER_GLOBAL_ROW_RE.search(first))
        )
        is_system = bool(SYSTEM_ROW_RE.match(first))
        if not is_header and not is_system:
            if counted >= top_n:
                omitted_items += 1
                omitted_lines += len(it)
                continue
            counted += 1
        out.append("    " + first)
        out.extend("      " + c.strip() for c in it[1:])
    return out, omitted_items, omitted_lines


def extract_wifi(lines: list[str]) -> list[str]:
    """擷取 'Wifi Statistics:' 區塊，保留相對縮排。"""
    idx = next((i for i, l in enumerate(lines) if re.match(r"^\s*Wifi Statistics:\s*$", l, re.IGNORECASE)), None)
    if idx is None:
        return []
    base = indent_of(lines[idx])
    out: list[str] = []
    first: int | None = None
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        ind = indent_of(l)
        if ind <= base:
            break
        if first is None:
            first = ind
        out.append("  " + " " * max(0, ind - first) + l.strip())
    return out


WAKEUP_HEADER_RE = re.compile(r"^\s*All wakeup reasons:\s*$", re.IGNORECASE)


def extract_wakeup_reasons(lines: list[str], top_n: int) -> tuple[list[str], int]:
    idx = next((i for i, l in enumerate(lines) if WAKEUP_HEADER_RE.match(l)), None)
    if idx is None:
        return [], 0
    entries: list[str] = []
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if not re.match(r"^\s*Wakeup reason\s", l, re.IGNORECASE):
            break
        if "times)" not in l:
            continue
        entries.append("  " + l.strip())
    return entries[:top_n], max(0, len(entries) - top_n)


HIST_LINE_RE = re.compile(
    r"^\s*(0|\+?(?:\d+d)?(?:\d+h)?(?:\d+m)?(?:\d+s)?\d+ms)\s+\(\d+\)\s+(\d{3})\s+(.*)$"
)


def _hist_hours(tok: str) -> float:
    if tok == "0":
        return 0.0
    mm = re.match(r"\+?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?(\d+)ms", tok)
    d, h, m, s, ms = (int(x or 0) for x in mm.groups()) if mm else (0, 0, 0, 0, 0)
    return d * 24 + h + m / 60 + s / 3600 + ms / 3600000


def extract_charge_steps(text: str, max_rows: int = 40) -> list[str]:
    """從 Battery History 取所有 charge= 取樣（charge 與 level 更新時間可能錯開，不依 level 去重），換算每筆 Δ 與 mAh/h。"""
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if re.match(r"^\s*Battery History", l)), None)
    if idx is None:
        return []
    samples: list[tuple[int, int, float]] = []
    for l in lines[idx + 1:]:
        m = HIST_LINE_RE.match(l)
        if not m:
            continue
        ch = re.search(r"\bcharge=(\d+)", m.group(3))
        if not ch:
            continue
        lvl = int(m.group(2))
        samples.append((lvl, int(ch.group(1)), _hist_hours(m.group(1))))
    if len(samples) < 2:
        return []
    # dump 在充電中擷取時，後段 charge 會回升：放電終點取 charge 最低的取樣，不把充電後的電量當終點
    tail_note = None
    min_i = min(range(len(samples)), key=lambda i: (samples[i][1], i))
    rise = samples[-1][1] - samples[min_i][1]
    if min_i != len(samples) - 1 and rise >= 10:
        tail_note = (
            f"  ※ Battery History 在 L{samples[min_i][0]} 之後轉為充電（dump 擷取時 L{samples[-1][0]}，charge 回升 {rise} mAh）："
            "放電終點取最低點，不含充電段。"
        )
        samples = samples[:min_i + 1]
        if len(samples) < 2:
            return [tail_note]
    out: list[str] = []
    (l0, c0, t0), (l1, c1, t1) = samples[0], samples[-1]
    dl, dc, dt = l0 - l1, c0 - c1, t1 - t0
    per1 = None
    if dl > 0 and dt > 0:
        if dl >= 5:
            per1 = dc / dl
            out.append(
                f"  起訖：L{l0} {c0} mAh → L{l1} {c1} mAh｜下降 {dc} mAh / {dl}% / {dt:.2f} h"
                f"｜每 1% ≈ {per1:.1f} mAh（隱含滿電 ≈ {per1 * 100:.0f} mAh）｜平均 {dc / dt:.1f} mAh/h"
            )
        else:
            out.append(
                f"  起訖：L{l0} {c0} mAh → L{l1} {c1} mAh｜下降 {dc} mAh / {dl}% / {dt:.2f} h｜平均 {dc / dt:.1f} mAh/h"
                "（電量變化 < 5%，每 1% 與滿電容量受級距邊界影響，不換算）"
            )
    if tail_note:
        out.append(tail_note)
    from math import gcd as _gcd
    _g = 0
    for a_, b_ in zip(samples, samples[1:]):
        if a_[1] != b_[1]:
            _g = _gcd(_g, abs(a_[1] - b_[1]))
    step_txt = f"本機 charge 皆為 {_g} mAh 的整數倍" if _g >= 2 else "步進因機型而異（本機未呈現固定整數倍）"
    out.append(
        f"  ※ charge= 為整數 mAh，{step_txt}；單筆 Δ 有 ±1 個步進的量化誤差；以下已合併到約 1% 級距再算速率，"
        "速率為該視窗平均值，視窗短（< 0.05 h）者仍只具量級參考。"
    )
    thr = (per1 * 0.9) if per1 else None
    rows = []
    anchor = samples[0]
    last = samples[0]
    n = 0
    for sp in samples[1:]:
        n += 1
        last = sp
        d = anchor[1] - sp[1]
        if thr is not None and d < thr:
            continue
        if thr is None and n < 5:
            continue
        h = sp[2] - anchor[2]
        rate = f"{d / h:.1f}" if h > 0 else "N/A"
        rows.append(f"  L{anchor[0]}→L{sp[0]} {sp[1]} mAh @ +{sp[2]:.2f} h｜Δ{d} mAh / {h:.2f} h = {rate} mAh/h（{n} 筆）")
        anchor, n = sp, 0
    if n and anchor is not last:
        d = anchor[1] - last[1]
        h = last[2] - anchor[2]
        rate = f"{d / h:.1f}" if h > 0 else "N/A"
        rows.append(f"  L{anchor[0]}→L{last[0]} {last[1]} mAh @ +{last[2]:.2f} h｜Δ{d} mAh / {h:.2f} h = {rate} mAh/h（{n} 筆，未滿 1% 級距）")
    if len(rows) > max_rows:
        out.append(f"  ...（僅列最後 {max_rows} 個級距視窗，前面省略 {len(rows) - max_rows} 個）")
        rows = rows[-max_rows:]
    return out + rows



def extract_history_text(text: str, mask_enabled: bool, max_lines: int = 3000) -> list[str]:
    """第 8 節：Battery History 精簡原文（標題行 + RESET:TIME + 每筆 charge= 取樣的「偏移 (次數) 級距 charge=」）。
    格式與原始 dump 相同，供 battery.py 離線讀取；超過 max_lines 時等距抽樣，保留第一筆、最後一筆與 charge 最低點。"""
    if max_lines <= 0:
        return []
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if re.match(r"^\s*Battery History", l)), None)
    if idx is None:
        return []
    out: list[str] = [lines[idx].strip()]
    reset_line = None
    rows: list[tuple[str, int, int, int]] = []          # (偏移, 次數, 級距, charge)
    for l in lines[idx + 1:]:
        if reset_line is None and "RESET:TIME" in l:
            m = re.search(r"RESET:TIME:?\s*(\S+)", l)
            if m:
                reset_line = "RESET:TIME: " + ("[TIMESTAMP]" if mask_enabled else m.group(1))
            continue
        m = HIST_LINE_RE.match(l)
        if not m:
            continue
        ch = re.search(r"\bcharge=(\d+)", m.group(3))
        if not ch:
            continue
        cnt = re.match(r"\s*\S+\s+\((\d+)\)", l)
        rows.append((m.group(1), int(cnt.group(1)) if cnt else 1, int(m.group(2)), int(ch.group(1))))
    if not rows:
        return []
    first = next((l for l in lines[idx + 1:] if l.strip()), "")
    if reset_line:
        out.append("  0 (3) " + reset_line)
    elif re.search(r"\(\d+\)\s+TIME:", first):
        # 第一行是 TIME 而非 RESET:TIME：最舊的紀錄已被丟棄，battery.py 靠這行提示「history 不再從統計起點起算」
        out.append("  0 (28) TIME: " + ("[TIMESTAMP]" if mask_enabled else first.split("TIME:", 1)[1].strip()))
    if len(rows) > max_lines:
        keep = {0, len(rows) - 1, min(range(len(rows)), key=lambda i: (rows[i][3], i))}
        step = (len(rows) - 1) / float(max_lines - 1)
        keep.update(int(round(k * step)) for k in range(max_lines))
        out.append(f"  ※ 已等距抽樣：原 {len(rows)} 筆 → {len(keep)} 筆（保留第一筆、最後一筆與 charge 最低點）")
        rows = [rows[i] for i in sorted(keep)]
    out.extend(f"  {off} ({n}) {lvl:03d} charge={c}" for off, n, lvl, c in rows)
    return out


def extract_wakelocks(
    lines: list[str], header_re: re.Pattern, line_re: re.Pattern, top_n: int
) -> tuple[list[str], int]:
    idx = next((i for i, l in enumerate(lines) if header_re.match(l)), None)
    if idx is None:
        return [], 0

    entries: list[str] = []
    entry_indent: int | None = None
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if not line_re.match(l):
            break
        if entry_indent is None:
            entry_indent = indent_of(l)
        elif indent_of(l) != entry_indent:
            break
        if "times)" not in l:  # 截斷行（缺少時間與次數）不列入
            continue
        entries.append("  " + l.strip())
    omitted = max(0, len(entries) - top_n)
    return entries[:top_n], omitted


# ---------------------------------------------------------------- 主程式 ----

def build_report(text: str, source: str, mask: Masker, args: argparse.Namespace) -> str:
    region = get_region(text)
    lines = region.splitlines()

    summary = extract_summary(lines)
    power, power_omit_items, power_omit_lines = extract_power(lines, args.top_power)
    partial, partial_omit = extract_wakelocks(lines, PARTIAL_HEADER_RE, PARTIAL_LINE_RE, args.top_wl)
    kernel, kernel_omit = extract_wakelocks(lines, KERNEL_HEADER_RE, KERNEL_LINE_RE, args.top_kernel)
    wifi = extract_wifi(lines)
    wakeup, wakeup_omit = extract_wakeup_reasons(lines, args.top_wakeup)
    charge_steps = extract_charge_steps(text)
    hist_text = extract_history_text(text, mask.enabled, args.hist_lines)

    mode = (
        "安全分享模式（已隱藏 App 名稱並遮蔽部分識別資訊，仍須人工確認）"
        if mask.enabled else "原始模式（未遮蔽，請勿直接分享）"
    )
    out: list[str] = [
        "=== Android 電量分析精華摘要 ===",
        f"工具版本：battery_extract {__version__}",
        f"來源檔案：{source if (not mask.enabled or args.show_source) else mask_source(source)}",
        f"輸出模式：{mode}",
    ]
    if mask.enabled:
        out.append("注意：遮蔽規則無法涵蓋所有格式，分享前仍建議人工確認。")

    def section(title: str, body: list[str], omitted: int = 0, empty_msg: str = "  （查無資料）") -> None:
        out.append("")
        out.append(title)
        if not body:
            out.append(empty_msg)
            return
        out.extend(mask(l) for l in body)
        if omitted:
            out.append(f"  ... (已省略後方 {omitted} 筆項目)")

    section("## 1. 整體放電概況 (Statistics since last charge)", summary)
    section("## 2. 各硬體與 App 耗電排名 (Estimated power use)", power, power_omit_items)
    section("## 3. 背景程式喚醒鎖排名 (All partial wake locks)", partial, partial_omit)
    section("## 4. 底層硬體驅動喚醒鎖 (All kernel wake locks)", kernel, kernel_omit)
    section("## 5. Wi‑Fi 統計 (Wifi Statistics)", wifi, 0, "  （查無 Wi‑Fi 統計）")

    section("## 6. 喚醒原因 (All wakeup reasons)", wakeup, wakeup_omit, "  （查無喚醒原因）")
    section("## 7. 電量級距與 charge counter (Battery History)", charge_steps, 0, "  （查無 Battery History 的 charge= 取樣）")
    if hist_text:
        out.append("")
        out.append("## 8. Battery History 精簡原文（供 battery.py 離線重跑；只含時間偏移、電量級距、charge=）")
        out.extend(hist_text)     # 不經 mask：只有數字與標題行，且 RESET:TIME 已在產生時遮蔽

    out.append("")
    out.append("## 處理統計")
    if mask.enabled:
        out.append(f"  遮蔽替換總次數：{sum(mask.counts.values())}")
        for key in ("pkg", "acct", "email", "account", "timestamp"):
            if mask.counts[key]:
                out.append(f"    - {key}：{mask.counts[key]}")
    out.append(f"  省略項目：耗電 {power_omit_items}｜partial wakelock {partial_omit}｜kernel wakelock {kernel_omit}｜wakeup reason {wakeup_omit}")
    return "\n".join(out) + "\n"


def parse_args() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="擷取 batterystats 精華並遮蔽識別資訊")
    ap.add_argument("file", nargs="?", help="batterystats 文字檔；省略則用 adb 讀取")
    ap.add_argument("-o", "--output", help="輸出到檔案（預設印到畫面）")
    ap.add_argument("--raw", action="store_true", help="不遮蔽（僅供自己查看）")
    ap.add_argument("--top-power", type=int, default=25, help="耗電排名保留項目數（預設 25）")
    ap.add_argument("--top-wl", type=int, default=35, help="Partial wakelock 保留筆數（預設 35）")
    ap.add_argument("--top-wakeup", type=int, default=10, help="喚醒原因保留筆數（預設 10）")
    ap.add_argument("--show-source", action="store_true", help="輸出時保留來源檔名（預設遮蔽 IP:port）")
    ap.add_argument("--top-kernel", type=int, default=35, help="Kernel wakelock 保留筆數（預設 35）")
    ap.add_argument("--hist-lines", type=int, default=3000, help="第 8 節 Battery History 精簡原文最多保留筆數（預設 3000，0 = 不輸出）")
    ap.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__} ({__date__})")
    return ap.parse_args()


def main() -> None:
    args = parse_args()
    text, source = read_input(args.file)
    if "batterystats" not in text.lower() and STATS_HEADER not in text:
        sys.exit("輸入內容看起來不是 dumpsys batterystats 輸出。")
    report = build_report(text, source, Masker(enabled=not args.raw), args)
    if args.output:
        Path(args.output).write_text(report, encoding="utf-8")
        print(f"已輸出：{args.output}")
    else:
        sys.stdout.write(report)


if __name__ == "__main__":
    main()
