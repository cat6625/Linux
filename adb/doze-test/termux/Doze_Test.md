# Doze Test 腳本與工作流程完整指令手冊

**手冊版本：v1.1.4｜更新日期：2026-12-03**

### 腳本版本對照表（`verify_battery_pipeline.py` 會與程式內版本常數比對，不一致會警告）

| 檔案 | 版本 |
| --- | --- |
| `battery.py` | v1.3.6 |
| `dump_battery.sh` | v1.9.19 |
| `batch-battery.sh` | v1.1.1 |
| `battery_extract.py` | v2.3.4 |
| `verify_battery_pipeline.py` | v1.1.0 |

### 改版檢查表（修正指南）

每次改腳本，請同步改四處：**① 檔頭「版本／日期」② 檔頭變更紀錄最上面一筆 ③ 程式內版本常數（`__version__`／`SCRIPT_VERSION`）④ 本表**。
改完執行 `python3 verify_battery_pipeline.py`，第 0 項會檢查 ①②③ 是否一致；本表不一致只會警告。

### 手冊修訂紀錄

* **v1.1.4（2026-12-03）**：`battery_extract.py` 更新至 v2.3.4（精華檔新增第 8 節 history 最小原始格式，`battery.py -f xxx_extract.txt` 可直接讀到 history，不必再手動 grep／cat 合併；修正充電中擷取時第 7 節把充電後電量當終點的問題）；Q4 改寫；`dump_battery.sh` 更新至 v1.9.19（`--charge-log` 電流單位判斷修正）；第八節補上 SM-T220 的充電到 80% 與拔電實測。
* **v1.1.3（2026-12-02）**：更正「拔電後統計何時重置」——M127F 實測 logcat 顯示三星保護上限拔電的重置不符合 AOSP 任何一項條件（先前手冊把它歸為「低電量充到 ≥80%」是錯的）；新增第八節機型實測紀錄與 Q4（raw 太大時的替代做法）；`dump_battery.sh --charge-log` 改為預設只取樣插著充電器的裝置並可用關鍵字指定（v1.9.18）；`battery.py` 更新至 v1.3.6。
* **v1.1.2（2026-12-02）**：`dump_battery.sh` 新增 `--charge-log`（充電中連續取樣，給沒有 `BattActionChangedLogBuffer` 的機型如 SM-M127F）；`battery.py` 更新至 v1.3.5（低電量「每 1%」與「千分比對照」假警告修正）。
* **v1.1.1（2026-12-02）**：「拔電後統計重置」改依 AOSP 規則重寫（見第六節）；`battery.py` 更新至 v1.3.4。
* **v1.1.0（2026-12-01）**：新增版本對照表與改版檢查表；`batch-battery.sh` 結束代碼改為 `250`／`251`（原 `2`／`1` 與失敗場數撞號）；`verify_battery_pipeline.py` 新增版號一致性檢查與 `--charge-max`、`--fail-on-diff`、`-V`；`battery.py` 更新至 v1.3.3；新增「拔電後統計重置」與「停充事件」說明。
* v1.0.0：初版。

本手冊整理 `~/Downloads/doze-test/test` 目錄下核心腳本的目的、目錄分工、常用指令與測試驗證流程，方便日常操作與後續回歸比對。

---

## 一、 目錄分工與檔案定位

| 路徑 / 檔案 | 角色與用途 | 備註 |
| --- | --- | --- |
| `dump_battery.sh` | 連線 ADB 裝置、擷取 `batterystats` / `battery` / `props` / `jobhist`，並產出精華檔與分析報告 | 預設輸出至 `reports/`，不分機型集中存放（`v1.9.16`） |
| `batch-battery.sh` | 離線批次重跑 `battery.py`（使用既有歷史原始檔） | 預設掃描 `reports`（含子目錄），輸出至 `reports/reports/`，避免覆蓋舊報告（`v1.1.1`） |
| `verify_battery_pipeline.py` | 自動化語法檢查、樣本執行、欄位合理性檢查、批次報告交叉比對與基準快照比對 | 支援 `--save-baseline` 與 `--baseline-dir` 做回歸比對 |
| `battery.py` | 電池與待機耗電分析核心腳本 | 目前版本為 `v1.3.5` |
| `battery_extract.py` | 擷取 `*_raw.txt` 精華檔（`*_extract.txt`） | 由 `dump_battery.sh` 自動呼叫 |
| `jobhist.py` | 分析 `dumpsys jobscheduler` 長任務與逾時紀錄 | 支援管線輸入（`-`）與 `--min`、`--top` 參數 |
| `device_notes.txt` | 裝置測試情境設定檔（選填） | 格式為 `機型或IP|說明`，會自動寫入 `*_props.txt` 並印在報告標頭 |
| `reports/` | `dump_battery.sh` 擷取新資料與新報告的預設輸出目錄 | 亦為 `batch-battery.sh` 預設掃描來源 |
| `reports/reports/` | `batch-battery.sh` 預設重算報告的專屬輸出目錄 | 內含 `*_report.txt`（不可放非報告檔） |
| `reports/處理/keep/` | 歷史保留樣本區（支援多層日期子資料夾） | `verify_battery_pipeline.py` 優先搜尋來源；亦可用 `BASE_DIR` 指定重跑 |
| `.verify_baseline/` | 基準報告快照目錄 | 建議存放在專案目錄下（避免 `/tmp` `tmpfs` 重開機遺失） |
| `old-reports/` | 暫時移出的舊報告隔離區 | 避免測試或比對時被舊檔干擾 |

