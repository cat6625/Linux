#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_battery_pipeline.py - 固定樣本自動比對與欄位檢查腳本（防改壞、防漏段、防人為誤判）
版本：v1.3.1
日期：2026-12-04

【修正指南／改版檢查表】每次改版請同步改這四處（本腳本的「版號一致性檢查」也會檢查自己）：
  1) 本檔頭「版本」「日期」  2) 下方變更紀錄最上面一筆  3) __version__  4) __date__

v1.3.1（2026-12-04）：
- 修正 1.5 目錄邊界檢查的誤報：reports/ 根目錄本來就會有 dump_battery.sh 每次抓取產生的 *_report.txt，不再警告，
  改為只顯示份數（ℹ️）；仍檢查 reports/reports（batch_battery.sh 輸出區）內不可混入非報告檔
v1.3.0（2026-12-04，裝置 key 別名）：
- 支援 device_alias.txt（格式「舊key = 新key」，與 alias_lib.sh 規則相同）：同裝置判斷、每台取最新樣本、charge-file 挑選、保留區資料夾檢查
  都改用「標準 key」；充電檔因別名跨 key 混合時，「時間最新 N 份」改依時間戳排序（原本依檔名開頭）
- 新增「1.6 裝置別名檢查」（保留區檢查順延為 1.7）：格式錯誤、同一舊 key 對應兩個新 key、循環、左右相同都算錯誤；有 device_alias.txt 卻沒有 alias_lib.sh
  （shell 腳本會無聲忽略別名）也算錯誤；別名目標 key 沒有任何檔案只提示
- 版號一致性檢查可辨識函式庫檔（alias_lib.sh 的 LIB_VERSION／LIB_DATE；刻意不用 SCRIPT_VERSION，避免被 source 時蓋掉主腳本版本）
v1.2.0（2026-12-04，依「路徑與安全」檢查修正）：
- 預設「完全不寫檔」：測試報告留在記憶體做比對，不再寫 /tmp/battery_verify_out（Termux 的 /tmp 唯讀會直接失敗）。
  只有指定 --out-dir 才落地；該資料夾無法建立時只警告並改回不寫檔
- 新增 --check-only：只做環境、版號、語法、目錄邊界、保留區檢查，不跑樣本、不寫任何檔（Termux 建議先用這個）
- 專案根目錄偵測改為「腳本所在資料夾」優先，移除寫死的 ~/Downloads/doze-test 候選（實際目錄是 .../doze-test/test，永遠不會命中）
- 保留區改為 reports/keep（原 reports/處理/keep；舊路徑仍會被搜尋並提示改名）
- 新增「保留區檢查」：檔名格式、整組是否齊全、檔案所在資料夾與裝置 key 是否相符（防移錯）、與 reports/ 的同名副本內容是否相同、
  reports/keep/INDEX.tsv（由 keep_battery.sh 寫入）的檔案存在與 sha256；沒有 meta（含序號）進保留區
- 樣本挑選改為「每個裝置 key 取最新一份」（原本取檔名排序前 N 份，等於只看機型字母最前面的幾台）；
  新增固定樣本清單 .verify_samples.txt（--pin-samples 寫入）與 --samples-file，基準比對才不會因樣本變動而失效
- 基準安全：有任何檢查未通過時拒絕 --save-baseline（--force-baseline 可強制）；新增 --prune-baseline 清除不在本次樣本內的舊基準報告
  （預設只提示，不刪檔）；寫入失敗會明確回報
- 版號一致性：檔頭有「版本」但沒有「日期」會報錯；手冊版本對照表漏列腳本會警告
- 新增「環境檢查」（python／bash／adb 等，只提示）；腳本名稱統一為 batch_battery.sh
v1.1.0（2026-12-01，檢查 v1.0.0 後修正）：
- 新增「0. 版號一致性檢查」：*.py／*.sh 的檔頭版本、日期、變更紀錄第一筆 與 __version__／SCRIPT_VERSION 是否一致，
  並比對 Doze_Test.md 的「腳本版本對照表」；只看檔案最上面也不會被舊版號誤導
- 修正 normalize_for_diff：報告標頭用全形括號「（v1.3.2 / 2026-11-30）」，原正規式只認半形，
  所以版本一變，批次交叉比對與基準比對每份報告第一行都會誤報差異
- 修正 discover_samples 的同裝置判斷：原本取檔名前兩段（機型含底線如 Redmi_Note_15_5G 會錯），
  改成與 batch_battery.sh 相同的 ^(.+)_YYYYMMDD_HHMMSS$ 規則；不再用 glob（機型名稱含 [ ] 時會出錯）
- 修正 charge-file 挑選：原本取排序最前 5 份，與 batch_battery.sh（時間最新 10 份）不同，交叉比對會因此出現假差異；
  現在同樣取時間最新者，上限預設 10（--charge-max）。本場 battery／props 找不到時也像 batch 一樣遞迴找同檔名
