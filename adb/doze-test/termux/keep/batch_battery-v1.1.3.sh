#!/usr/bin/env bash
# ==============================================================================
# 腳本名稱：batch_battery.sh（離線批次重跑 battery.py）
# 版本資訊：v1.1.3
# 更新日期：2026-12-04
#
# 【修正指南／改版檢查表】每次改版請同步改這四處（verify_battery_pipeline.py 會檢查是否一致）：
#   1) 本檔頭「版本資訊」「更新日期」  2) 下方變更紀錄最上面一筆  3) SCRIPT_VERSION  4) SCRIPT_DATE
#
# v1.1.3（2026-12-04，裝置 key 別名）：
#   - 支援 device_alias.txt（格式「舊key = 新key」，由 alias_lib.sh 載入）：同裝置判斷改用「標準 key」，舊 key（以連線位址計算）的充電檔
#     可以掛載到新 key（依裝置序號計算）的場次；alias_lib.sh 缺少時退回不使用別名
#   - 檔案排序改為「時間戳優先」（別名讓不同 key 的檔案混在一起，--charge-file 取「時間最新 N 份」不能只看檔名開頭）
# v1.1.2（2026-12-04，依「路徑與安全」檢查修正）：
#   - 路徑改以「腳本所在資料夾」為基準（SCRIPT_DIR）：BASE_DIR 預設 ${SCRIPT_DIR}/reports、SCRIPT_PATH 預設 ${SCRIPT_DIR}/battery.py，
#     不再依賴執行時的目前目錄；BASE_DIR／SCRIPT_PATH 仍可用環境變數覆蓋（相對路徑則以目前目錄解讀）
#   - 歷史保留區改為 reports/keep（原 reports/處理/keep，中文路徑在 Termux／zip／git 容易出問題）；偵測到舊資料夾時提示改名
#   - 同名副本規則：同名檔案優先採用 keep/ 內那份，其餘略過；內容不同（cmp）時額外警告，不再無聲略過
#   - find 的 -path／-name 加入萬用字元跳脫（路徑或機型名稱含 [ ] * ? 時不會誤判）
#   - 腳本名稱統一為 batch_battery.sh（舊寫法 batch-battery.sh 已全部改掉）
# v1.1.1（2026-12-01，檢查 v1.1.0 後修正）：
#   - 結束代碼修正：原本「環境錯誤 = 2」「找不到 raw = 1」會和「失敗 2 場／1 場」撞號。
#     現在 0 = 全部成功；1~125 = 失敗場數；250 = 環境錯誤；251 = 找不到任何 *_raw.txt
#   - 同名檔案去重：reports/ 與 reports/處理/keep/ 若有同一場的副本，只處理排序最前的一份並提示，
#     不再重複分析、互相覆蓋報告；charge-file 索引同樣去重，避免副本占用 CHARGE_FILE_MAX 名額
#   - battery.py 失敗時顯示 stderr 最後 3 行（原本 2>/dev/null 看不到原因）
#   - 檔頭「環境變數」說明的 BASE_DIR 預設值改為 reports（v1.1.0 程式已改，註解未同步）
#   - 新增 bash 4+ 檢查（mapfile 需要）；移除未使用的 raw_dir；啟動時印出腳本版本
# v1.1.0（2026-12-01）：
#   - 遞迴搜尋 BASE_DIR（-maxdepth 6，支援 M14 的日期子資料夾），並排除 BASE_DIR/reports 輸出資料夾
#   - 依 ${SAFE_MODEL}_${SAFE_ID} 配對同裝置：本場 _battery.txt／_props.txt（同時間戳）
#     + 其他場次內容含 status: 2（充電紀錄；相容 status:2）的 _battery.txt 作為 --charge-file
#   - 參數固定：-n 20 -m --merge-wl --strict-mask
#   - 加入 battery.py --help 版本防呆（不支援 --charge-file 時略過掛載並提示）
#   - 修正 pipe 進 while 造成計數在子 shell 遺失；依失敗數回傳結束代碼（上限 125）
#   - 報告先寫暫存檔，成功且非空才改名，失敗不留殘檔
#   - 預設 BASE_DIR 改為 reports（含 reports/處理/keep 等子目錄），輸出到 reports/reports
#
# 用法（請在最外層專案目錄執行）：
#   ./batch_battery.sh                                  # 在哪個目錄執行都可以（以腳本所在資料夾為基準）
#   BASE_DIR="<腳本資料夾>/reports/keep" ./batch_battery.sh   # 只重跑歷史保留區（輸出在 reports/keep/reports）
#
# 環境變數（可選）：
#   BASE_DIR="<腳本資料夾>/reports"   # 搜尋根目錄（預設在腳本所在資料夾下的 reports）
#   SCRIPT_PATH="<腳本資料夾>/battery.py"
#   SEARCH_DEPTH=6                 # find -maxdepth
#   CHARGE_FILE_MAX=10             # 每場最多掛載幾份 --charge-file（取時間最新者；0 = 不限）
#
# 結束代碼：0 = 全部成功；1~125 = 失敗場數；250 = 環境錯誤；251 = 找不到任何 *_raw.txt
# ==============================================================================

