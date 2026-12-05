#!/usr/bin/env bash
# ==============================================================================
# 腳本名稱：keep_battery.sh（把一場測試的整組檔案安全地搬進歷史保留區 reports/keep）
# 版本資訊：v1.1.0
# 更新日期：2026-12-05
#
# 【修正指南／改版檢查表】每次改版請同步改這四處（verify_battery_pipeline.py 會檢查是否一致）：
#   1) 本檔頭「版本資訊」「更新日期」  2) 下方變更紀錄最上面一筆  3) SCRIPT_VERSION  4) SCRIPT_DATE
#
# v1.1.0（2026-12-05）：
#   - 新增 --only <類型[,類型…]>（raw、props、battery、extract、report、jobhist）與 --charge-only（= --only battery）：
#     只搬指定類型，其餘檔案留在原處。原本給任何一個檔案路徑都會把「同一場的整組」一起搬（M14 這種整組有 683 KB raw 的場次不適合整組進保留區）；
#     只搬 battery 時仍要求含充電紀錄（status: 2），否則拒絕（--force 才放行）
#   - 新增 --restore：把已登記在 INDEX.tsv 的檔案搬回 reports/（複製→驗證 sha256 與索引記錄相符→更新索引→才刪保留區的檔案），
#     不覆蓋、保留區檔案被改過就拒絕；會先備份 INDEX.tsv.bak。取代「手動搬出再手動改 INDEX.tsv」
#   - 預覽時若給的是檔案路徑、但會搬的不只那一個檔案，提示可加 --only
# v1.0.1（2026-12-04，裝置 key 別名）：
#   - 支援 device_alias.txt（alias_lib.sh）：保留區資料夾改用「標準 key」（舊 key 與新 key 的檔案會放在同一個資料夾）；
#     檔名維持原樣不改，INDEX.tsv 第一欄記錄標準 key；預覽會標示「key 經別名轉為…」
# v1.0.0（2026-12-04）：初版。目的：避免手動 mv 移錯／漏搬，並留下參考檔
#   - 一次搬「同一場」的整組檔案：_raw／_props／_battery／_extract／_report／_jobhist
#     （_meta.txt 含裝置真實序號，一律不搬、不進保留區，只提示）
#   - 目的地固定為 reports/keep/<機型_dev代號>/（資料夾名 = 檔名的 key，與 batch_battery.sh／dump_battery.sh 的配對規則相同）
#   - 預設只「預覽」，加 --apply 才真的搬；搬移方式為「複製 → 驗證 sha256 → 才刪原檔」，中途失敗不會遺失資料
#   - 絕不覆蓋：目的地已有同名檔就整組拒絕；不完整的組（有 raw 但缺 props／battery，或只有 battery 卻沒有充電紀錄）預設拒絕，--force 才放行
#   - 搬完把每個檔案登記到 reports/keep/INDEX.tsv（key、時間戳、相對路徑、sha256、大小、充電筆數、電量範圍、登記時間、備註），
#     verify_battery_pipeline.py 的「保留區檢查」會用它驗證檔案是否存在、是否被改過
#
# 用法（在哪個目錄執行都可以；預設路徑以腳本所在資料夾為基準）：
#   ./keep_battery.sh SM-M146B_dev123456_20261101_100000                 # 預覽（不動任何檔案）
#   ./keep_battery.sh --apply SM-M146B_dev123456_20261101_100000         # 真的搬
#   ./keep_battery.sh --apply reports/SM-M146B_dev123456_20261101_100000_raw.txt   # 也可以直接給其中任一個檔案
#   ./keep_battery.sh --apply --note "充電 20→80% 實測" 前綴1 前綴2 ...
#   ./keep_battery.sh --apply --charge-only reports/SM-M146B_dev352722_20261201_225205_battery.txt   # 只搬充電檔，不帶 raw 等其他檔案
#   ./keep_battery.sh --apply --restore SM-M146B_dev352722_20261201_163743                          # 搬回 reports/ 並更新索引
#
# 選項：
#   --only <類型,…>    只搬指定類型（raw、props、battery、extract、report、jobhist；逗號分隔），其餘留在原處
#   --charge-only      等同 --only battery（只搬充電紀錄檔，最常用）
#   --restore          反向操作：把已登記在 INDEX.tsv 的檔案搬回 reports/（同樣預設只預覽，加 --apply 才執行）
#   --apply            真的搬移（預設只預覽）
#   --note <文字>      備註，寫進 INDEX.tsv
#   --reports-dir <夾> 來源資料夾（預設 <腳本資料夾>/reports）；若參數是「既有檔案路徑」，則以該檔案所在資料夾為來源
#   --force            放行「不完整的組」（不建議）
#   -h, --help         顯示說明
#
# 結束代碼：0 = 全部成功（或預覽完成）；1 = 有任何一組被拒絕或失敗；250 = 環境錯誤
# ==============================================================================

