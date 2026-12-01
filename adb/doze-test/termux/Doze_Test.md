# Doze Test 腳本與工作流程完整指令手冊

本手冊整理 `~/Downloads/doze-test/test` 目錄下核心腳本的目的、目錄分工、常用指令與測試驗證流程，方便日常操作與後續回歸比對。

---

## 一、 目錄分工與檔案定位

| 路徑 / 檔案 | 角色與用途 | 備註 |
| --- | --- | --- |
| `dump_battery.sh` | 連線 ADB 裝置、擷取 `batterystats` / `battery` / `props` / `jobhist`，並產出精華檔與分析報告 | 預設輸出至 `reports/`，不分機型集中存放（`v1.9.16`） |
| `batch-battery.sh` | 離線批次重跑 `battery.py`（使用既有歷史原始檔） | 預設掃描 `reports`（含子目錄），輸出至 `reports/reports/`，避免覆蓋舊報告（`v1.1.0`） |
| `verify_battery_pipeline.py` | 自動化語法檢查、樣本執行、欄位合理性檢查、批次報告交叉比對與基準快照比對 | 支援 `--save-baseline` 與 `--baseline-dir` 做回歸比對 |
| `battery.py` | 電池與待機耗電分析核心腳本 | 目前版本為 `v1.3.2` |
| `battery_extract.py` | 擷取 `*_raw.txt` 精華檔（`*_extract.txt`） | 由 `dump_battery.sh` 自動呼叫 |
| `jobhist.py` | 分析 `dumpsys jobscheduler` 長任務與逾時紀錄 | 支援管線輸入（`-`）與 `--min`、`--top` 參數 |
| `device_notes.txt` | 裝置測試情境設定檔（選填） | 格式為 `機型或IP|說明`，會自動寫入 `*_props.txt` 並印在報告標頭 |
| `reports/` | `dump_battery.sh` 擷取新資料與新報告的預設輸出目錄 | 亦為 `batch-battery.sh` 預設掃描來源 |
| `reports/reports/` | `batch-battery.sh` 預設重算報告的專屬輸出目錄 | 內含 `*_report.txt`（不可放非報告檔） |
| `reports/處理/keep/` | 歷史保留樣本區（支援多層日期子資料夾） | `verify_battery_pipeline.py` 優先搜尋來源；亦可用 `BASE_DIR` 指定重跑 |
| `.verify_baseline/` | 基準報告快照目錄 | 建議存放在專案目錄下（避免 `/tmp` `tmpfs` 重開機遺失） |
| `old-reports/` | 暫時移出的舊報告隔離區 | 避免測試或比對時被舊檔干擾 |

---

## 二、 `dump_battery.sh`（v1.9.16）：裝置連線與資料擷取

### 腳本目的

透過無線或有線 ADB 連線多台測試裝置，擷取 `batterystats`、系統屬性與電池狀態（`props`、`battery`、`meta`），執行 `jobhist.py` 與 `battery.py` 產出分析報告，並依同裝置（`${SAFE_MODEL}_${SAFE_ID}`）遞迴搜尋含 `status: 2`（充電中）紀錄的其他 `*_battery.txt` 自動掛載 `--charge-file`。

### 常用指令

```bash
# 1. 互動選擇裝置抓取 batterystats（若 offline 會嘗試重連）
bash dump_battery.sh

# 2. 進入互動式裝置選單與單機 ADB 快捷指令模式（1-13 快捷指令、直接下 adb 指令）
bash dump_battery.sh -i

# 3. 批次抓取所有連線裝置（預設會先自動掃描 DEFAULT_IPS）
bash dump_battery.sh all

# 4. 跳過預設 IP 自動掃描，直接抓目前已連線裝置
AUTO_SCAN_DEFAULT_IPS=0 bash dump_battery.sh all

# 5. 依 IP 或 Port 關鍵字抓取特定裝置
bash dump_battery.sh 192.168.1.112

# 6. 批次產生精簡報告（--merge-wl --hide-wm --strict-mask）
bash dump_battery.sh -q

# 7. 批次執行 jobhist.py 分析（--min 10 --top 10）
bash dump_battery.sh -j

# 8. 開啟 / 關閉 full-wake-history
bash dump_battery.sh --wake-history-on
bash dump_battery.sh --wake-history-off

# 9. 手動追加充電紀錄檔（可重複指定）
bash dump_battery.sh all --charge-file reports/SM-M146B_xxx_battery.txt

# 10. 查看完整說明
bash dump_battery.sh --help
```