---

## 二、 `dump_battery.sh`（v1.9.19）：裝置連線與資料擷取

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

# 10. 充電中連續取樣（預設每 60 秒一筆、共 15 分鐘；Ctrl-C 可提早結束）
#     預設只取樣「插著充電器」的裝置；沒插電的會列出並略過
bash dump_battery.sh --charge-log 60 20
bash dump_battery.sh --charge-log 60 20 M127F        # 用關鍵字（序號／IP／機型）指定裝置
CHARGE_LOG_ALL=1 bash dump_battery.sh --charge-log 60 20   # 強制取樣全部連線裝置

# 11. 查看完整說明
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

## 三、 `batch-battery.sh`（v1.1.1）：離線批次重跑報告

### 腳本目的

使用既有歷史原始檔（不需重新連線手機抓新資料），以新版 `battery.py` 批次重新產生分析報告並集中輸出到 `reports/reports/`，避免覆蓋舊報告。固定帶入 `-n 20 -m --merge-wl --strict-mask`，並自動配對同裝置的 `_battery.txt`、`_props.txt` 與含充電紀錄（`status: 2` / `status:2`）的其他 `_battery.txt`。同名副本（例如 `reports/` 與 `reports/處理/keep/` 各有一份）只處理排序最前的一份。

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
* `1 ~ 125`：失敗場數（上限 `125`）
* `250`：環境錯誤（找不到 `battery.py`、`BASE_DIR`、python，或 bash 低於 4，或無法建立輸出目錄）
* `251`：找不到任何 `*_raw.txt`

> v1.1.0 以前環境錯誤為 `2`、找不到 raw 為 `1`，與「失敗 2 場／1 場」撞號，v1.1.1 起已分開。

---

## 四、 `verify_battery_pipeline.py`（v1.1.0）：自動化檢測與基準比對

### 腳本目的

在每次修改 `battery.py`、`dump_battery.sh` 或 `batch-battery.sh` 後，自動完成六項檢查：

0. **版號一致性檢查**：每支 `*.py`／`*.sh` 的檔頭版本、日期、變更紀錄第一筆必須等於程式內 `__version__`／`SCRIPT_VERSION`；並比對本手冊的版本對照表（只警告）。

1. **語法與版本檢查**：檢查 `*.py`（`py_compile`）、`*.sh`（`bash -n`）與 `battery.py -V`。
2. **目錄邊界檢查**：檢查 `reports/reports/` 輸出內容（不可含非報告檔）與 `reports/` 根目錄是否有誤放的 `*_report.txt`。
3. **固定樣本執行與欄位檢查**：優先從 `reports/處理/keep`（無則回退 `reports/`）搜尋樣本執行 `battery.py`，並檢查必要段落、核心欄位格式、充電比值合理區間（`0.50~1.20`），以及報告標頭版本是否等於 `battery.py -V`。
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

# 5. 每場最多帶入幾份 --charge-file（預設 10，與 batch-battery.sh 相同；0 = 不限）
python3 verify_battery_pipeline.py --charge-max 10

# 6. 批次／基準比對只要有差異就視為失敗（預設只警告）
python3 verify_battery_pipeline.py --baseline-dir .verify_baseline --fail-on-diff