set -u

SCRIPT_VERSION="v1.1.0"
SCRIPT_DATE="2026-12-05"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
REPORTS_DIR="${REPORTS_DIR:-${SCRIPT_DIR}/reports}"
APPLY=0
FORCE=0
RESTORE=0
ONLY=""
NOTE=""
ARGS=()

# 裝置 key 別名（舊 key = 新 key）；alias_lib.sh 缺少時退回「不使用別名」
if [ -f "${SCRIPT_DIR}/alias_lib.sh" ]; then
  # shellcheck source=alias_lib.sh
  . "${SCRIPT_DIR}/alias_lib.sh"
else
  declare -A ALIAS_MAP=()
  load_aliases() { :; }
  canon_key() { printf '%s' "$1"; }
fi
load_aliases

SUFFIXES=(raw props battery extract report jobhist)   # 會搬的檔案類型（meta 不搬）
CHARGE_RE='status:[[:space:]]*2([^0-9]|$)'

show_help() {
  sed -n '/^# 用法/,/^# 結束代碼/p' "$0" | sed 's/^# \{0,1\}//'
}

die_env() {
  echo "❌ $1"
  exit 250
}

sha_of() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum -- "$1" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 -- "$1" | awk '{print $1}'
  else
    return 1
  fi
}

size_of() {
  wc -c < "$1" | tr -d '[:space:]'
}

# 充電筆數與電量範圍（只看含 status: 2 的行；沒有就回傳 0 與 -）
charge_info() {
  local f="$1" n range
  n=$(grep -Ec "$CHARGE_RE" "$f" 2>/dev/null || true)
  n="${n:-0}"
  range=$(grep -E "$CHARGE_RE" "$f" 2>/dev/null | awk '
    { if (match($0, /level:[[:space:]]*[0-9]+/)) {
        s = substr($0, RSTART, RLENGTH); gsub(/[^0-9]/, "", s); v = s + 0
        if (!seen || v < lo) lo = v
        if (!seen || v > hi) hi = v
        seen = 1 } }
    END { if (seen) printf "%d-%d", lo, hi; else printf "-" }')
  printf '%s\t%s' "$n" "${range:--}"
}

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) show_help; exit 0 ;;
    --apply) APPLY=1; shift ;;
    --force) FORCE=1; shift ;;
    --restore) RESTORE=1; shift ;;
    --charge-only) ONLY="battery"; shift ;;
    --only)
      [ $# -ge 2 ] || die_env "--only 需要指定類型（例如 battery 或 raw,props,battery）。"
      ONLY="$2"; shift 2 ;;
    --note)
      [ $# -ge 2 ] || die_env "--note 需要指定文字。"
      NOTE="$2"; shift 2 ;;
    --reports-dir)
      [ $# -ge 2 ] || die_env "--reports-dir 需要指定資料夾。"
      REPORTS_DIR="$2"; shift 2 ;;
    --) shift; while [ $# -gt 0 ]; do ARGS+=("$1"); shift; done ;;
    -*) die_env "不認得的選項：$1（--help 看說明）" ;;
    *) ARGS+=("$1"); shift ;;
  esac
done

[ ${#ARGS[@]} -gt 0 ] || { show_help; exit 1; }
if [ -n "$ONLY" ]; then
  IFS=',' read -ra _only_arr <<< "$ONLY"
  for _o in "${_only_arr[@]}"; do
    case "$_o" in
      raw|props|battery|extract|report|jobhist) ;;
      *) die_env "--only 不認得的類型：${_o}（可用：raw、props、battery、extract、report、jobhist）" ;;
    esac
  done
  SUFFIXES=("${_only_arr[@]}")
  [ "$RESTORE" = "1" ] && die_env "--restore 不能和 --only 一起用（--restore 會搬回該場在索引內的所有檔案）。"
fi
sha_of /dev/null >/dev/null 2>&1 || die_env "找不到 sha256sum（Termux：pkg install coreutils；Ubuntu 內建）。"
NOTE="${NOTE//$'\t'/ }"
NOTE="${NOTE//$'\n'/ }"

