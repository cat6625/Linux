#!/usr/bin/env bash
# ==============================================================================
# 腳本名稱：dump_battery.sh
# 版本資訊：v1.9.22
# 更新日期：2026-12-04
#
# 【修正指南／改版檢查表】每次改版請同步改這四處（verify_battery_pipeline.py 會檢查是否一致）：
#   1) 本檔頭「版本資訊」「更新日期」  2) 下方變更紀錄最上面一筆  3) SCRIPT_VERSION  4) SCRIPT_DATE
#
# v1.9.22（2026-12-04，無線偵錯 port 改變的殘留項）：
#   - 無線偵錯重開或換 port 後，adb 會留下舊 port 的 offline 殘留項（例如 192.168.1.140:37331 已離線、新的 192.168.1.140:44963 在線）。
#     refresh_online_devices 現在會把「IP 與某台在線裝置相同、port 不同」的 offline 項視為殘留，自動 adb disconnect 並從 offline 提示中移除，
#     並顯示一次「已清除殘留舊 port」；真正掉線（該 IP 沒有在線連線）的 offline 裝置維持原樣
#   - 修正：「偵測到多台正常連線裝置」選單原本提示「按 r 重連」卻不接受 r（只有 -i 選單有處理，輸入 r 會顯示無效選項）；
#     現在有 offline 裝置時列出 r 選項並可用，輸入提示也補上 r
#   - r 重連後若仍有 offline，提示「無線偵錯 port 改變時 r 一定失敗（重連的是舊 port），請按 c 輸入新的 IP:Port」
# v1.9.21（2026-12-04，裝置 key 改用裝置序號＋別名檔＋無裝置選單）：
#   - 裝置代號（檔名的 devNNNNNN）改以「裝置本身的序號」計算：依序讀 ro.serialno → ro.boot.serialno，過濾空值／unknown／占位字串；
#     讀不到才退回用連線位址（並警告）。Ubuntu 用 192.168.1.113、Termux 用 127.0.0.1 連同一台手機，現在會得到同一個 key，
#     充電檔因此可以共用；同機型的兩台手機各自在 Termux 連 127.0.0.1 也不會再撞同一個 key。檔名只放雜湊，真實序號仍只在 _meta.txt
#     （KEEP_SERIAL_IN_NAME=1 時改為放序號本身，序號優先於連線位址）
#   - ⚠️ 相容性：新抓的檔案會用新 key，舊檔案（以連線位址算的 key）不會自動接上。新增 device_alias.txt（格式「舊key = 新key」，
#     由 alias_lib.sh 載入）：自動掛載 --charge-file 時，別名視為同一台裝置。舊檔處理方式見 Doze_Test.md
#   - 新增 --list-keys（列出 reports 內各 key 的場數、充電檔數與別名轉換結果；不需連線裝置）
#   - 新增 --alias-suggest [舊IP ...] [--write]（依目前連線裝置算出新 key，並檢查 DEFAULT_IPS／127.0.0.1／指定舊 IP 對應的舊 key
#     是否有舊檔，列出建議的別名行；--write 才寫入 device_alias.txt，且不重複寫）
#   - 沒有任何 device 時不再直接結束：在互動終端機顯示 c／r／q 選單（與 -i 共用 no_device_menu）；
#     非互動（cron、管線）仍回傳 exit 1。多台選單按 c 後仍沒有裝置也回到選單，不再結束。手動連線提示補上 Termux 本機寫法 127.0.0.1:PORT
# v1.9.20（2026-12-04，依「路徑與安全」檢查修正）：
#   - 路徑改以「腳本所在資料夾」為基準（SCRIPT_DIR）：OUT_DIR 預設 ${SCRIPT_DIR}/reports，battery.py／jobhist.py／battery_extract.py／
#     device_notes.txt 也都從腳本資料夾找，不再依賴執行時的目前目錄（原本在別的目錄執行會找不到 battery.py 而「靜默略過」分析）。
#     OUT_DIR、DEVICE_NOTES、BATTERY_PY、JOBHIST_PY、EXTRACT_PY 仍可用環境變數覆蓋
#   - 找不到 battery.py／battery_extract.py／jobhist.py 時明確提示，不再靜默略過
#   - jobhist.py 呼叫（完整抓取與 -j）補上 --strict-mask，與手冊 Q3「預設遮蔽信箱」一致
#   - 自動搜尋 --charge-file 加入「同名副本去重」：reports/ 與 reports/keep/ 有同一份時只掛載一份（優先 keep/），
#     也排除與本場同名的副本；與 batch_battery.sh、verify_battery_pipeline.py 規則一致
#   - DEFAULT_IPS 說明改為「以程式內預設值為準」（原檔頭與 --help 寫 .167、程式是 .140）；說明裡的腳本名統一為 batch_battery.sh；
#     修正 Jobscheduler 區塊縮排
# v1.9.19（2026-12-03）：
#   - 修正 --charge-log 的 current now 單位判斷：原本只看「絕對值 ≥ 100000 就當 µA」，SM-T220 這類 µA 機型在停充或低電流時
#     （例如 current now: 7800 = 7.8 mA）會被誤記成 7800 mA。改為優先用 dumpsys battery 的 mSavedBatteryMaxCurrent 判斷：
#     ≥ 100000 視為 µA（T220 為 2739000；M127F 2249、M146B 3727 為 mA）；沒有該欄位才退回絕對值判斷
# v1.9.18（2026-12-02）：
#   - --charge-log 預設只取樣「目前插著充電器」的裝置（ac／usb／wireless 任一為 true）；沒插電的裝置會列出並略過
#     （原本會抓所有連線裝置，M146B 放電中也被記了 20 分鐘）。可加第三個參數用關鍵字指定裝置（比對序號／IP／機型，不分大小寫），
#     或設 CHARGE_LOG_ALL=1 強制取樣全部連線裝置；全部裝置都沒插電時不建立檔案、結束代碼 1
# v1.9.17（2026-12-02）：
#   - 新增 --charge-log [取樣間隔秒=60] [持續分鐘=15]：充電中每隔 N 秒讀一次 dumpsys battery（level／status／current now／
#     voltage／temperature／charge counter），寫成 ${SAFE_MODEL}_${SAFE_ID}_${TS}_battery.txt，每行比照
#     BattActionChangedLogBuffer 的 ACTION_BATTERY_CHANGED 格式。給沒有該緩衝區的機型（如 SM-M127F / Android 13）補上電流樣本：
#     檔名與內容都符合自動掛載規則（含 status:2），battery.py --charge-file 與本腳本、batch_battery.sh 的自動搜尋可直接使用
#   - 注意：該檔的 current_avg 欄位實為 current now 瞬時值，不是裝置回報的平均電流；ac 欄位 = 任一充電來源
# v1.9.16：
#   - 充電檔自動搜尋改為「遞迴」：依 ${SAFE_MODEL}_${SAFE_ID} 在 OUT_DIR 下 -maxdepth 6 找同裝置其他 *_battery.txt（排除本場自己），
#     且只掛載內容含 status: 2（充電紀錄；同時相容 status:2）的檔案作為 battery.py --charge-file
#   - 新增手動 --charge-file <檔案>（可重複）；手動指定的檔案不做 status: 2 過濾
#   - 新增 battery.py 版本防呆：先用 battery.py --help 確認支援 --charge-file，不支援就略過掛載並提示（不中斷報告）
#   - 無本場 _battery.txt 時不掛載（battery.py 在沒有 dumpsys battery 內容時不會使用 charge-file）
#   - 新增環境變數 CHARGE_SEARCH_DEPTH（預設 6）、CHARGE_FILE_MAX（預設 10；0 = 不限；取時間最新者）
# v1.9.15：自動尋找同裝置其他 *_battery.txt 作為 --charge-file（OUT_DIR -maxdepth 4、最多 10 份、未過濾內容）
# v1.9.14：
#   - 修正 TCP Port 探測與主機在線判斷
#   - 修正掃描逾時例外處理
#   - 加入 quick report 暫存 props 清理
#   - 修正選單 4 Python 執行前檢查
#   - 修正 battery pipeline 退出碼與輸出檢查
#
# v1.9.13：
#   - 修正選單 4 的 Python 執行檔選擇與 pipeline exit code
#   - 修正 force_scan 未傳入 host_alive 的問題
#   - 區分 meminfo 空輸出與 DUMP TIMEOUT
#   - BatteryStats 擷取檢查 ADB 退出碼；meta 納入產出清單
#   - battery.py 參數改用 Bash 陣列，支援含空格路徑
# v1.9.12：
#   - 選單 4) 修正三個問題：     (a) heredoc 搶 stdin（cmd | python3 - <<EOF 時 python 讀不到管道內容），改為 python3 -c
#     (b) 同一 pid 在 by process / by OOM / by category 等 section 重複出現，改為按 pid 去重並取最大 PSS；
#         且只解析「Total PSS by process」段（PSS 優先，無 PSS 才回退「Total RSS by process」），
#         避免 Cached/Dalvik/.so mmap 等分類聚合行混入排名
#     (c) 螢幕關閉時 Samsung 會掛起 meminfo dump（10s DUMP TIMEOUT），改為偵測超時 → 提示 → sleep 3 → 自動重試一次；
#         重試仍失敗給出 3 條可操作建議
#   - 4) 輸出標題標明資料來源（Total PSS 或 Total RSS），避免 M12 這類只給 RSS 的機型被誤讀為 PSS
# v1.9.11：
#   - 新增 full-wake-history 開關：互動選單 6)/7)，或 --wake-history-on / --wake-history-off 對所有連線裝置批次執行
#     （adb shell dumpsys batterystats --enable|--disable full-wake-history）
#   - 選單 1) 摘要的 awk 加保護：遇到 CONNECTIVITY POWER SUMMARY START、下一個頂層標題，或超過 150 行就停止，避免其他機型沒有該標記時印出整份 dump
#   - 移除已不使用的 fetch_batterystats_cache／show_wakelock_ranking／show_alarm_ranking／run_jobhist_check
# v1.9.10：完整 report 帶入 _battery.txt（--battery-file）；quick 由 battery.py 線上自動讀 dumpsys battery
# v1.9.9：報告標頭帶入測試情境與裝置回報（quick 與完整 report 都有）：
#   - device_notes.txt（可用 DEVICE_NOTES 指定路徑；每行「機型或IP|說明」，# 開頭為註解），例：SM-M146B|充電100% 未開電池保護 已 batterystats --reset
#   - 讀取 /sys/class/power_supply/battery/ 的 capacity、charge_full、charge_full_design、batt_full_capacity、cycle_count 與 settings 中含 protect／charge_limit 的鍵（原樣輸出，不做解讀；讀不到就略過）
# v1.9.8：檔名裝置代號只依 IP 計算（M14 這類無線偵錯 port 每次變動的裝置，檔名代號不再每次不同；舊檔名的代號會與先前版本不同）
# v1.9.7：
#   - 固定 Port 優先（FIXED_PORT，預設 5555；m12/m14 這類會自動關閉無線偵錯的裝置，插一次 USB 執行 adb -s <序號> tcpip 5555 後拔線）
#   - 已連線的 IP 直接略過掃描；IP 無回應（裝置關機／離開區網）略過 20,000 port 掃描（FORCE_SCAN=1 可強制）
#   - 互動模式：含 | ; & < > $ ` 或引號的指令仍交給本機 shell（管線／awk／grep 在本機執行，與 v1.9.4 相同），單純指令才用陣列傳參
# v1.9.6：
#   - 新增 AUTO_SCAN_DEFAULT_IPS（預設 1）：執行 all / a 批次抓檔前自動掃描 DEFAULT_IPS 補連裝置
#   - 延續 v1.9.5 預設 IP 清單（192.168.1.112 192.168.1.113 192.168.1.142 192.168.1.167）、命中即停掃描與防呆修正

