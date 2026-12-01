#!/usr/bin/env bash
# ==============================================================================
# 腳本名稱：batch-battery.sh（離線批次重跑 battery.py）
# 版本資訊：v1.1.0
# 更新日期：2026-12-01
#
# v1.1.0：
#   - 遞迴搜尋 BASE_DIR（-maxdepth 6，支援 M14 的日期子資料夾），並排除 BASE_DIR/reports 輸出資料夾
#   - 依 ${SAFE_MODEL}_${SAFE_ID} 配對同裝置：本場 _battery.txt／_props.txt（同時間戳）
#     + 其他場次內容含 status: 2（充電紀錄；相容 status:2）的 _battery.txt 作為 --charge-file
#   - 參數固定：-n 20 -m --merge-wl --strict-mask
#   - 加入 battery.py --help 版本防呆（不支援 --charge-file 時略過掛載並提示）
#   - 修正 pipe 進 while 造成計數在子 shell 遺失；依失敗數回傳結束代碼（上限 125）
#   - 報告先寫暫存檔，成功且非空才改名，失敗不留殘檔
#
# 用法（請在最外層專案目錄執行）：
#   ./batch-battery.sh
#
# 環境變數（可選）：
#   BASE_DIR="reports/處理/keep"   # 搜尋根目錄
#   SCRIPT_PATH="./battery.py"
#   SEARCH_DEPTH=6                 # find -maxdepth
#   CHARGE_FILE_MAX=10             # 每場最多掛載幾份 --charge-file（取時間最新者；0 = 不限）
#
# 結束代碼：0 = 全部成功；1~125 = 失敗場數；1 也代表找不到任何 *_raw.txt；2 = 環境錯誤
# ==============================================================================

set -u

SCRIPT_PATH="${SCRIPT_PATH:-./battery.py}"
BASE_DIR="${BASE_DIR:-reports/處理/keep}"
BASE_DIR="${BASE_DIR%/}"
OUT_DIR="${BASE_DIR}/reports"
SEARCH_DEPTH="${SEARCH_DEPTH:-6}"
CHARGE_FILE_MAX="${CHARGE_FILE_MAX:-10}"
[[ "$SEARCH_DEPTH" =~ ^[1-9][0-9]*$ ]] || SEARCH_DEPTH=6
[[ "$CHARGE_FILE_MAX" =~ ^[0-9]+$ ]] || CHARGE_FILE_MAX=10

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  echo "❌ 錯誤：找不到 python3 或 python。"
  exit 2
fi

# 1. 環境檢查
if [ ! -f "$SCRIPT_PATH" ]; then
  echo "❌ 錯誤：找不到 $SCRIPT_PATH，請確認目前位於最外層專案目錄。"
  exit 2
fi
if [ ! -d "$BASE_DIR" ]; then
  echo "❌ 錯誤：找不到資料夾 $BASE_DIR。"
  exit 2
fi
mkdir -p "$OUT_DIR" || { echo "❌ 無法建立輸出資料夾：$OUT_DIR"; exit 2; }

# battery.py 版本防呆：--help 沒有 --charge-file 就不掛載
CHARGE_SUPPORTED=0
help_text=$("$PYTHON_BIN" "$SCRIPT_PATH" --help 2>/dev/null) || help_text=""
if grep -q -- '--charge-file' <<< "$help_text"; then
  CHARGE_SUPPORTED=1
else
  echo "⚠️ $SCRIPT_PATH --help 未列出 --charge-file（需 v1.3.1 以上），將略過充電檔掛載。"
fi

# 檔案內容是否含充電紀錄（status: 2 或 status:2；不誤中 status: 20）
has_charge_records() {
  grep -Eq 'status:[[:space:]]*2([^0-9]|$)' "$1" 2>/dev/null
}

# 依檔名（含時間戳）排序的 find；排除輸出資料夾
find_sorted() {
  find "$BASE_DIR" -maxdepth "$SEARCH_DEPTH" -path "$OUT_DIR" -prune -o -type f -name "$1" -print 2>/dev/null \
    | awk -F/ '{print $NF "\t" $0}' | LC_ALL=C sort | cut -f2-
}

