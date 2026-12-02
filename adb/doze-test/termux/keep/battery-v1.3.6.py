#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
battery.py - Android dumpsys batterystats 耗電與喚醒分析工具
版本：v1.3.6
日期：2026-12-02

【修正指南／改版檢查表】每次改版請同步改這四處（verify_battery_pipeline.py 會檢查是否一致）：
  1) 本檔頭「版本」「日期」  2) 下方變更紀錄最上面一筆  3) __version__  4) __date__

v1.3.6（2026-12-02）：
- 修正拔電重置提示（v1.3.4 把三星 80%／85% 保護歸因於「②低電量充到 ≥80%」是錯的）。SM-M127F 實測 logcat：
  Resetting battery stats: level=85 status=4 dischargeLevel=85 lowAmount=77 highAmount=79
  對照 AOSP 條件 ①status=FULL 或 level≥90 ②dischargeLevel<20 且 level≥80 ③highAmount≥200，三項都不成立卻仍重置，
  所以三星在「保護上限停充（status=4）後拔電」的重置不是 AOSP 原規則，是廠商另加的（推論）。
  M146B（L80）、M127F（L85）都是在保護上限拔電；只充一部分（例如 20→60%）是否重置仍未知
  （驗證：拔電後立刻 adb logcat -d | grep "Resetting battery stats"，沒有這行就是沒重置）

v1.3.5（2026-12-02，依 SM-M127F 充電前／充電中兩份報告修正）：
- 修正低電量的「每 1% ≈ N mAh」與「千分比對照」假警告：整數 level 在低電量時會讓 counter ÷ level 高估
  （M12 L21：1100 mAh ÷ 21 = 52.4，實際約 50；因此「與 Discharge 差 +5.2%」是假警告，L71 時只差 0.5%）。
  現在 counter ÷ level 只在 level ≥ 40 時當每‰單位，低於 40 且 Battery History 的每 1% 可靠時改用 history（即使只涵蓋部分統計期間），
  只剩 level 20–39 且沒有 history 時才退回 counter ÷ level，並註明誤差；電量服務狀態那一行也加註低電量的高估幅度
- 與 dump_battery.sh v1.9.17 的 --charge-log 搭配：該模式產生的 *_battery.txt（ACTION_BATTERY_CHANGED 格式的逐筆取樣）
  可直接當 --charge-file，給沒有 BattActionChangedLogBuffer 的機型（如 M12 / Android 13）算 counter÷電流積分

v1.3.4（2026-12-02）：
- 拔電自動重置提示改依 AOSP BatteryStatsImpl 的實際規則（拔電時檢查，且 OEM 可用 config 關閉）：
  ① 先前 status=FULL 或拔電 level≥90；② 插電時 level<20 且拔電 level≥80；③ 高放電累計≥200%。
  M146B 在 L80（status 4、非 FULL、<90）拔電仍重置，較符合②，不是①；只充一小部分依規則不會重置，但本機未實測。
  提示改附驗證指令：拔電後立刻 adb logcat -d | grep "Resetting battery stats"（該行會印出 level／status／dischargeLevel）

v1.3.3（2026-12-01，依 SM-M146B 充電到 80% 的實測修正）：
- 修正檔頭版本停在 v1.2.6、程式已是 v1.3.2 的不一致；補上本改版檢查表
- Battery History：dump 在「充電中」擷取時，放電終點改取 charge 最低的取樣（原本取最後一筆，會變成 L80→L60、
  48 h、平均 mAh/h 偏低 3 倍）；並標示「之後轉為充電」
- 每 1% 的 mAh：已判定 counter 為固定單位（如 4.5 mAh/‰）時，改用 單位×10（45.0），不再用 counter ÷ 顯示 level
  （顯示 level 為整數，L20 的 940.5 mAh 會被算成 47.0）；Battery History 的下降量 ÷ 級距另列為參考
- --charge-file 改為與本場 battery.txt 合併後取「最長的充電段」（原本本場已有比值就完全不讀 charge-file），
  並列出各充電段的比值（≥2 段時不再提示需另一段確認）
- 新增「停充事件」：status 2→4（NOT_CHARGING）且仍插著充電器時，列出電量／counter／電流／電壓／溫度，
  並與 mProtectionThreshold 比對；註明 BATTERY_CHANGED 的 protection 欄位停充時仍為 0，不能用來判斷
- 新增統計起點提示：RESET:TIME 與拔電事件（EventLogBuffer）只差 ≤10 秒 → 疑似拔電自動重置。
  使用者觀察：紅米充到 100%、三星充到保護上限（SM-M146B 為 80%）才會重置；只充一小部分是否重置未知
- 新增「統計結束 ≈ 插電時間」提示：Time on battery 在插電時停止，插電後的充電段不在放電統計內
- 修正檔頭重複的「v1.2.3：」行

v1.2.7–v1.3.2：原檔頭未逐版記錄（請自行補上）。程式內可見的相關功能：「充電段實測」（charge_counter_ratio：
  多份 battery.txt 去重排序、取樣間隔 >10 分鐘斷段）、--charge-file、Charge counter 單位（gcd）推論。

v1.2.6：
- 新增 Battery History 緩衝區使用率提示（已用 ≥95% 或第一行已不是 RESET:TIME 時，標示最舊紀錄可能已被丟棄，容量與耗電趨勢不能從統計起點起算）

v1.2.5：
- 喚醒原因占比改用「總 CPU uptime（含亮屏）」為分母並註明：喚醒後接著的亮屏使用也算在該原因的時間內（M146B 的 goodix_fp_irq 即為指紋解鎖後的使用）
- 容量不一致說明依已有資料調整：已偵測到 counter 為固定單位換算時直接指向「電池服務狀態」；沒有 sys.* 回報時不再要求補 sysfs

v1.2.4（依 SM-M146B 的 dumpsys battery 與 history 實測）：
- 新增「電池服務狀態」：level / Charge counter、保護相關欄位原樣、BSOH / ASOC / FirstUseDate / cycle_count、charge counter 取樣的量化單位（gcd）
- charge counter 全為某單位（如 4.5 mAh）的整數倍且約等於 電量% × 10 倍單位時，標註「100% = N mAh 為回報換算值（推論），不是實測容量」
- 熄屏 %/h 在 charge counter 每 1% 與估計容量不一致時，額外列出以 counter 每 1% 換算的 %/h
- threshold / recharge_level / prev_ 類設定標註「設定值或歷史值，不代表目前狀態」
- 新增 --battery-file；線上模式自動讀取 dumpsys battery

v1.2.3：
- 報告標頭新增「測試情境」（--context 或 props 的 test_context，使用者記錄）、「統計起點」（Battery History 的 RESET:TIME 與起點 L/charge）、「裝置回報」（props 的 sys.* / settings.*，原樣顯示）
- 不再把「100% 只對應 4500 mAh」歸因為充電上限／電池保護：batterystats 看不到該設定，改為明列「原因未判定」並列出需補的資料

v1.2.2：
- 級距提醒改用 Battery History 的每 1% mAh（M146B 實為 43.9 mAh，原用估計容量 58.3 mAh 誤判 12.04 級，實際 16.0 級）
- 模型與 actual 上限差距在誤差內時寫「≈」，不再出現沒有對應說明的「見下」；負差只在確有容量基準不一致時才指向它
- [全域] 元件榜加總超過 Discharge 110% 時直接列出加總與比值

v1.2.1（依 4 台機型 quick 報告的審查意見與資料對照修正）：
- 「Discharge ＝ 模型」的註解改依 Battery History 判斷哪個是量測值（Discharge 與 charge counter 下降量一致時，模型已被校正到 Discharge）
- history 涵蓋不足（緩衝區被截斷）時不再與 Discharge 比對；最近級距改為「每 ≥1% 一個視窗」，不再列出幾 mAh 的雜訊取樣
- 顯示 100% 對應的 charge counter 與設定檔容量不一致時，說明 actual = 電量% × 設定檔容量 會高估／低估，並用 history 每 1% 重算
- 模型低於 actual 上限時不再稱 Over-counted，改為「模型低於 actual 上限」
- 學習容量與 charge counter 換算的滿電容量比較（±8%）；取代以 Discharge 換算區間的誤判
- Screen on（級距分項）與元件榜 Screen（模型估算）口徑差異說明；多 user UID（u0a / u10a / u10s）分列提示；常見系統 UID 角色標示
- 新增「喚醒原因」Top N（All wakeup reasons）與高頻／長時間 kernel wakelock 標示

v1.2.0（依 21061119DG 兩次 dump + Battery History 對照後修正）：
- 新增「容量對照」：Amount discharged 上下限 → 隱含滿電容量；Battery History 的 charge= 取樣 → 每 1% mAh 與平均 mAh/h；
  學習容量不在隱含區間時不再暗示「健康度」
- 功耗模型比值同時列出「÷ actual 中點」「÷ Discharge」並說明 Over-counted = 模型 − actual 上限
- 級距提醒門檻放寬（±0.1 級），並說明 Discharge 以電量級距為單位更新
- 熄屏 CPU / Doze 占比標明欄位名稱（Device idling vs Idle mode）與分母差異
- 排名註解改為「分攤後與未分攤基準混用」，移除誤導的「舊版輸出」字樣
- partial wakelock：累計小於單次最長時一律顯示「實際持有」
- mask_emails 冪等（已遮蔽的 s***w@x 不再變成 s***w***@x）；離線模式遮蔽來源檔名的 IP:port；新增 --props / --show-source

v1.1.10：
- 新增「統計結束（約）」＝ 起算時間 + 電池使用時長，可當作每台 dump 的實際擷取時間
  （批次檔名的時間只是腳本開始時間，各裝置之間可差數分鐘）
- UID 明細的元件加總遠小於該 UID 總耗電時，補「未列明 X mAh」（例如 GNSS 前台服務的分攤）
- Wi‑Fi 非穩定狀態只列 ≥1 秒的項目，不再列出毫秒級的握手狀態
- Android 13+ 差距提示補充：若差距在不同統計時間點維持固定，就是起點偏移

v1.1.9：
- 修正「估計容量 = 設定檔容量（比值 100%）卻說容量來源不一致」的自相矛盾說明；
  容量一致時改說明差距約為幾個 1% 級距，並提示可能是『放電計數與顯示電量起點不同』
- 背景喚醒新增「實際持有」（actual=，牆上時間）：累計時間在多個鎖同時持有時會被攤分，
  所以累計可以小於單次最長，兩者不是同一種時間

v1.1.8（對照四機 v1.1.7 輸出後）：
- 新增 Wi‑Fi 統計區段（Wifi kernel active / Rx / Tx / 流量 / 封包 / 訊號 / 連線狀態）
- 喚醒鎖若仍在持有（"running for"），標示「⚠ 目前仍在持有」
- 功耗模型說明改寫：Android 13+ 的 Discharge 與模型估算相同，不再誤判為「模型只解釋 74%」；
  改列「估計 / 學習 / 設定檔」三種容量對照
- actual drain 為 0 時顯示「無資料」，不再印「0 mAh」
- 亮屏或熄屏樣本不足、放電以 1% 級距換算時加註可信度說明
- 小於 1 mAh 的項目改用較多小數顯示（不再顯示 0.0）

v1.1.7：Android 15（如 SM-M146B）UID 明細位於下一行，原本讀不到 → 補上延續行解析

v1.1.6：背景喚醒排行新增「單次最長」（取自 max=，30 秒以上才顯示）

v1.1.5 修正（對照 battery_extract 原始內容後）：
- UID 明細改列出佔比最大的前 4 項元件（screen / cpu / audio / video / mobile_radio / sensors / gnss ...），
  不再只看 screen / cpu / wake，避免 u0a366 這類 audio+video 約 200 mAh 被漏掉
- 功耗模型只解釋實際放電的 80% 以下（或高估 120% 以上）時加註警示
- 新增 --strict-mask：信箱完整遮成 [EMAIL]（預設保留首尾字元與網域）

v1.1.4 修正（依 v1.1.3 重跑結果）：
- 總覽排行拆成「UID / 系統項目」與「元件耗電」兩份，避免 [全域] cpu/screen 與各 UID 重疊混排
- 新增「功耗模型估算 vs 系統實際」一行；Unaccounted / Over-counted 標示為模型差額
- 舊格式分攤後數值加註「不可與 Screen 等元件相加」
- 學習容量略高於估計容量（>100.5%）即不顯示健康度
- 信箱遮蔽不再誤改 @SyncManager@com.xxx 這類同步標籤