# v1.9.5：
#   - 預設 IP 更新為 192.168.1.112 192.168.1.113 192.168.1.142 192.168.1.167，提示改為「預設 IP」不限紅米
#   - scan_open_ports 改為併發命中即停（找到可用 port 立即取消其餘任務），加快連線速度
#   - connect_by_ip 支援先試指定 ip:port，失敗後再掃描，避免白等
#   - interactive_adb_loop 一般 ADB 指令改用陣列傳遞參數，降低 eval 風險
#   - get_model 增加短暫重試與型號 fallback，避免剛連上抓空值而整台跳過
#   - 關鍵字比對改為收集所有符合裝置；batch_jobhist 拆開執行與存檔判斷；暫存檔改用安全字元命名

# v1.9.4：輸出檔名不再含 IP:port（改為 dev+serial 雜湊，KEEP_SERIAL_IN_NAME=1 可還原）；
#         新增 _props.txt（機型/Android 版本）、_battery.txt（dumpsys battery）、_meta.txt（擷取時間；含序號，請勿分享）；
#         report 一律加 --strict-mask 並帶 --props；選單 1 不再於第一個空行截斷；選單 5/6 暫存檔不再殘留

# 用法說明：
#   1. 批次抓取 batterystats 報告（預設模式）：
#        ./dump_battery.sh [all|a|<IP或Port關鍵字>]
#   2. 互動式裝置選單與單機下達 ADB 指令模式（秒開，不自動慢速掃 port）：
#        ./dump_battery.sh -i | --interactive
#   3. 批次產生 battery.py 精簡報告（--merge-wl --hide-wm --strict-mask）：
#        ./dump_battery.sh -q | --quick-report
#   4. 批次執行 jobhist.py 長任務與逾時分析（--min 10 --top 10）：
#        ./dump_battery.sh -j | --jobhist
#   5. 手動追加充電紀錄檔（可重複；與自動搜尋的結果合併，僅用於批次抓檔模式）：
#        ./dump_battery.sh all --charge-file reports/M14/xxx_battery.txt --charge-file other_battery.txt
#   6. 顯示說明：
#        ./dump_battery.sh -h | --help
#
# 環境變數（可選）：
#   DEFAULT_IPS="ip1 ip2 ..."                  # 常用裝置固定 IP（空白分隔；預設值以程式內 DEFAULT_IPS 為準）
#   SCAN_RANGES="5555 30000-49999"             # 裝置重連時掃描的 port 範圍
#   SCAN_TIMEOUT=0.15                          # 單一 port 連線逾時秒數
#   SCAN_WORKERS=200                           # Python 併發掃描執行緒數
#   SKIP_PORT_SCAN=0                           # 設為 1 可跳過掃描（僅嘗試原 port）
#   OUT_DIR="<腳本資料夾>/reports"             # 報告輸出資料夾（預設在腳本所在資料夾下）
#   BATTERY_PY / JOBHIST_PY / EXTRACT_PY        # 分析腳本路徑（預設在腳本所在資料夾）
#   CHARGE_SEARCH_DEPTH=6                      # 自動搜尋同裝置充電檔的遞迴深度（find -maxdepth）
#   CHARGE_FILE_MAX=10                         # 自動掛載的 --charge-file 上限（取時間最新者；0 = 不限）
# ==============================================================================

set -u

# 以腳本所在資料夾為基準（不依賴執行時的目前目錄，換機器／換資料夾也不會找錯檔）
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"

SCRIPT_VERSION="v1.9.22"
SCRIPT_DATE="2026-12-04"
OUT_DIR="${OUT_DIR:-${SCRIPT_DIR}/reports}"
OUT_DIR="${OUT_DIR%/}"
BATTERY_PY="${BATTERY_PY:-${SCRIPT_DIR}/battery.py}"
JOBHIST_PY="${JOBHIST_PY:-${SCRIPT_DIR}/jobhist.py}"
EXTRACT_PY="${EXTRACT_PY:-${SCRIPT_DIR}/battery_extract.py}"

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
DEFAULT_IPS="${DEFAULT_IPS:-192.168.1.112 192.168.1.113 192.168.1.142 192.168.1.140}"
AUTO_SCAN_DEFAULT_IPS="${AUTO_SCAN_DEFAULT_IPS:-1}"
FIXED_PORT="${FIXED_PORT:-5555}"   # 優先嘗試的固定 port；設為空字串可停用
FORCE_SCAN="${FORCE_SCAN:-0}"      # 1 = IP 無回應時仍強制掃描
SCAN_RANGES="${SCAN_RANGES:-5555 30000-49999}"
SCAN_TIMEOUT="${SCAN_TIMEOUT:-0.12}"
SCAN_WORKERS="${SCAN_WORKERS:-200}"
SKIP_PORT_SCAN="${SKIP_PORT_SCAN:-0}"
CHARGE_SEARCH_DEPTH="${CHARGE_SEARCH_DEPTH:-6}"
CHARGE_FILE_MAX="${CHARGE_FILE_MAX:-10}"
[[ "$CHARGE_SEARCH_DEPTH" =~ ^[1-9][0-9]*$ ]] || CHARGE_SEARCH_DEPTH=6
[[ "$CHARGE_FILE_MAX" =~ ^[0-9]+$ ]] || CHARGE_FILE_MAX=10
MANUAL_CHARGE_FILES=()        # 由 --charge-file 指定（已驗證存在且非空）
CHARGE_FILES_FOUND=()         # collect_charge_files 的結果
BATTERY_CHARGE_SUPPORT=""     # battery.py 是否支援 --charge-file（空 = 尚未檢查）
TMP_BSTATS=""
TMP_PROPS=""
CREATED_FILES=()

if command -v python3 >/dev/null 2>&1; then
  PYTHON_BIN="python3"
elif command -v python >/dev/null 2>&1; then
  PYTHON_BIN="python"
else
  PYTHON_BIN=""
fi

cleanup() {
  if [ -n "${TMP_BSTATS:-}" ] && [ -f "$TMP_BSTATS" ]; then
    rm -f "$TMP_BSTATS"
  fi

  if [ -n "${TMP_PROPS:-}" ] && [ -f "$TMP_PROPS" ]; then
    rm -f "$TMP_PROPS"
  fi
}
trap cleanup EXIT

show_help() {
  cat <<EOF
ADB Doze 測試與裝置管理工具 (${SCRIPT_VERSION} | 更新日期: ${SCRIPT_DATE})

用法：
  $0 [選項 | 目標裝置關鍵字]

參數與選項：
  -h, --help          顯示此說明訊息
  -i, --interactive   列出裝置型號並選擇單一裝置，下達 ADB 指令或使用快捷指令選單
  -q, --quick-report  批次產生 battery.py 精簡報告（--merge-wl --hide-wm --strict-mask）
  -j, --jobhist       批次執行 jobhist.py 長任務/逾時檢查（--min 10 --top 10）
  --wake-history-on   對所有連線裝置開啟 full-wake-history（記錄每次 wakelock，history 會更快寫滿）
  --wake-history-off  對所有連線裝置關閉 full-wake-history
  --charge-log [秒] [分] [關鍵字]  充電中連續取樣（預設每 60 秒、持續 15 分鐘；Ctrl-C 可提早結束），輸出可直接當 --charge-file 的 *_battery.txt
                      預設只取樣「插著充電器」的裝置；可用關鍵字（序號／IP／機型）指定，CHARGE_LOG_ALL=1 則取樣全部連線裝置
                      （給沒有 BattActionChangedLogBuffer 的機型，如 SM-M127F；需先插上充電器）
  --list-keys         列出 reports 內各裝置 key 的場數／充電檔數／別名轉換結果（不需連線裝置）
  --alias-suggest [舊IP ...] [--write]
                      依目前連線裝置算出新 key，檢查舊 key（以 DEFAULT_IPS、127.0.0.1、指定舊 IP 計算）是否有舊檔，
                      列出建議的別名行；加 --write 才寫入 device_alias.txt（不重複寫）
  --charge-file <檔>  手動追加一份 dumpsys battery 輸出（含充電段）給 battery.py --charge-file，可重複
                      （批次抓檔模式適用；自動搜尋同裝置 status: 2 的 *_battery.txt 仍會一併掛載）
  all, a              批次抓取所有正常連線裝置的 batterystats（預設會先自動掃描預設 IP）
  <關鍵字>            批次抓取符合 IP 或 Port 關鍵字的裝置

環境變數（可選）：
  DEFAULT_IPS="${DEFAULT_IPS}"   # 目前生效值
  AUTO_SCAN_DEFAULT_IPS=1   # 執行 all / a 時自動掃描 DEFAULT_IPS（設為 0 可停用）
  SCAN_RANGES="5555 30000-49999"
  SCAN_TIMEOUT=0.12
  SCAN_WORKERS=200
  SKIP_PORT_SCAN=0
  FIXED_PORT=5555           # 先試固定 port，成功就不掃描
  FORCE_SCAN=0              # 1 = IP 無回應時仍強制掃描
  OUT_DIR="${OUT_DIR}"   # 目前生效值（預設在腳本所在資料夾下的 reports）
  DEVICE_ALIAS="<腳本資料夾>/device_alias.txt"   # 裝置 key 別名檔（舊key = 新key）
  CHARGE_SEARCH_DEPTH=6     # 自動搜尋同裝置充電檔的遞迴深度
  CHARGE_FILE_MAX=10        # 自動掛載 --charge-file 上限（0 = 不限）

範例：
  $0                  互動選擇抓取 batterystats（若 offline 會快速掃 port 重連）
  $0 all              自動掃描預設 IP 後一次抓取所有連線裝置的 batterystats
  AUTO_SCAN_DEFAULT_IPS=0 $0 all   跳過預設 IP 自動掃描，直接抓目前已連線裝置
  $0 -q               批次輸出所有連線裝置的 battery.py 精簡報告
  $0 -j               批次輸出所有連線裝置的 jobhist.py 分析
  $0 -i               進入互動式裝置選擇與 ADB 指令模式
  $0 all --charge-file old_battery.txt   批次抓取並額外掛載指定的充電紀錄檔
  $0 --charge-log 60 20          每 60 秒取樣一次、共 20 分鐘（只取樣插著充電器的裝置）
  $0 --charge-log 60 20 M127F    只取樣機型含 M127F 的裝置
EOF
}

require_script() {
  if [ ! -f "$1" ]; then
    echo "❌ 錯誤：找不到 $1（預期與 dump_battery.sh 放在同一資料夾；也可用環境變數 BATTERY_PY／JOBHIST_PY／EXTRACT_PY 指定）。"
    return 1
  fi
  return 0
}