### 常用環境變數

* `OUT_DIR`：輸出目錄（預設 `reports`）
* `DEFAULT_IPS`：預設掃描 IP 清單（預設 `192.168.1.112 192.168.1.113 192.168.1.142`）
* `AUTO_SCAN_DEFAULT_IPS`：執行 `all` / `a` 時是否自動掃描預設 IP（`1` 為啟用，`0` 為停用）
* `CHARGE_SEARCH_DEPTH`：自動搜尋同裝置充電檔的遞迴深度（預設 `6`）
* `CHARGE_FILE_MAX`：自動掛載 `--charge-file` 的上限數量（預設 `10`，`0` 為不限）
* `KEEP_SERIAL_IN_NAME`：設為 `1` 可保留原始序號於檔名（預設以雜湊匿名代號呈現）

---

## 三、 `batch-battery.sh`（v1.1.0）：離線批次重跑報告

### 腳本目的

使用既有歷史原始檔（不需重新連線手機抓新資料），以新版 `battery.py` 批次重新產生分析報告並集中輸出到 `reports/reports/`，避免覆蓋舊報告。固定帶入 `-n 20 -m --merge-wl --strict-mask`，並自動配對同裝置的 `_battery.txt`、`_props.txt` 與含充電紀錄（`status: 2` / `status:2`）的其他 `_battery.txt`。

### 常用指令

```bash
# 1. 預設執行：掃描 reports（深度 6，自動排除 reports/reports），輸出至 reports/reports/
./batch-battery.sh

# 2. 只重跑歷史保留區（輸出會落在 reports/處理/keep/reports/）
BASE_DIR="reports/處理/keep" ./batch-battery.sh

# 3. 調整搜尋深度與每場最多掛載的充電檔數量（0 表示不限）
SEARCH_DEPTH=6 CHARGE_FILE_MAX=10 ./batch-battery.sh

# 4. 指定其他路徑的 battery.py
SCRIPT_PATH="./battery.py" ./batch-battery.sh
```

### 結束代碼說明

* `0`：全部場次成功
* `1`：找不到任何 `*_raw.txt`，或有 1 場失敗
* `2`：環境錯誤（找不到 `battery.py`、`BASE_DIR` 或無法建立輸出目錄）
* `2 ~ 125`：失敗場數（上限 `125`）

---

## 四、 `verify_battery_pipeline.py`：自動化檢測與基準比對

### 腳本目的

在每次修改 `battery.py`、`dump_battery.sh` 或 `batch-battery.sh` 後，自動完成五項檢查：

1. **語法與版本檢查**：檢查 `*.py`（`py_compile`）、`*.sh`（`bash -n`）與 `battery.py -V`。
2. **目錄邊界檢查**：檢查 `reports/reports/` 輸出內容（不可含非報告檔）與 `reports/` 根目錄是否有誤放的 `*_report.txt`。
3. **固定樣本執行與欄位檢查**：優先從 `reports/處理/keep`（無則回退 `reports/`）搜尋樣本執行 `battery.py`，並檢查必要段落、核心欄位格式與充電比值合理區間（`0.50~1.20`）。
4. **批次報告交叉比對**：將測試產出與 `reports/reports/` 既有批次報告做正規化比對。
5. **基準快照比對（Baseline Diff）**：與 `.verify_baseline` 對照，抓出非預期的內容變動。

### 常用指令

```bash
# 1. 執行完整檢查（輸出寫入 /tmp/battery_verify_out）
python3 verify_battery_pipeline.py

# 2. 將目前通過的報告存為基準快照（建議放在專案目錄下的 .verify_baseline）
python3 verify_battery_pipeline.py --save-baseline .verify_baseline

# 3. 修改腳本後，與基準快照做差異比對
python3 verify_battery_pipeline.py --baseline-dir .verify_baseline

# 4. 調整測試樣本數、輸出目錄，或不自動掛載 --charge-file
python3 verify_battery_pipeline.py --max-samples 8 --out-dir /tmp/battery_verify_out --no-charge-file
```

