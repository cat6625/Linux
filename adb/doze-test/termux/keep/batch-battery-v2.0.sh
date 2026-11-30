#!/usr/bin/env bash
# ==============================================================================
# Android 電池數據自動化批次分析腳本（支援 battery.py v1.3.1+ --charge-file）
# ==============================================================================

SCRIPT_PATH="./battery.py"
BASE_DIR="reports/處理/keep"
OUT_DIR="${BASE_DIR}/reports"

# 1. 環境檢查
if [ ! -f "$SCRIPT_PATH" ]; then
    echo "❌ 錯誤：找不到 $SCRIPT_PATH，請確認目前位於最外層專案目錄。"
    exit 1
fi

mkdir -p "$OUT_DIR"

# 2. 搜尋各機型子目錄下的 *_raw.txt
find "$BASE_DIR" -maxdepth 2 -type f -name "*_raw.txt" | sort | while IFS= read -r raw; do
    prefix="${raw%_raw.txt}"
    base=$(basename "$prefix")
    model_dir=$(dirname "$raw")

    # 組合基本參數（包含 v1.3.0 驗證過的所有選項）
    args=(-f "$raw" -n 20 -m --merge-wl --strict-mask)

    # 掛載本場測試的 battery.txt 與 props.txt
    own_bat="${prefix}_battery.txt"
    [ -f "$own_bat" ] && args+=(--battery-file "$own_bat")
    [ -f "${prefix}_props.txt" ] && args+=(--props "${prefix}_props.txt")

    # 【v1.3.1 新增邏輯】自動收集同機型資料夾下的「其他」battery.txt 作為 --charge-file
    for other_bat in "$model_dir"/*_battery.txt; do
        # 確保檔案存在，且不是本場自己的 battery.txt
        if [ -f "$other_bat" ] && [ "$other_bat" != "$own_bat" ]; then
            args+=(--charge-file "$other_bat")
        fi
    done

    echo "▶ 正在分析: $base ..."
    
    # 執行分析並輸出報告（檔名自動帶入版本號方便區分）
    if python3 "$SCRIPT_PATH" "${args[@]}" > "${OUT_DIR}/${base}_report.txt"; then
        echo "  ✅ 完成 -> ${OUT_DIR}/${base}_report.txt"
    else
        echo "  ⚠️ 失敗 -> $base 執行時發生錯誤"
    fi
done

echo "🎉 批次分析完成！所有報告已存入：${OUT_DIR}"

