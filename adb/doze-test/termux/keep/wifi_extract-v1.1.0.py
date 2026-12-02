#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
wifi_extract.py - 從 dumpsys wifi（常有數 MB 且含 SSID／MAC／IP）擷取與耗電、喚醒相關的關鍵行，並遮蔽個資後再分享。
版本：v1.1.0
日期：2026-11-29

用法：
    python3 wifi_extract.py wifi.txt                    # 讀檔
    adb shell dumpsys wifi | python3 wifi_extract.py -  # 直接從 stdin
    python3 wifi_extract.py wifi.txt --max 0 -o wifi_full_safe.txt
    python3 wifi_extract.py wifi.txt --from "11-28 05:35" --to "11-28 06:35" --timeline --no-dedup --max 0

說明與限制：
- 沒有針對特定機型的格式樣本，採「關鍵字白名單」：只留名稱含 power save / DTIM / link speed / rssi / tx / rx /
  multicast / roam / scan / keepalive / suspend ... 的行，其餘一律丟棄；各機型的欄位名稱不同，可能漏掉或多留。
- 遮蔽：MAC、IPv4／IPv6、SSID／BSSID 值、email、以雙引號包住的名稱（可能是網路名稱）。遮蔽規則無法涵蓋所有格式，分享前請人工確認。
- 每個關鍵字類別各自計數；--max > 0 時限制輸出行數，--max 0 代表不截斷。
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter, OrderedDict
from datetime import datetime
from pathlib import Path

__version__ = "v1.1.0"
__date__ = "2026-11-29"

FAMILIES: "OrderedDict[str, re.Pattern]" = OrderedDict(
    [
        ("省電／DTIM", re.compile(r"power ?save|dtim|listen ?interval|low.?power|wifi ?sleep|\bPS\b", re.I)),
        ("連線品質", re.compile(r"link ?speed|frequency|\brssi\b|signal|noise|channel width|wifi standard|max supported", re.I)),
        ("封包／計數", re.compile(r"\btx(ed)?[ _]?(packets|bytes|success|retries|bad)|\brx(ed)?[ _]?(packets|bytes|success)|link ?layer ?stat|packets|retries", re.I)),
        ("多播／過濾", re.compile(r"multicast|mdns|\bnsd\b|packet ?filter|\bapf\b|ra ?filter|broadcast", re.I)),
        ("漫遊／掃描", re.compile(r"roam|scan (throttl|interval|count)|periodic scan|autojoin|\bscanning\b", re.I)),
        ("維持連線", re.compile(r"keep.?alive|idle ?mode|suspend|wake ?lock|wakelock|screen ?(on|off|state)|\bmscreen", re.I)),
        ("狀態", re.compile(r"supplicant ?state|wi-?fi ?(state|is)|connected|disconnect|validated|network ?score|ip ?config", re.I)),
    ]
)

MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")
IPV4_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d{1,5})?\b")
IPV6_RE = re.compile(r"\b(?:[0-9A-Fa-f]{1,4}:){2,7}[0-9A-Fa-f]{1,4}\b")
EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+*-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
SSID_RE = re.compile(r"((?:SSID|BSSID|ssid|bssid)\s*[:=]\s*)(\"[^\"]*\"|[^\s,;]+)")
QUOTED_RE = re.compile(r'"[^"\n]{1,64}"')

# 常見時間戳記擷取（支援 YYYY-MM-DD HH:MM:SS(.mmm) / ISO T / MM-DD HH:MM:SS(.mmm) / HH:MM:SS(.mmm)）
TS_FULL_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)(?:\.\d+)?\b")
TS_MD_RE = re.compile(r"\b(\d{2}-\d{2})\s+(\d{2}:\d{2}(?::\d{2})?)(?:\.\d+)?\b")
TS_HMS_RE = re.compile(r"\b(\d{2}:\d{2}(?::\d{2})?)(?:\.\d+)?\b")