# 7. 查看版本
python3 verify_battery_pipeline.py -V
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
   * **抓取時機**：針對 `Charge counter` 有縮放比例的機型（如 Samsung SM-M146B 實測 counter ÷ 電流積分 0.70–0.74，隨電量區段略有變動，不是固定常數），需在**充電進行中（建議電量 20% → 70% 穩定快充區間）且尚未拔掉充電線前**執行 `dump_battery.sh` 抓取。一旦拔線，`status` 會立刻轉為 `3`（放電），便無法作為充電積分依據。
   * **檔名規範**：`dump_battery.sh` 與 `batch-battery.sh` 會透過正規表達式 `^(.+)_[0-9]{8}_[0-9]{6}$` 比對同裝置檔案。將有效充電檔移入 `reports/處理/keep/<機型>/` 時，**請保持原始 `機型_dev代號_YYYYMMDD_HHMMSS_battery.txt` 命名格式**（勿在中間或尾端隨意插入額外文字），腳本即可自動識別並掛載。
   * **完整度**：`battery.py` v1.3.3 起會把本場與 `--charge-file` 合併、取**最長的連續充電段**（取樣間隔須 ≤ 10 分鐘），並列出各段比值。環形緩衝約涵蓋 30 分鐘，充電時請**每 20 分鐘內抓一次**，否則中間會斷段（M14 實測 17:41→17:56 有 14.5 分鐘缺口）。
   * **沒有 `BattActionChangedLogBuffer` 的機型（如 SM-M127F / Android 13）**：battery 檔只有單一瞬時電流，`battery.py` 算不出「充電段實測」。請在充電中執行 `bash dump_battery.sh --charge-log 60 20`，它會寫出 `機型_dev代號_時間_battery.txt`（ACTION_BATTERY_CHANGED 格式逐筆取樣）；留在 `reports/` 下會被自動掛載為 `--charge-file`。注意該檔的 `current_avg` 其實是 `current now` 瞬時值，且至少要 5 筆、間隔 ≤ 10 分鐘、電量上升 ≥ 5%（約 10 分鐘以上）才會被採用。
   * **停充事件**：充電到保護上限（Samsung 80%）時，`BATTERY_CHANGED` 會出現 `status 2→4`（`NOT_CHARGING`，仍插著充電器）、電流掉到約 0；`protection` 欄位停充時仍為 `0`，**不能用它判斷保護是否作動**，報告改用「停充事件」判斷。
   * **拔電後統計何時重置**：AOSP `BatteryStatsImpl` 在拔電時檢查四項（OEM 可用 config 關閉）：① 先前 `status=FULL` 或拔電 `level ≥ 90`；② `dischargeLevel < 20` 且拔電 `level ≥ 80`；③ 高放電累計 `highAmount ≥ 200`。紅米充到 100% 屬 ①。
     * **三星保護上限拔電也會重置，但不符合上述任何一項**：M127F 實測 logcat 為 `Resetting battery stats: level=85 status=4 dischargeLevel=85 lowAmount=77 highAmount=79`——`status=4`（不是 FULL）、`level 85 < 90`、`dischargeLevel 85 ≥ 20`、`highAmount 79 < 200`。M146B 在 L80（status 4）拔電 1 秒內重置也是同一型態。由此推論這是三星另加的規則（推論，沒看到三星原始碼）。
     * **只充一小部分**（例如 20→60%）是否重置：**未知**，尚未實測。
     * **驗證方法**：拔電後**立刻**執行 `adb logcat -d | grep "Resetting battery stats"`；有這行就是重置了，並直接顯示 `level`／`status`／`dischargeLevel`／`lowAmount`／`highAmount`；沒有這行就是沒重置。
     * 要保留放電段統計，必須在**拔電前**先 dump 一次；`RESET:TIME` 與拔電事件只差約 1 秒就是這種重置，`battery.py` 會提示。
   * **統計結束時間 = 插電時間**：`Time on battery` 在插電時停止，插電後才擷取的 dump，放電統計仍停在插電那一刻，充電段不會算進去。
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
* **Q4：`*_raw.txt` 太大，要給別人（或給 AI）分析時怎麼辦？**
  * **v2.3.4 以後的精華檔（`*_extract.txt`）直接就夠用**：它新增第 8 節「Battery History 最小原始格式」（只含 offset／電量級距／`charge=`，約 14 KB，時間戳遮蔽），`battery.py -f xxx_extract.txt --battery-file xxx_battery.txt --props xxx_props.txt` 就能算出統計起訖、每 1%、放電終點與容量對照，也會保留「history 已被截斷」的提示。已用真實 M127F history 驗證，與完整 raw 的 Battery History 輸出一致。
  * 精華檔**沒有**需要絕對時間的提示（拔電重置、插電停止），因為時間戳在安全模式下被遮蔽；要這些提示請用完整 raw，或用 `--raw` 產生不遮蔽的精華檔（僅自己看）。
  * **舊版精華檔（≤ v2.3.3）**只有第 7 節的文字摘要，`battery.py` 讀不到 history。補救：

    ```bash
    grep -E '^ *Battery History|RESET:TIME|\) TIME:|charge=' xxx_raw.txt > xxx_hist.txt
    cat xxx_extract.txt xxx_hist.txt > xxx_combined.txt
    python3 battery.py -f xxx_combined.txt -n 20 -m --merge-wl --strict-mask --battery-file xxx_battery.txt --props xxx_props.txt
    ```

    history 行含 uid 與事件旗標，分享前請自行確認內容。