REPORTS_DIR="${REPORTS_DIR%/}"
KEEP_DIR="${REPORTS_DIR}/keep"
INDEX="${KEEP_DIR}/INDEX.tsv"
echo "keep_battery.sh ${SCRIPT_VERSION}（${SCRIPT_DATE}）｜$([ "$APPLY" = 1 ] && echo '執行模式' || echo '預覽模式（不動任何檔案；加 --apply 才會搬）')"
echo "保留區：${KEEP_DIR}"

# 反向操作：把 INDEX.tsv 內登記的某一場檔案搬回 REPORTS_DIR；成功回傳 0
restore_group() {
  local prefix="$1" rows row rel dest src want_sha got_sha idx_tmp
  local -a r_files=() r_rows=()
  if [ ! -f "$INDEX" ]; then
    echo "  ❌ 找不到 ${INDEX}，無法搬回（沒有索引的檔案請自行用 mv）。"
    return 1
  fi
  rows="$(awk -F'\t' -v p="/${prefix}_" '!/^#/ && NF >= 5 && index($3, p) > 0 { print }' "$INDEX")"
  if [ -z "$rows" ]; then
    echo "  ❌ INDEX.tsv 沒有這一場（${prefix}）的紀錄。"
    return 1
  fi
  while IFS= read -r row; do
    [ -n "$row" ] || continue
    rel="$(printf '%s' "$row" | cut -f3)"
    want_sha="$(printf '%s' "$row" | cut -f4)"
    src="${KEEP_DIR}/${rel}"
    dest="${REPORTS_DIR}/${rel##*/}"
    if [ ! -f "$src" ]; then echo "  ❌ 保留區找不到：${rel}（索引有記錄）"; return 1; fi
    got_sha="$(sha_of "$src")"
    if [ "$got_sha" != "$want_sha" ]; then echo "  ❌ ${rel} 的 sha256 與索引不符（檔案被改過？），拒絕搬回。"; return 1; fi
    if [ -e "$dest" ]; then echo "  ❌ 目的地已存在：${dest}（不覆蓋）"; return 1; fi
    r_files+=("$rel"); r_rows+=("$row")
    printf '    %-9s %s\n' "搬回" "${rel##*/}"
  done <<< "$rows"
  if [ "$APPLY" != "1" ]; then
    echo "  （預覽）目的地：${REPORTS_DIR}/；加 --apply 才會搬回並從索引移除這 ${#r_files[@]} 筆。"
    return 0
  fi
  local i ok=1 copied=()
  for i in "${!r_files[@]}"; do
    rel="${r_files[$i]}"; src="${KEEP_DIR}/${rel}"; dest="${REPORTS_DIR}/${rel##*/}"
    if cp -p -- "$src" "$dest" 2>/dev/null && [ "$(sha_of "$dest")" = "$(printf '%s' "${r_rows[$i]}" | cut -f4)" ]; then
      copied+=("$dest")
    else
      echo "  ❌ 複製或雜湊驗證失敗：${rel}"; ok=0; break
    fi
  done
  if [ "$ok" = "1" ]; then
    # 先備份索引，再用「去掉這幾筆」的內容覆蓋；成功才刪保留區的檔案
    idx_tmp="${INDEX}.tmp"
    cp -p -- "$INDEX" "${INDEX}.bak" 2>/dev/null || { echo "  ❌ 無法備份索引"; ok=0; }
    if [ "$ok" = "1" ]; then
      printf '%s\n' "${r_rows[@]}" > "${idx_tmp}.rm"
      if grep -vxFf "${idx_tmp}.rm" "$INDEX" > "$idx_tmp" || [ -s "$idx_tmp" ]; then
        mv -f -- "$idx_tmp" "$INDEX" || { echo "  ❌ 更新索引失敗"; ok=0; }
      else
        echo "  ❌ 更新索引失敗"; ok=0
      fi
      rm -f -- "${idx_tmp}.rm" "$idx_tmp"
    fi
  fi
  if [ "$ok" != "1" ]; then
    local c; for c in "${copied[@]}"; do rm -f -- "$c"; done
    echo "  ↩️ 已還原：保留區與索引都沒有變動。"
    return 1
  fi
  for rel in "${r_files[@]}"; do rm -f -- "${KEEP_DIR}/${rel}"; done
  rmdir "${KEEP_DIR}/${r_files[0]%/*}" 2>/dev/null || true
  echo "  ✅ 已搬回 ${#r_files[@]} 個檔案到 ${REPORTS_DIR}/，並從 INDEX.tsv 移除（備份：INDEX.tsv.bak）"
  return 0
}

