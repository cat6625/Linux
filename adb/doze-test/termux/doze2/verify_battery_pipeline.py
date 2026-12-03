#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_battery_pipeline.py - 固定樣本自動比對與欄位檢查腳本（防改壞、防漏段、防人為誤判）
版本：v1.1.0
日期：2026-12-01

【修正指南／改版檢查表】每次改版請同步改這四處（本腳本的「版號一致性檢查」也會檢查自己）：
  1) 本檔頭「版本」「日期」  2) 下方變更紀錄最上面一筆  3) __version__  4) __date__

v1.1.0（2026-12-01，檢查 v1.0.0 後修正）：
- 新增「0. 版號一致性檢查」：*.py／*.sh 的檔頭版本、日期、變更紀錄第一筆 與 __version__／SCRIPT_VERSION 是否一致，
  並比對 Doze_Test.md 的「腳本版本對照表」；只看檔案最上面也不會被舊版號誤導
- 修正 normalize_for_diff：報告標頭用全形括號「（v1.3.2 / 2026-11-30）」，原正規式只認半形，
  所以版本一變，批次交叉比對與基準比對每份報告第一行都會誤報差異
- 修正 discover_samples 的同裝置判斷：原本取檔名前兩段（機型含底線如 Redmi_Note_15_5G 會錯），
  改成與 batch-battery.sh 相同的 ^(.+)_YYYYMMDD_HHMMSS$ 規則；不再用 glob（機型名稱含 [ ] 時會出錯）
- 修正 charge-file 挑選：原本取排序最前 5 份，與 batch-battery.sh（時間最新 10 份）不同，交叉比對會因此出現假差異；
  現在同樣取時間最新者，上限預設 10（--charge-max）。本場 battery／props 找不到時也像 batch 一樣遞迴找同檔名