def mask(line: str) -> str:
    line = SSID_RE.sub(r"\1[SSID]", line)
    line = MAC_RE.sub("[MAC]", line)
    line = EMAIL_RE.sub("[EMAIL]", line)
    line = IPV6_RE.sub("[IP6]", line)
    line = IPV4_RE.sub("[IP]", line)
    line = QUOTED_RE.sub('"[NAME]"', line)
    return line


def _normalize_hms(hms: str) -> str:
    parts = hms.split(":")
    if len(parts) == 2:
        return f"{parts[0]}:{parts[1]}:00"
    return hms


def parse_bound(bound: str | None, is_end: bool) -> tuple[str, datetime | None] | None:
    """
    將 --from / --to 字串轉成可比對的正規化表示：
    - 若含日期（YYYY-MM-DD 或 MM-DD），回傳 ("dt", datetime)，缺少年份預設 2026（若缺秒數，起點補 :00、終點補 :59）
    - 若只有時間（HH:MM 或 HH:MM:SS），回傳 ("hms", None)，並以字串 HH:MM:SS 比對
    """
    if not bound:
        return None
    s = bound.strip()

    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}(?::\d{2})?)", s)
    if m:
        hms = _normalize_hms(m.group(2))
        if len(m.group(2).split(":")) == 2 and is_end:
            hms = f"{m.group(2)}:59"
        return ("dt", datetime.fromisoformat(f"{m.group(1)}T{hms}"))

    m = re.fullmatch(r"(\d{2}-\d{2})\s+(\d{2}:\d{2}(?::\d{2})?)", s)
    if m:
        hms = _normalize_hms(m.group(2))
        if len(m.group(2).split(":")) == 2 and is_end:
            hms = f"{m.group(2)}:59"
        return ("dt", datetime.fromisoformat(f"2026-{m.group(1)}T{hms}"))

    m = re.fullmatch(r"(\d{2}:\d{2}(?::\d{2})?)", s)
    if m:
        hms = _normalize_hms(m.group(1))
        if len(m.group(1).split(":")) == 2 and is_end:
            hms = f"{m.group(1)}:59"
        return ("hms_str", hms)  # type: ignore[return-value]

    raise ValueError(f"無法辨識的時間格式：{bound}（請使用如 '11-28 05:35'、'2026-11-28 05:35:00' 或 '05:35'）")


def extract_line_time(line: str) -> tuple[str, object] | None:
    m = TS_FULL_RE.search(line)
    if m:
        hms = _normalize_hms(m.group(2))
        try:
            return ("dt", datetime.fromisoformat(f"{m.group(1)}T{hms}"))
        except ValueError:
            pass

    m = TS_MD_RE.search(line)
    if m:
        hms = _normalize_hms(m.group(2))
        try:
            return ("dt", datetime.fromisoformat(f"2026-{m.group(1)}T{hms}"))
        except ValueError:
            pass

    m = TS_HMS_RE.search(line)
    if m:
        hms = _normalize_hms(m.group(1))
        parts = [int(x) for x in hms.split(":")]
        if len(parts) == 3 and parts[0] < 24 and parts[1] < 60 and parts[2] < 60:
            return ("hms_str", hms)

    return None


def in_time_range(
    line: str,
    start_b: tuple[str, object] | None,
    end_b: tuple[str, object] | None,
    strict_time: bool,
) -> bool:
    if not start_b and not end_b:
        return True

    ts = extract_line_time(line)
    if ts is None:
        return not strict_time

    kind, val = ts
    if kind == "dt":
        dt_val: datetime = val  # type: ignore[assignment]
        if start_b and start_b[0] == "dt" and dt_val < start_b[1]:  # type: ignore[operator]
            return False
        if end_b and end_b[0] == "dt" and dt_val > end_b[1]:  # type: ignore[operator]
            return False
        return True

    if kind == "hms_str":
        hms_val: str = val  # type: ignore[assignment]
        if start_b and start_b[0] == "hms_str" and hms_val < start_b[1]:  # type: ignore[operator]
            return False
        if end_b and end_b[0] == "hms_str" and hms_val > end_b[1]:  # type: ignore[operator]
            return False
        return True

    return True