fail=0
done_n=0
SEEN=$'\n'

for arg in "${ARGS[@]}"; do
  # 1) 由參數取得「來源資料夾」與「前綴」
  src_dir="$REPORTS_DIR"
  name="${arg##*/}"
  if [ -f "$arg" ]; then
    src_dir="$(cd "$(dirname "$arg")" && pwd -P)"
  fi
  prefix="$name"
  for s in raw props battery extract report jobhist meta quick; do
    prefix="${prefix%_${s}.txt}"
  done
  if ! [[ "$prefix" =~ ^(.+)_([0-9]{8}_[0-9]{6})$ ]]; then
    echo "❌ 拒絕：$arg 的檔名不符「機型_dev代號_YYYYMMDD_HHMMSS」格式，搬進去也無法被自動配對。"
    fail=$((fail + 1)); continue
  fi
  orig_key="${BASH_REMATCH[1]}"
  stamp="${BASH_REMATCH[2]}"
  key="$(canon_key "$orig_key")"
  case "$SEEN" in *$'\n'"$prefix"$'\n'*) continue ;; esac
  SEEN+="$prefix"$'\n'

  echo "=========================================="
  echo "▶ ${prefix}（來源：${src_dir}）"
  if [ "$key" != "$orig_key" ]; then
    echo "  ℹ️ key 經 device_alias.txt 轉為標準 key：${key}（資料夾用標準 key，檔名不改）"
  fi

  if [ "$RESTORE" = "1" ]; then
    if restore_group "$prefix"; then done_n=$((done_n + 1)); else fail=$((fail + 1)); fi
    continue
  fi

  case "$src_dir/" in
    "$KEEP_DIR"/*) echo "  ❌ 拒絕：來源已在保留區內。"; fail=$((fail + 1)); continue ;;
  esac

  # 2) 找出這一組有哪些檔案
  files=()
  sufs=()
  for s in "${SUFFIXES[@]}"; do
    f="${src_dir}/${prefix}_${s}.txt"
    if [ -s "$f" ]; then
      files+=("$f"); sufs+=("$s")
    elif [ -e "$f" ]; then
      echo "  ⚠️ ${prefix}_${s}.txt 是空檔，不搬。"
    fi
  done
  if [ -z "$ONLY" ] && [ -s "${src_dir}/${prefix}_meta.txt" ]; then
    echo "  ℹ️ ${prefix}_meta.txt 含裝置真實序號，不搬進保留區（留在原處，不要分享）。"
  fi
  if [ ${#files[@]} -eq 0 ]; then
    echo "  ❌ 拒絕：在 ${src_dir} 找不到這一組的任何檔案。"
    fail=$((fail + 1)); continue
  fi

  has() { local x; for x in "${sufs[@]}"; do [ "$x" = "$1" ] && return 0; done; return 1; }

  # 3) 完整度檢查（防漏搬）
  problems=()
  if has raw; then
    has props   || problems+=("有 raw 但缺 props")
    has battery || problems+=("有 raw 但缺 battery（日後 batch 重算少了本場電池資料）")
  else
    if has battery; then
      grep -Eq "$CHARGE_RE" "${src_dir}/${prefix}_battery.txt" 2>/dev/null || problems+=("只有 battery 且沒有充電紀錄（status: 2），保留價值低")
    else
      problems+=("沒有 raw 也沒有 battery，只有零散檔案")
    fi
  fi
  if [ ${#problems[@]} -gt 0 ]; then
    for p in "${problems[@]}"; do echo "  ⚠️ 不完整：$p"; done
    if [ "$FORCE" != "1" ]; then
      echo "  ❌ 拒絕（確定要搬請加 --force）。"
      fail=$((fail + 1)); continue
    fi
  fi

  # 4) 目的地檢查（絕不覆蓋）
  dest_dir="${KEEP_DIR}/${key}"
  clash=0
  for f in "${files[@]}"; do
    if [ -e "${dest_dir}/${f##*/}" ]; then
      echo "  ❌ 目的地已存在同名檔：${dest_dir}/${f##*/}"
      clash=1
    fi
  done
  if [ "$clash" = "1" ]; then
    echo "  ❌ 拒絕：不會覆蓋保留區的檔案（若來源是重複副本，請確認內容相同後自行刪除來源）。"
    fail=$((fail + 1)); continue
  fi

  # 5) 預覽／執行
  echo "  目的地：${dest_dir}/"
  idx=0
  shas=(); sizes=(); cinfos=()
  for f in "${files[@]}"; do
    sh1="$(sha_of "$f")"; sz="$(size_of "$f")"
    ci=$'-\t-'
    [ "${sufs[$idx]}" = "battery" ] && ci="$(charge_info "$f")"
    shas+=("$sh1"); sizes+=("$sz"); cinfos+=("$ci")
    printf '    %-9s %10s bytes  %s\n' "${sufs[$idx]}" "$sz" "${f##*/}"
    idx=$((idx + 1))
  done
  if [ -z "$ONLY" ] && [ -f "$arg" ] && [ ${#files[@]} -gt 1 ]; then
    echo "  ℹ️ 你給的是單一檔案，但這一場有 ${#files[@]} 個檔案會一起搬；只想搬某一類請加 --only（例如 --charge-only 只搬充電檔）。"
  fi
  if [ -n "$ONLY" ]; then
    left=()
    for s in raw props battery extract report jobhist; do
      case ",${ONLY}," in *",${s},"*) continue ;; esac
      [ -s "${src_dir}/${prefix}_${s}.txt" ] && left+=("$s")
    done
    [ ${#left[@]} -gt 0 ] && echo "  ℹ️ 只搬 ${ONLY}；留在原處：${left[*]}"
  fi
  if [ "$APPLY" != "1" ]; then
    echo "  （預覽）加 --apply 才會搬移。"
    continue
  fi

  mkdir -p "$dest_dir" || { echo "  ❌ 無法建立 ${dest_dir}"; fail=$((fail + 1)); continue; }
  if [ ! -f "$INDEX" ]; then
    printf '# key\tstamp\tfile\tsha256\tbytes\tcharge_rows\tlevel_range\tarchived_at\tnote\n' > "$INDEX" \
      || { echo "  ❌ 無法建立 ${INDEX}"; fail=$((fail + 1)); continue; }
  fi

  ok_group=1
  idx=0
  rows=""
  moved=()
  now="$(date '+%Y-%m-%d %H:%M:%S')"
  for f in "${files[@]}"; do
    dest="${dest_dir}/${f##*/}"
    # 複製 → 驗證雜湊 → 才刪原檔：任何一步失敗都不會遺失資料
    if cp -p -- "$f" "$dest" 2>/dev/null && [ "$(sha_of "$dest")" = "${shas[$idx]}" ]; then
      moved+=("$f")
      rows+="${key}"$'\t'"${stamp}"$'\t'"${key}/${f##*/}"$'\t'"${shas[$idx]}"$'\t'"${sizes[$idx]}"$'\t'"${cinfos[$idx]}"$'\t'"${now}"$'\t'"${NOTE}"$'\n'
    else
      echo "  ❌ 複製或雜湊驗證失敗：${f##*/}（原檔保留，已複製的檔案也保留供你檢查）"
      rm -f -- "$dest"
      ok_group=0
      break
    fi
    idx=$((idx + 1))
  done

  if [ "$ok_group" = "1" ]; then
    # 先登記索引，再刪原檔；索引寫入失敗就不刪原檔
    if printf '%s' "$rows" >> "$INDEX"; then
      for f in "${moved[@]}"; do rm -f -- "$f"; done
      echo "  ✅ 已搬移 ${#moved[@]} 個檔案並登記 INDEX.tsv"
      done_n=$((done_n + 1))
    else
      echo "  ❌ 寫入 ${INDEX} 失敗：原檔未刪除，保留區內的副本請自行確認。"
      fail=$((fail + 1))
    fi
  else
    # 回復：已成功複製的檔案不留半組在保留區
    for f in "${moved[@]}"; do rm -f -- "${dest_dir}/${f##*/}"; done
    echo "  ↩️ 已還原：保留區內沒有留下這一組的任何檔案，原檔完整保留。"
    fail=$((fail + 1))
  fi
done

echo "=========================================="
if [ "$APPLY" = "1" ]; then
  echo "完成：搬移 ${done_n} 組、失敗／拒絕 ${fail} 組。建議接著執行：python3 ${SCRIPT_DIR}/verify_battery_pipeline.py --check-only"
else
  echo "預覽結束（沒有動任何檔案）；拒絕 ${fail} 組。確認無誤後加 --apply 執行。"
fi
[ "$fail" -eq 0 ]
