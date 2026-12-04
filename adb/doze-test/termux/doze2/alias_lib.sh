#!/usr/bin/env bash
# ==============================================================================
# 腳本名稱：alias_lib.sh（裝置 key 別名函式庫；由 dump_battery.sh／batch_battery.sh／keep_battery.sh 以 source 載入，不單獨執行）
# 版本資訊：v1.0.0
# 更新日期：2026-12-04
#
# 【修正指南／改版檢查表】每次改版請同步改這四處（verify_battery_pipeline.py 會檢查是否一致）：
#   1) 本檔頭「版本資訊」「更新日期」  2) 下方變更紀錄最上面一筆  3) LIB_VERSION  4) LIB_DATE
#
# v1.0.0（2026-12-04）：初版。
#   - load_aliases：讀取 device_alias.txt（預設在腳本所在資料夾；可用 DEVICE_ALIAS 指定）到 ALIAS_MAP
#   - canon_key：把任何 key 轉成「標準 key」（最多追 8 層，避免循環）
#   - 格式：每行「舊key = 新key」（# 之後為註解、空行略過）；key 只允許英數、底線、減號；
#     右邊是標準 key；同一個舊 key 不可對應到兩個不同的新 key（衝突的那行會被略過並警告）
#   - 呼叫端需先設定 SCRIPT_DIR
# ==============================================================================

LIB_VERSION="v1.0.0"
LIB_DATE="2026-12-04"   # 常數刻意不用 SCRIPT_VERSION／SCRIPT_DATE：本檔被 source 進主腳本，同名會蓋掉主腳本的版本

declare -A ALIAS_MAP=()

load_aliases() {
  ALIAS_MAP=()
  local f="${DEVICE_ALIAS:-${SCRIPT_DIR:-.}/device_alias.txt}" line left right n=0
  [ -f "$f" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    n=$((n + 1))
    line="${line%%#*}"
    line="${line//$'\r'/}"
    [[ "$line" =~ ^[[:space:]]*$ ]] && continue
    if [[ "$line" =~ ^[[:space:]]*([A-Za-z0-9_-]+)[[:space:]]*=[[:space:]]*([A-Za-z0-9_-]+)[[:space:]]*$ ]]; then
      left="${BASH_REMATCH[1]}"
      right="${BASH_REMATCH[2]}"
      if [ "$left" = "$right" ]; then
        echo "⚠️ ${f##*/} 第 ${n} 行：左右相同，略過。" >&2
      elif [ -n "${ALIAS_MAP[$left]:-}" ] && [ "${ALIAS_MAP[$left]}" != "$right" ]; then
        echo "⚠️ ${f##*/} 第 ${n} 行：${left} 已對應到 ${ALIAS_MAP[$left]}，與 ${right} 衝突，略過這一行。" >&2
      else
        ALIAS_MAP["$left"]="$right"
      fi
    else
      echo "⚠️ ${f##*/} 第 ${n} 行格式不符（需為「舊key = 新key」），略過。" >&2
    fi
  done < "$f"
  return 0
}

canon_key() {
  local k="$1" i=0 nxt
  while [ "$i" -lt 8 ]; do
    nxt="${ALIAS_MAP[$k]:-}"
    [ -z "$nxt" ] && break
    k="$nxt"
    i=$((i + 1))
  done
  printf '%s' "$k"
}