# 2. 預先建立「含充電紀錄」的 battery 檔索引（key 與路徑平行陣列），避免每場重複掃描
CB_KEYS=()
CB_PATHS=()
while IFS= read -r f; do
  [ -n "$f" ] && [ -s "$f" ] || continue
  b="${f##*/}"
  b="${b%_battery.txt}"
  [[ "$b" =~ ^(.+)_[0-9]{8}_[0-9]{6}$ ]] || continue
  has_charge_records "$f" || continue
  CB_KEYS+=("${BASH_REMATCH[1]}")
  CB_PATHS+=("$f")
done < <(find_sorted "*_battery.txt")

# 3. 逐場分析
mapfile -t RAW_FILES < <(find_sorted "*_raw.txt")
if [ ${#RAW_FILES[@]} -eq 0 ]; then
  echo "⚠️ 在 $BASE_DIR（-maxdepth $SEARCH_DEPTH，已排除 $OUT_DIR）找不到任何 *_raw.txt。"
  exit 1
fi

ok=0
fail=0
for raw in "${RAW_FILES[@]}"; do
  prefix="${raw%_raw.txt}"
  base="${prefix##*/}"
  raw_dir="${raw%/*}"

  # key = ${SAFE_MODEL}_${SAFE_ID}；檔名不符命名規則時只用本場檔案，不跨場配對
  key=""
  if [[ "$base" =~ ^(.+)_[0-9]{8}_[0-9]{6}$ ]]; then
    key="${BASH_REMATCH[1]}"
  fi

  args=(-f "$raw" -n 20 -m --merge-wl --strict-mask)

  # 本場 battery / props：先找同資料夾同時間戳，找不到再遞迴找同檔名
  own_bat="${prefix}_battery.txt"
  own_props="${prefix}_props.txt"
  if [ ! -s "$own_bat" ]; then
    own_bat="$(find_sorted "${base}_battery.txt" | head -n 1)"
  fi
  if [ ! -s "$own_props" ]; then
    own_props="$(find_sorted "${base}_props.txt" | head -n 1)"
  fi
  [ -n "$own_bat" ] && [ -s "$own_bat" ] && args+=(--battery-file "$own_bat")
  [ -n "$own_props" ] && [ -s "$own_props" ] && args+=(--props "$own_props")

  # 同裝置其他場次的充電紀錄（battery.py 只有在有本場 battery 時才會使用 charge-file）
  charge_n=0
  if [ -n "$own_bat" ] && [ -s "$own_bat" ] && [ -n "$key" ] && [ "$CHARGE_SUPPORTED" = "1" ]; then
    picked=()
    for i in "${!CB_PATHS[@]}"; do
      [ "${CB_KEYS[$i]}" = "$key" ] || continue
      [ "${CB_PATHS[$i]}" -ef "$own_bat" ] && continue
      picked+=("${CB_PATHS[$i]}")
    done
    if [ ${#picked[@]} -gt 0 ]; then
      if [ "$CHARGE_FILE_MAX" -gt 0 ] && [ ${#picked[@]} -gt "$CHARGE_FILE_MAX" ]; then
        picked=("${picked[@]: -$CHARGE_FILE_MAX}")
      fi
      for cf in "${picked[@]}"; do
        args+=(--charge-file "$cf")
      done
      charge_n=${#picked[@]}
    fi
  fi

  report="${OUT_DIR}/${base}_report.txt"
  tmp_report="${report}.tmp"
  echo "▶ 分析：$base（battery:$([ -n "$own_bat" ] && [ -s "$own_bat" ] && echo 有 || echo 無)｜props:$([ -n "$own_props" ] && [ -s "$own_props" ] && echo 有 || echo 無)｜charge-file:${charge_n}）"

  if "$PYTHON_BIN" "$SCRIPT_PATH" "${args[@]}" > "$tmp_report" 2>/dev/null && [ -s "$tmp_report" ]; then
    mv -f "$tmp_report" "$report"
    echo "  ✅ 完成 -> $report"
    ok=$((ok + 1))
  else
    rm -f "$tmp_report"
    echo "  ❌ 失敗 -> $base（battery.py 執行錯誤或輸出為空）"
    fail=$((fail + 1))
  fi
done

echo "=========================================="
echo "批次分析結束：成功 ${ok}、失敗 ${fail}（共 ${#RAW_FILES[@]} 場）｜報告資料夾：${OUT_DIR}"

# 結束代碼 = 失敗場數（上限 125，避免 exit code 溢位或落入 126+ 的保留區）
if [ "$fail" -gt 125 ]; then
  exit 125
fi
exit "$fail"