require_python() {
  if [ -z "$PYTHON_BIN" ]; then
    echo "❌ 錯誤：找不到 python3 或 python 執行檔，無法執行分析腳本。"
    return 1
  fi
  return 0
}

sanitize_id() {
  printf '%s' "$1" | tr -c 'A-Za-z0-9_-' '_'
}

get_model() {
  local serial="$1"
  local attempt m
  for attempt in 1 2 3; do
    m=$(adb -s "$serial" shell getprop ro.product.model 2>/dev/null | tr -d '\r' | xargs)
    if [ -n "$m" ]; then
      printf '%s\n' "$m"
      return 0
    fi
    sleep 0.25
  done
  m=$(adb -s "$serial" shell getprop ro.product.device 2>/dev/null | tr -d '\r' | xargs)
  printf '%s\n' "$m"
}

# 序號是否可信（排除空值、unknown、全同字元、常見占位字串）
valid_serial() {
  local s="$1" low first
  [ "${#s}" -ge 6 ] || return 1
  low="$(printf '%s' "$s" | tr 'A-Z' 'a-z')"
  case "$low" in
    unknown|null|none|undefined|error:*|*"not found"*|*"no devices"*|*offline*|0123456789abcdef) return 1 ;;
  esac
  first="${s:0:1}"
  [ -n "${s//"$first"/}" ] || return 1
  return 0
}

# 讀取裝置本身的序號（不同連線方式：USB、區網 IP、Termux 的 127.0.0.1 都會得到同一個值）；讀不到回傳 1
stable_serial() {
  local conn="$1" prop s attempt
  for attempt in 1 2 3; do
    for prop in ro.serialno ro.boot.serialno; do
      s="$(adb -s "$conn" shell getprop "$prop" 2>/dev/null | tr -d '\r[:space:]')"
      if valid_serial "$s"; then
        printf '%s' "$s"
        return 0
      fi
    done
    sleep 0.25
  done
  return 1
}

hash6() {
  printf '%s' "$1" | cksum | cut -d' ' -f1 | cut -c1-6
}

anon_id() {
  local serial="$1" stable="" base
  stable="$(stable_serial "$serial")" || stable=""
  if [ "${KEEP_SERIAL_IN_NAME:-0}" = "1" ]; then
    sanitize_id "${stable:-$serial}"
    return
  fi
  if [ -n "$stable" ]; then
    base="$stable"
  else
    # 退回舊做法：只用連線位址（去掉 :port）；這種 key 無法與其他連線方式共用
    base="${serial%%:*}"
    echo "⚠️ 讀不到 ${serial} 的裝置序號（ro.serialno），改用連線位址計算代號；這份檔案的 key 不會與其他連線方式共用。" >&2
  fi
  printf 'dev%s' "$(hash6 "$base")"
}