---

## 五、 建議的日常操作 SOP

1. **抓新資料與測試**：用 `bash dump_battery.sh` 或 `bash dump_battery.sh -i` 連線裝置並擷取資料（存於 `reports/`）。
2. **歷史樣本重算**：更新 `battery.py` 後，先跑 `./batch-battery.sh` 在 `reports/reports/` 產出重算報告。
3. **自動化驗收與定錨**：
   * 確認當前版本無誤時，執行 `python3 verify_battery_pipeline.py --save-baseline .verify_baseline` 存檔。
   * 之後每次修改腳本，執行 `python3 verify_battery_pipeline.py --baseline-dir .verify_baseline` 確認沒有改壞原有輸出。
4. **留意 `/tmp` 空間**：`/tmp` 為 `tmpfs`（512 MB），長期基準檔請留在 `.verify_baseline`，測試完可適度清理 `/tmp/battery_verify_out`。

---

## 六、 數據採集與歸檔最佳實務

1. **充電基準檔（`*_battery.txt`）的採集與留存**
   * **抓取時機**：針對 `Charge counter` 有縮放比例的機型（如 Samsung SM-M146B 的 0.70–0.76 縮放），需在**充電進行中（建議電量 20% → 70% 穩定快充區間）且尚未拔掉充電線前**執行 `dump_battery.sh` 抓取。一旦拔線，`status` 會立刻轉為 `3`（放電），便無法作為充電積分依據。
   * **檔名規範**：`dump_battery.sh` 與 `batch-battery.sh` 會透過正規表達式 `^(.+)_[0-9]{8}_[0-9]{6}$` 比對同裝置檔案。將有效充電檔移入 `reports/處理/keep/<機型>/` 時，**請保持原始 `機型_dev代號_YYYYMMDD_HHMMSS_battery.txt` 命名格式**（勿在中間或尾端隨意插入額外文字），腳本即可自動識別並掛載。
2. **善用 `device_notes.txt` 記錄測試條件**
   * 在專案根目錄建立 `device_notes.txt`，每行寫入 `機型或IP|測試說明`（例如：`SM-M146B|充電80% 開電池保護 已 reset`），每次抓取時會自動寫入 `*_props.txt` 並印在報告標頭，避免事後忘記測試前提。
3. **抓取 `Job history` 逾時現場的技巧**
   * Android 的 `Job history` 環狀緩衝區僅保留最近約 50 筆紀錄。若要追查背景任務逾時，請在熄屏靜置待機 20～30 分鐘後、**不要點亮或解鎖螢幕**，直接從電腦端執行 `bash dump_battery.sh -j`，避免亮屏瞬間觸發的 Google Play 商店或同步任務把舊紀錄洗掉。

---

## 七、 常見問題與快速排解

* **Q1：無線 ADB 經常斷線或重啟後 Port 改變？**
  * 針對會自動關閉無線偵錯或重設 Port 的機型（如 Samsung M12 / M14），可先用 USB 線連接電腦執行一次 `adb -s <序號> tcpip 5555` 後拔線；之後 `dump_battery.sh` 會優先秒連 `5555` 固定埠，無需每次掃描 20,000 個埠。
* **Q2：互動模式執行選單 4（`meminfo`）出現 `DUMP TIMEOUT`？**
  * Samsung 機型在螢幕完全關閉進入深層休眠時會暫停回應 `meminfo`。腳本已內建自動等待 3 秒重試一次；若仍逾時，可先執行選單 `8)` 喚醒螢幕或選單 `12)` 解除強制 Doze 後再試。
* **Q3：需要把報告分享給外部 AI 分析時如何保護隱私？**
  * `dump_battery.sh` 與 `batch-battery.sh` 預設已開啟 `--strict-mask`（將所有 Email 遮蔽為 `[EMAIL]`）並隱藏區網 IP。**切勿分享 `*_meta.txt` 或未遮蔽的 `*_raw.txt`**（`*_meta.txt` 內含裝置真實硬體序號）。