set -u

SCRIPT_VERSION="v1.1.3"
SCRIPT_DATE="2026-12-04"

if [ "${BASH_VERSINFO[0]:-0}" -lt 4 ]; then
  echo "❌ 需要 bash 4 以上（mapfile）；目前 ${BASH_VERSION:-未知}。"
  exit 250
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
SCRIPT_PATH="${SCRIPT_PATH:-${SCRIPT_DIR}/battery.py}"
BASE_DIR="${BASE_DIR:-${SCRIPT_DIR}/reports}"
BASE_DIR="${BASE_DIR%/}"
OUT_DIR="${BASE_DIR}/reports"

# 裝置 key 別名（舊 key = 新 key）；alias_lib.sh 缺少時退回「不使用別名」
if [ -f "${SCRIPT_DIR}/alias_lib.sh" ]; then
  # shellcheck source=alias_lib.sh
  . "${SCRIPT_DIR}/alias_lib.sh"
else
  declare -A ALIAS_MAP=()
  load_aliases() { :; }
  canon_key() { printf '%s' "$1"; }
  if [ -f "${DEVICE_ALIAS:-${SCRIPT_DIR}/device_alias.txt}" ]; then
    echo "⚠️ 找不到 ${SCRIPT_DIR}/alias_lib.sh，device_alias.txt 不會生效。" >&2
  fi
fi
load_aliases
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
  exit 250
fi

# 1. 環境檢查
if [ ! -f "$SCRIPT_PATH" ]; then
  echo "❌ 錯誤：找不到 $SCRIPT_PATH（預期與 batch_battery.sh 放在同一資料夾；也可用 SCRIPT_PATH 指定）。"
  exit 250
fi
if [ ! -d "$BASE_DIR" ]; then
  echo "❌ 錯誤：找不到資料夾 $BASE_DIR。"
  exit 250
fi
echo "batch_battery.sh ${SCRIPT_VERSION}（${SCRIPT_DATE}）｜BASE_DIR=${BASE_DIR}"
if [ -d "${BASE_DIR}/處理/keep" ]; then
  echo "⚠️ 發現舊的保留區 ${BASE_DIR}/處理/keep，建議改名：mv \"${BASE_DIR}/處理/keep\" \"${BASE_DIR}/keep\"（或用 keep_battery.sh 整組搬）。"
fi
mkdir -p "$OUT_DIR" || { echo "❌ 無法建立輸出資料夾：$OUT_DIR"; exit 250; }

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

# 萬用字元跳脫（find 的 -path／-name 會把 [ ] * ? 當萬用字元）
glob_escape() {
  printf '%s' "$1" | sed 's/[][*?\\]/\\&/g'
}
OUT_PAT="$(glob_escape "$OUT_DIR")"

# 依檔名（含時間戳）排序的 find；排除輸出資料夾。
# 同名檔案排在一起，且 keep/ 內的排在前面，後面「只收第一份」就會優先採用保留區那份
find_sorted() {
  # $1 是 find 的 -name 樣式（要比對字面檔名時，呼叫端先用 glob_escape 處理）
  find "$BASE_DIR" -maxdepth "$SEARCH_DEPTH" -path "$OUT_PAT" -prune -o -type f -name "$1" -print 2>/dev/null \
    | awk -F/ -v base="${BASE_DIR}/" '{ rel = substr($0, length(base) + 1); n = split($NF, a, "_"); ts = (n >= 3) ? a[n-2] "_" a[n-1] : ""; print ts "\t" $NF "\t" ((rel ~ /^keep\// || rel ~ /\/keep\//) ? 0 : 1) "\t" $0 }' \
    | LC_ALL=C sort -t "$(printf '\t')" -k1,1 -k2,2 -k3,3n -k4 | cut -f4-
}

# 同名副本處理：已收過同名檔就略過；內容不同時警告（呼叫端傳入：新檔、已收的那份）
warn_if_differs() {
  if ! cmp -s "$1" "$2" 2>/dev/null; then
    echo "⚠️ 同名但內容不同：採用 $2，略過 $1（請確認哪份才是正確的，避免移錯／改過）"
  fi
}