# 讀取 device_notes.txt：每行「機型或IP|說明」，回傳第一個符合者
device_note_for() {
  local f="${DEVICE_NOTES:-${SCRIPT_DIR}/device_notes.txt}" line key note
  [ -f "$f" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    case "$line" in ''|\#*) continue ;; esac
    key="${line%%|*}"
    note="${line#*|}"
    key="${key//[[:space:]]/}"
    if [ -n "$key" ] && { [ "$key" = "$2" ] || [ "$key" = "$3" ]; }; then
      printf '%s' "$note"
      return 0
    fi
  done < "$f"
}

# 產生 props 檔：getprop、電池 sysfs、含 protect／charge_limit 的 settings、使用者備註（test_context）
write_props_file() {
  local serial="$1" out="$2" model="$3" p f v note
  : > "$out"
  for p in ro.product.brand ro.product.model ro.product.device ro.build.version.release ro.build.version.sdk ro.build.display.id; do
    echo "${p}=$(adb -s "$serial" shell getprop "$p" 2>/dev/null | tr -d '\r')" >> "$out"
  done
  for f in capacity charge_full charge_full_design batt_full_capacity cycle_count health status; do
    v=$(adb -s "$serial" shell "cat /sys/class/power_supply/battery/$f 2>/dev/null" 2>/dev/null | tr -d '\r' | head -n 1)
    [ -n "$v" ] && echo "sys.${f}=${v}" >> "$out"
  done
  adb -s "$serial" shell "settings list global; settings list secure; settings list system" 2>/dev/null \
    | tr -d '\r' | grep -iE '^[^=]*(protect|charge_limit|full_charge)[^=]*=' | head -n 20 | sed 's/^/settings./' >> "$out"
  note=$(device_note_for "" "$model" "${serial%%:*}")
  [ -n "$note" ] && echo "test_context=${note}" >> "$out"
  return 0
}

check_tcp_port() {
  local ip="$1"
  local port="$2"

  if command -v timeout >/dev/null 2>&1; then
    timeout "$SCAN_TIMEOUT" bash -c \
      'exec 3<>/dev/tcp/"$1"/"$2"' _ "$ip" "$port" \
      2>/dev/null
    return $?
  fi

  if [ -n "$PYTHON_BIN" ]; then
    "$PYTHON_BIN" - "$ip" "$port" "$SCAN_TIMEOUT" <<'PY'
import socket
import sys

ip = sys.argv[1]
port = int(sys.argv[2])
timeout = float(sys.argv[3])

try:
    with socket.create_connection((ip, port), timeout=timeout):
        sys.exit(0)
except OSError:
    sys.exit(1)
PY
    return $?
  fi

  # 沒有 timeout 與 Python 時，使用 Bash TCP 備援
  # 注意：此備援無法保證逾時時間
  (echo >/dev/tcp/"$ip"/"$port") >/dev/null 2>&1
}

scan_and_connect_ports() {
  local ip="$1"
  if [ -z "$PYTHON_BIN" ]; then
    local p
    while read -r p; do
      [ -z "$p" ] && continue
      if check_tcp_port "$ip" "$p" && adb connect "${ip}:${p}" 2>/dev/null | grep -q "connected"; then
        echo "$p"
        return 0
      fi
    done < <(expand_ports)
    return 1
  fi

  "$PYTHON_BIN" - "$ip" "$SCAN_RANGES" "$SCAN_TIMEOUT" "$SCAN_WORKERS" <<'PY'
import socket
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed

ip = sys.argv[1]
ranges = sys.argv[2].split()
timeout = float(sys.argv[3])
workers = int(sys.argv[4])

ports = []
for tok in ranges:
    if "-" in tok:
        a, b = tok.split("-", 1)
        if a.isdigit() and b.isdigit():
            s, e = int(a), int(b)
            if s <= e:
                ports.extend(range(s, e + 1))
    elif tok.isdigit():
        ports.append(int(tok))

def try_port(p: int):
    try:
        with socket.create_connection((ip, p), timeout=timeout):
            res = subprocess.run(
                ["adb", "connect", f"{ip}:{p}"],
                capture_output=True,
                text=True,
                timeout=2.0,
            )
            if "connected" in (res.stdout or ""):
                return p
    except (OSError, subprocess.TimeoutExpired):
        pass
    return None

executor = ThreadPoolExecutor(max_workers=workers)
try:
    futures = [executor.submit(try_port, p) for p in ports]
    for fut in as_completed(futures):
        found = fut.result()
        if found is not None:
            print(found)
            sys.exit(0)
finally:
    executor.shutdown(wait=False, cancel_futures=True)

sys.exit(1)
PY
}

# 該 IP 是否已有 ip:port 形式、狀態為 device 的 ADB 連線
ip_already_connected() {
  local ip="$1"
  adb devices 2>/dev/null | tr -d '\r' | awk -v ip="$ip" '$2 == "device" && index($1, ip ":") == 1 { f = 1 } END { exit !f }'
}

# IP 是否有回應：TCP 連 5555，「連上」或「被拒絕（RST）」都代表主機在線；逾時才視為無回應
host_alive() {
  local ip="$1"
  local force="${2:-0}"

  [ "$FORCE_SCAN" = "1" ] && return 0
  [ "$force" = "1" ] && return 0

  # FIXED_PORT 有設定時，使用指定 Port 判斷主機是否在線
  if [ -n "$FIXED_PORT" ]; then
    if [ -n "$PYTHON_BIN" ]; then
      "$PYTHON_BIN" - "$ip" "$FIXED_PORT" <<'PY'
import errno
import socket
import sys

ip = sys.argv[1]
port = int(sys.argv[2])

for _ in range(2):
    s = socket.socket()
    s.settimeout(1.5)
    try:
        rc = s.connect_ex((ip, port))
    finally:
        s.close()

    if rc in (0, errno.ECONNREFUSED):
        sys.exit(0)

sys.exit(1)
PY
      return $?
    fi

    if check_tcp_port "$ip" "$FIXED_PORT"; then
      return 0
    fi

    return 1
  fi

  # FIXED_PORT 為空時，改用 ping 判斷主機是否在線
  ping -c 1 -W 1 "$ip" >/dev/null 2>&1
}

connect_by_ip() {
  local target_input="$1"
  local force_scan="${2:-0}"
  local ip="${target_input%%:*}"
  local hint_port="${target_input##*:}"
  [ "$hint_port" = "$target_input" ] && hint_port=""

  if ! [[ "$ip" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
    echo "❌ IP 格式不正確：$ip"
    return 1
  fi

  if [ -n "$hint_port" ]; then
    adb disconnect "${ip}:${hint_port}" >/dev/null 2>&1
    if check_tcp_port "$ip" "$hint_port"; then
      if adb connect "${ip}:${hint_port}" 2>/dev/null | grep -q "connected"; then
        echo "✅ 已直接連線至 ${ip}:${hint_port}"
        return 0
      fi
    fi
    echo "⚠️  指定埠 ${ip}:${hint_port} 無法連線，改嘗試掃描 ${ip}..."
  fi

  if [ -z "$hint_port" ] && ip_already_connected "$ip"; then
    echo "✅ ${ip} 已有連線，略過掃描"
    return 0
  fi

  if [ -n "$FIXED_PORT" ] && [ "$FIXED_PORT" != "$hint_port" ]; then
    if check_tcp_port "$ip" "$FIXED_PORT" && adb connect "${ip}:${FIXED_PORT}" 2>/dev/null | grep -q "connected"; then
      echo "✅ 已連線至固定 port ${ip}:${FIXED_PORT}"
      return 0
    fi
  fi

  if ! host_alive "$ip" "$force_scan"; then
    echo "❌ ${ip} 無回應（裝置未開機、離開區網或 Wi‑Fi 休眠），略過 port 掃描；FORCE_SCAN=1 可強制掃描"
    return 1
  fi

  if [ "$SKIP_PORT_SCAN" = "1" ] && [ "$force_scan" != "1" ]; then
    echo "⏭️  已設定 SKIP_PORT_SCAN=1，略過 port 掃描。"
    return 1
  fi

  local found_port=""
  echo "🔍 正在快速掃描 ${ip} 的 ADB port (${SCAN_RANGES})..."
  found_port=$(scan_and_connect_ports "$ip" 2>/dev/null | head -n 1 | xargs)

  if [ -n "$found_port" ]; then
    echo "✅ 掃描成功！已連線至 ${ip}:${found_port}"
    return 0
  else
    echo "❌ 無法自動連上 ${ip}（請確認裝置已開啟「無線偵錯」，且螢幕處於喚醒狀態）"
    return 1
  fi
}

scan_default_ips_batch() {
  local def_arr=() dip
  read -ra def_arr <<< "$DEFAULT_IPS"
  [ ${#def_arr[@]} -eq 0 ] && return 0

  echo "🔍 批次前自動掃描預設 IP（${DEFAULT_IPS}）..."
  for dip in "${def_arr[@]}"; do
    echo "------------------------------------------"
    connect_by_ip "$dip" 1
  done
  echo ""
}

prompt_manual_ip_connect() {
  local def_arr=()
  read -ra def_arr <<< "$DEFAULT_IPS"

  echo "------------------------------------------"
  if [ ${#def_arr[@]} -gt 0 ]; then
    echo "預設裝置 IP 清單："
    local idx
    for idx in "${!def_arr[@]}"; do
      echo "  $((idx+1))) ${def_arr[$idx]}"
    done
    echo "  a) 全部掃描並重連上述預設 IP（直接按 Enter 預設執行此項）"
    echo "  或直接輸入其他 IP / IP:Port（輸入 q 取消）；Termux 連本機請輸入 127.0.0.1:PORT（無線偵錯的 PORT 每次會變）"
    local choice
    read -rp "請選擇或輸入 IP: " choice
    choice=$(echo "$choice" | xargs)

    if [[ "$choice" == "q" || "$choice" == "Q" ]]; then
      echo "已取消。"
      return 1
    elif [[ -z "$choice" || "$choice" == "a" || "$choice" == "A" ]]; then
      local dip
      for dip in "${def_arr[@]}"; do
        echo "------------------------------------------"
        connect_by_ip "$dip" 1
      done
      return 0
    elif [[ "$choice" =~ ^[0-9]+$ ]] && [ "$choice" -ge 1 ] && [ "$choice" -le ${#def_arr[@]} ]; then
      connect_by_ip "${def_arr[$((choice-1))]}" 1
      return $?
    else
      connect_by_ip "$choice" 1
      return $?
    fi
  else
    local manual_ip
    read -rp "請輸入裝置區網 IP（例如 192.168.1.112，直接按 Enter 取消）: " manual_ip
    manual_ip=$(echo "$manual_ip" | xargs)
    if [ -z "$manual_ip" ]; then
      echo "已取消。"
      return 1
    fi
    connect_by_ip "$manual_ip" 1
  fi
}

STALE_NOTICE=()

# offline 項是否為「殘留的舊 port」：IP 與某台在線裝置相同、port 不同（無線偵錯重開／換 port 後 adb 會留著舊 port）
is_stale_offline() {
  local off="$1" d
  [[ "$off" == *:* ]] || return 1
  for d in ${DEVICES[@]+"${DEVICES[@]}"}; do
    [[ "$d" == *:* ]] || continue
    if [ "${d%%:*}" = "${off%%:*}" ] && [ "$d" != "$off" ]; then
      return 0
    fi
  done
  return 1
}

refresh_online_devices() {
  local dev_out off
  local raw_off=()
  dev_out="$(adb devices 2>/dev/null)"
  mapfile -t DEVICES < <(awk '$2 == "device" {print $1}' <<< "$dev_out")
  mapfile -t raw_off < <(awk '$2 == "offline" {print $1}' <<< "$dev_out")
  OFFLINE_DEVICES=()
  for off in ${raw_off[@]+"${raw_off[@]}"}; do
    if is_stale_offline "$off"; then
      adb disconnect "$off" >/dev/null 2>&1 || true
      STALE_NOTICE+=("$off")
    else
      OFFLINE_DEVICES+=("$off")
    fi
  done
}

# 印出（並清空）已清除的殘留舊 port 通知
print_stale_notice() {
  if [ ${#STALE_NOTICE[@]} -gt 0 ]; then
    echo "🧹 已清除 ${#STALE_NOTICE[@]} 個殘留的舊 port 項目（同一個 IP 已有新的連線）：${STALE_NOTICE[*]}"
    STALE_NOTICE=()
  fi
}

recover_offline_devices() {
  local offline_list=() dev
  refresh_online_devices
  print_stale_notice
  offline_list=(${OFFLINE_DEVICES[@]+"${OFFLINE_DEVICES[@]}"})

  if [ ${#offline_list[@]} -eq 0 ]; then
    echo "ℹ️  目前清單中沒有 offline 裝置（若裝置剛重開無線偵錯，請按 c 掃描預設 IP 或輸入新的 IP:Port）。"
    return 0
  fi

  echo "⚠️  偵測到 ${#offline_list[@]} 台裝置處於 offline 狀態，開始嘗試重連..."
  for dev in "${offline_list[@]}"; do
    echo "------------------------------------------"
    echo "處理 offline 裝置：$dev"
    connect_by_ip "$dev" 0
  done
  refresh_online_devices
  print_stale_notice
  if [ ${#OFFLINE_DEVICES[@]} -gt 0 ]; then
    echo "ℹ️  仍為 offline：${OFFLINE_DEVICES[*]}"
    echo "    若是無線偵錯的 port 改變（重開機或重新開關無線偵錯後 port 會變），r 重連的是舊 port，一定會失敗；請按 c 輸入新的 IP:Port。"
  fi
  echo ""
}

print_device_table() {
  local i model
  print_stale_notice
  printf "  %-4s %-22s %-24s\n" "編號" "ADB 位址/序號" "裝置型號"
  echo "  --------------------------------------------------------"
  for i in "${!DEVICES[@]}"; do
    model=$(get_model "${DEVICES[$i]}")
    printf "  %-4d %-22s %-24s\n" "$((i+1))" "${DEVICES[$i]}" "${model:-無回應}"
  done
  if [ ${#OFFLINE_DEVICES[@]} -gt 0 ]; then
    echo "  --------------------------------------------------------"
    echo "  ⚠️  目前 offline 裝置：${OFFLINE_DEVICES[*]}（按 r 可嘗試重連）"
  fi
}

prepare_batch_devices() {
  mkdir -p "$OUT_DIR"
  recover_offline_devices
  refresh_online_devices

  if [ ${#DEVICES[@]} -eq 0 ]; then
    if [ -t 0 ] && [ -t 1 ]; then
      echo "目前沒有已連線的 ADB 裝置。"
      no_device_menu || return 1
      refresh_online_devices
    fi
  fi

  if [ ${#DEVICES[@]} -eq 0 ]; then
    echo "錯誤：未偵測到任何正常連線 (device) 的 ADB 裝置。"
    return 1
  fi
  return 0
}

batch_quick_report() {
  require_python || exit 1
  require_script "$BATTERY_PY" || exit 1
  prepare_batch_devices || exit 1
  local ts model safe_model safe_id out_file dev
  ts=$(date +%Y%m%d_%H%M%S)

  for dev in "${DEVICES[@]}"; do
    model=$(get_model "$dev")
    if [ -z "$model" ]; then
      echo "=========================================="
      echo "❌ 錯誤：裝置 ($dev) 回應逾時或已斷線，跳過。"
      continue
    fi
    safe_model=$(sanitize_id "$model")
    safe_id=$(anon_id "$dev")
    out_file="${OUT_DIR}/${safe_model}_${safe_id}_${ts}_quick.txt"

    echo "=========================================="
    echo "📱 裝置：[$model] ($dev)"
    local props_tmp
    props_tmp=$(mktemp) || {
      echo "❌ 無法建立暫存檔，略過此裝置。"
      continue
    }

    TMP_PROPS="$props_tmp"

    write_props_file "$dev" "$props_tmp" "$model"

    if ANDROID_SERIAL="$dev" "$PYTHON_BIN" "$BATTERY_PY" \
      --merge-wl --hide-wm --strict-mask \
      --props "$props_tmp" > "$out_file"; then
      echo "✅ 已產生：$out_file"
    else
      echo "❌ 產生失敗：$out_file"
      rm -f "$out_file"
    fi

    rm -f "$props_tmp"
    TMP_PROPS=""
  done
}

batch_wake_history() {
  local mode="$1" flag dev model
  if [ "$mode" = "on" ]; then flag="--enable"; else flag="--disable"; fi
  prepare_batch_devices || exit 1
  if [ "$mode" = "on" ]; then
    echo "⚠️  開啟後 history 會記錄每次 wakelock，緩衝區（預設 4096KB）預期更快寫滿；請縮短擷取間隔。"
  fi
  for dev in "${DEVICES[@]}"; do
    model=$(get_model "$dev")
    echo "=========================================="
    echo "📱 裝置：[${model:-未知}] ($dev)"
    adb -s "$dev" shell dumpsys batterystats "$flag" full-wake-history
    echo "(exit code: $?)"
  done
}

batch_jobhist() {
  require_python || exit 1
  require_script "$JOBHIST_PY" || exit 1
  prepare_batch_devices || exit 1
  local ts model safe_model safe_id out_file dev
  ts=$(date +%Y%m%d_%H%M%S)

  for dev in "${DEVICES[@]}"; do
    model=$(get_model "$dev")
    model="${model:-未知型號}"
    safe_model=$(sanitize_id "$model")
    safe_id=$(anon_id "$dev")
    out_file="${OUT_DIR}/${safe_model}_${safe_id}_${ts}_jobhist.txt"

    echo "=========================================="
    echo "📱 裝置：[$model] ($dev)"
    if ANDROID_SERIAL="$dev" "$PYTHON_BIN" "$JOBHIST_PY" --min 10 --top 10 --strict-mask > "$out_file"; then
      cat "$out_file"
      echo "✅ 已存檔：$out_file"
    else
      echo "❌ 執行失敗：$out_file"
      rm -f "$out_file"
    fi
  done
}

# 【v1.9.17】讀一次 dumpsys battery，輸出一行 ACTION_BATTERY_CHANGED 格式的取樣；讀不到必要欄位回傳 1
# current now 少數機型以 µA 回報（以 mSavedBatteryMaxCurrent ≥ 100000 判斷，缺欄位時退回絕對值判斷），換成 mA；缺值時記為 0
charge_log_sample() {
  local dev="$1"
  adb -s "$dev" shell dumpsys battery 2>/dev/null | tr -d '\r' | awk -v ts="$(date '+%m-%d %H:%M:%S.000')" '
    /^[[:space:]]*AC powered:/        { ac = $3 }
    /^[[:space:]]*USB powered:/       { usb = $3 }
    /^[[:space:]]*Wireless powered:/  { wl = $3 }
    /^[[:space:]]*status:/            { st = $2 }
    /^[[:space:]]*level:/             { lv = $2 }
    /^[[:space:]]*voltage:/           { vo = $2 }
    /^[[:space:]]*temperature:/       { te = $2 }
    /^[[:space:]]*current now:/       { cu = $3 }
    /^[[:space:]]*[Cc]harge counter:/ { if (cc == "") cc = $3 }
    /mSavedBatteryMaxCurrent:/        { mx = $2 }
    END {
      if (lv == "" || st == "" || cc == "") exit 1
      if (cu == "") cu = 0
      # 單位：mSavedBatteryMaxCurrent ≥ 100000 → µA；沒有該欄位才用 current now 的絕對值判斷
      if ((mx != "" && mx + 0 >= 100000) || (mx == "" && (cu >= 100000 || cu <= -100000))) cu = int(cu / 1000)
      plug = (ac == "true" || usb == "true" || wl == "true") ? "true" : "false"
      printf "%s  Sending ACTION_BATTERY_CHANGED: level:%s, status:%s, ac:%s, usb:%s, wireless:%s, voltage:%s, temperature:%s, current_avg:%s, cc:%s, scale:100\n",
             ts, lv, st, plug, (usb == "true" ? "true" : "false"), (wl == "true" ? "true" : "false"), vo, te, cu, cc
    }'
}

# 【v1.9.17】充電中連續取樣：$1 取樣間隔秒（5–600，預設 60）、$2 持續分鐘（1–720，預設 15）
batch_charge_log() {
  local interval="${1:-60}" minutes="${2:-15}" keyword="${3:-}" kw_lc probe label skipped=0
  if ! [[ "$interval" =~ ^[0-9]+$ ]] || [ "$interval" -lt 5 ] || [ "$interval" -gt 600 ]; then
    echo "錯誤：取樣間隔需為 5–600 秒（目前：$interval）。"
    exit 2
  fi
  if ! [[ "$minutes" =~ ^[0-9]+$ ]] || [ "$minutes" -lt 1 ] || [ "$minutes" -gt 720 ]; then
    echo "錯誤：持續時間需為 1–720 分鐘（目前：$minutes）。"
    exit 2
  fi
  prepare_batch_devices || exit 1

  local ts dev model safe_model safe_id f i line end now n_ok
  kw_lc=$(printf '%s' "$keyword" | tr '[:upper:]' '[:lower:]')
  local -a devs=() files=() counts=() charging=()
  ts=$(date +%Y%m%d_%H%M%S)
  for dev in "${DEVICES[@]}"; do
    model=$(get_model "$dev")
    model="${model:-未知型號}"
    label="[$model] ($dev)"
    if [ -n "$kw_lc" ]; then
      case "$(printf '%s %s' "$dev" "$model" | tr '[:upper:]' '[:lower:]')" in
        *"$kw_lc"*) ;;
        *) echo "⏭ $label 與關鍵字「$keyword」不符，略過"; skipped=$((skipped + 1)); continue ;;
      esac
    fi
    if [ "${CHARGE_LOG_ALL:-0}" != "1" ]; then
      probe=$(charge_log_sample "$dev") || probe=""
      case "$probe" in
        *"ac:true"*) ;;
        *) echo "⏭ $label 目前沒有插著充電器（或讀不到電池狀態），略過（CHARGE_LOG_ALL=1 可強制取樣）"; skipped=$((skipped + 1)); continue ;;
      esac
    fi
    safe_model=$(sanitize_id "$model")
    safe_id=$(anon_id "$dev")
    f="${OUT_DIR}/${safe_model}_${safe_id}_${ts}_battery.txt"
    {
      echo "# charge-log（dump_battery.sh ${SCRIPT_VERSION}）：每 ${interval} 秒讀一次 dumpsys battery"
      echo "# 每行比照 BattActionChangedLogBuffer；current_avg 欄位實為 current now 瞬時值，ac 欄位 = 任一充電來源"
      echo "[BattActionChangedLogBuffer]"
    } > "$f"
    devs+=("$dev"); files+=("$f"); counts+=(0); charging+=(0)
    echo "📱 [$model] ($dev) -> $f"
  done

  if [ ${#devs[@]} -eq 0 ]; then
    echo "❌ 沒有可取樣的裝置（略過 ${skipped} 台）。請確認已插上充電器，或用關鍵字／CHARGE_LOG_ALL=1 指定。"
    exit 1
  fi
  echo "開始充電取樣：每 ${interval} 秒、持續 ${minutes} 分鐘（Ctrl-C 可提早結束）。請確認已插上充電器。"
  CHARGE_LOG_STOP=0
  trap 'CHARGE_LOG_STOP=1' INT
  end=$(( $(date +%s) + minutes * 60 ))
  while [ "$CHARGE_LOG_STOP" = "0" ]; do
    for i in "${!devs[@]}"; do
      if line=$(charge_log_sample "${devs[$i]}") && [ -n "$line" ]; then
        printf '%s\n' "$line" >> "${files[$i]}"
        counts[$i]=$(( ${counts[$i]} + 1 ))
        case "$line" in *"status:2,"*) charging[$i]=$(( ${charging[$i]} + 1 )) ;; esac
        echo "  ${line:6:8} ${devs[$i]}｜$(printf '%s' "${line#*ACTION_BATTERY_CHANGED: }" | sed 's/, ac:[^,]*, usb:[^,]*, wireless:[^,]*//; s/, scale:100//')"
      else
        echo "  ⚠️ ${devs[$i]} 讀取失敗，略過本次取樣"
      fi
    done
    now=$(date +%s)
    [ "$now" -ge "$end" ] && break
    sleep "$interval" &
    wait $! 2>/dev/null
  done
  trap - INT

  echo "=========================================="
  for i in "${!devs[@]}"; do
    n_ok=${charging[$i]}
    if [ "${counts[$i]}" -eq 0 ]; then
      echo "❌ ${devs[$i]}：沒有取得任何取樣，刪除 ${files[$i]}"
      rm -f "${files[$i]}"
      continue
    fi
    CREATED_FILES+=("${files[$i]}")
    echo "✅ ${devs[$i]}：${counts[$i]} 筆（其中充電中 status:2 共 ${n_ok} 筆）-> ${files[$i]}"
    if [ "$n_ok" -lt 5 ]; then
      echo "   ⚠️ 充電中取樣少於 5 筆，battery.py 的「充電段實測」不會採用（需 ≥5 筆、間隔 ≤10 分鐘、電量上升 ≥5%）。"
    fi
  done
  echo "之後用 battery.py --charge-file <上述檔案>，或把檔案留在 ${OUT_DIR} 下讓 dump_battery.sh／batch_battery.sh 自動掛載。"
}

confirm_action() {
  local prompt_msg="$1"
  local ans
  echo "$prompt_msg"
  read -rp "確定要執行嗎？輸入 y 確認，其他鍵取消: " ans
  ans=$(echo "$ans" | xargs)
  [[ "$ans" == "y" || "$ans" == "Y" ]]
}

show_quick_menu() {
  echo "  ---------------- 快捷指令選單（查看優先）----------------"
  echo "   [唯讀查看]"
  echo "    1) 快速檢查 Statistics since last charge 摘要"
  echo "    2) 查看電池即時狀態 (dumpsys battery)"
  echo "    3) 查看 Doze 狀態與歷史 (dumpsys deviceidle)"
  echo "    4) 查看 Total PSS 記憶體排行前 25 名 (meminfo)"
  echo "    5) 查看 RAM 摘要 (meminfo)"
  echo "   [資料收集設定 - 需防呆]"
  echo "    6) 開啟 full-wake-history (dumpsys batterystats --enable full-wake-history)"
  echo "    7) 關閉 full-wake-history (dumpsys batterystats --disable full-wake-history)"
  echo "   [螢幕與狀態變更 - 需防呆]"
  echo "    8) 關閉/喚醒螢幕 (input keyevent 26)"
  echo "    9) 模擬拔線 (dumpsys battery unplug)"
  echo "   10) 還原電池狀態 (dumpsys battery reset)"
  echo "   11) 強制進入 Doze (dumpsys deviceidle force-idle)"
  echo "   12) 解除強制 Doze (dumpsys deviceidle unforce)"
  echo "   [資料重置 - 需防呆]"
  echo "   13) 重置電池統計 (dumpsys batterystats --reset)"
  echo "  ----------------------------------------------------------"
}

run_quick_command() {
  local target_dev="$1"
  local choice="$2"
  case "$choice" in
    1)
      echo "▶ 執行：Statistics since last charge 摘要"
      adb -s "$target_dev" shell "dumpsys batterystats | tr -d '\r' | awk '/^Statistics since last charge:/{f=1; print; next} f && (/CONNECTIVITY POWER SUMMARY START/ || /^[^[:space:]]/ || ++n > 150){exit} f{print}'" 2>/dev/null
      echo "(exit code: ${PIPESTATUS[0]})"
      ;;
    2)
      echo "▶ 執行：dumpsys battery"
      adb -s "$target_dev" shell dumpsys battery
      echo "(exit code: $?)"
      ;;
    3)
      echo "▶ 執行：dumpsys deviceidle"
      adb -s "$target_dev" shell dumpsys deviceidle
      echo "(exit code: $?)"
      ;;
    4)
      if ! require_python; then
        return 1
      fi
      echo "▶ 執行：dumpsys meminfo Total PSS 排行（前 25 名 + 目標行程定位）"
      local mem_raw
      mem_raw=$(adb -s "$target_dev" shell dumpsys meminfo 2>/dev/null | tr -d '\r')
      if printf '%s\n' "$mem_raw" | grep -q 'DUMP TIMEOUT'; then
        echo "⚠️  dumpsys meminfo 逾時（螢幕關閉時 Samsung 會掛起 meminfo dump）。"
        echo "    請先點亮螢幕（或先執行 8) 喚醒），3 秒後自動重試一次..."
        sleep 3
        mem_raw=$(adb -s "$target_dev" shell dumpsys meminfo 2>/dev/null | tr -d '\r')
      fi
      if [ -z "$mem_raw" ]; then
        echo "❌ 重試後仍沒有任何輸出；這不一定是 DUMP TIMEOUT。"
        echo "   請確認 ADB 連線、裝置是否仍在線，以及螢幕是否已點亮。"
        echo "(exit code: 1)"
        return 0
      fi
      if printf '%s\n' "$mem_raw" | grep -q 'DUMP TIMEOUT'; then
        echo "❌ 重試後仍發生 DUMP TIMEOUT。請確認："
        echo "   1. 螢幕已點亮且解鎖"
        echo "   2. 裝置未進入深層 Doze（可先執行 12) 解除強制 Doze）"
        echo "   3. 必要時改跑：adb -s $target_dev shell dumpsys meminfo -a"
        echo "(exit code: 1)"
        return 0
      fi
      printf '%s\n' "$mem_raw" | "$PYTHON_BIN" -c '
import re
import sys

text = sys.stdin.read()
lines = text.splitlines()

def find_section(label):
    start = None
    for i, ln in enumerate(lines):
        if re.match(rf"^Total {label} by process:", ln.strip()):
            start = i + 1
            break
    if start is None:
        return None
    out = []
    for ln in lines[start:]:
        s = ln.strip()
        if not s or re.match(r"^Total (PSS|RSS) by ", s):
            break
        out.append(ln)
    return out

# PSS 段優先；沒有 PSS 才回退 RSS（Samsung Android 11/12 可能只給 RSS）
pss = find_section("PSS")
rss = find_section("RSS")
if pss:
    proc_lines, src = pss, "PSS"
elif rss:
    proc_lines, src = rss, "RSS"
else:
    print("⚠ 未找到 Total PSS by process 或 Total RSS by process 段")
    print("   請手動確認：adb shell dumpsys meminfo | grep -A 5 \"by process\"")
    sys.exit(0)

pat = re.compile(r"^\s*([0-9][0-9,]*)\s*K:\s+(.+?)\s*$")
pid_pat = re.compile(r"\(pid[:\s]+([0-9]+)([^)]*)\)")

best = {}
for line in proc_lines:
    mm = pat.match(line)
    if not mm:
        continue
    val = int(mm.group(1).replace(",", ""))
    body = mm.group(2).strip()
    pm = pid_pat.search(body)
    key = "pid:" + pm.group(1) if pm else "name:" + body.split()[0]
    if key not in best or val > best[key][0]:
        best[key] = (val, body)

if not best:
    print("⚠ Total " + src + " by process 段內沒有可解析的 K: 行程行")
    sys.exit(0)

rows = sorted(best.values(), key=lambda x: x[0], reverse=True)
total = len(rows)

print(f"（資料來源：Total {src} by process，共 {total} 個唯一行程）")

TARGET_KEYWORDS = ["pearlauncher", "lawnchair", "launcher", "miui.home"]

def match_target(body):
    low = body.lower()
    for kw in TARGET_KEYWORDS:
        if kw in low:
            return kw
    return None

targets = []
for rank, (val, body) in enumerate(rows, 1):
    hit = match_target(body)
    if hit:
        targets.append((rank, val, body, hit))
    if rank <= 25 or hit:
        mark = f"  <-- TARGET ({hit})" if hit else ""
        print(f"#{rank:<3} {val:>10,}K : {body}{mark}")

print()
print("--- 目標行程排名摘要 ---")
names = "、".join(TARGET_KEYWORDS)
if not targets:
    print(f"未在行程清單中找到 {names}")
else:
    for rank, val, body, hit in targets:
        print(f"名次: #{rank} / {total} | {src}: {val:,}K ({val / 1024:.1f} MB) | [{hit}] {body}")
'
      local py_status=${PIPESTATUS[1]}
      echo "(Python exit code: $py_status)"
      ;;
    5)
      echo "▶ 執行：dumpsys meminfo RAM 摘要"
      adb -s "$target_dev" shell dumpsys meminfo |
        tr -d '\r' |
        grep -E '^[[:space:]]*(Total|Free|Used) RAM:'
      echo "(exit code: ${PIPESTATUS[0]})"
      ;;

    6)
      if confirm_action "⚠️  即將對 [$target_dev] 開啟 full-wake-history（預期 history 會記錄每次 wakelock，緩衝區更快寫滿；M146B 未開啟時約 50 小時就已用滿 4096KB，開啟後請縮短擷取間隔）。"; then
        echo "▶ 執行：dumpsys batterystats --enable full-wake-history"
        adb -s "$target_dev" shell dumpsys batterystats --enable full-wake-history
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    7)
      if confirm_action "⚠️  即將對 [$target_dev] 關閉 full-wake-history。"; then
        echo "▶ 執行：dumpsys batterystats --disable full-wake-history"
        adb -s "$target_dev" shell dumpsys batterystats --disable full-wake-history
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    8)
      if confirm_action "⚠️  即將對 [$target_dev] 送出電源鍵事件（關閉或喚醒螢幕）。"; then
        echo "▶ 執行：input keyevent 26"
        adb -s "$target_dev" shell input keyevent 26
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    9)
      if confirm_action "⚠️  即將對 [$target_dev] 模擬拔線（dumpsys battery unplug）。"; then
        echo "▶ 執行：dumpsys battery unplug"
        adb -s "$target_dev" shell dumpsys battery unplug
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    10)
      if confirm_action "⚠️  即將還原 [$target_dev] 的電池模擬狀態（dumpsys battery reset）。"; then
        echo "▶ 執行：dumpsys battery reset"
        adb -s "$target_dev" shell dumpsys battery reset
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    11)
      if confirm_action "⚠️  即將強制 [$target_dev] 進入 Doze（dumpsys deviceidle force-idle）。"; then
        echo "▶ 執行：dumpsys deviceidle force-idle"
        adb -s "$target_dev" shell dumpsys deviceidle force-idle
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    12)
      if confirm_action "⚠️  即將解除 [$target_dev] 的強制 Doze（dumpsys deviceidle unforce）。"; then
        echo "▶ 執行：dumpsys deviceidle unforce"
        adb -s "$target_dev" shell dumpsys deviceidle unforce
        echo "(exit code: $?)"
      else
        echo "已取消。"
      fi
      ;;
    13)
      if confirm_action "⚠️  即將清除 [$target_dev] 目前累積的 batterystats 統計資料（--reset）。"; then
        echo "▶ 執行：dumpsys batterystats --reset"
        adb -s "$target_dev" shell dumpsys batterystats --reset
        rm -f "${TMP_BSTATS:-}"
        TMP_BSTATS=""
        echo "(exit code: $?)"
      else
        echo "已取消重置。"
      fi
      ;;
    *)
      return 1
      ;;
  esac
  return 0
}

# 沒有任何 device 時的選單：回傳 0 = 現在有裝置了；1 = 使用者離開（或輸入結束）
no_device_menu() {
  local ans
  refresh_online_devices
  while [ ${#DEVICES[@]} -eq 0 ]; do
    echo "=========================================="
    echo "❌ 目前沒有任何狀態為 device 的 ADB 裝置。"
    if [ ${#OFFLINE_DEVICES[@]} -gt 0 ]; then
      echo "⚠️  偵測到 offline 裝置：${OFFLINE_DEVICES[*]}"
    fi
    echo "  c) 掃描預設 IP (${DEFAULT_IPS}) 或手動輸入 IP/IP:Port 連線"
    echo "  r) 重新掃描並嘗試重連 offline 裝置"
    echo "  q) 離開程式"
    read -rp "請輸入選項 (c/r/q 或直接按 Enter 重新整理): " ans || return 1
    if [[ "$ans" == "q" || "$ans" == "Q" ]]; then
      return 1
    elif [[ "$ans" == "c" || "$ans" == "C" ]]; then
      prompt_manual_ip_connect
    elif [[ "$ans" == "r" || "$ans" == "R" ]]; then
      recover_offline_devices
    fi
    refresh_online_devices
  done
  return 0
}

interactive_adb_loop() {
  refresh_online_devices

  while true; do
    if [ ${#DEVICES[@]} -eq 0 ]; then
      no_device_menu || exit 0
    fi

    echo "=========================================="
    echo "請選擇要下達 ADB 指令的裝置（${SCRIPT_VERSION}）："
    print_device_table
    echo "  c) 掃描預設 IP (${DEFAULT_IPS}) 或手動輸入 IP/IP:Port 連線"
    echo "  r) 重新掃描並嘗試重連 offline 裝置"
    echo "  q) 離開程式"
    echo "------------------------------------------"

    local dev_choice=""
    while true; do
      read -rp "請輸入選項: " dev_choice
      if [[ -z "$dev_choice" ]]; then
        continue
      fi
      break
    done

    if [[ "$dev_choice" == "q" || "$dev_choice" == "Q" ]]; then
      echo "已離開。"
      exit 0
    elif [[ "$dev_choice" == "c" || "$dev_choice" == "C" ]]; then
      prompt_manual_ip_connect
      refresh_online_devices
      continue
    elif [[ "$dev_choice" == "r" || "$dev_choice" == "R" ]]; then
      recover_offline_devices
      refresh_online_devices
      continue
    elif ! [[ "$dev_choice" =~ ^[0-9]+$ ]] || [ "$dev_choice" -lt 1 ] || [ "$dev_choice" -gt ${#DEVICES[@]} ]; then
      echo "❌ 無效的選項，請重新輸入。"
      continue
    fi

    local target_dev="${DEVICES[$((dev_choice-1))]}"
    local target_model
    target_model=$(get_model "$target_dev")
    target_model="${target_model:-未知型號}"

    echo ""
    echo "已選定裝置：[$target_model] ($target_dev)"
    show_quick_menu
    echo "操作說明：輸入 1-13 執行快捷指令、輸入 m 重新顯示快捷選單、直接輸入 adb 參數執行、輸入 b 返回裝置選單、輸入 q 離開。"

    local cmd_input
    while true; do
      read -rp "adb ($target_model)> " cmd_input

      if [[ -z "$cmd_input" ]]; then
        continue
      elif [[ "$cmd_input" == "m" || "$cmd_input" == "M" || "$cmd_input" == "menu" ]]; then
        show_quick_menu
        continue
      elif [[ "$cmd_input" == "b" || "$cmd_input" == "B" || "$cmd_input" == "back" ]]; then
        echo "↩️  返回裝置選單..."
        echo ""
        refresh_online_devices
        break
      elif [[ "$cmd_input" == "q" || "$cmd_input" == "Q" || "$cmd_input" == "exit" ]]; then
        echo "已離開。"
        exit 0
      elif [[ "$cmd_input" =~ ^([1-9]|1[0-3])$ ]]; then
        run_quick_command "$target_dev" "$cmd_input"
        continue
      fi

      cmd_input="${cmd_input#adb }"
      case "$cmd_input" in
        *[\|\;\&\<\>\$\`\"\']*)
          # 含管線／重導向／引號：交給本機 shell 解析（grep、awk、head 在本機執行；只在你自己的終端使用）
          eval "adb -s \"$target_dev\" $cmd_input"
          ;;
        *)
          local adb_args=()
          read -ra adb_args <<< "$cmd_input"
          adb -s "$target_dev" "${adb_args[@]}"
          ;;
      esac
      echo "(exit code: $?)"
    done
  done
}

# battery.py 是否支援 --charge-file：以 battery.py --help 判斷（結果快取，整個流程只檢查一次）
battery_supports_charge_file() {
  if [ -z "$BATTERY_CHARGE_SUPPORT" ]; then
    local help_text=""
    BATTERY_CHARGE_SUPPORT=0
    if [ -n "$PYTHON_BIN" ] && [ -f "$BATTERY_PY" ]; then
      help_text=$("$PYTHON_BIN" "$BATTERY_PY" --help 2>/dev/null) || help_text=""
      if grep -q -- '--charge-file' <<< "$help_text"; then
        BATTERY_CHARGE_SUPPORT=1
      fi
    fi
  fi
  [ "$BATTERY_CHARGE_SUPPORT" = "1" ]
}

# 檔案內容是否含充電紀錄（status: 2 或 status:2；不誤中 status: 20 之類）
has_charge_records() {
  grep -Eq 'status:[[:space:]]*2([^0-9]|$)' "$1" 2>/dev/null
}

# 收集要掛載的 --charge-file，結果放在全域 CHARGE_FILES_FOUND
#   $1 SAFE_MODEL  $2 SAFE_ID  $3 本場 _battery.txt（排除用）
#   來源 1：手動 --charge-file（不過濾內容）
#   來源 2：OUT_DIR 遞迴（-maxdepth CHARGE_SEARCH_DEPTH）下同裝置的其他 *_battery.txt，且內容含 status: 2
collect_charge_files() {
  local key own="${3:-}" f m base skip b seen=$'\n'
  key="$(canon_key "${1}_${2}")"
  local own_base="${own##*/}"
  local -a auto=()
  CHARGE_FILES_FOUND=()

  if [ ${#MANUAL_CHARGE_FILES[@]} -gt 0 ]; then
    for m in "${MANUAL_CHARGE_FILES[@]}"; do
      [ -n "$own" ] && [ "$m" -ef "$own" ] && continue
      CHARGE_FILES_FOUND+=("$m")
    done
  fi

  if [ -d "$OUT_DIR" ]; then
    # 依「時間戳」排序（別名讓不同 key 的檔案混在一起，不能只看檔名開頭），確保「最新」真的是時間最新；
    # 同名副本（reports/ 與 reports/keep/ 各一份）排在一起且 keep/ 優先，下面只收第一份
    while IFS= read -r f; do
      [ -n "$f" ] && [ -s "$f" ] || continue
      if [ -n "$own" ] && [ "$f" -ef "$own" ]; then
        continue
      fi
      b="${f##*/}"
      # 與本場同名的副本（例如本場檔案已被複製到 keep/）不可再當成「其他場次」
      [ -n "$own_base" ] && [ "$b" = "$own_base" ] && continue
      base="${b%_battery.txt}"
      # 檔名需為 ${SAFE_MODEL}_${SAFE_ID}_YYYYMMDD_HHMMSS，避免機型名稱互為前綴時誤配
      [[ "$base" =~ ^(.+)_[0-9]{8}_[0-9]{6}$ ]] || continue
      [ "$(canon_key "${BASH_REMATCH[1]}")" = "$key" ] || continue
      has_charge_records "$f" || continue
      case "$seen" in *$'\n'"$b"$'\n'*) continue ;; esac
      skip=0
      if [ ${#MANUAL_CHARGE_FILES[@]} -gt 0 ]; then
        for m in "${MANUAL_CHARGE_FILES[@]}"; do
          if [ "$f" -ef "$m" ] || [ "$b" = "${m##*/}" ]; then skip=1; break; fi
        done
      fi
      seen+="$b"$'\n'
      [ "$skip" = "0" ] && auto+=("$f")
    done < <(find "$OUT_DIR" -maxdepth "$CHARGE_SEARCH_DEPTH" -type f -name "*_battery.txt" 2>/dev/null \
              | awk -F/ -v base="${OUT_DIR}/" '{ rel = substr($0, length(base) + 1); n = split($NF, a, "_"); ts = (n >= 3) ? a[n-2] "_" a[n-1] : ""; print ts "\t" $NF "\t" ((rel ~ /^keep\// || rel ~ /\/keep\//) ? 0 : 1) "\t" $0 }' \
              | LC_ALL=C sort -t "$(printf '\t')" -k1,1 -k2,2 -k3,3n -k4 | cut -f4-)
  fi

  if [ ${#auto[@]} -gt 0 ]; then
    if [ "$CHARGE_FILE_MAX" -gt 0 ] && [ ${#auto[@]} -gt "$CHARGE_FILE_MAX" ]; then
      auto=("${auto[@]: -$CHARGE_FILE_MAX}")
    fi
    CHARGE_FILES_FOUND+=("${auto[@]}")
  fi
  return 0
}

dump_device() {
  local SERIAL="$1"
  local TS="$2"
  local MODEL SAFE_MODEL SAFE_ID PREFIX T0 p

  MODEL=$(get_model "$SERIAL")
  if [ -z "$MODEL" ]; then
    echo "=========================================="
    echo "❌ 錯誤：裝置 ($SERIAL) 回應逾時或已斷線，跳過此裝置。"
    return 1
  fi

  SAFE_MODEL=$(sanitize_id "$MODEL")
  SAFE_ID=$(anon_id "$SERIAL")
  PREFIX="${OUT_DIR}/${SAFE_MODEL}_${SAFE_ID}_${TS}"

  echo "=========================================="
  echo "目標裝置：[${MODEL}] (${SERIAL})"
  T0=$(date '+%Y-%m-%d %H:%M:%S')
  echo "正在擷取 batterystats..."
  if ! adb -s "$SERIAL" shell dumpsys batterystats > "${PREFIX}_raw.txt" 2>/dev/null; then
    echo "❌ 錯誤：[${MODEL}] ADB 擷取指令失敗，已自動清理。"
    rm -f "${PREFIX}_raw.txt"
    return 1
  fi

  if [ ! -s "${PREFIX}_raw.txt" ]; then
    echo "❌ 錯誤：[${MODEL}] 擷取輸出為空，已自動清理。"
    rm -f "${PREFIX}_raw.txt"
    return 1
  fi
  CREATED_FILES+=("${PREFIX}_raw.txt")

  write_props_file "$SERIAL" "${PREFIX}_props.txt" "$MODEL"
  CREATED_FILES+=("${PREFIX}_props.txt")
  adb -s "$SERIAL" shell dumpsys battery 2>/dev/null \
    | tr -d '\r' > "${PREFIX}_battery.txt"

  local -a battery_pipe_status=("${PIPESTATUS[@]}")

  if [ "${battery_pipe_status[0]}" -eq 0 ] \
    && [ "${battery_pipe_status[1]}" -eq 0 ] \
    && [ -s "${PREFIX}_battery.txt" ]; then

    CREATED_FILES+=("${PREFIX}_battery.txt")
  else
    echo "⚠️ Battery 狀態擷取失敗，略過 _battery.txt。"
    rm -f "${PREFIX}_battery.txt"
  fi
  { echo "serial=$SERIAL"; echo "model=$MODEL"; echo "batterystats_start=$T0"; echo "batterystats_end=$(date '+%Y-%m-%d %H:%M:%S')"; } > "${PREFIX}_meta.txt"
  CREATED_FILES+=("${PREFIX}_meta.txt")

  # Jobscheduler 分析：直接透過管線傳送，不建立原始暫存檔（--strict-mask 與 battery.py 一致）
  local JOBHIST_FILE="${PREFIX}_jobhist.txt"

  echo "📊 分析 Jobscheduler..."
  if [ -z "$PYTHON_BIN" ] || [ ! -f "$JOBHIST_PY" ]; then
    echo "⚠️ 找不到 python 或 ${JOBHIST_PY}，略過 Jobscheduler 分析。"
  elif adb -s "$SERIAL" shell dumpsys jobscheduler 2>/dev/null |
      tr -d '\r' |
      "$PYTHON_BIN" "$JOBHIST_PY" - --min 10 --top 15 --strict-mask \
        > "$JOBHIST_FILE"; then
    if [ -s "$JOBHIST_FILE" ]; then
      CREATED_FILES+=("$JOBHIST_FILE")
      echo "✅ Jobscheduler 分析完成：$JOBHIST_FILE"
    else
      rm -f "$JOBHIST_FILE"
      echo "⚠️ Jobscheduler 分析沒有產生報告"
    fi
  else
    rm -f "$JOBHIST_FILE"
    echo "⚠️ Jobscheduler 分析失敗"
  fi

  echo "正在產生精華檔與分析報告..."
  if [ -n "$PYTHON_BIN" ] && [ -f "$EXTRACT_PY" ]; then
    if "$PYTHON_BIN" "$EXTRACT_PY" "${PREFIX}_raw.txt" -o "${PREFIX}_extract.txt" && [ -s "${PREFIX}_extract.txt" ]; then
      CREATED_FILES+=("${PREFIX}_extract.txt")
    else
      rm -f "${PREFIX}_extract.txt"
    fi
  else
    echo "⚠️ 找不到 python 或 ${EXTRACT_PY}，略過精華檔。"
  fi

  if [ -z "$PYTHON_BIN" ] || [ ! -f "$BATTERY_PY" ]; then
    echo "⚠️ 找不到 python 或 ${BATTERY_PY}，略過分析報告（raw 已保留）。"
  else
    local report_args=(
      -f "${PREFIX}_raw.txt"
      -n 20
      -m
      --merge-wl
      --strict-mask
      --props "${PREFIX}_props.txt"
    )
    if [ -s "${PREFIX}_battery.txt" ]; then
      report_args+=(--battery-file "${PREFIX}_battery.txt")
    fi

    # 【v1.9.16】掛載其他充電紀錄作為 --charge-file：手動指定 + 同裝置遞迴搜尋（只取含 status: 2 者）
    # battery.py 只有在有本場 dumpsys battery 內容時才會用 charge-file，所以沒有本場 _battery.txt 就不掛載
    if [ -s "${PREFIX}_battery.txt" ]; then
      if battery_supports_charge_file; then
        local cf
        collect_charge_files "$SAFE_MODEL" "$SAFE_ID" "${PREFIX}_battery.txt"
        for cf in "${CHARGE_FILES_FOUND[@]+"${CHARGE_FILES_FOUND[@]}"}"; do
          report_args+=(--charge-file "$cf")
        done
        echo "🔋 --charge-file：共掛載 ${#CHARGE_FILES_FOUND[@]} 份（手動 ${#MANUAL_CHARGE_FILES[@]}、含 status: 2 的同裝置檔自動搜尋）"
      else
        echo "⚠️ battery.py --help 未列出 --charge-file（需 v1.3.1 以上），略過掛載充電檔。"
      fi
    elif [ ${#MANUAL_CHARGE_FILES[@]} -gt 0 ]; then
      echo "⚠️ 本場沒有 _battery.txt，battery.py 不會使用 --charge-file，略過。"
    fi

    if "$PYTHON_BIN" "$BATTERY_PY" "${report_args[@]}" > "${PREFIX}_report.txt" && [ -s "${PREFIX}_report.txt" ]; then
      CREATED_FILES+=("${PREFIX}_report.txt")
    else
      echo "⚠️ battery.py 分析失敗，未保留 report 檔。"
      rm -f "${PREFIX}_report.txt"
    fi
  fi

  echo "✅ 完成輸出：${PREFIX}_*"
}

# 掃描 OUT_DIR（遞迴、同名檔只算一次）統計各 key：KEY_RAW／KEY_BAT／KEY_CHG／KEY_LAST
scan_keys() {
  declare -gA KEY_RAW=() KEY_BAT=() KEY_CHG=() KEY_LAST=()
  local f b kind key ts seen=$'\n'
  [ -d "$OUT_DIR" ] || return 0
  while IFS= read -r f; do
    b="${f##*/}"
    case "$seen" in *$'\n'"$b"$'\n'*) continue ;; esac
    seen+="$b"$'\n'
    case "$b" in
      *_raw.txt) kind=raw; b="${b%_raw.txt}" ;;
      *_battery.txt) kind=bat; b="${b%_battery.txt}" ;;
      *) continue ;;
    esac
    [[ "$b" =~ ^(.+)_([0-9]{8}_[0-9]{6})$ ]] || continue
    key="${BASH_REMATCH[1]}"
    ts="${BASH_REMATCH[2]}"
    if [ "$kind" = "raw" ]; then
      KEY_RAW[$key]=$(( ${KEY_RAW[$key]:-0} + 1 ))
    else
      KEY_BAT[$key]=$(( ${KEY_BAT[$key]:-0} + 1 ))
      if [ -s "$f" ] && has_charge_records "$f"; then
        KEY_CHG[$key]=$(( ${KEY_CHG[$key]:-0} + 1 ))
      fi
    fi
    if [[ "$ts" > "${KEY_LAST[$key]:-}" ]]; then KEY_LAST[$key]="$ts"; fi
  done < <(find "$OUT_DIR" -maxdepth "$CHARGE_SEARCH_DEPTH" -type f \( -name "*_raw.txt" -o -name "*_battery.txt" \) 2>/dev/null | LC_ALL=C sort)
}

list_keys() {
  if [ ! -d "$OUT_DIR" ]; then
    echo "找不到輸出資料夾：$OUT_DIR"
    return 1
  fi
  scan_keys
  local keys=() k
  mapfile -t keys < <(printf '%s\n' "${!KEY_RAW[@]}" "${!KEY_BAT[@]}" | awk 'NF' | LC_ALL=C sort -u)
  echo "裝置 key 一覽（${OUT_DIR}，遞迴 ${CHARGE_SEARCH_DEPTH} 層；同名檔只算一次）"
  if [ ${#keys[@]} -eq 0 ]; then
    echo "  （沒有符合命名規則的 *_raw.txt／*_battery.txt）"
    return 0
  fi
  printf '  %-32s %-6s %-8s %-10s %-16s %s\n' "key" "raw" "battery" "含充電紀錄" "最新時間" "別名轉換後的標準 key"
  for k in "${keys[@]}"; do
    printf '  %-32s %-6s %-8s %-10s %-16s %s\n' "$k" "${KEY_RAW[$k]:-0}" "${KEY_BAT[$k]:-0}" "${KEY_CHG[$k]:-0}" "${KEY_LAST[$k]:--}" "$(canon_key "$k")"
  done
  echo "（標準 key 與 key 不同 = 已由 device_alias.txt 視為同一台裝置）"
}

# 依目前連線的裝置算出新 key，並檢查舊 key（連線位址型）是否有舊檔，列出建議的別名行
alias_suggest() {
  local write=0 extra=() a dev model safe_model new_id new_key src host h old_key
  local cands n_files n_chg flag
  local alias_file="${DEVICE_ALIAS:-${SCRIPT_DIR}/device_alias.txt}"
  local suggest=()
  for a in "$@"; do
    case "$a" in
      --write) write=1 ;;
      *) extra+=("${a%%:*}") ;;
    esac
  done
  refresh_online_devices
  if [ ${#DEVICES[@]} -eq 0 ]; then
    echo "❌ 沒有已連線的裝置，無法計算新 key（請先連線裝置，或執行 $0 -i 按 c 連線）。"
    return 1
  fi
  scan_keys
  local def_arr=()
  read -ra def_arr <<< "$DEFAULT_IPS"
  for dev in "${DEVICES[@]}"; do
    model="$(get_model "$dev")"
    model="${model:-未知型號}"
    safe_model="$(sanitize_id "$model")"
    if stable_serial "$dev" >/dev/null; then src="裝置序號（ro.serialno）"; else src="⚠️ 讀不到序號，退回連線位址"; fi
    new_id="$(anon_id "$dev" 2>/dev/null)"
    new_key="${safe_model}_${new_id}"
    host="${dev%%:*}"
    echo "=========================================="
    echo "📱 [$model] ($dev)"
    echo "   新 key：${new_key}（來源：${src}）"
    cands=" "
    for h in "$host" "${def_arr[@]}" "127.0.0.1" ${extra[@]+"${extra[@]}"}; do
      h="${h%%:*}"
      [ -n "$h" ] || continue
      case "$cands" in *" $h "*) continue ;; esac
      cands+="$h "
      old_key="${safe_model}_dev$(hash6 "$h")"
      [ "$old_key" = "$new_key" ] && continue
      n_files=$(( ${KEY_RAW[$old_key]:-0} + ${KEY_BAT[$old_key]:-0} ))
      n_chg="${KEY_CHG[$old_key]:-0}"
      [ "$n_files" -gt 0 ] || continue
      flag=""
      case "$h" in 127.0.0.1|localhost) flag="（Termux 連本機的舊 key：同機型的多台手機會相同，請確認舊檔都屬於這一台）" ;; esac
      if [ "$(canon_key "$old_key")" = "$(canon_key "$new_key")" ]; then
        echo "   ✅ 已設定別名：${old_key}（以 ${h} 計算；raw ${KEY_RAW[$old_key]:-0}／battery ${KEY_BAT[$old_key]:-0}／含充電 ${n_chg}）"
      else
        echo "   ➕ 發現舊檔：${old_key}（以 ${h} 計算；raw ${KEY_RAW[$old_key]:-0}／battery ${KEY_BAT[$old_key]:-0}／含充電 ${n_chg}）${flag}"
        suggest+=("${old_key} = ${new_key}")
      fi
    done
  done
  echo "=========================================="
  if [ ${#suggest[@]} -eq 0 ]; then
    echo "沒有需要新增的別名（舊 key 沒有檔案，或都已設定）。提示：舊檔若來自其他 IP，可把舊 IP 當參數：$0 --alias-suggest 192.168.1.50"
    return 0
  fi
  echo "建議加入 ${alias_file}："
  printf '  %s\n' "${suggest[@]}"
  if [ "$write" != "1" ]; then
    echo "（目前只是預覽；確認後加 --write 才會寫入：$0 --alias-suggest --write）"
    return 0
  fi
  if [ ! -f "$alias_file" ]; then
    printf '# 裝置 key 別名：每行「舊key = 新key」（右邊為標準 key）；# 之後為註解\n# 由 dump_battery.sh --alias-suggest --write 產生，可自行編輯\n' > "$alias_file" || { echo "❌ 無法建立 ${alias_file}"; return 1; }
  fi
  local line added=0
  for line in "${suggest[@]}"; do
    if grep -Fxq -- "$line" "$alias_file" 2>/dev/null; then continue; fi
    printf '%s\n' "$line" >> "$alias_file" || { echo "❌ 寫入 ${alias_file} 失敗"; return 1; }
    added=$((added + 1))
  done
  echo "✅ 已寫入 ${added} 行到 ${alias_file}。建議接著執行：python3 ${SCRIPT_DIR}/verify_battery_pipeline.py --check-only"
}

# 預處理 --charge-file（可重複、位置不拘），其餘參數維持原本的位置參數行為
_posargs=()
while [ $# -gt 0 ]; do
  case "$1" in
    --charge-file|--charge-file=*)
      if [ "$1" = "--charge-file" ]; then
        if [ $# -lt 2 ]; then
          echo "❌ --charge-file 需要指定檔案路徑。"
          exit 2
        fi
        _cf_path="$2"
        shift 2
      else
        _cf_path="${1#--charge-file=}"
        shift
      fi
      if [ -f "$_cf_path" ] && [ -s "$_cf_path" ]; then
        MANUAL_CHARGE_FILES+=("$_cf_path")
      else
        echo "⚠️ --charge-file 檔案不存在或為空，略過：$_cf_path"
      fi
      ;;
    *)
      _posargs+=("$1")
      shift
      ;;
  esac
done
set -- "${_posargs[@]+"${_posargs[@]}"}"

case "${1:-}" in
  -h|--help)
    show_help
    exit 0
    ;;
  -i|--interactive)
    interactive_adb_loop
    exit 0
    ;;
  -q|--quick-report)
    batch_quick_report
    exit 0
    ;;
  -j|--jobhist)
    batch_jobhist
    exit 0
    ;;
  --list-keys)
    list_keys
    exit $?
    ;;
  --alias-suggest)
    shift
    alias_suggest "$@"
    exit $?
    ;;
  --charge-log)
    batch_charge_log "${2:-60}" "${3:-15}" "${4:-}"
    exit 0
    ;;
  --wake-history-on)
    batch_wake_history on
    exit 0
    ;;
  --wake-history-off)
    batch_wake_history off
    exit 0
    ;;
esac

mkdir -p "$OUT_DIR"

if [[ "${1:-}" == "a" || "${1:-}" == "A" || "${1:-}" == "all" ]]; then
  if [ "${AUTO_SCAN_DEFAULT_IPS:-1}" = "1" ]; then
    scan_default_ips_batch
  fi
fi

recover_offline_devices
refresh_online_devices

if [ ${#DEVICES[@]} -eq 0 ]; then
  if [ -t 0 ] && [ -t 1 ]; then
    echo "目前沒有已連線的 ADB 裝置。"
    no_device_menu || { echo "已離開。"; exit 0; }
  else
    # 非互動（cron、管線）：維持以結束代碼 1 回報
    echo "錯誤：未偵測到任何正常連線 (device) 的 ADB 裝置。"
    exit 1
  fi
fi

TARGETS=()
if [ -n "${1:-}" ]; then
  if [[ "$1" == "a" || "$1" == "A" || "$1" == "all" ]]; then
    TARGETS=("${DEVICES[@]}")
  else
    for dev in "${DEVICES[@]}"; do
      if [[ "$dev" == *"$1"* ]]; then
        TARGETS+=("$dev")
      fi
    done
    if [ ${#TARGETS[@]} -eq 0 ]; then
      echo "錯誤：找不到包含 '$1' 的正常連線裝置。"
      exit 1
    fi
  fi
elif [ ${#DEVICES[@]} -eq 1 ]; then
  TARGETS=("${DEVICES[0]}")
else
  while true; do
    echo "偵測到多台正常連線裝置，請選擇要擷取的目標（${SCRIPT_VERSION}）："
    print_device_table
    echo "  a) 全部抓取 (共 ${#DEVICES[@]} 台裝置)"
    echo "  c) 掃描預設 IP (${DEFAULT_IPS}) 或手動輸入 IP/IP:Port 連線"
    if [ ${#OFFLINE_DEVICES[@]} -gt 0 ]; then
      echo "  r) 重新掃描並嘗試重連 offline 裝置"
    fi
    echo "  q) 離開程式"

    while true; do
      read -rp "請輸入編號 (1-${#DEVICES[@]})、a、c、r 或 q: " CHOICE
      [[ -z "$CHOICE" ]] && continue
      break
    done

    if [[ "$CHOICE" == "q" || "$CHOICE" == "Q" ]]; then
      echo "已離開。"
      exit 0
    elif [[ "$CHOICE" == "c" || "$CHOICE" == "C" ]]; then
      prompt_manual_ip_connect
      refresh_online_devices
      if [ ${#DEVICES[@]} -eq 0 ]; then
        no_device_menu || { echo "已離開。"; exit 0; }
      fi
      continue
    elif [[ "$CHOICE" == "r" || "$CHOICE" == "R" ]]; then
      recover_offline_devices
      refresh_online_devices
      if [ ${#DEVICES[@]} -eq 0 ]; then
        no_device_menu || { echo "已離開。"; exit 0; }
      fi
      continue
    elif [[ "$CHOICE" == "a" || "$CHOICE" == "A" ]]; then
      TARGETS=("${DEVICES[@]}")
      break
    elif [[ "$CHOICE" =~ ^[0-9]+$ ]] && [ "$CHOICE" -ge 1 ] && [ "$CHOICE" -le ${#DEVICES[@]} ]; then
      TARGETS=("${DEVICES[$((CHOICE-1))]}")
      break
    else
      echo "錯誤：無效的選項，請重新輸入。"
    fi
  done
fi

BATCH_TS=$(date +%Y%m%d_%H%M%S)
for dev in "${TARGETS[@]}"; do
  dump_device "$dev" "$BATCH_TS"
done

echo "=========================================="
echo "作業結束！本次成功產出的檔案："
if [ ${#CREATED_FILES[@]} -gt 0 ]; then
  ls -lh "${CREATED_FILES[@]}"
else
  echo "(無產出檔案)"
fi
