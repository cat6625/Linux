#!/usr/bin/env bash
# build_zhouyi_epub.sh — 一次跑完《周易》epub 的修復流程與驗證
# 版本：1.2.0　更新日期：2026-12-16
#
# 修正指南（changelog）
# - v1.2.0 (2026-12-16) 新增步驟 6：呼叫 epub_to_text.py 把最終 epub 轉成純文字檔
#                       （${NAME}_final.txt，可上傳專案、可直接給 compare_guaci.py 讀）；
#                       步驟總數 5 → 6
# - v1.1.0 (2026-12-16) 新增第 4 參數 OUT_DIR：所有輸出（中間 epub、報告 CSV、驗證報告）
#                       統一放進該子目錄（自動建立）；腳本改以自身所在目錄呼叫 python 工具，
#                       不必在腳本目錄下執行
# - v1.0.1 (2026-12-15) 前一版
# - v1.0.0 (2026-12-14) 初版
#
# 用法：bash build_zhouyi_epub.sh [周易.epub] [卦辭整理稿.md] [彖傳整理稿.md] [輸出目錄]
# 例：  bash build_zhouyi_epub.sh 周易.epub 王弼卦辭整理_Claude版.md 王弼彖傳整理_Claude版.md out
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="${1:-周易.epub}"
GUA="${2:-王弼卦辭整理_Claude版.md}"
TUAN="${3:-王弼彖傳整理_Claude版.md}"
OUT="${4:-.}"

mkdir -p "$OUT"
NAME="$(basename "${SRC%.epub}")"
FIXED="$OUT/${NAME}_fixed.epub"
PATCHED="$OUT/${NAME}_fixed_patched.epub"
FINAL="$OUT/${NAME}_fixed_patched_trad.epub"
TXT="$OUT/${NAME}_final.txt"

echo "== 1/6 還原維基文庫缺字 =="
python "$HERE/fix_wikisource_epub.py" "$SRC" "$FIXED"
echo "== 2/6 套用卦辭、彖傳校勘與用字 =="
python "$HERE/patch_guaci.py" "$FIXED" "$PATCHED" --wangbi-chars --unify-chars
echo "== 3/6 小象簡轉繁並修正 =="
python "$HERE/tradify_xiaoxiang.py" "$PATCHED" "$FINAL"
echo "== 4/6 驗證：卦辭 =="
python "$HERE/compare_guaci.py" "$FINAL" "$GUA" --hide-variants --out "$OUT/驗證_卦辭"
echo "== 5/6 驗證：彖傳 =="
python "$HERE/compare_guaci.py" "$FINAL" "$TUAN" --section tuan --hide-variants --out "$OUT/驗證_彖傳"
echo "== 6/6 轉出純文字（可上傳專案）=="
python "$HERE/epub_to_text.py" "$FINAL" "$TXT"
echo "完成：$FINAL"
echo "純文字：$TXT"
