#!/usr/bin/env bash
# build_zhouyi_epub.sh — 一次跑完《周易》epub 的修復流程與驗證
# 版本：1.0.0　更新日期：2026-12-13
# 用法：bash build_zhouyi_epub.sh [周易.epub] [卦辭整理稿.md] [彖傳整理稿.md]
set -euo pipefail

SRC="${1:-周易.epub}"
GUA="${2:-王弼卦辭整理_Claude版.md}"
TUAN="${3:-王弼彖傳整理_Claude版.md}"
STEM="${SRC%.epub}"

echo "== 1/5 還原維基文庫缺字 =="
python fix_wikisource_epub.py "$SRC"
echo "== 2/5 套用卦辭、彖傳校勘與用字 =="
python patch_guaci.py "${STEM}_fixed.epub" --wangbi-chars --unify-chars
echo "== 3/5 小象簡轉繁並修正 =="
python tradify_xiaoxiang.py "${STEM}_fixed_patched.epub"
FINAL="${STEM}_fixed_patched_trad.epub"
echo "== 4/5 驗證：卦辭 =="
python compare_guaci.py "$FINAL" "$GUA" --hide-variants --out 驗證_卦辭
echo "== 5/5 驗證：彖傳 =="
python compare_guaci.py "$FINAL" "$TUAN" --section tuan --hide-variants --out 驗證_彖傳
echo "完成：$FINAL"