- 同名樣本（reports/ 與保留區的副本）只測一份
- 語法檢查改用 compile()：py_compile 會在專案目錄與 /tmp 產生 __pycache__
- 新增檢查：報告標頭版本必須等於 battery.py -V；基準／批次比對的差異份數列入總結（--fail-on-diff 可讓差異回傳 1）
- 新增 -V／--version
v1.0.0：初版（語法、目錄邊界、樣本欄位、批次交叉比對、基準快照）
"""

from __future__ import annotations

import argparse
import difflib
import hashlib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

__version__ = "v1.3.1"
__date__ = "2026-12-04"


REQUIRED_SECTIONS = [
    "裝置與系統資訊",
    "電池與統計週期資訊",
    "整體耗電摘要",
    "亮屏與熄屏耗電率",
    "待機、Doze 與喚醒細節",
]

EXPECTED_METRICS = [
    r"累計放電：\d+\s*mAh",
    r"估計電池容量：\d+\s*mAh",
    r"熄屏（Screen off）：",
]

# 相容 status: 2 與 status:2，並排除 status: 20 等多位数狀態
CHARGE_STATUS_RE = re.compile(r"status:\s*2(?!\d)")

STAMP_RE = re.compile(r"^(.+)_(\d{8}_\d{6})$")
KEY_DIR_RE = re.compile(r"^.+_dev\d+$")          # 看起來像「裝置 key 資料夾」（機型_dev代號）
GROUP_SUFFIXES = ("_raw.txt", "_props.txt", "_battery.txt", "_extract.txt", "_report.txt", "_jobhist.txt", "_meta.txt", "_quick.txt")
SAMPLES_FILE_NAME = ".verify_samples.txt"


def find_project_root(explicit_root: str | None) -> Path:
    if explicit_root:
        p = Path(explicit_root).expanduser().resolve()
        if (p / "battery.py").is_file():
            return p
        sys.exit(f"❌ 指定的 --root 找不到 battery.py：{p}")

    # 以「腳本所在資料夾」優先：不依賴執行時的目前目錄，也不寫死任何使用者路徑
    here = Path(__file__).resolve().parent
    for c in (here, here.parent, Path.cwd()):
        if (c / "battery.py").is_file():
            return c.resolve()
    sys.exit("❌ 找不到包含 battery.py 的專案根目錄，請用 --root 指定。")


def run_cmd(cmd: list[str], cwd: Path, timeout: int = 120) -> subprocess.CompletedProcess:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def check_syntax_and_versions(root: Path) -> bool:
    print("=== 1. 語法與版本檢查 ===")
    ok = True

    py_files = sorted(root.glob("*.py"))
    for py in py_files:
        try:
            compile(py.read_text(encoding="utf-8", errors="replace"), str(py), "exec")
            print(f"  ✅ Python 語法通過：{py.name}")
        except (SyntaxError, ValueError) as exc:
            ok = False
            print(f"  ❌ Python 語法錯誤：{py.name} -> {exc}")

    sh_files = sorted(root.glob("*.sh"))
    for sh in sh_files:
        res = run_cmd(["bash", "-n", str(sh)], root)
        if res.returncode == 0:
            print(f"  ✅ Shell 語法通過：{sh.name}")
        else:
            ok = False
            msg = (res.stderr or res.stdout or "").strip()
            print(f"  ❌ Shell 語法錯誤：{sh.name} -> {msg}")

    ver_res = run_cmd([sys.executable, "battery.py", "-V"], root)
    if ver_res.returncode == 0:
        print(f"  ℹ️  battery.py 版本：{(ver_res.stdout or ver_res.stderr).strip()}")
    else:
        ok = False
        print("  ❌ 無法取得 battery.py 版本（-V 失敗）")

    return ok


HEAD_LINES = 80
VER_RE = r"v\d+\.\d+\.\d+"


def _head(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()[:HEAD_LINES]


def _first(pattern: str, lines: list[str]) -> str | None:
    rx = re.compile(pattern)
    for ln in lines:
        m = rx.search(ln)
        if m:
            return m.group(1)
    return None


def script_versions(root: Path) -> dict[str, str]:
    """各腳本以「程式內常數」為準的版本（供對照表檢查）。"""
    out: dict[str, str] = {}
    for f in sorted(list(root.glob("*.py")) + list(root.glob("*.sh"))):
        text = f.read_text(encoding="utf-8", errors="replace")
        m = re.search(rf'^(?:__version__|SCRIPT_VERSION|LIB_VERSION)\s*=\s*"({VER_RE})"', text, re.M)
        if m:
            out[f.name] = m.group(1)
    return out


def is_termux() -> bool:
    return "com.termux" in os.environ.get("PREFIX", "") or "com.termux" in os.environ.get("HOME", "")


def check_environment() -> None:
    """只提示、不判失敗：verify 本身只需要 python 與 bash，其餘是 dump_battery.sh 的依賴。"""
    print("=== 0.5 環境檢查（只提示）===")
    print(f"  ℹ️  Python {sys.version.split()[0]}（{sys.executable}）")
    need = {
        "bash": "語法檢查與所有 .sh 腳本",
        "adb": "dump_battery.sh 抓裝置資料（只做離線檢查可不裝）",
        "timeout": "dump_battery.sh 掃 port（coreutils）",
        "awk": "dump_battery.sh／batch_battery.sh",
        "sha256sum": "keep_battery.sh 計算檔案雜湊（coreutils）",
        "find": "batch_battery.sh／dump_battery.sh",
    }
    missing = []
    for exe, why in need.items():
        if shutil.which(exe):
            print(f"  ✅ {exe}")
        else:
            missing.append(exe)
            print(f"  ⚠️  找不到 {exe}：{why}")
    if missing and is_termux():
        print("  ℹ️  Termux 可執行：pkg install android-tools python coreutils findutils gawk")
    elif missing:
        print("  ℹ️  Ubuntu 可執行：sudo apt install adb python3 coreutils findutils gawk")
    if is_termux():
        print("  ℹ️  Termux：本腳本預設不寫檔，不需要 /tmp；要保留測試報告請用 --out-dir 指到可寫入的資料夾")


def check_version_consistency(root: Path) -> bool:
    """檔頭版本／日期／變更紀錄第一筆 必須與程式內常數一致；Doze_Test.md 的版本對照表也要一致（文件只警告）。"""
    print("=== 0. 版號一致性檢查（檔頭 vs 程式常數）===")
    ok = True
    for f in sorted(list(root.glob("*.py")) + list(root.glob("*.sh"))):
        text = f.read_text(encoding="utf-8", errors="replace")
        code_ver = _first(rf'^(?:__version__|SCRIPT_VERSION|LIB_VERSION)\s*=\s*"({VER_RE})"', text.splitlines())
        code_date = _first(r'^(?:__date__|SCRIPT_DATE|LIB_DATE)\s*=\s*"(\d{4}-\d{2}-\d{2})"', text.splitlines())
        if not code_ver:
            print(f"  ℹ️  {f.name}：沒有 __version__／SCRIPT_VERSION／LIB_VERSION，略過")
            continue
        head = _head(f)
        head_ver = _first(rf"版本(?:資訊)?[：:]\s*({VER_RE})", head)
        head_date = _first(r"(?:更新)?日期[：:]\s*(\d{4}-\d{2}-\d{2})", head)
        log_ver = _first(rf"^[#\s]*({VER_RE})[（(：:]", head)
        problems = []
        if head_ver is None:
            problems.append("檔頭沒有「版本」")
        elif head_ver != code_ver:
            problems.append(f"檔頭版本 {head_ver} ≠ 程式 {code_ver}")
        if code_date and head_date is None:
            problems.append("檔頭沒有「日期」")
        elif code_date and head_date != code_date:
            problems.append(f"檔頭日期 {head_date} ≠ 程式 {code_date}")
        if log_ver and log_ver != code_ver:
            problems.append(f"變更紀錄最上面一筆 {log_ver} ≠ 程式 {code_ver}")
        if problems:
            ok = False
            print(f"  ❌ {f.name}：" + "；".join(problems))
        else:
            print(f"  ✅ {f.name}：{code_ver}" + (f"（{code_date}）" if code_date else ""))

    doc = root / "Doze_Test.md"
    if doc.is_file():
        actual = script_versions(root)
        listed = dict(re.findall(rf"^\|\s*`?([\w.-]+\.(?:py|sh))`?\s*\|\s*`?({VER_RE})`?\s*\|", doc.read_text(encoding="utf-8", errors="replace"), re.M))
        if not listed:
            print("  ℹ️  Doze_Test.md 沒有「腳本版本對照表」，略過文件版號檢查")
        for name, ver in listed.items():
            if name in actual and actual[name] != ver:
                print(f"  ⚠️  Doze_Test.md 記載 {name} 為 {ver}，實際 {actual[name]}（請更新手冊）")
            elif name not in actual:
                print(f"  ℹ️  Doze_Test.md 列了 {name}，專案目錄找不到或沒有版本常數")
        if listed:
            for name in sorted(actual):
                if name not in listed:
                    print(f"  ⚠️  Doze_Test.md 的版本對照表沒有列 {name}（實際 {actual[name]}）")
    return ok


def check_directory_boundaries(root: Path) -> bool:
    """檢查 batch_battery.sh 與 dump_battery.sh 輸出目錄邊界。"""
    print("\n=== 1.5 目錄邊界檢查 ===")
    ok = True
    reports_dir = root / "reports"
    batch_out_dir = root / "reports" / "reports"

    if batch_out_dir.is_dir():
        non_reports = [
            p.name for p in sorted(batch_out_dir.iterdir())
            if p.is_file() and not p.name.endswith("_report.txt")
        ]
        if non_reports:
            ok = False
            print(f"  ❌ reports/reports 內含非報告檔案：{', '.join(non_reports[:5])}")
        else:
            count = len(list(batch_out_dir.glob("*_report.txt")))
            print(f"  ✅ 批次輸出目錄正常：reports/reports（共 {count} 份報告）")
    else:
        print("  ℹ️  尚未建立 reports/reports（若尚未執行 batch_battery.sh 屬正常）")

    if reports_dir.is_dir():
        # reports/ 根目錄的 *_report.txt 是 dump_battery.sh 每次抓取的產出，屬正常，只顯示份數
        n_root = len(list(reports_dir.glob("*_report.txt")))
        print(f"  ℹ️  reports/ 根目錄有 {n_root} 份 dump_battery.sh 產生的報告（正常）")

    return ok


ALIAS_LINE_RE = re.compile(r"^\s*([A-Za-z0-9_-]+)\s*=\s*([A-Za-z0-9_-]+)\s*$")


def load_aliases(root: Path) -> tuple[dict[str, str], list[str], list[str]]:
    """讀 device_alias.txt（規則與 alias_lib.sh 相同）；回傳 (對照表, 錯誤, 警告)。"""
    amap: dict[str, str] = {}
    errors: list[str] = []
    warns: list[str] = []
    f = root / "device_alias.txt"
    if not f.is_file():
        return amap, errors, warns
    for no, raw in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        line = raw.split("#", 1)[0].replace("\r", "")
        if not line.strip():
            continue
        m = ALIAS_LINE_RE.match(line)
        if not m:
            errors.append(f"第 {no} 行格式不符（需為「舊key = 新key」，key 只可用英數、底線、減號）：{raw.strip()}")
            continue
        left, right = m.group(1), m.group(2)
        if left == right:
            warns.append(f"第 {no} 行左右相同（無作用）：{raw.strip()}")
        elif left in amap and amap[left] != right:
            errors.append(f"第 {no} 行：{left} 已對應到 {amap[left]}，又對應到 {right}（同一個舊 key 不可對應兩個新 key）")
        else:
            amap[left] = right
    for start in list(amap):
        seen = {start}
        k = start
        while k in amap:
            k = amap[k]
            if k in seen:
                errors.append(f"別名循環：{start} → … → {k}")
                break
            seen.add(k)
    return amap, errors, warns


def canon(key: str, amap: dict[str, str]) -> str:
    for _ in range(8):
        nxt = amap.get(key)
        if not nxt:
            break
        key = nxt
    return key


def check_alias_file(root: Path) -> tuple[bool, dict[str, str]]:
    """裝置別名檢查（device_alias.txt）；回傳 (是否通過, 對照表)。"""
    print("\n=== 1.6 裝置別名檢查（device_alias.txt）===")
    f = root / "device_alias.txt"
    if not f.is_file():
        print("  ℹ️  沒有 device_alias.txt（舊 key 與新 key 的檔案不會互相掛載；做法見 Doze_Test.md「舊檔如何處理」）")
        return True, {}
    amap, errors, warns = load_aliases(root)
    ok = True
    for e in errors:
        ok = False
        print(f"  ❌ {e}")
    for w in warns:
        print(f"  ⚠️  {w}")
    if not (root / "alias_lib.sh").is_file():
        ok = False
        print("  ❌ 有 device_alias.txt 但找不到 alias_lib.sh：dump_battery.sh／batch_battery.sh／keep_battery.sh 會無聲忽略別名")
    # 別名目標 key 是否有檔案
    reports = root / "reports"
    keys_with_files: set[str] = set()
    if reports.is_dir():
        for p in reports.rglob("*"):
            if p.is_file():
                suf = _group_suffix(p.name)
                m = STAMP_RE.match(p.name[: -len(suf)]) if suf else None
                if m:
                    keys_with_files.add(m.group(1))
    for target in sorted(set(amap.values())):
        if canon(target, amap) not in keys_with_files and target not in keys_with_files:
            print(f"  ℹ️  別名目標 {target} 目前沒有任何檔案（還沒用新 key 抓過資料時屬正常）")
    for left in sorted(amap):
        if left not in keys_with_files:
            print(f"  ℹ️  舊 key {left} 目前沒有任何檔案（可保留，或確認是否寫錯）")
    print(f"  {'✅' if ok else '❌'} 別名 {len(amap)} 筆")
    return ok, amap


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _excluded_output_dirs(root: Path) -> list[Path]:
    """batch_battery.sh 的輸出資料夾（reports/reports、keep/reports、舊保留區/reports）不當作樣本來源。"""
    reports = root / "reports"
    return [(reports / "reports").resolve(), (reports / "keep" / "reports").resolve(), (reports / "處理" / "keep" / "reports").resolve()]


def _is_excluded(p: Path, excluded: list[Path]) -> bool:
    rp = p.resolve()
    return any(ex in rp.parents for ex in excluded)


def _group_suffix(name: str) -> str | None:
    for s in GROUP_SUFFIXES:
        if name.endswith(s):
            return s
    return None


def check_keep_area(root: Path, amap: dict[str, str] | None = None) -> bool:
    """保留區（reports/keep）防移錯檢查；只有「確定有問題」才回傳 False，建議性項目只警告。"""
    print("\n=== 1.7 保留區檢查（reports/keep）===")
    reports = root / "reports"
    keep = reports / "keep"
    legacy = reports / "處理" / "keep"
    ok = True
    if legacy.is_dir():
        print("  ⚠️  發現舊保留區 reports/處理/keep：請改名為 reports/keep（mv reports/處理/keep reports/keep），或用 keep_battery.sh 整組搬")
    if not keep.is_dir():
        print("  ℹ️  尚未建立 reports/keep（沒有保留區時略過）")
        return True

    amap = amap or {}
    excluded = _excluded_output_dirs(root)
    files = [p for p in sorted(keep.rglob("*")) if p.is_file() and p.name != "INDEX.tsv" and not _is_excluded(p, excluded)]
    if not files:
        print("  ℹ️  reports/keep 內沒有檔案")
        return True

    groups: dict[str, set[str]] = {}
    problems = warns = 0
    for p in files:
        suf = _group_suffix(p.name)
        if suf is None:
            continue
        prefix = p.name[: -len(suf)]
        rel = p.relative_to(keep)
        m = STAMP_RE.match(prefix)
        if not m:
            problems += 1
            print(f"  ❌ 檔名不符「機型_dev代號_YYYYMMDD_HHMMSS」格式，無法被自動掛載：{rel}")
            continue
        key = m.group(1)
        groups.setdefault(prefix, set()).add(suf)
        folders = list(rel.parts[:-1])
        if suf == "_meta.txt":
            warns += 1
            print(f"  ⚠️  {rel}：meta 檔含裝置真實序號，不建議放進保留區（也不要分享）")
        if not folders:
            warns += 1
            print(f"  ⚠️  {rel}：直接放在 keep/ 根目錄，建議放進 keep/{key}/")
        elif key not in folders and canon(key, amap) not in folders:
            others = [f for f in folders if KEY_DIR_RE.match(f) and f != key and f != canon(key, amap)]
            if others:
                problems += 1
                print(f"  ❌ 可能移錯裝置：{rel}（檔名 key = {key}，但所在資料夾是 {others[0]}）")
            else:
                warns += 1
                print(f"  ⚠️  {rel}：所在資料夾與檔名 key（{key}）不符，建議放進 keep/{key}/")

    for prefix, sufs in sorted(groups.items()):
        if "_raw.txt" in sufs and not ({"_props.txt", "_battery.txt"} <= sufs):
            warns += 1
            miss = [s for s in ("_props.txt", "_battery.txt") if s not in sufs]
            print(f"  ⚠️  {prefix}：有 raw 但缺 {'、'.join(miss)}（整組搬移才完整，否則 batch 重算會少欄位或少充電檔）")

    # 與 reports/ 內其他位置的同名副本
    others_by_name: dict[str, list[Path]] = {}
    if reports.is_dir():
        for p in reports.rglob("*"):
            if p.is_file() and keep not in p.parents and legacy not in p.parents and not _is_excluded(p, excluded) and _group_suffix(p.name):
                others_by_name.setdefault(p.name, []).append(p)
    for p in files:
        for q in others_by_name.get(p.name, []):
            if sha256_of(p) == sha256_of(q):
                warns += 1
                print(f"  ⚠️  同名副本（內容相同）：{q.relative_to(root)} 與 keep/{p.relative_to(keep)}（請改用 mv，刪掉其中一份）")
            else:
                problems += 1
                print(f"  ❌ 同名但內容不同：{q.relative_to(root)} 與 keep/{p.relative_to(keep)}（請確認哪份才是正確的）")

    # INDEX.tsv
    index = keep / "INDEX.tsv"
    listed: set[str] = set()
    if index.is_file():
        for ln_no, line in enumerate(index.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if not line.strip() or line.startswith("#"):
                continue
            f = line.split("\t")
            if len(f) < 5:
                problems += 1
                print(f"  ❌ INDEX.tsv 第 {ln_no} 行欄位不足（需 key、stamp、file、sha256、bytes…）")
                continue
            rel_file, want_sha = f[2], f[3]
            listed.add(rel_file)
            target = keep / rel_file
            if not target.is_file():
                problems += 1
                print(f"  ❌ INDEX.tsv 記錄的檔案不存在：{rel_file}")
            elif sha256_of(target) != want_sha:
                problems += 1
                print(f"  ❌ 檔案內容與 INDEX.tsv 的 sha256 不符（被改過或損毀）：{rel_file}")
        for p in files:
            if p.name.endswith("_battery.txt") and CHARGE_STATUS_RE.search(p.read_text(encoding="utf-8", errors="replace")):
                if p.relative_to(keep).as_posix() not in listed:
                    warns += 1
                    print(f"  ⚠️  含充電紀錄但不在 INDEX.tsv：{p.relative_to(keep)}（請用 keep_battery.sh 登記）")
    else:
        print("  ℹ️  沒有 reports/keep/INDEX.tsv（用 keep_battery.sh 搬檔會自動建立並記錄 sha256）")

    if problems:
        ok = False
    print(f"  {'✅' if ok else '❌'} 保留區共 {len(files)} 個檔案、{len(groups)} 組：{problems} 項錯誤、{warns} 項警告")
    return ok


def _device_key(prefix: str, amap: dict[str, str] | None = None) -> str | None:
    """${SAFE_MODEL}_${SAFE_ID}（與 batch_battery.sh 相同規則，並依 device_alias.txt 轉成標準 key）；檔名不符規則回傳 None。"""
    m = STAMP_RE.match(prefix)
    return canon(m.group(1), amap or {}) if m else None


def _stamp(name: str) -> str:
    """檔名中的時間戳 YYYYMMDD_HHMMSS（排序用）；沒有則回傳空字串。"""
    m = re.search(r"(\d{8}_\d{6})_[a-z]+\.txt$", name)
    return m.group(1) if m else ""


def read_pinned(path: Path) -> list[str]:
    out: list[str] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        s = line.strip()
        if s and not s.startswith("#"):
            out.append(s)
    return out


def discover_samples(root: Path, max_samples: int, charge_max: int = 10, pinned: list[str] | None = None, amap: dict[str, str] | None = None) -> list[dict]:
    """
    搜尋 *_raw.txt（reports/keep → 舊保留區 → reports；同名只收第一份，keep 優先；排除批次輸出資料夾）。
    樣本：有固定清單時只用清單內的；否則「每個裝置 key 取最新一份」，依 key 排序取前 max_samples 個。
    charge-file：同裝置（同 key）、內容含 status: 2 的其他 *_battery.txt，取時間最新的 charge_max 份。
    """
    reports_dir = root / "reports"
    search_roots = []
    for d in (reports_dir / "keep", reports_dir / "處理" / "keep", reports_dir):
        if d.is_dir():
            search_roots.append(d)
    excluded = _excluded_output_dirs(root)

    def _rglob(pattern: str) -> list[Path]:
        found: dict[str, Path] = {}
        for sr in search_roots:
            for p in sorted(sr.rglob(pattern)):
                if _is_excluded(p, excluded):
                    continue
                found.setdefault(p.name, p)             # 同名副本只收第一份（keep 優先）
        return sorted(found.values(), key=lambda p: p.name)

    raw_files = _rglob("*_raw.txt")
    all_bat = _rglob("*_battery.txt")
    by_name = {p.name: p for p in all_bat}
    prop_by_name = {p.name: p for p in _rglob("*_props.txt")}

    charge_idx: list[tuple[str, Path]] = []
    for p in all_bat:
        if p.stat().st_size <= 0:
            continue
        key = _device_key(p.name[: -len("_battery.txt")], amap)
        if key and CHARGE_STATUS_RE.search(p.read_text(encoding="utf-8", errors="replace")):
            charge_idx.append((key, p))
    charge_idx.sort(key=lambda kp: (_stamp(kp[1].name), kp[1].name))   # 別名會讓不同 key 的檔案混在一起：依時間戳排序

    def _prefix(raw: Path) -> str:
        return raw.name[:-8] if raw.name.endswith("_raw.txt") else raw.stem

    if pinned:
        by_prefix = {_prefix(r): r for r in raw_files}
        chosen = []
        for name in pinned:
            if name in by_prefix:
                chosen.append(by_prefix[name])
            else:
                print(f"  ⚠️  固定樣本清單內找不到 raw：{name}（已略過；檔案被移走或改名？）")
    else:
        latest: dict[str, Path] = {}
        for r in sorted(raw_files, key=lambda x: (_stamp(x.name), x.name)):   # 依時間戳排序，同一台（含別名）取最新
            latest[_device_key(_prefix(r), amap) or _prefix(r)] = r
        chosen = [latest[k] for k in sorted(latest)][:max_samples]

    samples: list[dict] = []
    for raw in chosen:
        prefix = _prefix(raw)
        bat = raw.parent / f"{prefix}_battery.txt"
        props = raw.parent / f"{prefix}_props.txt"
        if not (bat.is_file() and bat.stat().st_size > 0):
            bat = by_name.get(f"{prefix}_battery.txt", bat)
        if not (props.is_file() and props.stat().st_size > 0):
            props = prop_by_name.get(f"{prefix}_props.txt", props)

        key = _device_key(prefix, amap)
        charge_candidates: list[Path] = []
        if key and bat.is_file() and bat.stat().st_size > 0:   # 沒有本場 battery 時 battery.py 不會使用 charge-file
            charge_candidates = [p for k, p in charge_idx if k == key and p.name != bat.name]
            if charge_max > 0:
                charge_candidates = charge_candidates[-charge_max:]

        samples.append({
            "name": prefix,
            "raw": raw,
            "battery": bat if bat.is_file() and bat.stat().st_size > 0 else None,
            "props": props if props.is_file() and props.stat().st_size > 0 else None,
            "charge_files": charge_candidates,
        })

    return samples


def check_report_content(report_text: str, expected_version: str | None = None) -> list[str]:
    issues: list[str] = []
    if not report_text.strip():
        return ["輸出報告完全空白"]

    if expected_version:
        m = re.search(r"裝置與系統資訊[（(](v\d+\.\d+\.\d+)\s*/", report_text)
        if not m:
            issues.append("報告標頭找不到版本")
        elif m.group(1) != expected_version:
            issues.append(f"報告標頭版本 {m.group(1)} ≠ battery.py -V 的 {expected_version}")

    for sec in REQUIRED_SECTIONS:
        if sec not in report_text:
            issues.append(f"缺少必要段落：{sec}")

    for pat in EXPECTED_METRICS:
        if not re.search(pat, report_text):
            issues.append(f"缺少預期欄位格式：/{pat}/")

    for m in re.finditer(r"counter Δ\s*[\d.]+\s*mAh\s*÷\s*電流積分\s*[\d.]+\s*mAh\s*=\s*([\d.]+)", report_text):
        ratio = float(m.group(1))
        if not (0.50 <= ratio <= 1.20):
            issues.append(f"充電比值超出合理範圍（0.50~1.20）：{ratio}")

    return issues


def normalize_for_diff(text: str) -> list[str]:
    """忽略版本號與來源路徑差異，專注比對分析內容。"""
    cleaned: list[str] = []
    for line in text.splitlines():
        line = re.sub(r"[（(]v\d+\.\d+\.\d+\s*/\s*\d{4}-\d{2}-\d{2}[）)]", "(VERSION)", line)
        line = re.sub(r"資料來源：.*", "資料來源：[NORMALIZED]", line)
        cleaned.append(line)
    return cleaned


def compare_two_reports(label_a: str, text_a: str, label_b: str, text_b: str, name: str) -> bool:
    """回傳 True 表示一致（已排除版本與路徑）。"""
    diff = list(difflib.unified_diff(normalize_for_diff(text_a), normalize_for_diff(text_b),
                                     fromfile=label_a, tofile=label_b, lineterm=""))
    if not diff:
        print(f"  ✅ 與 {label_a} 一致（已排除版本與路徑）：{name}")
        return True
    print(f"  ⚠️  與 {label_a} 有差異：{name}（共 {len(diff)} 行 diff）")
    for dl in diff[:20]:
        print(f"      {dl}")
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description="固定樣本自動比對與欄位檢查")
    parser.add_argument("--root", type=str, default=None, help="專案根目錄（含 battery.py；預設為本腳本所在資料夾）")
    parser.add_argument("--check-only", action="store_true", help="只做環境、版號、語法、目錄邊界、保留區檢查；不跑樣本、不寫任何檔（Termux 建議）")
    parser.add_argument("--max-samples", type=int, default=8, help="自動挑選時最多測試幾台裝置（每個裝置 key 取最新一份；預設 8）")
    parser.add_argument("--samples-file", type=str, default=None, help=f"固定樣本清單（每行一個「機型_dev代號_YYYYMMDD_HHMMSS」，# 為註解；預設 <根目錄>/{SAMPLES_FILE_NAME}，存在才使用）")
    parser.add_argument("--pin-samples", action="store_true", help="把本次挑到的樣本寫入固定樣本清單（之後基準比對就不會因新資料而換樣本）")
    parser.add_argument("--out-dir", type=str, default=None, help="把本次測試報告寫到此資料夾（預設不寫檔，報告只留在記憶體）")
    parser.add_argument("--baseline-dir", type=str, default=None, help="基準報告目錄（用於與前版做差異比對）")
    parser.add_argument("--save-baseline", type=str, default=None, help="將本次通過的報告存成新基準目錄（有檢查未通過時拒絕，除非 --force-baseline）")
    parser.add_argument("--force-baseline", action="store_true", help="即使有檢查未通過也存基準（不建議）")
    parser.add_argument("--prune-baseline", action="store_true", help="存基準時，刪除該資料夾內不在本次樣本中的 *_report.txt（預設只提示）")
    parser.add_argument("--no-charge-file", action="store_true", help="測試時不自動帶入 --charge-file")
    parser.add_argument("--charge-max", type=int, default=10, help="每場最多帶入幾份 --charge-file（時間最新者；0 = 不限；預設 10，與 batch_battery.sh 相同）")
    parser.add_argument("--fail-on-diff", action="store_true", help="批次／基準比對有差異時結束代碼回傳 1（預設只警告）")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__} ({__date__})")
    args = parser.parse_args()

    root = find_project_root(args.root)
    print(f"專案根目錄：{root}")

    out_dir: Path | None = None
    if args.out_dir and not args.check_only:
        cand = Path(args.out_dir).expanduser().resolve()
        try:
            cand.mkdir(parents=True, exist_ok=True)
            out_dir = cand
        except OSError as exc:
            print(f"⚠️  無法建立 --out-dir {cand}（{exc}），改為不寫檔。")
    print(f"測試報告輸出：{out_dir if out_dir else '不寫檔（只留在記憶體）'}")

    version_ok = check_version_consistency(root)
    print()
    check_environment()
    print()
    all_ok = check_syntax_and_versions(root) and version_ok
    all_ok = check_directory_boundaries(root) and all_ok
    alias_ok, amap = check_alias_file(root)
    all_ok = check_keep_area(root, amap) and all_ok
    all_ok = alias_ok and all_ok

    if args.check_only:
        print("\n=== 總結（--check-only）===")
        print("🎉 檢查通過！" if all_ok else "⚠️  有檢查項目未通過，請查看上方 ❌ 提示。")
        return 0 if all_ok else 1

    print("\n=== 2. 固定樣本執行與欄位檢查 ===")
    samples_path = Path(args.samples_file).expanduser().resolve() if args.samples_file else root / SAMPLES_FILE_NAME
    pinned = read_pinned(samples_path) if samples_path.is_file() else None
    if pinned:
        print(f"  ℹ️  使用固定樣本清單：{samples_path.name}（{len(pinned)} 筆）")
    samples = discover_samples(root, args.max_samples, args.charge_max, pinned, amap)
    if not samples:
        print("  ⚠️  未找到任何 *_raw.txt 樣本（已跳過樣本執行，僅完成語法檢查）。")
        return 0 if all_ok else 1

    if args.pin_samples:
        try:
            samples_path.write_text("# verify_battery_pipeline.py --pin-samples 寫入；每行一個樣本，刪掉不要的行即可\n" +
                                    "\n".join(s["name"] for s in samples) + "\n", encoding="utf-8")
            print(f"  📌 已寫入固定樣本清單：{samples_path}（{len(samples)} 筆）")
        except OSError as exc:
            print(f"  ❌ 無法寫入固定樣本清單 {samples_path}：{exc}")
            all_ok = False

    ver_out = run_cmd([sys.executable, "battery.py", "-V"], root)
    ver_m = re.search(r"v\d+\.\d+\.\d+", (ver_out.stdout or "") + (ver_out.stderr or ""))
    expected_version = ver_m.group(0) if ver_m else None
    diff_count = 0
    passed_reports: dict[str, str] = {}
    for s in samples:
        cmd = [sys.executable, "battery.py", "-f", str(s["raw"]), "-n", "20", "-m", "--merge-wl", "--strict-mask"]
        if s["battery"]:
            cmd.extend(["--battery-file", str(s["battery"])])
        if s["props"]:
            cmd.extend(["--props", str(s["props"])])
        if not args.no_charge_file:
            for cf in s["charge_files"]:
                cmd.extend(["--charge-file", str(cf)])

        res = run_cmd(cmd, root, timeout=180)
        text = res.stdout or ""
        if out_dir:
            try:
                (out_dir / f"{s['name']}_report.txt").write_text(text, encoding="utf-8")
            except OSError as exc:
                print(f"  ⚠️  無法寫入測試報告 {s['name']}：{exc}")

        if res.returncode != 0:
            all_ok = False
            err = (res.stderr or "").strip()
            print(f"  ❌ 執行失敗：{s['name']}（exit={res.returncode}）-> {err}")
            continue

        issues = check_report_content(text, expected_version)
        if issues:
            all_ok = False
            print(f"  ❌ 欄位檢查未通過：{s['name']}")
            for it in issues:
                print(f"      - {it}")
        else:
            passed_reports[s["name"]] = text
            cf_note = f"（含 {len(s['charge_files'])} 份 charge-file）" if (not args.no_charge_file and s["charge_files"]) else ""
            print(f"  ✅ 通過：{s['name']}{cf_note}")

    batch_dir = root / "reports" / "reports"
    if batch_dir.is_dir() and passed_reports:
        matched_batch = [
            (name, text, batch_dir / f"{name}_report.txt")
            for name, text in passed_reports.items()
            if (batch_dir / f"{name}_report.txt").is_file()
        ]
        if matched_batch:
            print("\n=== 2.5 批次報告交叉比對（reports/reports）===")
            for name, text, b_path in matched_batch:
                if not compare_two_reports("batch-report", b_path.read_text(encoding="utf-8", errors="replace"), "current", text, name):
                    diff_count += 1

    if args.baseline_dir:
        base_dir = Path(args.baseline_dir).expanduser().resolve()
        print(f"\n=== 3. 基準差異比對（對照：{base_dir}）===")
        if not base_dir.is_dir():
            print("  ⚠️  基準資料夾不存在（先用 --save-baseline 建立）。")
        for name, text in passed_reports.items():
            base_path = base_dir / f"{name}_report.txt"
            if not base_path.is_file():
                print(f"  ℹ️  無對應基準檔，略過比對：{name}")
                continue
            if not compare_two_reports("baseline", base_path.read_text(encoding="utf-8", errors="replace"), "current", text, name):
                diff_count += 1

    if args.save_baseline and passed_reports:
        save_dir = Path(args.save_baseline).expanduser().resolve()
        if not all_ok and not args.force_baseline:
            print(f"\n🛑 有檢查項目未通過，拒絕存基準（避免把壞掉的輸出當成標準）；確定要存請加 --force-baseline。")
        else:
            try:
                save_dir.mkdir(parents=True, exist_ok=True)
                for name, text in passed_reports.items():
                    (save_dir / f"{name}_report.txt").write_text(text, encoding="utf-8")
                print(f"\n💾 已將 {len(passed_reports)} 份通過報告存為基準：{save_dir}")
                stale = sorted(p for p in save_dir.glob("*_report.txt") if p.name[: -len("_report.txt")] not in passed_reports)
                if stale and args.prune_baseline:
                    for p in stale:
                        p.unlink()
                    print(f"  🧹 已刪除 {len(stale)} 份不在本次樣本內的舊基準報告")
                elif stale:
                    print(f"  ℹ️  基準資料夾內有 {len(stale)} 份不在本次樣本內的舊報告（加 --prune-baseline 才會刪除）")
            except OSError as exc:
                print(f"\n❌ 無法寫入基準資料夾 {save_dir}：{exc}")
                all_ok = False

    print("\n=== 總結 ===")
    if diff_count:
        print(f"  ⚠️  批次／基準比對共 {diff_count} 份報告有差異（改版後出現差異屬預期，請確認內容；--fail-on-diff 可視為失敗）。")
        if args.fail_on_diff:
            all_ok = False
    if all_ok:
        print("🎉 所有檢查通過！")
        return 0
    print("⚠️  有檢查項目未通過，請查看上方 ❌ 或 ⚠️ 提示。")
    return 1


if __name__ == "__main__":
    sys.exit(main())
