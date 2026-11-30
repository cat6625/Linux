#!/usr/bin/env bash
# ==============================================================================
# Android 電池數據自動化批次分析腳本
# 適用目錄結構：
#   ./battery.py
#   ./reports/處理/keep/<機型代號>/*_raw.txt
# ==============================================================================

# 1. 定義路徑變數（集中管理，未來改資料夾名稱只需改這裡）
SCRIPT_PATH="./battery.py"
BASE_DIR="reports/處理/keep"
OUT_DIR="${BASE_DIR}/reports"

# 2. 檢查腳本與來源目錄是否存在，避免在錯誤目錄執行
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ 錯誤：找不到 $SCRIPT_PATH，請確認目前位於最外層專案目錄。"
    exit 1
fi

if [ ! -d "$BASE_DIR" ]; then
    echo "❌ 錯誤：找不到資料目錄 $BASE_DIR。"
    exit 1
fi

# 3. 建立統一輸出目錄（-p 表示若已存在則不報錯）
mkdir -p "$OUT_DIR"

# 4. 搜尋 BASE_DIR 底下第一層機型子目錄的所有 *_raw.txt 並排序
#    -maxdepth 3 代表只搜尋 keep/<機型>/ 这一層，不會掃描到 keep/reports/
find "$BASE_DIR" -maxdepth 3 -type f -name "*_raw.txt" | sort | while IFS= read -r raw; do
    # 剝除尾端的 "_raw.txt"，取得含路徑的共同前綴
    prefix="${raw%_raw.txt}"
    # 剝除前面所有資料夾路徑，只保留純檔名前綴（用於命名輸出報告）
    base=$(basename "$prefix")

    # 組合基本分析參數（前20名、合併估算、合併喚醒、嚴格遮罩）
    args=(-f "$raw" -n 20 -m --merge-wl --strict-mask)

    # 動態偵測同目錄下是否有對應的 battery.txt 與 props.txt，有才加入參數
    [ -f "${prefix}_battery.txt" ] && args+=(--battery-file "${prefix}_battery.txt")
    [ -f "${prefix}_props.txt" ]   && args+=(--props "${prefix}_props.txt")

    echo "▶ 正在分析: $base ..."
    
    # 執行 Python 分析腳本並將結果導向統一輸出資料夾
    if python3 "$SCRIPT_PATH" "${args[@]}" > "${OUT_DIR}/${base}_report.txt"; then
        echo "  ✅ 完成 -> ${OUT_DIR}/${base}_report.txt"
    else
        echo "  ⚠️ 失敗 -> $base 執行時發生錯誤"
    fi
done

echo "🎉 所有批次分析已結束！報告統一存放於：${OUT_DIR}"