v1.1.3 修正（依 4 份實機輸出）：
- 耗電排行不再誤抓 per-UID 區段（Cpu times per freq / Starts / WiFi AP wakeups / Wakeup reason / User activity）
- Partial / Kernel wakelock 只解析「All ... wake locks」那一個連續區塊，不再混入 per-UID 重複行
- Wake lock 名稱含冒號時不再被截斷（例如 soc:qcom,dsi-display-primary、SyncManager: Syncing）
- 支援多使用者 UID（u10a204 -> 1010204），UID 反查改為一次載入套件表並快取
- 熄屏 uptime 改為解析 "realtime, X (pct%) uptime" 格式
- 喚醒比例改以電池使用總時長為分母
- cpu / wake / screen 欄位只取數值；支援 wake= 與 wakelock= 兩種寫法
- 舊版輸出（Android 11 以前）改以「Including smearing」後的數值排序
- 學習容量高於估計容量時不再顯示「健康度」，改為警示
- 超過累計放電的項目改為標記而非直接丟棄
- 補上 adb 逾時處理與 UTF-8 解碼
"""

from __future__ import annotations

import argparse
import re
from datetime import datetime, timedelta
import subprocess
import sys
from pathlib import Path

__version__ = "v1.3.6"
__date__ = "2026-12-02"

STATS_HEADER = "Statistics since last charge:"
STATS_NEXT_HEADER = "Statistics since last unplugged:"

# 時長：1h 2m 3s 4ms（單位間可有空白）
DUR_PATTERN = r"(?:\d+(?:\.\d+)?\s*(?:ms|d|h|m|s)\s*)+"

PARTIAL_HEADER_RE = re.compile(r"^\s*All partial wake locks?:\s*$", re.IGNORECASE)
KERNEL_HEADER_RE = re.compile(r"^\s*All kernel wake locks?:\s*$", re.IGNORECASE)
PARTIAL_LINE_RE = re.compile(r"^\s*Wake\s+lock\s", re.IGNORECASE)
KERNEL_LINE_RE = re.compile(r"^\s*Kernel\s+Wake\s+lock\b", re.IGNORECASE)
PARTIAL_ROW_RE = re.compile(
    rf"^\s*Wake\s+lock\s+(.+?):\s+({DUR_PATTERN})\((\d+)\s*times?\)", re.IGNORECASE
)
KERNEL_ROW_RE = re.compile(
    rf"^\s*Kernel\s+Wake\s+lock\s+(.*?):\s+({DUR_PATTERN})\((\d+)\s*times?\)", re.IGNORECASE
)

POWER_HEADER_RE = re.compile(r"^\s*Estimated power use\s*(?:\(mAh\))?\s*:\s*$", re.IGNORECASE)
OTHER_SECTION_RE = re.compile(
    r"^\s*(?:All (?:kernel|partial) wake locks?|Per-app |Battery History|All wakeup reasons)",
    re.IGNORECASE,
)
POWER_ITEM_START_RE = re.compile(
    r"^\s*(?:UID|Uid)\s+\S+:|^\s*(?:Capacity|Global)\b|^\s*[A-Za-z][\w ./-]*:\s*-?[\d.]+"
)
POWER_ITEM_RE = re.compile(
    r"^\s*((?:UID|Uid)\s+[^\s:]+|[A-Za-z_][\w ./-]*?):\s*(-?\d+(?:\.\d+)?|-?\.\d+)(.*)$"
)
POWER_GLOBAL_ROW_RE = re.compile(
    r"^\s*([A-Za-z_][\w ./-]*?):\s*(-?\d+(?:\.\d+)?)\s+apps:\s*(-?\d+(?:\.\d+)?)(.*)$"
)

# 出現這些開頭代表已離開 Estimated power use 區塊（或不是耗電列）
NON_POWER_PREFIXES = (
    "cpu freqs",
    "total cpu time",
    "total screen-off",
    "screen-off cpu",
    "cpu times per freq",
    "starts",
    "wifi ap wakeups",
    "user activity",
    "wakeup reason",
    "screen brightnesses",
    "connectivity",
    "total full wakelock",
    "total partial wakelock",
    "device light",
    "device full",
    "idle mode",
    "time on battery",
    "per-app",
    "wifi multicast",
)
EXCLUDED_POWER_NAMES = {
    "capacity",
    "global",
    "computed drain",
    "actual drain",
    "rated",
    "typical",
}

UID_RE = re.compile(r"^\s*(?:Uid\s+)?(?:u(\d+)a(\d+)|(\d{1,7}))\b", re.IGNORECASE)
USER_APP_RE = re.compile(r"\bu\d+a\d+\b", re.IGNORECASE)


# ------------------------------------------------------------------ ADB ----

def run_adb_shell(args: list[str], timeout: int = 15, check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["adb", "shell", *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=check,
    )


def get_prop(prop_name: str) -> str | None:
    try:
        res = run_adb_shell(["getprop", prop_name], timeout=5)
        val = (res.stdout or "").strip()
        return val if val else None
    except Exception:
        return None


def get_device_info() -> dict[str, str | None]:
    brand = get_prop("ro.product.brand")
    model = get_prop("ro.product.model")
    device = get_prop("ro.product.device")
    android_ver = get_prop("ro.build.version.release")
    sdk_ver = get_prop("ro.build.version.sdk")
    build_id = get_prop("ro.build.display.id")

    if brand and model and not model.lower().startswith(brand.lower()):
        model_display = f"{brand.capitalize()} {model}"
    else:
        model_display = model or brand or device

    android_display = None
    if android_ver and sdk_ver:
        android_display = f"Android {android_ver} (API {sdk_ver})"
    elif android_ver:
        android_display = f"Android {android_ver}"

    return {"model": model_display, "android": android_display, "build": build_id}


def get_stats_from_adb() -> str:
    try:
        result = run_adb_shell(["dumpsys", "batterystats"], timeout=60, check=True)
        return result.stdout.replace("\r", "")
    except FileNotFoundError:
        sys.exit("找不到 adb。請在 Termux 安裝 android-tools，或改用 --file 讀取存檔。")
    except subprocess.TimeoutExpired:
        sys.exit("adb 讀取逾時，請確認連線狀態後再試。")
    except subprocess.CalledProcessError as e:
        err = (e.stderr or "").strip()
        sys.exit(f"讀取失敗：{err or e}")


def read_stats_from_file(file_path: str) -> str:
    p = Path(file_path)
    if not p.is_file():
        sys.exit(f"找不到指定的檔案：{file_path}")
    try:
        return p.read_text(encoding="utf-8", errors="replace").replace("\r", "")
    except Exception as e:
        sys.exit(f"讀取檔案失敗：{e}")


# ------------------------------------------------------------ 基本工具 ----

def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip())


def extract_summary_section(text: str) -> str:
    """取 'Statistics since last charge:' 起算、下一個 'Statistics since' 之前的區段。"""
    start = text.find(STATS_HEADER)
    if start == -1:
        return text
    sub = text[start:]
    idx = sub.find(STATS_NEXT_HEADER, len(STATS_HEADER))
    return sub[:idx] if idx != -1 else sub


STRICT_MASK = False


def mask_email_match(match: re.Match) -> str:
    if STRICT_MASK:
        return "[EMAIL]"
    local = match.group(1)
    domain = match.group(2)
    if not local:
        masked_local = "***"
    elif len(local) == 1:
        masked_local = f"{local}***"
    else:
        masked_local = f"{local[0]}***{local[-1]}"
    return f"{masked_local}@{domain}"


def mask_emails(text: str) -> str:
    """將電子信箱去識別化，例如 alice@gmail.com -> a***e@gmail.com。"""
    return re.sub(
        r"(?<![@\w.%+-])([A-Za-z0-9._%+*-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b",
        mask_email_match,
        text,
    )


def parse_duration_to_hours(duration_str: str) -> float | None:
    units = {"d": 86400.0, "h": 3600.0, "m": 60.0, "s": 1.0, "ms": 0.001}
    tokens = re.findall(r"(\d+(?:\.\d+)?)\s*(ms|d|h|m|s)(?![A-Za-z])", duration_str)
    if not tokens:
        return None
    total_seconds = sum(float(amount) * units[unit] for amount, unit in tokens)
    return total_seconds / 3600.0


# ----------------------------------------------------------------- UID ----

def extract_uid_token(name: str) -> tuple[str | None, str | None]:
    """
    從項目名稱開頭擷取 UID。回傳 (raw_token, numeric_uid)。
    u0a182 -> ('u0a182', '10182')；u10a204 -> ('u10a204', '1010204')；1041 -> ('1041', '1041')
    """
    m = UID_RE.match(name)
    if not m:
        return None, None
    if m.group(2) is not None:
        user = int(m.group(1))
        app = int(m.group(2))
        return f"u{user}a{app}".lower(), str(user * 100000 + 10000 + app)
    return m.group(3), m.group(3)


_package_map: dict[int, list[str]] | None = None
_cmd_uid_supported: bool | None = None


def _load_package_map() -> dict[int, list[str]]:
    """只執行一次 dumpsys package，建立 appId -> [套件] 對照表（跨使用者共用 appId）。"""
    global _package_map
    if _package_map is not None:
        return _package_map
    mapping: dict[int, list[str]] = {}
    try:
        res = run_adb_shell(["dumpsys", "package"], timeout=60)
        current_pkg: str | None = None
        if res.returncode == 0 and res.stdout:
            for line in res.stdout.splitlines():
                if line and not line[0].isspace():
                    current_pkg = None
                    continue
                pkg_m = re.match(r"^\s*Package \[([^\]]+)\]", line)
                if pkg_m:
                    current_pkg = pkg_m.group(1).strip()
                    continue
                if re.match(r"^\s*SharedUser \[", line):
                    current_pkg = None
                    continue
                uid_m = re.match(r"^\s*(?:userId|appId)=(\d+)\b", line)
                if uid_m and current_pkg:
                    app_id = int(uid_m.group(1)) % 100000
                    lst = mapping.setdefault(app_id, [])
                    if current_pkg not in lst:
                        lst.append(current_pkg)
    except Exception:
        pass
    _package_map = mapping
    return mapping


def query_packages_by_uid(num_uid: str | None) -> list[str]:
    """先用 cmd package --uid 精準查詢；不支援或查無結果時用快取的套件表。"""
    global _cmd_uid_supported
    if not num_uid:
        return []

    if _cmd_uid_supported is not False:
        try:
            res = run_adb_shell(["cmd", "package", "list", "packages", "--uid", num_uid], timeout=8)
            if res.returncode != 0:
                _cmd_uid_supported = False
            else:
                _cmd_uid_supported = True
                pkgs: list[str] = []
                for line in (res.stdout or "").splitlines():
                    line = line.strip()
                    if line.startswith("package:"):
                        pkg = line.split(":", 1)[1].strip().split()[0]
                        if pkg and pkg not in pkgs:
                            pkgs.append(pkg)
                if pkgs:
                    return pkgs
        except Exception:
            _cmd_uid_supported = False

    try:
        return list(_load_package_map().get(int(num_uid) % 100000, []))
    except ValueError:
        return []


def resolve_uids_packages(rows: list[dict], offline: bool = False) -> dict[str, list[str]]:
    """只針對傳入項目涉及的 UID 反查套件；離線讀檔時跳過。"""
    if offline:
        return {}
    resolved: dict[str, list[str]] = {}
    for item in rows:
        _, num_uid = extract_uid_token(item["name"])
        if not num_uid or num_uid in resolved:
            continue
        resolved[num_uid] = query_packages_by_uid(num_uid)
    return resolved


def format_uid_label(name: str, uid_pkgs_map: dict[str, list[str]]) -> str:
    _, num_uid = extract_uid_token(name)
    pkgs = uid_pkgs_map.get(num_uid or "")
    if not pkgs:
        aid = AID_NAMES.get(num_uid or "")
        return f"{name} [AID {aid}]" if aid else name
    preview = ", ".join(pkgs[:2]) + (" 等" if len(pkgs) > 2 else "")
    return f"{name} [{preview}]"


# ------------------------------------------------------------- Wakelock ----

def _collect_wakelock_block(text: str, header_re: re.Pattern, line_re: re.Pattern) -> list[str]:
    """
    只取標題後面「連續」的 wake lock 行，且縮排需與第一筆相同；
    遇到第一個不符合的非空行就結束，避免混入 per-UID 區段的重複行。
    """
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if header_re.match(l)), None)
    if idx is None:
        return []
    entries: list[str] = []
    entry_indent: int | None = None
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if not line_re.match(l):
            break
        ind = indent_of(l)
        if entry_indent is None:
            entry_indent = ind
        elif ind != entry_indent:
            break
        entries.append(l)
    return entries


def _row_to_lock(row_m: re.Match) -> dict | None:
    name = re.sub(r"\s+", " ", row_m.group(1).strip()) or "(unnamed)"
    hours = parse_duration_to_hours(row_m.group(2).strip())
    if hours is None or hours <= 0:
        return None
    mx = re.search(r"\bmax=(\d+)", row_m.string)
    rn = re.search(r"\(running for (\d+)ms\)", row_m.string)
    ac = re.search(r"\bactual=(\d+)", row_m.string)
    return {
        "name": name,
        "hours": hours,
        "minutes": hours * 60.0,
        "count": int(row_m.group(3)),
        "max_ms": int(mx.group(1)) if mx else None,
        "running_ms": int(rn.group(1)) if rn else None,
        "actual_ms": int(ac.group(1)) if ac else None,
        "merged_count": 1,
    }


def parse_kernel_wakelocks(text: str, top_n: int = 10) -> list[dict]:
    locks: list[dict] = []
    for line in _collect_wakelock_block(text, KERNEL_HEADER_RE, KERNEL_LINE_RE):
        row_m = KERNEL_ROW_RE.match(line)
        if not row_m:
            continue
        lock = _row_to_lock(row_m)
        if lock:
            locks.append(lock)
    locks.sort(key=lambda item: item["hours"], reverse=True)
    return locks[:top_n]


def parse_partial_wakelocks(
    text: str,
    top_n: int = 10,
    hide_wm: bool = False,
    merge_wl: bool = False,
) -> list[dict]:
    raw_locks: list[dict] = []
    for line in _collect_wakelock_block(text, PARTIAL_HEADER_RE, PARTIAL_LINE_RE):
        row_m = PARTIAL_ROW_RE.match(line)
        if not row_m:
            continue
        lock = _row_to_lock(row_m)
        if not lock:
            continue
        if hide_wm and re.search(r"\bWindowManager\b", lock["name"], re.IGNORECASE):
            continue
        raw_locks.append(lock)

    deduped: list[dict] = []
    seen_keys: set[tuple[str, float, int]] = set()
    for item in sorted(raw_locks, key=lambda x: x["hours"], reverse=True):
        key = (item["name"].lower(), round(item["minutes"], 2), item["count"])
        if key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(item)

    if merge_wl:
        merged_map: dict[str, dict] = {}
        for item in deduped:
            key = item["name"].lower()
            if key not in merged_map:
                merged_map[key] = dict(item)
            else:
                acc = merged_map[key]
                acc["hours"] += item["hours"]
                acc["minutes"] += item["minutes"]
                acc["count"] += item["count"]
                if item.get("max_ms") is not None:
                    acc["max_ms"] = max(acc.get("max_ms") or 0, item["max_ms"])
                if item.get("running_ms") is not None:
                    acc["running_ms"] = max(acc.get("running_ms") or 0, item["running_ms"])
                if item.get("actual_ms") is not None:
                    acc["actual_ms"] = (acc.get("actual_ms") or 0) + item["actual_ms"]
                acc["merged_count"] += 1
        deduped = list(merged_map.values())

    deduped.sort(key=lambda item: item["hours"], reverse=True)
    return deduped[:top_n]


# ---------------------------------------------------------- 估算耗電 ----

def _item_name(line: str) -> str:
    s = line.strip()
    m = re.match(r"^((?:UID|Uid)\s+[^\s:]+|[^:]+?)(?:\s*:|$)", s)
    return m.group(1).strip() if m else s


def _power_block_lines(text: str) -> list[tuple[str, bool]]:
    """
    回傳 Estimated power use 區塊內的 (行, 是否為項目起始行)。
    不依賴標題縮排：
      - 縮排比上一個項目深 -> 該項目的延續行
      - 符合項目格式 -> 新項目
      - 項目名稱屬於非耗電列（Cpu times per freq / Starts / ...）或其他格式 -> 區塊結束
    """
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if POWER_HEADER_RE.match(l)), None)
    if idx is None:
        return []

    out: list[tuple[str, bool]] = []
    last_indent = -1
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if OTHER_SECTION_RE.match(l):
            break
        ind = indent_of(l)
        if out and ind > last_indent:
            out.append((l, False))
            continue
        if POWER_ITEM_START_RE.match(l):
            if _item_name(l).lower().startswith(NON_POWER_PREFIXES):
                break
            out.append((l, True))
            last_indent = ind
            continue
        break
    return out


def _num(pattern: str, extra: str) -> float | None:
    m = re.search(pattern, extra, re.IGNORECASE)
    if not m:
        return None
    try:
        return float(m.group(1))
    except ValueError:
        return None


def _format_num(val: float) -> str:
    s = f"{val:.6f}".rstrip("0").rstrip(".")
    return s if s else "0"


def parse_power_items(text: str, merge_same_name: bool = False) -> list[dict]:
    """解析 'Estimated power use' 區塊。舊版輸出以「Including smearing」後的數值為排序依據。"""
    items: list[dict] = []

    # 第一階段：把「項目起始行 + 其縮排更深的延續行」合併成一筆
    # （Android 15 的 UID 明細在下一行，例如 "      cpu=185 mobile_radio=25.9 ..."）
    entries: list[dict] = []
    last: dict | None = None
    for line, is_start in _power_block_lines(text):
        g = POWER_GLOBAL_ROW_RE.match(line)
        if g:
            entries.append({
                "name": f"[全域] {g.group(1).strip()}",
                "raw": float(g.group(2)),
                "extra": g.group(4),
            })
            last = None
            continue
        if is_start:
            m = POWER_ITEM_RE.match(line)
            last = None
            if not m:
                continue
            name = re.sub(r"\s+", " ", m.group(1).strip())
            if name.lower() in EXCLUDED_POWER_NAMES:
                continue
            last = {"name": name, "raw": float(m.group(2)), "extra": m.group(3)}
            entries.append(last)
        elif last is not None:
            last["extra"] += " " + line.strip()

    for ent in entries:
        name = ent["name"]
        raw_mah = ent["raw"]
        extra = ent["extra"]

        if raw_mah <= 0:
            continue

        parts: dict[str, float] = {}
        for k, v in re.findall(r"(?<![:\w])([a-z_]+)=(-?\d+(?:\.\d+)?)", extra):
            if k in ("proportional", "reattributed"):
                continue
            k = {"wake": "wakelock", "sensor": "sensors", "gps": "gnss", "radio": "mobile_radio"}.get(k, k)
            parts.setdefault(k, float(v))

        smeared = _num(r"Including smearing:\s*(-?[\d.]+)", extra)
        mah = smeared if (smeared is not None and smeared > 0) else raw_mah
        is_smeared = smeared is not None and smeared > 0
        unlisted = 0.0
        if parts and not is_smeared and re.match(r"(?i)uid\s", name):
            unlisted = max(0.0, mah - sum(parts.values()))

        items.append({
            "name": name,
            "mah": mah,
            "raw": raw_mah,
            "smeared": smeared is not None and smeared > 0 and abs(smeared - raw_mah) > 1e-9,
            "cpu_num": _num(r"\bcpu=(-?[\d.]+)", extra),
            "wake_num": _num(r"\bwake(?:\s?lock)?=(-?[\d.]+)", extra),
            "screen_num": _num(r"\bscreen=(-?[\d.]+)", extra),
            "parts": parts,
            "unlisted": unlisted,
            "is_user_app": bool(USER_APP_RE.search(name)),
            "is_global": name.startswith("[全域]"),
            "merged_count": 1,
        })

    if merge_same_name:
        merged_map: dict[str, dict] = {}
        for item in items:
            key = item["name"].lower()
            if key not in merged_map:
                merged_map[key] = dict(item)
            else:
                acc = merged_map[key]
                acc["mah"] += item["mah"]
                acc["raw"] += item["raw"]
                acc["merged_count"] += 1
                for k in ("cpu_num", "wake_num", "screen_num"):
                    if item[k] is not None:
                        acc[k] = (acc[k] or 0.0) + item[k]
                merged_parts = dict(acc.get("parts", {}))
                for pk, pv in item.get("parts", {}).items():
                    merged_parts[pk] = merged_parts.get(pk, 0.0) + pv
                acc["parts"] = merged_parts
        items = list(merged_map.values())

    items.sort(key=lambda item: item["mah"], reverse=True)
    return items


# --------------------------------------------------------- 摘要欄位 ----

def find_value(text: str, label: str) -> float | None:
    match = re.search(rf"^\s*{re.escape(label)}:\s*([-\d.]+)\s*mAh\b", text, re.MULTILINE)
    return float(match.group(1)) if match else None


def find_raw_line(text: str, label: str) -> str | None:
    match = re.search(rf"^\s*{re.escape(label)}:\s*(.+)$", text, re.MULTILINE)
    return match.group(1).strip() if match else None


def find_duration_hours(text: str, label: str) -> float | None:
    raw = find_raw_line(text, label)
    if not raw:
        return None
    before_paren = raw.split("(", 1)[0].strip()
    hours = parse_duration_to_hours(before_paren)
    if hours is not None:
        return hours
    return parse_duration_to_hours(raw)


def find_screen_off_uptime_hours(summary: str) -> float | None:
    """格式：'X (95.0%) realtime, Y (1.4%) uptime'；Y 在 '(pct%) uptime' 之前。"""
    raw = find_raw_line(summary, "Time on battery screen off")
    if not raw:
        return None
    m = re.search(r"realtime,\s*(.+?)\s*\([\d.]+%\)\s*uptime", raw, re.IGNORECASE)
    if not m:
        return None
    return parse_duration_to_hours(m.group(1).strip())


def find_total_uptime_hours(summary: str) -> float | None:
    raw = find_raw_line(summary, "Time on battery")
    if not raw:
        return None
    m = re.search(r"realtime,\s*(.+?)\s*\([\d.]+%\)\s*uptime", raw, re.IGNORECASE)
    return parse_duration_to_hours(m.group(1).strip()) if m else None


def find_power_model(text: str) -> tuple[float, float, float] | None:
    """從 Capacity 列取 (computed drain, actual 下限, actual 上限)。"""
    m = re.search(
        r"Computed drain:\s*([\d.]+),\s*actual drain:\s*([\d.]+)(?:\s*-\s*([\d.]+))?",
        text,
    )
    if not m:
        return None
    lo = float(m.group(2))
    hi = float(m.group(3)) if m.group(3) else lo
    return float(m.group(1)), lo, hi


def is_component(item: dict) -> bool:
    """非 UID 列（Screen / Idle / Cell standby / Unaccounted / [全域] ...）視為元件。"""
    return item.get("is_global", False) or not re.match(r"^(?:UID|Uid)\s", item["name"])


def fmt_mah(v: float) -> str:
    """小於 1 mAh 時多顯示小數，避免出現 0.0。"""
    if v >= 1.0:
        return f"{v:.1f}"
    if v >= 0.01:
        return f"{v:.2f}"
    return "<0.01"


def find_profile_capacity(text: str) -> tuple[float, float | None, float | None] | None:
    """Capacity 列：'Capacity: 6000, Rated: 5830, Typical: 6000, ...'（電源設定檔容量）。"""
    m = re.search(
        r"Capacity:\s*([\d.]+)(?:,\s*Rated:\s*([\d.]+))?(?:,\s*Typical:\s*([\d.]+))?",
        text,
    )
    if not m:
        return None
    return (
        float(m.group(1)),
        float(m.group(2)) if m.group(2) else None,
        float(m.group(3)) if m.group(3) else None,
    )


def fmt_pct(part: float | None, whole: float | None) -> str:
    if part is None or whole is None or whole <= 0:
        return "N/A"
    return f"{part / whole * 100:.1f}%"


def fmt_rate(
    mah: float | None,
    hours: float | None,
    est_cap: float | None = None,
    learned_cap: float | None = None,
    counter_cap: float | None = None,
) -> str:
    if mah is None or hours is None or hours <= 0:
        return "N/A"
    rate = mah / hours
    parts: list[str] = []
    if counter_cap and counter_cap > 0:
        parts.append(f"counter 基準 {rate / counter_cap * 100:.2f}%/h ← 跨次比較以此為準")
    if est_cap and est_cap > 0:
        if not (counter_cap and abs(est_cap - counter_cap) < 1):
            lbl = f"估計容量 {est_cap:.0f} 基準" if counter_cap else "標準"
            parts.append(f"{lbl} {rate / est_cap * 100:.2f}%/h")
    if learned_cap and learned_cap > 0 and learned_cap != est_cap:
        parts.append(f"學習 {rate / learned_cap * 100:.2f}%/h")
    if parts:
        return f"{rate:.1f} mAh/h（{'｜'.join(parts)}）"
    return f"{rate:.1f} mAh/h"


# ------------------------------------------------------------- 輸出 ----

HOST_RE = re.compile(r"\d{1,3}(?:[_.]\d{1,3}){3}(?:[_:]\d{2,5})?")
HIST_LINE_RE = re.compile(
    r"^\s*(0|\+?(?:\d+d)?(?:\d+h)?(?:\d+m)?(?:\d+s)?\d+ms)\s+\(\d+\)\s+(\d{3})\s+(.*)$"
)


def mask_source(name: str) -> str:
    """來源檔名常含區網 IP 與無線偵錯 port，預設遮蔽。"""
    return HOST_RE.sub("[HOST]", name)


def read_props(path: str) -> dict[str, str | None]:
    """讀 key=value 的 getprop 存檔（dump_battery.sh 產生），讓離線報告也有機型與 Android 版本。"""
    props: dict[str, str] = {}
    try:
        for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                props[k.strip()] = v.strip()
    except OSError:
        return {}
    brand, model = props.get("ro.product.brand"), props.get("ro.product.model")
    if brand and model and not model.lower().startswith(brand.lower()):
        model_display = f"{brand.capitalize()} {model}"
    else:
        model_display = model or brand or props.get("ro.product.device")
    rel, sdk = props.get("ro.build.version.release"), props.get("ro.build.version.sdk")
    android = f"Android {rel} (API {sdk})" if rel and sdk else (f"Android {rel}" if rel else None)
    extras = [(k, v) for k, v in props.items() if (k.startswith("sys.") or k.startswith("settings.")) and v]
    return {
        "model": model_display or None,
        "android": android,
        "build": props.get("ro.build.display.id") or None,
        "context": props.get("test_context") or None,
        "extras": extras,
    }


def parse_discharge_bounds(summary: str) -> tuple[int, int] | None:
    lo = re.search(r"Amount discharged \(lower bound\):\s*(\d+)", summary)
    hi = re.search(r"Amount discharged \(upper bound\):\s*(\d+)", summary)
    if not (lo and hi):
        return None
    return int(lo.group(1)), int(hi.group(1))


def _hist_hours(tok: str) -> float:
    if tok == "0":
        return 0.0
    mm = re.match(r"\+?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?(\d+)ms", tok)
    d, h, m, s, ms = (int(x or 0) for x in mm.groups()) if mm else (0, 0, 0, 0, 0)
    return d * 24 + h + m / 60 + s / 3600 + ms / 3600000


def parse_history_charge(text: str) -> list[tuple[int, int, float]]:
    """Battery History 的 (level, charge mAh, 距統計起點小時)；charge= 只在數值變動時出現。"""
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if re.match(r"^\s*Battery History", l)), None)
    if idx is None:
        return []
    out: list[tuple[int, int, float]] = []
    for l in lines[idx + 1:]:
        m = HIST_LINE_RE.match(l)
        if not m:
            continue
        ch = re.search(r"\bcharge=(\d+)", m.group(3))
        if ch:
            out.append((int(m.group(2)), int(ch.group(1)), _hist_hours(m.group(1))))
    return out


AID_NAMES = {
    "0": "root", "1000": "system", "1001": "radio", "1002": "bluetooth", "1013": "media",
    "1021": "gps", "1036": "logd", "1041": "audioserver", "1047": "cameraserver",
    "1051": "netd", "2000": "shell",
}
WAKEUP_HEADER_RE = re.compile(r"^\s*All wakeup reasons:\s*$", re.IGNORECASE)
WAKEUP_ROW_RE = re.compile(r"^\s*Wakeup reason\s+(.+?):\s+((?:\d+(?:ms|d|h|m|s)\s*)+)\((\d+) times\)")


def parse_wakeup_reasons(text: str, top_n: int = 10) -> list[dict]:
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if WAKEUP_HEADER_RE.match(l)), None)
    if idx is None:
        return []
    rows: list[dict] = []
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if not re.match(r"^\s*Wakeup reason\s", l):
            break
        m = WAKEUP_ROW_RE.match(l)
        if not m:
            continue
        hours = parse_duration_to_hours(m.group(2).strip())
        if hours is None:
            continue
        rows.append({"name": m.group(1).strip(), "hours": hours, "count": int(m.group(3))})
    rows.sort(key=lambda r: r["hours"], reverse=True)
    return rows[:top_n]


def history_stats(hist: list[tuple[int, int, float]], battery_hours: float | None) -> dict | None:
    """Battery History 的放電段統計。dump 在充電中擷取時，後段 charge 會回升：
    放電終點取 charge 最低的取樣（第一次出現），不把充電後的電量當終點。"""
    if len(hist) < 2:
        return None
    min_i = min(range(len(hist)), key=lambda i: (hist[i][1], i))
    rise = hist[-1][1] - hist[min_i][1]
    end_i = min_i if (min_i != len(hist) - 1 and rise >= 10) else len(hist) - 1
    (l0, c0, t0), (l1, c1, t1) = hist[0], hist[end_i]
    dl, dc, dt = l0 - l1, c0 - c1, t1 - t0
    if dl <= 0 or dt <= 0 or dc <= 0:
        return None
    per1 = dc / dl
    return {
        "l0": l0, "c0": c0, "l1": l1, "c1": c1, "dl": dl, "dc": dc, "dt": dt,
        "per1": per1, "cap100": per1 * 100.0, "reliable": dl >= 5,
        "coverage": (dt / battery_hours) if battery_hours else 1.0,
        "tail_charging": end_i != len(hist) - 1,
        "tail_level": hist[-1][0], "tail_rise": rise, "tail_hours": hist[-1][2],
    }


def history_windows(hist: list[tuple[int, int, float]], per1: float, n: int = 5) -> list[str]:
    """每累積 ≥0.9 個 1% 級距（約 per1 mAh）取一個視窗，避免把幾 mAh 的細碎取樣當成級距。"""
    if len(hist) < 2 or per1 <= 0:
        return []
    out: list[str] = []
    anchor = hist[0]
    for s in hist[1:]:
        d = anchor[1] - s[1]
        if d >= per1 * 0.9:
            h = s[2] - anchor[2]
            if h > 0:
                out.append(f"L{s[0]} {d} mAh/{h:.2f} h = {d / h:.1f} mAh/h")
            anchor = s
    return out[-n:]


def multiuser_note(names: list[str]) -> str | None:
    """同一 appId 在不同 user（u0a / u10a / u10s）分列時提示，避免當成不同程式或重複加總。"""
    seen: dict[tuple[str, str], set[str]] = {}
    for nm in names:
        m = re.search(r"\bu(\d+)([ais])(\d+)\b", nm)
        if m:
            seen.setdefault((m.group(2), m.group(3)), set()).add(f"u{m.group(1)}{m.group(2)}{m.group(3)}")
    dup = [sorted(v) for v in seen.values() if len(v) > 1]
    if not dup:
        return None
    ex = "；".join(" / ".join(d) for d in dup[:3])
    return (
        f"※ 同一 App 在不同 user（工作設定檔、Secure Folder、雙開等）會分列：{ex}。"
        "它們是同一個 appId 的不同副本，不是不同程式；加總前請先合併。"
    )

BATT_CHANGED_RE = re.compile(
    r"^(\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?)\s+Sending ACTION_BATTERY_CHANGED:\s*(.*)$", re.M
)
EVENT_RE = re.compile(
    r"^(\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?)\s+android\.intent\.action\.(ACTION_POWER_CONNECTED|ACTION_POWER_DISCONNECTED)\s*$",
    re.M,
)


def _parse_log_ts(ts: str):
    """dumpsys battery 的 'MM-DD HH:MM:SS(.mmm)'（無年份）→ datetime（年份暫用 2000）；格式不符回傳 None。"""
    fmt = "%Y-%m-%d %H:%M:%S.%f" if "." in ts else "%Y-%m-%d %H:%M:%S"
    try:
        return datetime.strptime("2000-" + ts, fmt)
    except ValueError:
        return None


def parse_changed_rows(text: str) -> list[dict]:
    """BattActionChangedLogBuffer 的 ACTION_BATTERY_CHANGED 取樣；缺欄位的值為 None，多份檔案重疊時依內容去重。"""
    rows: dict[tuple, dict] = {}
    for m in BATT_CHANGED_RE.finditer(text):
        t = _parse_log_ts(m.group(1))
        if t is None:
            continue
        kv = dict(re.findall(r"(\w+):(-?[\w.]+)", m.group(2)))

        def _i(k: str) -> int | None:
            try:
                return int(kv[k])
            except (KeyError, ValueError):
                return None

        r = {"t": t, "status": _i("status"), "level": _i("level"), "cc": _i("cc"), "cur": _i("current_avg"),
             "volt": _i("voltage"), "temp": _i("temperature"), "ac": kv.get("ac") == "true"}
        rows[(r["t"], r["status"], r["level"], r["cc"], r["cur"])] = r
    return sorted(rows.values(), key=lambda r: r["t"])


def charge_counter_ratio(text: str) -> dict | None:
    """用 BattActionChangedLogBuffer 的「充電中」連續取樣，比較 counter 增量與 current_avg 對時間的積分。
    ratio = counter Δ / 電流積分；≈1 代表 counter 為真實 mAh，明顯 <1 代表 counter 是縮放值。
    取樣需 status=2、間隔 ≤10 分鐘、至少 5 筆、電量上升 ≥5%；否則回傳 None（安全略過）。
    回傳最長的一段（電量上升最多），並在 "segments" 列出所有符合條件的充電段（依時間）。"""
    # 多份 battery.txt 的環形緩衝可能重疊：parse_changed_rows 已依內容去重並依時間排序，
    # 否則同一段充電被重複計入、或時間倒退，會污染電流積分與 counter Δ
    rows = [r for r in parse_changed_rows(text) if None not in (r["status"], r["level"], r["cc"], r["cur"])]
    segs: list[dict] = []
    seg: list[dict] = []

    def flush() -> None:
        if len(seg) >= 5 and seg[-1]["level"] - seg[0]["level"] >= 5:
            integ = 0.0
            for x, y in zip(seg, seg[1:]):
                integ += (x["cur"] + y["cur"]) / 2.0 * (y["t"] - x["t"]).total_seconds() / 3600.0
            dcc = (seg[-1]["cc"] - seg[0]["cc"]) / 1000.0
            if integ > 50 and dcc > 0:
                segs.append({
                    "ratio": dcc / integ, "dcc": dcc, "integ": integ, "n": len(seg),
                    "dl": seg[-1]["level"] - seg[0]["level"], "l0": seg[0]["level"], "l1": seg[-1]["level"],
                    "t0": seg[0]["t"], "t1": seg[-1]["t"],
                })

    for r in rows:
        if r["status"] != 2 or r["cur"] <= 0:
            flush()
            seg = []
            continue
        if seg and (r["t"] - seg[-1]["t"]).total_seconds() > 600:
            flush()
            seg = []
        seg.append(r)
    flush()
    if not segs:
        return None
    best = dict(max(segs, key=lambda x: (x["dl"], x["n"])))
    best["segments"] = sorted(segs, key=lambda x: x["t0"])
    return best


def detect_charge_stop(rows: list[dict]) -> dict | None:
    """充電中（status 2）轉為 NOT_CHARGING（status 4）且仍插著充電器（ac:true）的最後一次事件。
    只認「看得到轉換」的取樣；緩衝一開始就是 status 4 的情況不判定。"""
    ev = None
    for i in range(1, len(rows)):
        x, y = rows[i - 1], rows[i]
        if x["status"] == 2 and y["status"] == 4 and y["ac"] and (y["t"] - x["t"]).total_seconds() <= 600:
            ev = i
    if ev is None:
        return None
    first = rows[ev]
    run = [first]
    for r in rows[ev + 1:]:
        if r["status"] == 4 and r["ac"]:
            run.append(r)
        else:
            break
    after = run[1:]
    out = {"t": first["t"], "level": first["level"], "cc": first["cc"], "cur": first["cur"], "n_after": len(after)}
    if after:
        curs = [abs(r["cur"]) for r in after if r["cur"] is not None]
        out["span_min"] = (after[-1]["t"] - first["t"]).total_seconds() / 60.0
        out["max_abs_cur"] = max(curs) if curs else None
        out["volt0"], out["volt1"] = first["volt"], after[-1]["volt"]
        out["temp0"], out["temp1"] = first["temp"], after[-1]["temp"]
    return out


def _event_datetimes(text: str, kind: str, ref: datetime) -> list[datetime]:
    """EventLogBuffer 的插拔事件（無年份）→ 以 ref 的年份補齊；晚於 ref 一天以上則視為前一年。"""
    out: list[datetime] = []
    for m in EVENT_RE.finditer(text):
        if m.group(2) != kind:
            continue
        t0 = _parse_log_ts(m.group(1))
        if t0 is None:
            continue
        try:
            t = t0.replace(year=ref.year)
            if t > ref + timedelta(days=1):
                t = t.replace(year=ref.year - 1)
        except ValueError:
            continue
        out.append(t)
    return sorted(out)


def reset_unplug_note(bat_text: str, reset_str: str) -> str | None:
    """RESET:TIME 與拔電事件只差 ≤10 秒 → 拔電自動重置的提示；沒有 battery.txt 或對不上時回傳 None。"""
    if not bat_text:
        return None
    mt = re.match(r"(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})(?:-(\d+))?", reset_str)
    if not mt:
        return None
    try:
        ms = int((mt.group(7) or "0").ljust(3, "0")[:3])
        rt = datetime(*[int(x) for x in mt.groups()[:6]], microsecond=ms * 1000)
    except ValueError:
        return None
    evs = [t for t in _event_datetimes(bat_text, "ACTION_POWER_DISCONNECTED", rt) if t <= rt + timedelta(seconds=2)]
    if not evs:
        return None
    d = (rt - evs[-1]).total_seconds()
    if d > 10:
        return None
    return (
        f"※ 統計起點在拔電（{evs[-1]:%m-%d %H:%M:%S}）後 {max(d, 0.0):.1f} 秒：疑似拔電自動重置（上一份統計已清除）。\n"
        "※ AOSP 規則（拔電時檢查）：①先前 status=FULL 或拔電 level≥90；②dischargeLevel<20 且拔電 level≥80；③高放電累計≥200%。"
        "三星在保護上限停充（status=4）後拔電也會重置：M127F 實測 level=85 status=4 dischargeLevel=85 highAmount=79，三項 AOSP 條件都不成立，"
        "應是廠商另加的規則（推論）。只充一部分是否重置未知；拔電後立刻 adb logcat -d | grep \"Resetting battery stats\" 可直接確認。"
    )


def plug_stop_note(bat_text: str, stats_end: datetime) -> str | None:
    """統計結束時間 ≈ 插電時間（Time on battery 在插電時停止），且 battery 檔的取樣明顯更晚時提示。"""
    if not bat_text:
        return None
    conns = [t for t in _event_datetimes(bat_text, "ACTION_POWER_CONNECTED", stats_end)
             if abs((t - stats_end).total_seconds()) <= 10]
    rows = parse_changed_rows(bat_text)
    if not conns or not rows:
        return None
    try:
        last = rows[-1]["t"].replace(year=stats_end.year)
    except ValueError:
        return None
    gap_min = (last - stats_end).total_seconds() / 60.0
    if gap_min < 1:
        return None
    return (
        f"※ 統計結束 ≈ 插電時間 {conns[-1]:%m-%d %H:%M:%S}（Time on battery 在插電時停止）：這份 dump 不是插電當下擷取，"
        f"battery 檔最後取樣 {last:%m-%d %H:%M:%S}（晚 {gap_min:.0f} 分鐘），插電後的充電段不在放電統計內。"
    )


def counter_unit_mah(info: dict) -> float | None:
    """charge counter 取樣全為某單位（mAh）整數倍且 ≈ 電量千分比 × 單位 時回傳該單位（每 1‰）。"""
    from math import gcd
    lvl, cnt = info.get("level"), info.get("counter_uah")
    samples = [c for c in info.get("cc_samples", []) if c > 0]
    if cnt:
        samples = samples + [cnt]
    if len(samples) < 3 or not lvl or not cnt:
        return None
    g = 0
    for c in samples:
        g = gcd(g, c)
    if g >= 1000 and abs(cnt / g / 10.0 - lvl) <= 2:
        return g / 1000.0
    return None


def parse_dumpsys_battery(text: str) -> dict:
    """Samsung 與 AOSP 的 dumpsys battery；每個欄位缺少都安全略過。"""
    out: dict = {}
    m = re.search(r"^\s*level:\s*(\d+)", text, re.M)
    out["level"] = int(m.group(1)) if m else None
    m = re.search(r"^\s*Charge counter:\s*(\d+)", text, re.M | re.I)
    out["counter_uah"] = int(m.group(1)) if m else None
    log_cc = [int(x) for x in re.findall(r"\bcc:(\d+)", text)]
    log_lv = [int(x) for x in re.findall(r"ACTION_BATTERY_CHANGED:\s*level:(\d+)", text)]
    out["cc_samples"] = log_cc
    out["levels"] = log_lv
    out["protection_log"] = sorted(set(re.findall(r"\bprotection:(-?\d+)", text)))
    out["cycle_log"] = sorted(set(re.findall(r"\bcycle_count:(-?\d+)", text)))
    cur = [int(x) for x in re.findall(r"\bcurrent_avg:(-?\d+)", text)]
    out["current_avg"] = cur
    out["charge_ratio"] = charge_counter_ratio(text)
    out["stop_event"] = detect_charge_stop(parse_changed_rows(text))
    for key, pat in (
        ("protect_mode", r"mProtectBatteryMode:\s*(\S+)"),
        ("protect_threshold", r"mProtectionThreshold:\s*(\S+)"),
        ("protect_threshold_max", r"mMaximumProtectionThreshold:\s*(\S+)"),
        ("full_capacity_enable", r"mFullCapacityEnable:\s*(\S+)"),
        ("bsoh", r"mSavedBatteryBsoh:\s*(\S+)"),
        ("asoc", r"mSavedBatteryAsoc:\s*\[?(\S+?)\]?\s*$"),
        ("first_use", r"battery FirstUseDate:\s*\[?(\S+?)\]?\s*$"),
        ("usage", r"mSavedBatteryUsage:\s*\[?(\S+?)\]?\s*$"),
    ):
        mm = re.search(pat, text, re.M)
        out[key] = mm.group(1) if mm else None
    return out


def battery_service_lines(info: dict) -> list[str]:
    from math import gcd
    lines: list[str] = []
    lvl, cnt = info.get("level"), info.get("counter_uah")
    u_known = counter_unit_mah(info)
    if lvl and cnt and u_known:
        permil = cnt / 1000.0 / u_known
        line = (
            f"目前 level {lvl}%｜Charge counter {cnt / 1000:.1f} mAh = {permil:.0f}‰（{permil / 10:.1f}%）"
            f"→ 每 1% = {u_known * 10:g} mAh（固定單位 {u_known:g} mAh/‰，100% = {u_known * 1000:.0f} mAh）"
        )
        if abs(permil / 10 - lvl) >= 0.5:
            line += f"｜顯示 level 與 counter 換算差 {lvl - permil / 10:+.1f}%（level 為整數顯示，可差約 1 級，不是容量誤差）"
        lines.append(line)
    elif lvl and cnt and lvl >= 10:
        _lowlv = f"｜level 為整數，L{lvl} 時最多高估約 {100.0 / lvl:.0f}%，每 1% 請以 Battery History 為準" if lvl < 40 else ""
        lines.append(f"目前 level {lvl}%｜Charge counter {cnt / 1000:.1f} mAh → 每 1% ≈ {cnt / 1000 / lvl:.1f} mAh（隱含 100% ≈ {cnt / 1000 / lvl * 100:.0f} mAh）{_lowlv}")
    elif lvl and cnt:
        lines.append(f"目前 level {lvl}%｜Charge counter {cnt / 1000:.1f} mAh（電量 < 10%：UI 電量與 counter 在低端有偏移，不換算每 1% 與滿電容量）")
    samples = [c for c in info.get("cc_samples", []) if c > 0]
    if cnt:
        samples = samples + [cnt]
    if len(samples) >= 3:
        g = 0
        for c in samples:
            g = gcd(g, c)
        if g >= 1000 and lvl:
            k = cnt / g if cnt else None
            lines.append(f"Charge counter 取樣 {len(samples)} 筆全為 {g / 1000:g} mAh 的整數倍")
            if k and abs(k / 10.0 - lvl) <= 2:
                lines.append(
                    f"※ counter ≈ 電量千分比 × {g / 1000:g} mAh（每 1% = {g / 100:g} mAh，100% = {g * 1000 / 1000:.0f} mAh）：推論這是回報端以固定容量換算的值，"
                    "不是實測容量；mAh 與 mAh/h 以此為單位，與設定檔容量（Rated/Typical）無法直接互換。"
                )
    cr = info.get("charge_ratio")
    if cr:
        if cr["ratio"] < 0.9:
            tail = f"counter 明顯小於電流積分，較像縮放值；若成立，真實 mA ≈ 報告 mAh/h ÷ {cr['ratio']:.2f}（約 ×{1 / cr['ratio']:.2f}）"
        elif cr["ratio"] <= 1.1:
            tail = "counter 與電流積分一致，mAh 可視為真實值"
        else:
            tail = "counter 大於電流積分，電流欄位可能偏低，不做換算"
        segs = cr.get("segments") or []
        src = f"｜來源：{cr['src']}" if cr.get("src") else ""
        note = (
            "（current_avg 為瞬時值，僅作推論）" if len(segs) >= 2
            else "（單一充電段、current_avg 為瞬時值，僅作推論；需另一段不同區間／電流的充電確認）"
        )
        lines.append(
            f"充電段實測：電量 +{cr['dl']}%（{cr['n']} 筆）｜counter Δ {cr['dcc']:.0f} mAh ÷ 電流積分 {cr['integ']:.0f} mAh = {cr['ratio']:.2f}｜{tail}{src}{note}"
        )
        if len(segs) >= 2:
            rs = [x["ratio"] for x in segs]
            spread = max(rs) - min(rs)
            verdict = (
                f"比值隨區段變動（差 {spread:.2f}），不是固定常數，換算係數只能當範圍" if spread >= 0.03
                else "各段比值一致"
            )
            lines.append(
                "各充電段（取樣間隔 ≤10 分鐘才算連續）："
                + "｜".join(f"L{x['l0']}→L{x['l1']} {x['ratio']:.2f}（{x['n']} 筆）" for x in segs[:6])
                + f"｜{verdict}"
            )
    prot = []
    if info.get("protect_mode") is not None:
        prot.append(f"mProtectBatteryMode={info['protect_mode']}")
    if info.get("full_capacity_enable") is not None:
        prot.append(f"mFullCapacityEnable={info['full_capacity_enable']}")
    if info.get("protection_log"):
        prot.append("BATTERY_CHANGED 的 protection=" + "/".join(info["protection_log"]))
    if info.get("protect_threshold") is not None:
        prot.append(f"mProtectionThreshold={info['protect_threshold']}（設定值，非目前狀態）")
    if prot:
        lines.append("保護相關（原樣）：" + "｜".join(prot))
    se = info.get("stop_event")
    if se:
        txt = f"停充事件：{se['t']:%m-%d %H:%M:%S} L{se['level']} status 2→4（NOT_CHARGING，仍插著充電器）｜counter {se['cc'] / 1000:.1f} mAh"
        if u_known and se.get("cc"):
            txt += f"（{se['cc'] / 1000 / u_known / 10:.1f}%）"
        if se.get("cur") is not None:
            txt += f"｜切換瞬間電流 {se['cur']} mA"
        if se["n_after"]:
            txt += f"｜之後 {se['n_after']} 筆（{se['span_min']:.1f} 分鐘）|電流| ≤ {se['max_abs_cur']} mA"
            if se.get("volt0") is not None and se.get("volt1") is not None:
                txt += f"、電壓 {se['volt0']}→{se['volt1']} mV"
            if se.get("temp0") is not None and se.get("temp1") is not None:
                txt += f"、溫度 {se['temp0'] / 10:.1f}→{se['temp1'] / 10:.1f} °C"
        lines.append(txt)
        try:
            thr_i = int(str(info.get("protect_threshold")))
        except ValueError:
            thr_i = None
        if thr_i is not None and se["level"] == thr_i and str(info.get("protect_mode")) == "1":
            lines.append(
                f"※ 停在保護閾值 {thr_i}%（mProtectionThreshold，設定值）且 mProtectBatteryMode=1：判定為電池保護停充；"
                "BATTERY_CHANGED 的 protection 欄位停充時仍為 0，不能用來判斷保護是否作動。"
            )
        elif thr_i is not None:
            lines.append(f"※ 停充點 L{se['level']} 與保護閾值 {thr_i}%（設定值）不符或保護模式未開，停充原因未判定。")
    health = []
    for key, label in (("bsoh", "BSOH"), ("asoc", "ASOC"), ("first_use", "FirstUseDate"), ("usage", "SavedBatteryUsage")):
        if info.get(key):
            health.append(f"{label}={info[key]}")
    if info.get("cycle_log"):
        health.append("cycle_count=" + "/".join(info["cycle_log"]) + "（0 可能代表未回報）")
    if health:
        lines.append("健康相關（原樣）：" + "｜".join(health))
    cur = info.get("current_avg") or []
    low = sorted(abs(c) for c in cur if abs(c) < 100)
    if low:
        lines.append(f"current_avg：{len(cur)} 筆，|電流| < 100 mA 共 {len(low)} 筆，中位數 {low[len(low) // 2]} mA（瞬時取樣，不能直接換算成平均 mAh/h）")
    return lines

def _size_to_bytes(num: str, unit: str) -> float:
    mult = {"B": 1.0, "KB": 1024.0, "MB": 1024.0**2, "GB": 1024.0**3}
    return float(num) * mult.get(unit.upper(), 1.0)


def _fmt_bytes(b: float) -> str:
    for unit, div in (("GB", 1024.0**3), ("MB", 1024.0**2), ("KB", 1024.0)):
        if b >= div:
            return f"{b / div:.2f} {unit}"
    return f"{b:.0f} B"


def parse_wifi_stats(text: str) -> dict | None:
    """解析 'Wifi Statistics:' 區塊（時間、流量、封包、狀態、RSSI）。"""
    lines = text.splitlines()
    idx = next((i for i, l in enumerate(lines) if re.match(r"^\s*Wifi Statistics:\s*$", l, re.IGNORECASE)), None)
    if idx is None:
        return None
    base = indent_of(lines[idx])
    block: list[str] = []
    for l in lines[idx + 1:]:
        if not l.strip():
            continue
        if indent_of(l) <= base:
            break
        block.append(l.strip())

    dur = rf"({DUR_PATTERN})\s*\(([\d.]+)%\)"
    d: dict = {"states": [], "supplicant": [], "rssi": []}
    section = None
    for l in block:
        m = re.match(rf"(?i)wifi kernel active time:\s*{dur}", l)
        if m:
            d["active_h"] = parse_duration_to_hours(m.group(1)); d["active_pct"] = float(m.group(2)); continue
        m = re.match(rf"(?i)wifi (scan|sleep|idle|rx|tx) time:\s*{dur}", l)
        if m:
            k = m.group(1).lower()
            d[f"{k}_h"] = parse_duration_to_hours(m.group(2)); d[f"{k}_pct"] = float(m.group(3)); continue
        m = re.match(r"(?i)wifi (?:battery|power) drain:\s*([\d.]+)\s*mAh", l)
        if m:
            d["drain_mah"] = float(m.group(1)); continue
        m = re.match(r"(?i)wifi data (received|sent):\s*([\d.]+)\s*(B|KB|MB|GB)", l)
        if m:
            d["data_" + m.group(1).lower()] = _size_to_bytes(m.group(2), m.group(3)); continue
        m = re.match(r"(?i)wifi packets (received|sent):\s*(\d+)", l)
        if m:
            d["pkts_" + m.group(1).lower()] = int(m.group(2)); continue
        if re.match(r"(?i)wifi states:", l):
            section = "states"; continue
        if re.match(r"(?i)wifi supplicant states:", l):
            section = "supplicant"; continue
        if re.match(r"(?i)wifi rx signal strength", l):
            section = "rssi"; continue
        if section in ("states", "supplicant"):
            m = re.match(rf"([\w-]+)\s+{dur}", l)
            if m:
                d[section].append((m.group(1), parse_duration_to_hours(m.group(2)), float(m.group(3))))
        elif section == "rssi":
            m = re.match(rf"(\w+)\s*\([^)]*\):\s*{dur}", l)
            if m:
                d["rssi"].append((m.group(1), parse_duration_to_hours(m.group(2)), float(m.group(3))))
    return d if len(d) > 3 else None


def print_wifi_stats(w: dict, battery_hours: float | None, discharge: float | None) -> None:
    print("\n=== Wi‑Fi 統計 ===")
    if "active_h" in w:
        print(f"Wi‑Fi 核心活躍（kernel active）：{w['active_h']:.2f} h（{w['active_pct']:.1f}%）")
    ctl = []
    for k, label in (("sleep", "睡眠"), ("idle", "閒置"), ("rx", "接收"), ("tx", "傳送"), ("scan", "掃描")):
        if f"{k}_h" in w:
            h = w[f"{k}_h"]
            t = f"{h * 60:.1f} 分" if h >= 1 / 60 else f"{h * 3600:.1f} 秒"
            ctl.append(f"{label} {t}（{w[f'{k}_pct']:.1f}%）")
    if ctl:
        print("控制器時間：" + "｜".join(ctl))
    rx, tx = w.get("data_received"), w.get("data_sent")
    if rx is not None and tx is not None:
        per_h = ""
        if battery_hours and battery_hours > 0:
            per_h = f"｜平均每小時 收 {_fmt_bytes(rx / battery_hours)} / 送 {_fmt_bytes(tx / battery_hours)}"
        print(f"流量：收 {_fmt_bytes(rx)} / 送 {_fmt_bytes(tx)}{per_h}")
    if "pkts_received" in w and "pkts_sent" in w:
        print(f"封包：收 {w['pkts_received']:,} / 送 {w['pkts_sent']:,}")
    if "drain_mah" in w:
        print(f"Wi‑Fi 耗電（驅動回報）：{w['drain_mah']:g} mAh（佔放電 {fmt_pct(w['drain_mah'], discharge)}）")
    def _dur(h: float) -> str:
        sec = h * 3600
        return f"{sec:.1f} 秒" if sec < 90 else (f"{sec / 60:.1f} 分" if sec < 5400 else f"{h:.2f} h")

    odd = [f"state {n} {_dur(h)}" for n, h, p in w["states"] if n.lower() != "sta" and h * 3600 >= 1.0]
    odd += [f"supplicant {n} {_dur(h)}" for n, h, p in w["supplicant"] if n.lower() != "completed" and h * 3600 >= 1.0]
    if odd:
        print("非穩定連線狀態：" + "｜".join(odd))
    if w["rssi"]:
        print("訊號分布：" + "｜".join(f"{n} {p:.1f}%" for n, _, p in w["rssi"] if p > 0))
    zero_ctl = all(w.get(k, 0) in (0, 0.0) for k in ("rx_h", "tx_h", "data_received", "data_sent"))
    if zero_ctl and "sleep_h" in w:
        print("※ Rx/Tx 時間與流量皆為 0：此機型驅動未回報控制器計數，只有 kernel active 可參考。")


def print_ranking(
    title: str,
    rows: list[dict],
    total_discharge: float | None,
    uid_pkgs_map: dict[str, list[str]],
) -> None:
    print(f"\n{title}")
    if not rows:
        print("  查無符合項目。")
        return

    for idx, item in enumerate(rows, start=1):
        label = mask_emails(format_uid_label(item["name"], uid_pkgs_map))
        if item.get("merged_count", 1) > 1:
            label = f"{label} [合併 {item['merged_count']} 筆]"
        share = fmt_pct(item["mah"], total_discharge)
        details = []
        parts = item.get("parts") or {}
        floor = max(0.05, item["mah"] * 0.01)
        for k, v in sorted(parts.items(), key=lambda kv: kv[1], reverse=True):
            if v >= floor and len(details) < 4:
                details.append(f"{k}={_format_num(v)}")
        unl = item.get("unlisted") or 0.0
        if unl >= max(5.0, item["mah"] * 0.2):
            details.append(f"未列明 {unl:.0f}")
        if item.get("smeared"):
            details.append(f"分攤前 {fmt_mah(item['raw'])}")
        extra_str = f"（{', '.join(details)}）" if details else ""
        flag = ""
        if total_discharge and total_discharge > 0 and item["mah"] > total_discharge:
            flag = " ⚠ 超過累計放電，請確認原始統計"
        if item["name"].lower() in ("unaccounted", "over-counted"):
            flag += "（功耗模型與實際放電的差額，不是某個 App）"
        print(f"{idx:>2}. {label}：{fmt_mah(item['mah'])} mAh（佔放電 {share}）{extra_str}{flag}")


def print_wakelock_ranking(
    title: str,
    locks: list[dict],
    total_hours: float | None,
    uid_pkgs_map: dict[str, list[str]] | None = None,
) -> None:
    print(f"\n{title}")
    if not locks:
        print("  查無喚醒明細。")
        return
    shared_note = [False]

    for idx, item in enumerate(locks, start=1):
        raw_label = format_uid_label(item["name"], uid_pkgs_map) if uid_pkgs_map else item["name"]
        label = mask_emails(raw_label)
        if item.get("merged_count", 1) > 1:
            label = f"{label} [合併 {item['merged_count']} 筆]"
        mins = item["minutes"]
        dur_str = f"{mins:.1f} 分鐘" if mins >= 1.0 else f"{mins * 60:.1f} 秒"
        share = f"｜佔使用時長 {fmt_pct(item['hours'], total_hours)}" if total_hours else ""
        mx_ms = item.get("max_ms")
        mx_str = ""
        if mx_ms is not None and mx_ms >= 30000:
            sec = mx_ms / 1000.0
            mx_str = f"，單次最長 {sec / 60:.1f} 分鐘" if sec >= 60 else f"，單次最長 {sec:.0f} 秒"
        act_ms = item.get("actual_ms")
        act_str = ""
        if act_ms is not None and act_ms >= 30000 and (
            act_ms >= item["hours"] * 3600000 * 1.2
            or (item.get("max_ms") or 0) > item["hours"] * 3600000
        ):
            act_str = f"｜實際持有 {act_ms / 60000:.1f} 分鐘" if act_ms >= 90000 else f"｜實際持有 {act_ms / 1000:.0f} 秒"
            shared_note[0] = True
        run_ms = item.get("running_ms")
        run_str = ""
        if run_ms is not None and run_ms >= 30000:
            run_str = f" ⚠ 目前仍在持有（已 {run_ms / 60000:.1f} 分鐘）"
        to_str = ""
        if mx_ms is not None and 590000 <= mx_ms <= 620000:
            to_str = " ⚠ 單次最長≈10 分鐘，疑似 job／sync 執行逾時（以 Job history 的 timeout 原因確認）"
        print(f"{idx:>2}. {label}：{dur_str}（{item['count']} 次{mx_str}）{act_str}{share}{run_str}{to_str}")
    if shared_note[0]:
        print("※ 累計時間在多個鎖同時持有時會被攤分；『實際持有』與『單次最長』是牆上時間，所以累計可以小於單次最長。")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="分析 Android dumpsys batterystats 耗電與喚醒資訊")
    parser.add_argument("top_n_pos", nargs="?", type=int, help="顯示前幾名項目（預設 10）")
    parser.add_argument("-n", "--top", type=int, default=10, help="顯示前幾名項目（預設 10）")
    parser.add_argument("-f", "--file", type=str, default=None, help="改從本機 batterystats 文字檔讀取")
    parser.add_argument("-m", "--merge", action="store_true", help="合併估算排行榜中的同名項目")
    parser.add_argument("--merge-wl", action="store_true", help="合併背景喚醒（Partial Wake Lock）中的同名項目")
    parser.add_argument("--hide-wm", action="store_true", help="背景喚醒排行隱藏 WindowManager 項目")
    parser.add_argument("--strict-mask", action="store_true", help="信箱完整遮成 [EMAIL]（預設保留首尾字元與網域）")
    parser.add_argument("--props", type=str, default=None, help="離線模式用：getprop 的 key=value 存檔（機型 / Android 版本）")
    parser.add_argument("--battery-file", type=str, default=None, help="dumpsys battery 輸出檔（離線模式用；線上模式會自動讀取）")
    parser.add_argument("--charge-file", type=str, action="append", default=None,
                        help="含充電段（BattActionChangedLogBuffer，status:2）的另一份 dumpsys battery 輸出檔；與本場 battery.txt 合併後取最長充電段算 counter÷電流積分比值，可重複指定")
    parser.add_argument("--context", type=str, default=None, help="測試情境（例如：充電 100%%、未開電池保護、已 batterystats --reset），會原樣印在報告標頭")
    parser.add_argument("--show-source", action="store_true", help="離線模式保留完整來源檔名（預設遮蔽 IP:port）")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__} ({__date__})")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    global STRICT_MASK
    STRICT_MASK = args.strict_mask
    top_n = max(1, args.top_n_pos if args.top_n_pos is not None else args.top)

    offline = bool(args.file)
    props_info = read_props(args.props) if args.props else {}
    device_info = props_info if offline else get_device_info()
    raw_text = read_stats_from_file(args.file) if offline else get_stats_from_adb()

    if STATS_HEADER not in raw_text and "Estimated power use" not in raw_text:
        sys.exit("輸入內容看起來不是 dumpsys batterystats 輸出。")

    summary = extract_summary_section(raw_text)

    start_clock = find_raw_line(summary, "Start clock time")
    est_cap = find_value(summary, "Estimated battery capacity")
    min_learned = find_value(summary, "Min learned battery capacity")
    max_learned = find_value(summary, "Max learned battery capacity")

    battery_hours = find_duration_hours(summary, "Time on battery")
    screen_on_hours = find_duration_hours(summary, "Screen on")
    screen_off_hours = find_duration_hours(summary, "Time on battery screen off")
    screen_off_uptime_hours = find_screen_off_uptime_hours(summary)
    total_uptime_hours = find_total_uptime_hours(summary)

    light_idle_hours = find_duration_hours(summary, "Device light idling")
    full_idle_hours = find_duration_hours(summary, "Device full idling")
    full_wake_hours = find_duration_hours(summary, "Total full wakelock time")
    partial_wake_hours = find_duration_hours(summary, "Total partial wakelock time")

    discharge = find_value(summary, "Discharge")
    screen_on_mah = find_value(summary, "Screen on discharge")
    screen_off_mah = find_value(summary, "Screen off discharge")
    light_doze_mah = find_value(summary, "Device light doze discharge")
    deep_doze_mah = find_value(summary, "Device deep doze discharge")

    bat_text = ""
    if args.battery_file:
        try:
            bat_text = Path(args.battery_file).read_text(encoding="utf-8", errors="replace")
        except OSError:
            bat_text = ""
    elif not offline:
        try:
            bat_text = subprocess.run(["adb", "shell", "dumpsys", "battery"], capture_output=True, text=True,
                                      encoding="utf-8", errors="replace", timeout=15).stdout
        except (OSError, subprocess.SubprocessError):
            bat_text = ""

    print(f"=== 裝置與系統資訊（{__version__} / {__date__}）===")
    if offline:
        print(f"資料來源：離線檔案（{args.file if args.show_source else mask_source(args.file)}）")
    if device_info.get("model"):
        print(f"機型：{device_info['model']}")
    if device_info.get("android"):
        print(f"系統版本：{device_info['android']}")
    if device_info.get("build"):
        print(f"韌體版本：{device_info['build']}")

    print("\n=== 電池與統計週期資訊 ===")
    if start_clock:
        print(f"統計起算時間：{start_clock}")
        mt = re.match(r"(\d{4})-(\d{2})-(\d{2})-(\d{2})-(\d{2})-(\d{2})", start_clock)
        if mt and battery_hours:
            try:
                t1 = datetime(*[int(x) for x in mt.groups()]) + timedelta(hours=battery_hours)
                print(f"統計結束（約）：{t1:%Y-%m-%d %H:%M:%S}（起算時間 + 電池使用時長，可當作這份 dump 的擷取時間）")
                _pn = plug_stop_note(bat_text, t1)
                if _pn:
                    print(_pn)
            except ValueError:
                pass
    if est_cap:
        print(f"估計電池容量：{est_cap:.0f} mAh")
    if min_learned or max_learned:
        min_s = f"{min_learned:.0f}" if min_learned else "?"
        max_s = f"{max_learned:.0f}" if max_learned else "?"
        ratio_s = ""
        if max_learned and est_cap:
            ratio = max_learned / est_cap
            if ratio > 1.005:
                ratio_s = (
                    f"（學習/估計 = {ratio * 100:.1f}%，兩者不一致，"
                    "不代表電池健康度；容量需以實測確認）"
                )
            else:
                ratio_s = f"（學習/估計 = {ratio * 100:.1f}%；是否為電池健康度需另行驗證，見「容量對照」）"
        print(f"學習容量範圍：{min_s} ~ {max_s} mAh{ratio_s}")
    prof = find_profile_capacity(summary)
    if prof:
        extra_cap = "".join(
            [f"｜Rated {prof[1]:.0f}" if prof[1] else "", f"｜Typical {prof[2]:.0f}" if prof[2] else ""]
        )
        print(f"電源設定檔容量：{prof[0]:.0f} mAh{extra_cap}")
    if battery_hours is not None:
        print(f"電池使用總時長：{battery_hours:.2f} 小時")

    hist = parse_history_charge(raw_text)
    hinfo = history_stats(hist, battery_hours)

    ctx = args.context or props_info.get("context")
    if ctx:
        print(f"測試情境（使用者記錄，非裝置回報）：{ctx}")
    else:
        print("測試情境：未提供（充電上限／電池保護／是否剛 reset 無法由 batterystats 判斷；可用 --context 或 device_notes.txt 補上）")
    reset_m = re.search(r"RESET:TIME:\s*(\S+)", raw_text)
    if reset_m:
        start_txt = f"｜起點 L{hist[0][0]} / charge {hist[0][1]} mAh" if hist else ""
        print(f"統計起點：Battery History 以 RESET:TIME {reset_m.group(1)} 起算（batterystats --reset 或充飽拔電後重置）{start_txt}")
        _rn = reset_unplug_note(bat_text, reset_m.group(1))
        if _rn:
            print(_rn)
    hb = re.search(r"Battery History \((\d+)% used, (\d+)KB used of (\d+)KB", raw_text)
    if hb:
        full = int(hb.group(1)) >= 95
        trunc = (not reset_m) and re.search(r"^\s*0 \(\d+\) TIME:", raw_text, re.M)
        extra = ""
        if trunc:
            extra = " ← 第一行是 TIME 而非 RESET:TIME：最舊的紀錄已被丟棄，history 不再從統計起點起算"
        elif full:
            extra = " ← 緩衝區已滿，之後最舊的紀錄會被覆蓋，建議更早擷取或另存"
        print(f"Battery History 緩衝區：已用 {hb.group(1)}%（{hb.group(2)}KB / {hb.group(3)}KB）{extra}")
    for k, v in props_info.get("extras", []):
        note = "（設定值或歷史值，不代表目前狀態）" if re.search(r"threshold|recharge_level|prev_", k) else ""
        print(f"裝置回報：{k} = {v}{note}")

    bat_info = parse_dumpsys_battery(bat_text) if bat_text else {}
    if bat_info and getattr(args, "charge_file", None):
        # 與本場合併後取最長的充電段（多份環形緩衝重疊時依內容去重）；比本場自己的更長才採用
        _ctext = bat_text
        _n_cf = 0
        for _cf in args.charge_file:
            try:
                _ctext += "\n" + Path(_cf).read_text(encoding="utf-8", errors="replace")
                _n_cf += 1
            except OSError:
                pass
        if _n_cf:
            _cr = charge_counter_ratio(_ctext)
            _own = bat_info.get("charge_ratio")
            if _cr and (not _own or _cr["dl"] > _own["dl"]):
                _cr["src"] = f"本場 + {_n_cf} 份 charge-file"
                bat_info["charge_ratio"] = _cr
    bat_lines = battery_service_lines(bat_info) if bat_text else []
    _u = counter_unit_mah(bat_info) if bat_info else None
    if hinfo and _u:
        hinfo["per1_raw"] = hinfo["per1"]
        hinfo["per1"] = _u * 10.0
        hinfo["cap100"] = _u * 1000.0
        hinfo["per1_src"] = "counter"
    if _u:
        counter_cap = _u * 1000.0
    elif hinfo and hinfo["reliable"] and est_cap and abs(hinfo["per1"] * 100 / est_cap - 1) > 0.08:
        counter_cap = hinfo["per1"] * 100.0
    else:
        counter_cap = None
    if bat_lines:
        print("\n=== 電池服務狀態（dumpsys battery）===")
        for ln in bat_lines:
            print(ln)

    print("\n=== 整體耗電摘要 ===")
    if discharge is not None:
        print(
            f"累計放電：{discharge:.0f} mAh"
            f"｜估計容量比：{fmt_pct(discharge, est_cap)}"
            f"｜學習容量比：{fmt_pct(discharge, max_learned)}"
        )
        model = find_power_model(summary)
        if model and (model[0] > 0 or model[2] > 0):
            computed, act_lo, act_hi = model
            if act_hi <= 0:
                act_s = "無資料（電量級距尚未下降）"
            elif act_lo == act_hi:
                act_s = f"{act_lo:.0f} mAh"
            else:
                act_s = f"{act_lo:.0f}–{act_hi:.0f} mAh"
            print(f"功耗模型估算：{computed:.0f} mAh｜系統實際（電量級距 × 設定檔容量）：{act_s}")
            act_mid = (act_lo + act_hi) / 2
            if computed > 0 and act_hi > 0 and discharge > 0:
                diff_hi = computed - act_hi
                ref_cap0 = prof[0] if prof else est_cap
                scale_hint = bool(
                    hinfo and hinfo["reliable"] and ref_cap0 and abs(hinfo["cap100"] / ref_cap0 - 1) > 0.08
                )
                if diff_hi >= 0:
                    oc = f"Over-counted ≈ 模型 − actual 上限（{act_hi:.0f}）= {diff_hi:.0f} mAh"
                elif -diff_hi <= max(discharge * 0.01, 10):
                    oc = f"模型 ≈ actual 上限（差 {diff_hi:.0f} mAh，在級距誤差內）"
                else:
                    oc = f"模型低於 actual 上限 {-diff_hi:.0f} mAh（不是 Over-counted" + (
                        "；actual 以設定檔容量換算，與 charge counter 的每 1% 不一致，見下）" if scale_hint else "）"
                    )
                print(
                    f"※ 比值基準：模型 ÷ actual 中點（{act_mid:.0f}）= {computed / act_mid * 100:.0f}%｜"
                    f"模型 ÷ Discharge = {computed / discharge * 100:.0f}%｜{oc}"
                )
            aligned = discharge > 0 and abs(computed - discharge) <= max(1.0, discharge * 0.01)
            if aligned:
                if hinfo and hinfo["coverage"] >= 0.95 and abs(hinfo["dc"] - discharge) <= max(3.0, discharge * 0.01):
                    print(
                        "※ Discharge 與功耗模型估算相同，且與 Battery History 的 charge counter 下降量一致："
                        "Discharge 是量測值，模型已被校正到該值，「模型 ÷ Discharge = 100%」不代表模型準確。"
                    )
                elif hinfo and hinfo["coverage"] < 0.95:
                    print("※ Battery History 只涵蓋部分統計期間，無法用 history 判定 Discharge 是量測值或模型值。")
                else:
                    print("※ Discharge 與功耗模型估算相同（Android 13+ 常見）；本檔無法判斷哪一個是量測值，不能用 100% 當作模型準確的證據。")
            def _pm(label: str) -> float | None:
                raw = find_raw_line(summary, label)
                mm = re.match(r"(\d+(?:\.\d+)?)\b", raw) if raw else None
                return float(mm.group(1)) if mm else None
            pm_on = _pm("Amount discharged permil while screen on")
            pm_off = _pm("Amount discharged permil while screen off")
            pm_doze = _pm("Amount discharged permil while screen doze") or 0.0
            # 每‰ 單位優先序：固定單位機型 → counter ÷ level（level≥40，整數 level 的高估 ≤2.5%）
            #   → history 每 1% ÷ 10（涵蓋 ≥95% 用全程；低電量時局部視窗也可用，每 1% 的 mAh 與涵蓋範圍無關）
            #   → 最後才退回 level 20–39 的 counter ÷ level（高估可達 2.5–5%）
            pm_unit, pm_src = None, ""
            _blv = (bat_info.get("level") or 0) if bat_info else 0
            if _u:
                pm_unit, pm_src = _u, "固定單位"
            elif bat_info and _blv >= 40 and bat_info.get("counter_uah"):
                pm_unit, pm_src = bat_info["counter_uah"] / 1000.0 / _blv / 10.0, "counter ÷ level"
            elif hinfo and hinfo["reliable"] and (hinfo["coverage"] >= 0.95 or (0 < _blv < 40)):
                pm_unit = hinfo["per1"] / 10.0
                pm_src = "history 每 1% ÷ 10" + ("" if hinfo["coverage"] >= 0.95 else "（局部視窗）")
            elif bat_info and _blv >= 20 and bat_info.get("counter_uah"):
                pm_unit, pm_src = bat_info["counter_uah"] / 1000.0 / _blv / 10.0, f"counter ÷ level，L{_blv} 約高估 {100.0 / _blv:.0f}%"
            if pm_unit and pm_on is not None and pm_off is not None and discharge > 0:
                pm_tot = pm_on + pm_off + pm_doze
                pm_mah = pm_tot * pm_unit
                pm_pct = (pm_mah / discharge - 1) * 100.0
                if abs(pm_mah - discharge) <= max(discharge * 0.03, 3 * pm_unit):
                    print(
                        f"※ 千分比對照：放電 {pm_tot:.0f}‰ × 每‰ {pm_unit:.3g} mAh（{pm_src}）= {pm_mah:.0f} mAh，與 Discharge {discharge:.0f} 相符（差 {pm_pct:+.1f}%）："
                        "Discharge 與電量級距一致；但功耗模型若已校正到實際放電也會相符，此項不能單獨證明 Discharge 是量測值。"
                    )
                else:
                    print(
                        f"※ 千分比對照：{pm_tot:.0f}‰ × 每‰ {pm_unit:.3g} mAh（{pm_src}）= {pm_mah:.0f} mAh，與 Discharge {discharge:.0f} 差 {pm_pct:+.1f}%"
                        "（可能是單位估計或 ±1‰ 取整誤差，也可能 Discharge 為模型值；無法單憑此項判斷）。"
                    )

            scale_printed = False
            ref_cap = prof[0] if prof else est_cap
            if hinfo and hinfo["reliable"] and ref_cap and act_hi > 0 and abs(hinfo["cap100"] / ref_cap - 1) > 0.08:
                lo_p, hi_p = act_lo / ref_cap * 100.0, act_hi / ref_cap * 100.0
                direction = "高估" if hinfo["cap100"] < ref_cap else "低估"
                _cr = bat_info.get("charge_ratio") if bat_info else None
                if _u:
                    msg = (
                        f"※ counter 滿標 {_u * 1000:.0f} mAh（每‰ {_u:g} mAh × 1000）是設定檔容量 {ref_cap:.0f} 的 {_u * 1000 / ref_cap * 100:.0f}%："
                        f"「actual（電量% × 設定檔容量）{act_lo:.0f}–{act_hi:.0f} mAh」與 counter 單位的 Discharge {discharge:.0f} mAh 基準不同，不可直接相減，也無法單憑這兩個數字判斷哪個接近真實 mAh（兩者互為固定倍數）。"
                    )
                    if _cr and _cr["ratio"] > 0:
                        conv = discharge / _cr["ratio"]
                        inside = act_lo * 0.97 <= conv <= act_hi * 1.03
                        msg += f"充電段比值 {_cr['ratio']:.2f} → 若 counter 為縮放值，Discharge ÷ {_cr['ratio']:.2f} ≈ {conv:.0f} mAh（{'落在' if inside else '不在'} actual 區間內；單一充電段，僅作推論）。"
                    else:
                        msg += "本份 battery.txt 沒有充電段，無法換算；需含一段充電紀錄的 battery.txt 才能判斷。"
                    print(msg + "跨次比較請用 counter 基準 %/h 或 mAh/h。")
                else:
                  print(
                    f"※ 顯示 100% 對應的 charge counter 約 {hinfo['cap100']:.0f} mAh（每 1% ≈ {hinfo['per1']:.1f} mAh），"
                    f"是設定檔容量 {ref_cap:.0f} 的 {hinfo['cap100'] / ref_cap * 100:.0f}%：「actual = 電量% × 設定檔容量」會{direction}；"
                    f"以 history 每 1% 重算 actual ≈ {lo_p * hinfo['per1']:.0f}–{hi_p * hinfo['per1']:.0f} mAh。"
                    + (
                        f"（history 起點 L{hinfo['l0']} = {hinfo['c0']} mAh）"
                        + (
                            "charge counter 為固定單位換算值，見「電池服務狀態」；"
                            if any("固定容量換算" in ln for ln in bat_lines)
                            else "原因無法由 batterystats 判定，請對照標頭的「測試情境」與「裝置回報」；"
                            + ("" if any(k.startswith("settings.") or k.startswith("sys.") for k, _ in props_info.get("extras", [])) else "兩者都沒有時需補充充電上限／電池保護狀態；")
                        )
                        + "此時 %/h 會被低估，請以 mAh/h 為準。"
                    )
                )
                scale_printed = True
            if computed > 0 and act_mid > 0:
                ratio = computed / act_mid
                if aligned and not scale_printed and (ratio < 0.9 or ratio > 1.1):
                    gap_pct = abs(ratio - 1) * 100
                    gap_mah = abs(computed - act_mid)
                    cap_ratio = (est_cap / prof[0]) if (prof and est_cap and prof[0] > 0) else None
                    if cap_ratio is not None and abs(cap_ratio - 1) > 0.05:
                        print(
                            f"※ 與電量級距換算值相差 {gap_pct:.0f}%：估計容量 {est_cap:.0f} 與設定檔容量 {prof[0]:.0f} 的比值為 "
                            f"{cap_ratio * 100:.0f}%，這通常是容量來源不一致；絕對 mAh 可能整體偏低或偏高，相對排名不受影響。"
                        )
                    else:
                        cap_ref = est_cap or (prof[0] if prof else None)
                        step = cap_ref / 100.0 if cap_ref else None
                        steps = gap_mah / step if step else None
                        cap_txt = "估計容量與設定檔容量一致，" if cap_ratio is not None else ""
                        if steps is not None and steps <= 2.0:
                            print(
                                f"※ 與電量級距換算值相差 {gap_pct:.0f}%（約 {gap_mah:.0f} mAh）：{cap_txt}"
                                f"差距在 2 個 1% 級距以內，可能只是級距粒度。"
                            )
                        else:
                            steps_txt = f"，約 {steps:.1f} 個 1% 級距" if steps is not None else ""
                            print(
                                f"※ 與電量級距換算值相差 {gap_pct:.0f}%（約 {gap_mah:.0f} mAh{steps_txt}）：{cap_txt}"
                                f"所以不是容量來源問題，也不是單純的級距粒度；較可能是『放電計數』與『顯示電量』的起點不同"
                                f"（例如顯示 100% 時已先耗電）；若不同統計時間點的差距維持固定，就是起點偏移。"
                                f"需要同時記錄起訖電量才能確認。"
                            )
                elif not aligned and ratio < 0.8:
                    print(f"※ 功耗模型只解釋 actual drain 中點的約 {ratio * 100:.0f}%，估算的絕對 mAh 偏低，只適合看相對排名。")
                elif not aligned and ratio > 1.2:
                    print(f"※ 功耗模型約為 actual drain 中點的 {ratio * 100:.0f}%，估算偏高，只適合看相對排名。")
        step_src = hinfo["per1"] if (hinfo and hinfo["reliable"]) else (est_cap / 100.0 if est_cap else None)
        if step_src and discharge > 0:
            step = step_src
            q = discharge / step
            if abs(q - round(q)) < 0.1 and round(q) >= 1:
                print(
                    f"※ 放電值接近 1% 級距的整數倍（每級約 {step:.1f} mAh，約 {q:.2f} 級）：Discharge 與 Doze 分項以電量級距為單位更新，"
                    f"單項 mAh 與 mAh/h 的誤差可達 ±1 級（約 {step:.0f} mAh）。"
                )
        if discharge == 0:
            print("※ 累計放電為 0：此檔沒有放電計數，mAh/h 與佔比皆不具意義，只能看時間分布與相對排名。")
        if screen_on_mah is not None and screen_off_mah is not None:
            diff = discharge - (screen_on_mah + screen_off_mah)
            print(f"亮屏 + 熄屏合計：{screen_on_mah + screen_off_mah:.0f} mAh（與 Discharge 差值：{diff:+.0f} mAh）")
    else:
        print("找不到累計放電（Discharge）資料。")

    bounds = parse_discharge_bounds(summary)
    if discharge and (bounds or hinfo):
        print("\n=== 容量對照（放電量 vs 電量級距）===")
        cap_lo = cap_hi = None
        if bounds and bounds[1] > 0:
            lo_p, hi_p = bounds
            cap_hi = discharge / (lo_p / 100.0) if lo_p > 0 else None
            cap_lo = discharge / (hi_p / 100.0)
            rng = f"{cap_lo:.0f}–{cap_hi:.0f}" if cap_hi else f"≥ {cap_lo:.0f}"
            print(f"電量下降 {lo_p}–{hi_p}%｜Discharge {discharge:.0f} mAh → 隱含滿電容量 {rng} mAh（以 Discharge 換算；Discharge 是否為量測值見上方判斷）")
        if hinfo:
            if hinfo.get("per1_src"):
                _p1 = (
                    f"每 1% = {hinfo['per1']:g} mAh（counter 固定單位；下降量 ÷ 級距 = {hinfo['per1_raw']:.1f}，含起訖 ±1 級誤差）"
                    f"（滿電 = {hinfo['cap100']:.0f} mAh）"
                )
            else:
                _p1 = f"每 1% ≈ {hinfo['per1']:.1f} mAh（隱含滿電 ≈ {hinfo['cap100']:.0f} mAh）"
            print(
                f"Battery History：L{hinfo['l0']} {hinfo['c0']} mAh → L{hinfo['l1']} {hinfo['c1']} mAh｜下降 {hinfo['dc']} mAh / {hinfo['dl']}% / {hinfo['dt']:.2f} h"
                f"｜{_p1}｜平均 {hinfo['dc'] / hinfo['dt']:.1f} mAh/h"
            )
            if hinfo.get("tail_charging"):
                print(
                    f"※ Battery History 在 L{hinfo['l1']} 之後轉為充電（dump 擷取時 L{hinfo['tail_level']}，charge 回升 {hinfo['tail_rise']} mAh）："
                    f"放電終點取最低點（{hinfo['dt']:.2f} h），不含充電段。"
                )
            if hinfo["coverage"] < 0.95 and battery_hours:
                print(
                    f"※ Battery History 只涵蓋 {hinfo['dt']:.1f} h / 統計 {battery_hours:.1f} h（緩衝區已截斷，起點 L{hinfo['l0']} 非統計起點）："
                    "每 1% 的 mAh 仍可用，但下降量不能與 Discharge 直接比較。"
                )
            elif abs(hinfo["dc"] - discharge) <= max(3.0, discharge * 0.01):
                print(
                    f"※ Discharge 與 charge counter 下降量一致（差 {hinfo['dc'] - discharge:+.0f} mAh）：Discharge 是量測值；"
                    "dump 當下尚未記錄的取樣不計入，可能少算最多一個取樣間隔。"
                )
            else:
                print(f"※ history 下降量 {hinfo['dc']} mAh 與 Discharge {discharge:.0f} mAh 差 {hinfo['dc'] - discharge:+.0f} mAh（兩者取樣時間點不同）。")
            _capc = (_u * 1000.0) if _u else hinfo["cap100"]
            if not hinfo["reliable"]:
                print(f"※ history 只有 {hinfo['dl']}% 的電量變化，每 1% 的 mAh 換算受級距邊界影響（±1 級），不用於容量判斷。")
            elif max_learned and abs(max_learned / _capc - 1) > 0.08:
                print(
                    f"※ 學習容量 {max_learned:.0f} mAh 與 charge counter 換算的滿電容量 {_capc:.0f} mAh 差 "
                    f"{(max_learned / _capc - 1) * 100:+.0f}%：" + ("counter 為固定單位的縮放值，不能與設定檔／學習容量直接比較，也不能據此判定電池健康度" + ("（見「充電段實測」比值）" if (bat_info and bat_info.get("charge_ratio")) else "（本份無充電段可驗證）") + "。" if counter_cap and _u else "兩者互相不吻合，不能據此判定電池健康度（需充放電實測或 charge counter 長期紀錄）。")
                )
            tail = history_windows(hist, hinfo["per1"])
            if tail:
                print("最近 1% 視窗：" + "｜".join(tail))
        else:
            if max_learned and cap_lo and (max_learned < cap_lo or (cap_hi and max_learned > cap_hi)):
                print(
                    f"※ 學習容量 {max_learned:.0f} mAh 不在隱含區間內（無 Battery History 可交叉驗證，Discharge 若為模型值此判斷不可靠）。"
                )
            print("（無 Battery History 的 charge= 取樣，只能用 Amount discharged 上下限對照）")

    print("\n=== 亮屏與熄屏耗電率 ===")
    if screen_on_mah is not None and screen_on_hours:
        print(
            f"亮屏（Screen on）：{screen_on_mah:.0f} mAh / {screen_on_hours:.2f} h"
            f" -> {fmt_rate(screen_on_mah, screen_on_hours, est_cap, max_learned, counter_cap)}"
        )
    if screen_off_mah is not None and screen_off_hours:
        print(
            f"熄屏（Screen off）：{screen_off_mah:.0f} mAh / {screen_off_hours:.2f} h"
            f" -> {fmt_rate(screen_off_mah, screen_off_hours, est_cap, max_learned, counter_cap)}"
        )
    if screen_on_hours is not None and screen_on_hours < 0.5:
        print(f"※ 亮屏時間只有 {screen_on_hours * 60:.0f} 分鐘，亮屏耗電率不具代表性。")
    if screen_on_mah is not None and est_cap and screen_on_hours and screen_on_mah < est_cap / 100.0 * 0.5:
        print("※ Screen on 的 mAh 取自電量級距分項（未跨過 1% 級距會顯示 0）；元件榜的 Screen 是功耗模型估算，兩者口徑不同，可並存。")
    if screen_off_hours is not None and screen_off_hours < 1.0:
        print(f"※ 熄屏時間只有 {screen_off_hours * 60:.0f} 分鐘，熄屏耗電率不具代表性。")
    if screen_off_hours and screen_off_uptime_hours is not None:
        print(
            f"熄屏期間 CPU 醒來（uptime）：{screen_off_uptime_hours:.2f} h"
            f"（佔熄屏 {fmt_pct(screen_off_uptime_hours, screen_off_hours)}；raw 以總電池時長為分母 {fmt_pct(screen_off_uptime_hours, battery_hours)}）"
        )
    if (est_cap or max_learned) and (screen_on_mah is not None or screen_off_mah is not None):
        print("※ 註：「估計容量」同一台機器的不同份 dump 也可能不同，不同次 %/h 不可直接比；" + ("請看 counter 基準 %/h 或 mAh/h。" if counter_cap else "請以 mAh/h 為主。"))

    print("\n=== 待機、Doze 與喚醒細節 ===")
    if light_doze_mah is not None:
        print(f"淺睡耗電（Light doze）：{light_doze_mah:.1f} mAh")
    if deep_doze_mah is not None:
        print(f"深睡耗電（Deep doze）：{deep_doze_mah:.1f} mAh")
    if screen_off_hours and screen_off_hours > 0:
        light_mode_hours = find_duration_hours(summary, "Idle mode light time")
        full_mode_hours = find_duration_hours(summary, "Idle mode full time")
        if light_idle_hours is not None:
            alt = f"｜Idle mode light time {light_mode_hours:.2f} h" if light_mode_hours is not None else ""
            print(f"淺睡待機時長（Device light idling）：{light_idle_hours:.2f} h（佔熄屏 {fmt_pct(light_idle_hours, screen_off_hours)}）{alt}")
        if full_idle_hours is not None:
            alt = f"｜Idle mode full time {full_mode_hours:.2f} h" if full_mode_hours is not None else ""
            print(f"深睡待機時長（Device full idling）：{full_idle_hours:.2f} h（佔熄屏 {fmt_pct(full_idle_hours, screen_off_hours)}）{alt}")
        print("※ 占比分母為熄屏時間；raw 括號內以總電池時長為分母，數字可能差 0.1–0.2 個百分點。Doze 分項 mAh 受 1% 級距量化，僅供量級參考。")
    if full_wake_hours is not None:
        print(f"Full wakelock 累計：{full_wake_hours * 60:.1f} 分鐘")
    if partial_wake_hours is not None:
        print(f"Partial wakelock 累計：{partial_wake_hours * 60:.1f} 分鐘")

    wifi = parse_wifi_stats(summary)
    if wifi:
        print_wifi_stats(wifi, battery_hours, discharge)

    top_kernel_locks = parse_kernel_wakelocks(summary, top_n=top_n)
    top_partial_locks = parse_partial_wakelocks(
        summary,
        top_n=top_n,
        hide_wm=args.hide_wm,
        merge_wl=args.merge_wl,
    )

    all_items = parse_power_items(summary, merge_same_name=args.merge)
    top_uid = [item for item in all_items if not is_component(item)][:top_n]
    top_comp = [item for item in all_items if is_component(item)][:top_n]
    top_u0a = [item for item in all_items if item["is_user_app"]][:top_n]
    any_smeared = any(item["smeared"] for item in all_items)

    uid_pkgs_map = resolve_uids_packages(top_uid + top_u0a + top_partial_locks, offline=offline)

    print_wakelock_ranking(
        f"=== 核心喚醒（Kernel Wake Lock）Top {top_n} ===",
        top_kernel_locks,
        battery_hours,
    )
    all_kernel = parse_kernel_wakelocks(summary, top_n=100000)
    flags = [
        f"{k['name']}（{k['count']:,} 次 / {fmt_pct(k['hours'], battery_hours)}）"
        for k in all_kernel
        if k["count"] >= 100000 or (battery_hours and k["hours"] / battery_hours >= 0.05)
    ]
    if flags:
        print("※ 高頻／長時間 kernel wakelock（次數 ≥ 100,000 或占使用時長 ≥ 5%）：" + "；".join(flags[:6]))
    wake_rows = parse_wakeup_reasons(summary, top_n=top_n)
    if wake_rows:
        print(f"\n=== 喚醒原因（All wakeup reasons）Top {len(wake_rows)} ===")
        for i, w in enumerate(wake_rows, start=1):
            share = f"｜占總 CPU uptime {fmt_pct(w['hours'], total_uptime_hours)}" if total_uptime_hours else ""
            mins = w["hours"] * 60
            dur = f"{mins:.1f} 分鐘" if mins >= 1 else f"{mins * 60:.1f} 秒"
            print(f"{i:>2}. {w['name']}：{dur}（{w['count']:,} 次）{share}")
        print("※ 時間為喚醒後到再次睡眠的牆上時間，喚醒後接著的亮屏使用也算在內（例如指紋／觸控喚醒）；僅說明「被什麼喚醒」，不能單獨推論流量或程式來源，需搭配 dumpsys wifi／封包資料。")
    print_wakelock_ranking(
        f"=== 背景喚醒（Partial Wake Lock）Top {top_n} ===",
        top_partial_locks,
        battery_hours,
        uid_pkgs_map,
    )
    print_ranking(
        f"=== 最耗電 UID / 系統項目 Top {top_n}（估算）===",
        top_uid,
        discharge,
        uid_pkgs_map,
    )
    print_ranking(
        f"=== 元件耗電 Top {top_n}（估算）===",
        top_comp,
        discharge,
        uid_pkgs_map,
    )
    if any(item["is_global"] for item in top_comp):
        comp_sum = sum(i["mah"] for i in top_comp if i["is_global"])
        sum_txt = ""
        if discharge and comp_sum > discharge * 1.1:
            sum_txt = f"本榜 [全域] 各列加總 {comp_sum:.0f} mAh = Discharge 的 {comp_sum / discharge * 100:.0f}%，各列互相重疊，單列（例如 idle）的占比不能解讀為純閒置漏電。"
        print("※ [全域] 各列是各 App 與系統的分攤合計，與上方 UID 排名重疊，且估算加總可能超過實際放電，請只看相對大小。" + sum_txt)
    if any_smeared:
        print(
            "※ 排名混用兩種基準：u0a 項目為分攤後數值（括號內「分攤前」為原始值），"
            "系統 UID（0 / 1000 / 1001 ... 標示 Excluded from smearing）為原始值；"
            "兩者不可直接比較或相加，佔比分母皆為 Discharge，各榜加總可超過 100%。"
        )
    mu = multiuser_note([it["name"] for it in all_items])
    if mu:
        print(mu)
    print_ranking(
        f"=== 使用者 App（u0a）Top {top_n}（估算）===",
        top_u0a,
        discharge,
        uid_pkgs_map,
    )


if __name__ == "__main__":
    main()