def main() -> None:
    ap = argparse.ArgumentParser(description="dumpsys wifi 關鍵行擷取與遮蔽")
    ap.add_argument("file", help="dumpsys wifi 輸出檔；- 表示 stdin")
    ap.add_argument("--max", type=int, default=200, help="最多輸出幾行；0 代表不截斷（預設 200）")
    ap.add_argument("--from", dest="time_from", help="起始時間（例如 '11-28 05:35' 或 '05:35'）")
    ap.add_argument("--to", dest="time_to", help="結束時間（例如 '11-28 06:35' 或 '06:35'）")
    ap.add_argument("--strict-time", action="store_true", help="啟用時間區間時，排除沒有時間戳記的行")
    ap.add_argument("--no-dedup", action="store_true", help="保留重複行（不依遮蔽後內容去重）")
    ap.add_argument("--timeline", action="store_true", help="依時間／行序輸出並標註類別，不按類別分組重排")
    ap.add_argument("-o", "--output", help="輸出到檔案（預設印到畫面）")
    ap.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    args = ap.parse_args()

    if args.max < 0:
        sys.exit("--max 不可為負數（0 代表不截斷）")

    try:
        start_b = parse_bound(args.time_from, is_end=False)
        end_b = parse_bound(args.time_to, is_end=True)
    except ValueError as e:
        sys.exit(str(e))

    if args.file == "-":
        text = sys.stdin.read()
        src = "stdin"
    else:
        p = Path(args.file)
        if not p.is_file():
            sys.exit(f"找不到檔案：{args.file}")
        text = p.read_text(encoding="utf-8", errors="replace")
        src = p.name
    lines = text.replace("\r", "").splitlines()

    counts: Counter = Counter()
    kept: list[tuple[str, str]] = []
    seen: set[str] = set()
    time_filtered = 0

    for l in lines:
        s = l.strip()
        if not s or len(s) > 400:
            continue
        if not in_time_range(s, start_b, end_b, args.strict_time):
            time_filtered += 1
            continue
        for fam, rx in FAMILIES.items():
            if rx.search(s):
                counts[fam] += 1
                m = mask(s)
                if args.no_dedup or m not in seen:
                    seen.add(m)
                    kept.append((fam, m))
                break

    range_desc = []
    if args.time_from:
        range_desc.append(f"起：{args.time_from}")
    if args.time_to:
        range_desc.append(f"迄：{args.time_to}")
    range_str = "｜時間篩選：" + " ".join(range_desc) if range_desc else ""
    mode_str = []
    if args.timeline:
        mode_str.append("時間序列")
    if args.no_dedup:
        mode_str.append("不去重")
    if args.max == 0:
        mode_str.append("不截斷")
    mode_desc = "｜模式：" + "+".join(mode_str) if mode_str else ""

    out = [
        f"=== dumpsys wifi 關鍵行（{__version__}；來源 {'[已遮蔽]' if src != 'stdin' else 'stdin'}）===",
        f"原始行數：{len(lines)}｜時間排除：{time_filtered}｜符合關鍵字：{sum(counts.values())}｜保留：{len(kept)}{range_str}{mode_desc}",
        "各類別符合行數：" + "｜".join(f"{k} {counts[k]}" for k in FAMILIES) if counts else "各類別符合行數：無",
        "注意：關鍵字白名單，可能漏掉或多留；遮蔽規則無法涵蓋所有格式，分享前請人工確認。",
        "",
    ]

    limit = len(kept) if args.max == 0 else min(len(kept), args.max)

    if args.timeline:
        out.append("## 時間序列（依原始順序）")
        for fam, m in kept[:limit]:
            out.append(f"  [{fam}] {m}")
    else:
        cur = None
        for fam, m in kept[:limit]:
            if fam != cur:
                out.append(f"## {fam}")
                cur = fam
            out.append("  " + m)

    if len(kept) > limit:
        out.append(f"... 已省略 {len(kept) - limit} 行（--max {args.max}）")

    result = "\n".join(out) + "\n"
    if args.output:
        Path(args.output).write_text(result, encoding="utf-8")
        print(f"已輸出：{args.output}")
    else:
        sys.stdout.write(result)


if __name__ == "__main__":
    main()