---

## 八、 機型實測紀錄（2026-12-02）

| 項目 | SM-M146B（Android 15） | SM-M127F（Android 13） | SM-T220（A7 Lite，Android 14，Termux 本機 adb） |
| --- | --- | --- | --- |
| `BattActionChangedLogBuffer` | 有（約 30 分鐘、2 分鐘一筆） | **沒有**，需用 `--charge-log` | 未檢查；`--charge-log` 21 筆正常 |
| `Charge counter` | 4.5 mAh/‰（100% = 4500），counter ÷ 電流積分 0.70–0.74 | 5 mAh 步進（100% ≈ 5000，官方典型 5000 mAh）；是否為正規化值未定 | **每 1% 才更新**（= level × 29.46 mAh，100% = 2946），不能用來積分 |
| 保護停充 | 80%：status 4、counter 3600.0 mAh（80.0%）、電流 -7 mA | 85%：status 4、counter 4250.0 mAh（85.0%）、`current now` 0 | 80%：status 4、counter 2356.8 mAh（80.0%）、`current now` 7800 µA（7.8 mA）；dumpsys 有 `mProtectionThreshold: 80` |
| 拔電後重置 | L80、status 4 → 1 秒內重置 | logcat：`level=85 status=4 dischargeLevel=85 lowAmount=77 highAmount=79` → 重置 | L80 拔電後 `RESET:TIME` 08:54:56.200、起點 L80（兩份 dump 08:52:41／08:55:08 之間）→ 推論同樣重置；T220 沒有 EventLogBuffer，也沒抓 logcat，未直接證實 |
| `current now` 單位 | mA | mA | **µA**（`mSavedBatteryMaxCurrent` 2739000；`-722000` = -722 mA） |

* **T220 充電到 80%（`--charge-log` 12-02 23:17→12-03 00:18，約 60 分鐘、52 筆，L15→L68）**：counter Δ 1561 mAh ÷ 電流積分 2010 mAh = **0.78**，平均約 2.0 A、0.87%/min。counter 仍只在電量跨級時更新（每級 29.46 mAh，100% = 2946 mAh，等於 `Last learned battery capacity` 2946），所以 counter Δ 以「級數 × 29.46」計。
  * 容量三種數字：counter 2946 mAh；電流積分推得的 100% ≈ 2010 ÷ 0.53 ≈ **3790 mAh**；電源設定檔 Typical 5100 mAh。若電流積分準確，約為標稱的 74%；但電流是每分鐘一次的瞬時值（部分取樣數值停滯），僅作推論。
  * 更早一次（12-02 22:17，L8→L10，約 20 分鐘）電流只有 190–430 mA，樣本太少，當時的粗估「差一倍」作廢，以這次 0.78 為準。
  * **取樣單位陷阱**：T220 的 `current now` 是 µA，`dump_battery.sh` v1.9.18 以前只看絕對值 ≥ 100000 判斷，停充時的 7800 µA 會被誤記成 7800 mA；v1.9.19 起改用 `mSavedBatteryMaxCurrent`。上面這份 12-02 的 charge-log 全程電流 > 100 mA，不受影響。
* **adb 本身的耗電**：M127F 拔電重置後 2 分鐘的報告中，`UID 2000 [AID shell]` 排第一（wifi 0.713 mAh），Wi‑Fi 送出 43.96 MB（平均 1.29 GB/h），就是無線 adb 傳輸 dump 的成本；剛重置後的統計前幾分鐘不乾淨。
