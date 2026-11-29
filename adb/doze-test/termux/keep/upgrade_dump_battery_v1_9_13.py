#!/usr/bin/env python3
# Upgrade dump_battery.sh v1.9.12 -> v1.9.13
# Usage: python3 upgrade_dump_battery_v1_9_13.py [input.sh] [output.sh]
# Default output: dump_battery_v1.9.13.sh
# The source file is not overwritten by default.

from pathlib import Path
import sys

src = Path(sys.argv[1] if len(sys.argv) > 1 else "dump_battery.sh")
dst = Path(sys.argv[2] if len(sys.argv) > 2 else "dump_battery_v1.9.13.sh")

if not src.is_file():
    raise SystemExit(f"找不到來源檔：{src}")

text = src.read_text(encoding="utf-8")
original = text
changes = []

def replace_once(old, new, label):
    global text
    count = text.count(old)
    if count != 1:
        raise SystemExit(
            f"停止：{label} 的原始片段應出現 1 次，實際 {count} 次。"
            "\\n沒有輸出修正版；請確認來源是未修改的 v1.9.12。"
        )
    text = text.replace(old, new, 1)
    changes.append(label)

replace_once(
'''      printf '%s\\n' "$mem_raw" | python3 -c '
''',
'''      printf '%s\\n' "$mem_raw" | "$PYTHON_BIN" -c '
''',
"選單 4 改用 PYTHON_BIN"
)

replace_once(
''''
      echo "(exit code: ${PIPESTATUS[0]})"
      ;;
    5)
''',
''''
      local py_status=${PIPESTATUS[1]}
      echo "(Python exit code: $py_status)"
      ;;
    5)
''',
"選單 4 修正 Python pipeline exit code"
)

replace_once(
'''host_alive() {
  local ip="$1"
  [ "$FORCE_SCAN" = "1" ] && return 0
''',
'''host_alive() {
  local ip="$1"
  local force="${2:-0}"
  [ "$FORCE_SCAN" = "1" ] && return 0
  [ "$force" = "1" ] && return 0
''',
"host_alive 支援函式參數 force_scan"
)

replace_once(
'''  if ! host_alive "$ip"; then
''',
'''  if ! host_alive "$ip" "$force_scan"; then
''',
"connect_by_ip 傳遞 force_scan"
)

replace_once(
'''      if [ -z "$mem_raw" ] || printf '%s\\n' "$mem_raw" | grep -q 'DUMP TIMEOUT'; then
        echo "❌ 重試後仍逾時。請確認："
        echo "   1. 螢幕已點亮且解鎖"
        echo "   2. 裝置未進入深層 Doze（可先執行 12) 解除強制 Doze）"
        echo "   3. 必要時改跑：adb -s $target_dev shell dumpsys meminfo -a"
        echo "(exit code: 1)"
        return 0
      fi
''',
'''      if [ -z "$mem_raw" ]; then
        echo "❌ 重試後仍沒有任何輸出；這不一定是 DUMP TIMEOUT。"
        echo "   請確認 ADB 連線、裝置是否仍在線，以及螢幕是否已點亮。"
        echo "(exit code: 1)"
        return 0
      fi
      if printf '%s\\n' "$mem_raw" | grep -q 'DUMP TIMEOUT'; then
        echo "❌ 重試後仍發生 DUMP TIMEOUT。請確認："
        echo "   1. 螢幕已點亮且解鎖"
        echo "   2. 裝置未進入深層 Doze（可先執行 12) 解除強制 Doze）"
        echo "   3. 必要時改跑：adb -s $target_dev shell dumpsys meminfo -a"
        echo "(exit code: 1)"
        return 0
      fi
''',
"meminfo 區分空輸出與 DUMP TIMEOUT"
)

