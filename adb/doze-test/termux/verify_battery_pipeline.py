#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
verify_battery_pipeline.py
固定樣本自動比對與欄位檢查腳本（防改壞、防漏段、防人為誤判）
"""

from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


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
        res = run_cmd([sys.executable, "-m", "py_compile", str(py)], root)
        if res.returncode == 0:
            print(f"  ✅ Python 語法通過：{py.name}")
        else:
            ok = False
            msg = (res.stderr or res.stdout or "").strip()
            print(f"  ❌ Python 語法錯誤：{py.name} -> {msg}")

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


def discover_samples(root: Path, max_samples: int) -> list[dict]:
    """
    優先從 reports/處理/keep 搜尋 *_raw.txt（支援多層子目錄），
    若找不到再回退搜尋 reports/。
    """
    search_roots = []
    keep_dir = root / "reports" / "處理" / "keep"
    reports_dir = root / "reports"
    if keep_dir.is_dir():
        search_roots.append(keep_dir)
    if reports_dir.is_dir():
        search_roots.append(reports_dir)

    raw_files: list[Path] = []
    seen: set[Path] = set()
    for sr in search_roots:
        for p in sorted(sr.rglob("*_raw.txt")):
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                raw_files.append(p)

    samples: list[dict] = []
    for raw in raw_files[:max_samples]:
        prefix = raw.name[:-8] if raw.name.endswith("_raw.txt") else raw.stem
        parent = raw.parent
        bat = parent / f"{prefix}_battery.txt"
        props = parent / f"{prefix}_props.txt"

        # 尋找同機型/同裝置代號的其他 battery.txt 作為候選 charge-file
        dev_prefix = "_".join(prefix.split("_")[:2]) if "_" in prefix else prefix
        charge_candidates: list[Path] = []
        if dev_prefix:
            for search_r in search_roots:
                for cand in sorted(search_r.rglob(f"{dev_prefix}_*_battery.txt")):
                    if cand.resolve() != bat.resolve() and cand.is_file() and cand.stat().st_size > 0:
                        if "status:2" in cand.read_text(encoding="utf-8", errors="replace"):
                            charge_candidates.append(cand)

        samples.append({
            "name": prefix,
            "raw": raw,
            "battery": bat if bat.is_file() and bat.stat().st_size > 0 else None,
            "props": props if props.is_file() and props.stat().st_size > 0 else None,
            "charge_files": charge_candidates[:5],
        })

    return samples


def check_report_content(report_text: str, sample_name: str) -> list[str]:
    issues: list[str] = []
    if not report_text.strip():
        return ["輸出報告完全空白"]

    for sec in REQUIRED_SECTIONS:
        if sec not in report_text:
            issues.append(f"缺少必要段落：{sec}")

    for pat in EXPECTED_METRICS:
        if not re.search(pat, report_text):
            issues.append(f"缺少預期欄位格式：/{pat}/")

    # 檢查充電比值是否出現異常跳動（若報告中有印出比值）
    for m in re.finditer(r"counter Δ\s*[\d.]+\s*mAh\s*÷\s*電流積分\s*[\d.]+\s*mAh\s*=\s*([\d.]+)", report_text):
        ratio = float(m.group(1))
        if not (0.50 <= ratio <= 1.20):
            issues.append(f"充電比值超出合理範圍（0.50~1.20）：{ratio}")

    return issues


def normalize_for_diff(text: str) -> list[str]:
    """忽略版本號與來源路徑差異，專注比對分析內容。"""
    cleaned: list[str] = []
    for line in text.splitlines():
        line = re.sub(r"\(v\d+\.\d+\.\d+\s*/\s*\d{4}-\d{2}-\d{2}\)", "(VERSION)", line)
        line = re.sub(r"資料來源：.*", "資料來源：[NORMALIZED]", line)
        cleaned.append(line)
    return cleaned


def main() -> int:
    parser = argparse.ArgumentParser(description="固定樣本自動比對與欄位檢查")
    parser.add_argument("--root", type=str, default=None, help="專案根目錄（含 battery.py）")
    parser.add_argument("--max-samples", type=int, default=8, help="最多測試幾份 *_raw.txt 樣本（預設 8）")
    parser.add_argument("--out-dir", type=str, default="/tmp/battery_verify_out", help="本次測試報告輸出目錄")
    parser.add_argument("--baseline-dir", type=str, default=None, help="基準報告目錄（用於與前版做差異比對）")
    parser.add_argument("--save-baseline", type=str, default=None, help="將本次通過的報告存成新基準目錄")
    parser.add_argument("--no-charge-file", action="store_true", help="測試時不自動帶入 --charge-file")
    args = parser.parse_args()

    root = find_project_root(args.root)
    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"專案根目錄：{root}")
    print(f"測試輸出目錄：{out_dir}")

    all_ok = check_syntax_and_versions(root)

    print("\n=== 2. 固定樣本執行與欄位檢查 ===")
    samples = discover_samples(root, args.max_samples)
    if not samples:
        print("  ⚠️  未找到任何 *_raw.txt 樣本（已跳過樣本執行，僅完成語法檢查）。")
        return 0 if all_ok else 1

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

        issues = check_report_content(res.stdout or "", s["name"])
        if issues:
            all_ok = False
            print(f"  ❌ 欄位檢查未通過：{s['name']}")
            for it in issues:
                print(f"      - {it}")
        else:
            passed_reports[s["name"]] = out_path
            cf_note = f"（含 {len(s['charge_files'])} 份 charge-file）" if (not args.no_charge_file and s["charge_files"]) else ""
            print(f"  ✅ 通過：{s['name']}{cf_note}")

    if args.baseline_dir:
        base_dir = Path(args.baseline_dir).expanduser().resolve()
        print(f"\n=== 3. 基準差異比對（對照：{base_dir}）===")
        for name, cur_path in passed_reports.items():
            base_path = base_dir / f"{name}_report.txt"
            if not base_path.is_file():
                print(f"  ℹ️  無對應基準檔，略過比對：{name}")
                continue
            a_lines = normalize_for_diff(base_path.read_text(encoding="utf-8", errors="replace"))
            b_lines = normalize_for_diff(cur_path.read_text(encoding="utf-8", errors="replace"))
            diff = list(difflib.unified_diff(a_lines, b_lines, fromfile="baseline", tofile="current", lineterm=""))
            if not diff:
                print(f"  ✅ 內容完全一致（已排除版本與路徑）：{name}")
            else:
                print(f"  ⚠️  發現差異：{name}（共 {len(diff)} 行 diff）")
                for dl in diff[:30]:
                    print(f"      {dl}")

    if args.save_baseline and passed_reports:
        save_dir = Path(args.save_baseline).expanduser().resolve()
        save_dir.mkdir(parents=True, exist_ok=True)
        for name, src_path in passed_reports.items():
            shutil.copy2(src_path, save_dir / f"{name}_report.txt")
        print(f"\n💾 已將 {len(passed_reports)} 份通過報告存為基準：{save_dir}")

    print("\n=== 總結 ===")
    if all_ok:
        print("🎉 所有檢查通過！")
        return 0
    else:
        print("⚠️  有檢查項目未通過，請查看上方 ❌ 或 ⚠️ 提示。")
        return 1


if __name__ == "__main__":
    sys.exit(main())