# 2. 預先建立「含充電紀錄」的 battery 檔索引（key 與路徑平行陣列），避免每場重複掃描
CB_KEYS=()
CB_PATHS=()
CB_SEEN=$'\n'
while IFS= read -r f; do
  [ -n "$f" ] && [ -s "$f" ] || continue
  b="${f##*/}"
  # 同名副本（例如 reports/ 與 reports/keep/ 各有一份）只收第一份（keep/ 優先）
  case "$CB_SEEN" in
    *$'\n'"$b"$'\t'*)
      _tmp="${CB_SEEN#*$'\n'"$b"$'\t'}"
      warn_if_differs "$f" "${_tmp%%$'\n'*}"
      continue
      ;;
  esac
  CB_SEEN+="$b"$'\t'"$f"$'\n'
  b="${b%_battery.txt}"
  [[ "$b" =~ ^(.+)_[0-9]{8}_[0-9]{6}$ ]] || continue
  has_charge_records "$f" || continue
  CB_KEYS+=("$(canon_key "${BASH_REMATCH[1]}")")
  CB_PATHS+=("$f")
done < <(find_sorted "*_battery.txt")

# 3. 逐場分析
mapfile -t RAW_FILES < <(find_sorted "*_raw.txt")
if [ ${#RAW_FILES[@]} -eq 0 ]; then
  echo "⚠️ 在 $BASE_DIR（-maxdepth $SEARCH_DEPTH，已排除 $OUT_DIR）找不到任何 *_raw.txt。"
  exit 251
fi

ok=0
fail=0
total=0
RAW_SEEN=$'\n'
for raw in "${RAW_FILES[@]}"; do
  prefix="${raw%_raw.txt}"
  base="${prefix##*/}"
  case "$RAW_SEEN" in
    *$'\n'"$base"$'\t'*)
      _tmp="${RAW_SEEN#*$'\n'"$base"$'\t'}"
      echo "⏭ 略過同名副本：$raw"
      warn_if_differs "$raw" "${_tmp%%$'\n'*}"
      continue
      ;;
  esac
  RAW_SEEN+="$base"$'\t'"$raw"$'\n'
  total=$((total + 1))

  # key = ${SAFE_MODEL}_${SAFE_ID}；檔名不符命名規則時只用本場檔案，不跨場配對
  key=""
  if [[ "$base" =~ ^(.+)_[0-9]{8}_[0-9]{6}$ ]]; then
    key="$(canon_key "${BASH_REMATCH[1]}")"
  fi

  args=(-f "$raw" -n 20 -m --merge-wl --strict-mask)

  # 本場 battery / props：先找同資料夾同時間戳，找不到再遞迴找同檔名
  own_bat="${prefix}_battery.txt"
  own_props="${prefix}_props.txt"
  if [ ! -s "$own_bat" ]; then
    own_bat="$(find_sorted "$(glob_escape "${base}_battery.txt")" | head -n 1)"
  fi
  if [ ! -s "$own_props" ]; then
    own_props="$(find_sorted "$(glob_escape "${base}_props.txt")" | head -n 1)"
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
  tmp_err="${report}.err"
  echo "▶ 分析：$base（battery:$([ -n "$own_bat" ] && [ -s "$own_bat" ] && echo 有 || echo 無)｜props:$([ -n "$own_props" ] && [ -s "$own_props" ] && echo 有 || echo 無)｜charge-file:${charge_n}）"

  if "$PYTHON_BIN" "$SCRIPT_PATH" "${args[@]}" > "$tmp_report" 2> "$tmp_err" && [ -s "$tmp_report" ]; then
    mv -f "$tmp_report" "$report"
    rm -f "$tmp_err"
    echo "  ✅ 完成 -> $report"
    ok=$((ok + 1))
  else
    rm -f "$tmp_report"
    echo "  ❌ 失敗 -> $base（battery.py 執行錯誤或輸出為空）"
    [ -s "$tmp_err" ] && tail -n 3 "$tmp_err" | sed 's/^/     /'
    rm -f "$tmp_err"
    fail=$((fail + 1))
  fi
done

echo "=========================================="
echo "批次分析結束：成功 ${ok}、失敗 ${fail}（共 ${total} 場，掃到 ${#RAW_FILES[@]} 個 raw）｜報告資料夾：${OUT_DIR}"

# 結束代碼 = 失敗場數（上限 125，避免 exit code 溢位或落入 126+ 的保留區）
if [ "$fail" -gt 125 ]; then
  exit 125
fi
exit "$fail"