- 同名樣本（reports/ 與 reports/處理/keep/ 的副本）只測一份
- 語法檢查改用 compile()：py_compile 會在專案目錄與 /tmp 產生 __pycache__
- 新增檢查：報告標頭版本必須等於 battery.py -V；基準／批次比對的差異份數列入總結（--fail-on-diff 可讓差異回傳 1）
- 新增 -V／--version
v1.0.0：初版（語法、目錄邊界、樣本欄位、批次交叉比對、基準快照）
"""

from __future__ import annotations

import argparse
import difflib
import re
import shutil
import subprocess
import sys
from pathlib import Path

__version__ = "v1.1.0"
__date__ = "2026-12-01"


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


def find_project_root(explicit_root: str | None) -> Path:
    if explicit_root:
        p = Path(explicit_root).expanduser().resolve()
        if (p / "battery.py").is_file():
            return p
        sys.exit(f"❌ 指定的 --root 找不到 battery.py：{p}")

    candidates = [
        Path.cwd(),
        Path(__file__).resolve().parent,
        Path(__file__).resolve().parent.parent,
        Path.home() / "Downloads" / "doze-test",
    ]
    for c in candidates:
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
        m = re.search(rf'^(?:__version__|SCRIPT_VERSION)\s*=\s*"({VER_RE})"', text, re.M)
        if m:
            out[f.name] = m.group(1)
    return out


def check_version_consistency(root: Path) -> bool:
    """檔頭版本／日期／變更紀錄第一筆 必須與程式內常數一致；Doze_Test.md 的版本對照表也要一致（文件只警告）。"""
    print("=== 0. 版號一致性檢查（檔頭 vs 程式常數）===")
    ok = True
    for f in sorted(list(root.glob("*.py")) + list(root.glob("*.sh"))):
        text = f.read_text(encoding="utf-8", errors="replace")
        code_ver = _first(rf'^(?:__version__|SCRIPT_VERSION)\s*=\s*"({VER_RE})"', text.splitlines())
        code_date = _first(r'^(?:__date__|SCRIPT_DATE)\s*=\s*"(\d{4}-\d{2}-\d{2})"', text.splitlines())
        if not code_ver:
            print(f"  ℹ️  {f.name}：沒有 __version__／SCRIPT_VERSION，略過")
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
        if code_date and head_date and head_date != code_date:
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
    return ok


def check_directory_boundaries(root: Path) -> bool:
    """檢查 batch-battery.sh 與 dump_battery.sh 輸出目錄邊界。"""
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
        print("  ℹ️  尚未建立 reports/reports（若尚未執行 batch-battery.sh 屬正常）")

    if reports_dir.is_dir():
        stray_reports = [p.name for p in sorted(reports_dir.glob("*_report.txt"))]
        if stray_reports:
            print(f"  ⚠️  reports/ 根目錄發現 *_report.txt：{', '.join(stray_reports[:5])}（請確認是否為預期存放位置）")
        else:
            print("  ✅ reports/ 根目錄無誤放的 *_report.txt")

    return ok


STAMP_RE = re.compile(r"^(.+)_(\d{8}_\d{6})$")


def _device_key(prefix: str) -> str | None:
    """${SAFE_MODEL}_${SAFE_ID}（與 batch-battery.sh 相同規則）；檔名不符規則回傳 None。"""
    m = STAMP_RE.match(prefix)
    return m.group(1) if m else None


def discover_samples(root: Path, max_samples: int, charge_max: int = 10) -> list[dict]:
    """
    優先從 reports/處理/keep 搜尋 *_raw.txt（支援多層子目錄），
    若找不到再回退搜尋 reports/。同名樣本只收第一份。
    charge-file：同裝置（同 key）、內容含 status: 2 的其他 *_battery.txt，取時間最新的 charge_max 份。
    """
    search_roots = []
    keep_dir = root / "reports" / "處理" / "keep"
    reports_dir = root / "reports"
    batch_out = (reports_dir / "reports").resolve()
    if keep_dir.is_dir():
        search_roots.append(keep_dir)
    if reports_dir.is_dir():
        search_roots.append(reports_dir)

    def _rglob(pattern: str) -> list[Path]:
        found: dict[str, Path] = {}
        for sr in search_roots:
            for p in sorted(sr.rglob(pattern)):
                if batch_out in p.resolve().parents:   # 排除批次輸出資料夾
                    continue
                found.setdefault(p.name, p)             # 同名副本只收第一份
        return sorted(found.values(), key=lambda p: p.name)

    raw_files = _rglob("*_raw.txt")
    all_bat = _rglob("*_battery.txt")
    by_name = {p.name: p for p in all_bat}
    prop_by_name = {p.name: p for p in _rglob("*_props.txt")}

    # 有充電紀錄的 battery 檔索引（依檔名時間戳排序，名稱符合 key_YYYYMMDD_HHMMSS 才算）
    charge_idx: list[tuple[str, Path]] = []
    for p in all_bat:
        if p.stat().st_size <= 0:
            continue
        key = _device_key(p.name[: -len("_battery.txt")])
        if key and CHARGE_STATUS_RE.search(p.read_text(encoding="utf-8", errors="replace")):
            charge_idx.append((key, p))

    samples: list[dict] = []
    for raw in raw_files[:max_samples]:
        prefix = raw.name[:-8] if raw.name.endswith("_raw.txt") else raw.stem
        bat = raw.parent / f"{prefix}_battery.txt"
        props = raw.parent / f"{prefix}_props.txt"
        if not (bat.is_file() and bat.stat().st_size > 0):
            bat = by_name.get(f"{prefix}_battery.txt", bat)      # 與 batch 一樣：同資料夾沒有就遞迴找同檔名
        if not (props.is_file() and props.stat().st_size > 0):
            props = prop_by_name.get(f"{prefix}_props.txt", props)

        key = _device_key(prefix)
        charge_candidates: list[Path] = []
        if key and bat.is_file() and bat.stat().st_size > 0:   # 沒有本場 battery 時 battery.py 不會使用 charge-file
            charge_candidates = [
                p for k, p in charge_idx
                if k == key and p.name != bat.name
            ]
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


def compare_two_reports(label_a: str, path_a: Path, label_b: str, path_b: Path, name: str) -> bool:
    """回傳 True 表示一致（已排除版本與路徑）。"""
    a_lines = normalize_for_diff(path_a.read_text(encoding="utf-8", errors="replace"))
    b_lines = normalize_for_diff(path_b.read_text(encoding="utf-8", errors="replace"))
    diff = list(difflib.unified_diff(a_lines, b_lines, fromfile=label_a, tofile=label_b, lineterm=""))
    if not diff:
        print(f"  ✅ 與 {label_a} 一致（已排除版本與路徑）：{name}")
        return True
    else:
        print(f"  ⚠️  與 {label_a} 有差異：{name}（共 {len(diff)} 行 diff）")
        for dl in diff[:20]:
            print(f"      {dl}")
        return False


def main() -> int:
    parser = argparse.ArgumentParser(description="固定樣本自動比對與欄位檢查")
    parser.add_argument("--root", type=str, default=None, help="專案根目錄（含 battery.py）")
    parser.add_argument("--max-samples", type=int, default=8, help="最多測試幾份 *_raw.txt 樣本（預設 8）")
    parser.add_argument("--out-dir", type=str, default="/tmp/battery_verify_out", help="本次測試報告輸出目錄")
    parser.add_argument("--baseline-dir", type=str, default=None, help="基準報告目錄（用於與前版做差異比對）")
    parser.add_argument("--save-baseline", type=str, default=None, help="將本次通過的報告存成新基準目錄")
    parser.add_argument("--no-charge-file", action="store_true", help="測試時不自動帶入 --charge-file")
    parser.add_argument("--charge-max", type=int, default=10, help="每場最多帶入幾份 --charge-file（時間最新者；0 = 不限；預設 10，與 batch-battery.sh 相同）")
    parser.add_argument("--fail-on-diff", action="store_true", help="批次／基準比對有差異時結束代碼回傳 1（預設只警告）")
    parser.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__} ({__date__})")
    args = parser.parse_args()

    root = find_project_root(args.root)
    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"專案根目錄：{root}")
    print(f"測試輸出目錄：{out_dir}")

    version_ok = check_version_consistency(root)
    print()
    all_ok = check_syntax_and_versions(root) and version_ok
    boundary_ok = check_directory_boundaries(root)
    all_ok = all_ok and boundary_ok

    print("\n=== 2. 固定樣本執行與欄位檢查 ===")
    samples = discover_samples(root, args.max_samples, args.charge_max)
    if not samples:
        print("  ⚠️  未找到任何 *_raw.txt 樣本（已跳過樣本執行，僅完成語法檢查）。")
        return 0 if all_ok else 1

    ver_out = run_cmd([sys.executable, "battery.py", "-V"], root)
    ver_m = re.search(r"v\d+\.\d+\.\d+", (ver_out.stdout or "") + (ver_out.stderr or ""))
    expected_version = ver_m.group(0) if ver_m else None
    diff_count = 0
    passed_reports: dict[str, Path] = {}
    for s in samples:
        cmd = [
            sys.executable,
            "battery.py",
            "-f",
            str(s["raw"]),
            "-n",
            "20",
            "-m",
            "--merge-wl",
            "--strict-mask",
        ]
        if s["battery"]:
            cmd.extend(["--battery-file", str(s["battery"])])
        if s["props"]:
            cmd.extend(["--props", str(s["props"])])
        if not args.no_charge_file:
            for cf in s["charge_files"]:
                cmd.extend(["--charge-file", str(cf)])

        res = run_cmd(cmd, root, timeout=180)
        out_path = out_dir / f"{s['name']}_report.txt"
        out_path.write_text(res.stdout or "", encoding="utf-8")

        if res.returncode != 0:
            all_ok = False
            err = (res.stderr or "").strip()
            print(f"  ❌ 執行失敗：{s['name']}（exit={res.returncode}）-> {err}")
            continue

        issues = check_report_content(res.stdout or "", expected_version)
        if issues:
            all_ok = False
            print(f"  ❌ 欄位檢查未通過：{s['name']}")
            for it in issues:
                print(f"      - {it}")
        else:
            passed_reports[s["name"]] = out_path
            cf_note = f"（含 {len(s['charge_files'])} 份 charge-file）" if (not args.no_charge_file and s["charge_files"]) else ""
            print(f"  ✅ 通過：{s['name']}{cf_note}")

    batch_dir = root / "reports" / "reports"
    if batch_dir.is_dir() and passed_reports:
        matched_batch = [
            (name, cur_path, batch_dir / f"{name}_report.txt")
            for name, cur_path in passed_reports.items()
            if (batch_dir / f"{name}_report.txt").is_file()
        ]
        if matched_batch:
            print("\n=== 2.5 批次報告交叉比對（reports/reports）===")
            for name, cur_path, b_path in matched_batch:
                if not compare_two_reports("batch-report", b_path, "current", cur_path, name):
                    diff_count += 1

    if args.baseline_dir:
        base_dir = Path(args.baseline_dir).expanduser().resolve()
        print(f"\n=== 3. 基準差異比對（對照：{base_dir}）===")
        for name, cur_path in passed_reports.items():
            base_path = base_dir / f"{name}_report.txt"
            if not base_path.is_file():
                print(f"  ℹ️  無對應基準檔，略過比對：{name}")
                continue
            if not compare_two_reports("baseline", base_path, "current", cur_path, name):
                diff_count += 1

    if args.save_baseline and passed_reports:
        save_dir = Path(args.save_baseline).expanduser().resolve()
        save_dir.mkdir(parents=True, exist_ok=True)
        for name, src_path in passed_reports.items():
            shutil.copy2(src_path, save_dir / f"{name}_report.txt")
        print(f"\n💾 已將 {len(passed_reports)} 份通過報告存為基準：{save_dir}")

    print("\n=== 總結 ===")
    if diff_count:
        print(f"  ⚠️  批次／基準比對共 {diff_count} 份報告有差異（改版後出現差異屬預期，請確認內容；--fail-on-diff 可視為失敗）。")
        if args.fail_on_diff:
            all_ok = False
    if all_ok:
        print("🎉 所有檢查通過！")
        return 0
    else:
        print("⚠️  有檢查項目未通過，請查看上方 ❌ 或 ⚠️ 提示。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