replace_once(
'''  adb -s "$SERIAL" shell dumpsys batterystats > "${PREFIX}_raw.txt" 2>/dev/null

  if [ ! -s "${PREFIX}_raw.txt" ]; then
    echo "❌ 錯誤：[${MODEL}] 擷取失敗或中途斷線（檔案為空），已自動清理。"
    rm -f "${PREFIX}_raw.txt"
    return 1
  fi
''',
'''  if ! adb -s "$SERIAL" shell dumpsys batterystats > "${PREFIX}_raw.txt" 2>/dev/null; then
    echo "❌ 錯誤：[${MODEL}] ADB 擷取指令失敗，已自動清理。"
    rm -f "${PREFIX}_raw.txt"
    return 1
  fi

  if [ ! -s "${PREFIX}_raw.txt" ]; then
    echo "❌ 錯誤：[${MODEL}] 擷取輸出為空，已自動清理。"
    rm -f "${PREFIX}_raw.txt"
    return 1
  fi
''',
"BatteryStats 擷取檢查 ADB 退出碼"
)

replace_once(
'''  { echo "serial=$SERIAL"; echo "model=$MODEL"; echo "batterystats_start=$T0"; echo "batterystats_end=$(date '+%Y-%m-%d %H:%M:%S')"; } > "${PREFIX}_meta.txt"

  echo "正在產生精華檔與分析報告..."
''',
'''  { echo "serial=$SERIAL"; echo "model=$MODEL"; echo "batterystats_start=$T0"; echo "batterystats_end=$(date '+%Y-%m-%d %H:%M:%S')"; } > "${PREFIX}_meta.txt"
  CREATED_FILES+=("${PREFIX}_meta.txt")

  echo "正在產生精華檔與分析報告..."
''',
"meta.txt 加入 CREATED_FILES"
)

replace_once(
'''  if [ -n "$PYTHON_BIN" ] && [ -f "battery.py" ]; then
    if "$PYTHON_BIN" battery.py -f "${PREFIX}_raw.txt" -n 20 -m --merge-wl --strict-mask --props "${PREFIX}_props.txt" $( [ -s "${PREFIX}_battery.txt" ] && printf -- "--battery-file %s" "${PREFIX}_battery.txt" ) > "${PREFIX}_report.txt" && [ -s "${PREFIX}_report.txt" ]; then
      CREATED_FILES+=("${PREFIX}_report.txt")
    else
      rm -f "${PREFIX}_report.txt"
    fi
  fi
''',
'''  if [ -n "$PYTHON_BIN" ] && [ -f "battery.py" ]; then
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

    if "$PYTHON_BIN" battery.py "${report_args[@]}" > "${PREFIX}_report.txt" && [ -s "${PREFIX}_report.txt" ]; then
      CREATED_FILES+=("${PREFIX}_report.txt")
    else
      echo "⚠️ battery.py 分析失敗，未保留 report 檔。"
      rm -f "${PREFIX}_report.txt"
    fi
  fi
''',
"battery.py 改用 Bash 陣列傳參"
)

if text == original:
    raise SystemExit("沒有任何內容變更；來源檔可能不是預期版本。")

if 'SCRIPT_VERSION="v1.9.12"' not in text:
    raise SystemExit('找不到 SCRIPT_VERSION="v1.9.12"，拒絕輸出以免版本標記不一致。')

text = text.replace('SCRIPT_VERSION="v1.9.12"', 'SCRIPT_VERSION="v1.9.13"', 1)
text = text.replace('# 版本資訊：v1.9.12', '# 版本資訊：v1.9.13', 1)
text = text.replace(
    '# v1.9.12：',
    '# v1.9.13：\\n'
    '#   - 修正選單 4 的 Python 執行檔選擇與 pipeline exit code\\n'
    '#   - 修正 force_scan 未傳入 host_alive 的問題\\n'
    '#   - 區分 meminfo 空輸出與 DUMP TIMEOUT\\n'
    '#   - BatteryStats 擷取檢查 ADB 退出碼；meta 納入產出清單\\n'
    '#   - battery.py 參數改用 Bash 陣列，支援含空格路徑\\n'
    '# v1.9.12：',
    1
)

dst.write_text(text, encoding="utf-8")
dst.chmod(0o755)
print(f"已產生：{dst}")
print("套用修正：")
for item in changes:
    print(f"  - {item}")
print("注意：多執行緒 Port 掃描的停止競爭仍需另行實機驗證，本修正版未宣稱已解決該項。")
print("請執行語法檢查：bash -n", str(dst))
