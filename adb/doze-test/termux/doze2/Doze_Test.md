# Doze Test 腳本與工作流程完整指令手冊

**手冊版本：v1.1.9｜更新日期：2026-12-05**

### 腳本版本對照表（`verify_battery_pipeline.py` 會與程式內版本常數比對，不一致會警告）

| 檔案 | 版本 |
| --- | --- |
| `battery.py` | v1.3.6 |
| `dump_battery.sh` | v1.9.22 |
| `batch_battery.sh` | v1.1.3 |
| `keep_battery.sh` | v1.1.0 |
| `alias_lib.sh` | v1.0.0 |
| `battery_extract.py` | v2.3.4 |
| `jobhist.py` | v1.3.4 |
| `verify_battery_pipeline.py` | v1.3.1 |

### 改版檢查表（修正指南）

每次改腳本，請同步改四處：**① 檔頭「版本／日期」② 檔頭變更紀錄最上面一筆 ③ 程式內版本常數（`__version__`／`SCRIPT_VERSION`）④ 本表**。
改完執行 `python3 verify_battery_pipeline.py`，第 0 項會檢查 ①②③ 是否一致；本表不一致只會警告。

### 手冊修訂紀錄

* **v1.1.9（2026-12-05）**：`keep_battery.sh` v1.1.0：新增 `--only`／`--charge-only`（只搬充電檔，其餘檔案留在原處）與 `--restore`（把已登記的檔案安全搬回 `reports/` 並更新 `INDEX.tsv`，取代手動搬出與手動改索引）。給單一檔案路徑時，若整組檔案都會一起搬，預覽會提示改用 `--only`。
* **v1.1.8（2026-12-04）**：`verify_battery_pipeline.py` v1.3.1：移除「reports/ 根目錄發現 `*_report.txt`」的誤報（那是 `dump_battery.sh` 每次抓取的正常產出，現在只顯示份數）。
* **v1.1.7（2026-12-04）**：`dump_battery.sh` v1.9.22：無線偵錯 port 改變後，adb 留下的舊 port offline 殘留項會自動清除（`adb disconnect`）並從 offline 提示移除；「多台裝置」選單補上 `r`（原本提示「按 r」卻不接受）；補充 `--alias-suggest` 只列出「有舊檔」的候選的說明。
* **v1.1.6（2026-12-04）**：裝置 key 與別名。① 檔名裡的裝置代號改以**裝置序號**（`ro.serialno`）計算，Ubuntu（`192.168.1.113`）與 Termux（`127.0.0.1`）連同一台手機會得到同一個 key，充電檔可共用，同機型的兩台手機也不會再撞同一個 key（`dump_battery.sh` v1.9.21）；② 新增 `device_alias.txt`＋`alias_lib.sh`（舊 key = 新 key），`dump_battery.sh`／`batch_battery.sh` v1.1.3／`keep_battery.sh` v1.0.1／`verify_battery_pipeline.py` v1.3.0 都支援；③ 新增 `--list-keys`、`--alias-suggest`；④ 沒有裝置時在互動終端機顯示 `c／r／q` 選單，不再直接結束；⑤ 充電檔「取時間最新 N 份」改依時間戳排序；⑥ 新增「三之二、裝置 key 與舊檔處理」。
* **v1.1.5（2026-12-04）**：路徑與安全整理。① 所有腳本改以**腳本所在資料夾**為基準（`dump_battery.sh` v1.9.20、`batch_battery.sh` v1.1.2），不再依賴執行時的目前目錄；② 歷史保留區由 `reports/處理/keep/` 改為 `reports/keep/`（避免中文路徑），新增 `keep_battery.sh` v1.0.0（整組搬移＋`INDEX.tsv` 登記）；③ `verify_battery_pipeline.py` v1.2.0：預設不寫檔（Termux `/tmp` 唯讀不再出錯）、新增 `--check-only`、保留區檢查、固定樣本清單、基準防呆；④ `dump_battery.sh` 呼叫 `jobhist.py` 補上 `--strict-mask`、自動掛載充電檔加入同名副本去重；⑤ `jobhist.py` v1.3.4（補日期、修正同毫秒配對）；⑥ 新增「零、環境安裝與路徑規則」；腳本一律寫 `batch_battery.sh`（舊寫法 `batch-battery.sh` 已全部改掉）。
* **v1.1.4（2026-12-03）**：`battery_extract.py` 更新至 v2.3.4（精華檔新增第 8 節 history 最小原始格式，`battery.py -f xxx_extract.txt` 可直接讀到 history，不必再手動 grep／cat 合併；修正充電中擷取時第 7 節把充電後電量當終點的問題）；Q4 改寫；`dump_battery.sh` 更新至 v1.9.19（`--charge-log` 電流單位判斷修正）；第八節補上 SM-T220 的充電到 80% 與拔電實測。
* **v1.1.3（2026-12-02）**：更正「拔電後統計何時重置」——M127F 實測 logcat 顯示三星保護上限拔電的重置不符合 AOSP 任何一項條件（先前手冊把它歸為「低電量充到 ≥80%」是錯的）；新增第八節機型實測紀錄與 Q4（raw 太大時的替代做法）；`dump_battery.sh --charge-log` 改為預設只取樣插著充電器的裝置並可用關鍵字指定（v1.9.18）；`battery.py` 更新至 v1.3.6。
* **v1.1.2（2026-12-02）**：`dump_battery.sh` 新增 `--charge-log`（充電中連續取樣，給沒有 `BattActionChangedLogBuffer` 的機型如 SM-M127F）；`battery.py` 更新至 v1.3.5（低電量「每 1%」與「千分比對照」假警告修正）。
* **v1.1.1（2026-12-02）**：「拔電後統計重置」改依 AOSP 規則重寫（見第六節）；`battery.py` 更新至 v1.3.4。
* **v1.1.0（2026-12-01）**：新增版本對照表與改版檢查表；`batch_battery.sh` 結束代碼改為 `250`／`251`（原 `2`／`1` 與失敗場數撞號）；`verify_battery_pipeline.py` 新增版號一致性檢查與 `--charge-max`、`--fail-on-diff`、`-V`；`battery.py` 更新至 v1.3.3；新增「拔電後統計重置」與「停充事件」說明。
* v1.0.0：初版。

本手冊整理「腳本所在資料夾」（例：`~/Downloads/doze-test/test`）下核心腳本的目的、目錄分工、常用指令與測試驗證流程，方便日常操作與後續回歸比對。所有腳本都以**自身所在資料夾**為基準找檔案與輸出，換機器或換位置不需要改任何設定。

---

## 零、 環境安裝與路徑規則

### 安裝套件

| 環境 | 安裝指令 |
| --- | --- |
| Termux | `pkg install android-tools python coreutils findutils gawk` |
| Ubuntu | `sudo apt install adb python3 coreutils findutils gawk` |

| 套件 | 用途 | 必要性 |
| --- | --- | --- |
| `android-tools`（Ubuntu 為 `adb`） | 提供 `adb`，擷取裝置資料 | 抓資料必要；只做離線分析／驗證可不裝 |
| `python`（`python3`） | `battery.py`、`jobhist.py`、`battery_extract.py`、`verify_battery_pipeline.py`，以及 `dump_battery.sh` 的 port 掃描 | 必要 |
| `coreutils` | `timeout`、`sha256sum`、`cksum` 等；`keep_battery.sh` 需要 `sha256sum` | 必要 |
| `findutils`、`gawk` | `find`、`xargs`、`awk`；多數系統已內建，缺才補 | 通常已內建 |
| `nmap` | 手動排查無線偵錯 port 時才會用到 | **腳本不需要**（port 掃描由 Python socket 完成） |

* 需要 **bash 4 以上**（`mapfile`）；Termux 與 Ubuntu 都符合，macOS 內建 bash 3.2 不符。
* 安裝後先跑 `python3 verify_battery_pipeline.py --check-only`：會列出缺少的指令（只提示）、檢查版號與語法，**不寫任何檔案**。

### 路徑規則

* 腳本一律以**自身所在資料夾**（`SCRIPT_DIR`）為基準：`reports/`、`battery.py`、`jobhist.py`、`battery_extract.py`、`device_notes.txt` 都在這個資料夾下找，**在哪個目錄執行都可以**。
* 需要時可用環境變數覆蓋：`OUT_DIR`、`DEVICE_NOTES`、`BATTERY_PY`、`JOBHIST_PY`、`EXTRACT_PY`（`dump_battery.sh`）、`BASE_DIR`、`SCRIPT_PATH`（`batch_battery.sh`）、`REPORTS_DIR`（`keep_battery.sh`）。
* Termux 的 `/tmp` 可能唯讀：`verify_battery_pipeline.py` 預設**完全不寫檔**，不受影響。

---

## 一、 目錄分工與檔案定位

| 路徑 / 檔案 | 角色與用途 | 備註 |
| --- | --- | --- |
| `dump_battery.sh` | 連線 ADB 裝置、擷取 `batterystats` / `battery` / `props` / `jobhist`，並產出精華檔與分析報告 | 預設輸出至 `reports/`，不分機型集中存放（`v1.9.16`） |
| `batch_battery.sh` | 離線批次重跑 `battery.py`（使用既有歷史原始檔） | 預設掃描 `reports`（含子目錄，同名副本優先採用 `keep/`），輸出至 `reports/reports/`，避免覆蓋舊報告 |
| `keep_battery.sh` | 把一場測試的**整組檔案**搬進歷史保留區 `reports/keep/<標準 key>/`，並登記 `INDEX.tsv` | 預設只預覽；複製→驗證 sha256→才刪原檔；不覆蓋、不搬 `_meta.txt` |
| `verify_battery_pipeline.py` | 自動化版號／語法檢查、保留區檢查、樣本執行、欄位合理性檢查、批次報告交叉比對與基準快照比對 | 預設不寫檔；`--check-only` 只做環境與靜態檢查；支援 `--save-baseline` 與 `--baseline-dir` 做回歸比對 |
| `battery.py` | 電池與待機耗電分析核心腳本 | 版本見上方對照表 |
| `battery_extract.py` | 擷取 `*_raw.txt` 精華檔（`*_extract.txt`） | 由 `dump_battery.sh` 自動呼叫 |
| `jobhist.py` | 分析 `dumpsys jobscheduler` 長任務與逾時紀錄 | 支援管線輸入（`-`）與 `--min`、`--top`、`--strict-mask` 參數 |
| `alias_lib.sh` | 裝置 key 別名函式庫（被 `dump_battery.sh`、`batch_battery.sh`、`keep_battery.sh` 載入，不單獨執行） | 必須與上述腳本放同一資料夾；缺少時別名不會生效（verify 會報錯） |
| `device_alias.txt` | 裝置 key 別名檔（選填）：每行 `舊key = 新key` | 放在腳本所在資料夾；用 `dump_battery.sh --alias-suggest --write` 產生，可手動編輯 |
| `device_notes.txt` | 裝置測試情境設定檔（選填，放在腳本所在資料夾） | 格式為 `機型或IP|說明`，會自動寫入 `*_props.txt` 並印在報告標頭 |
| `reports/` | `dump_battery.sh` 擷取新資料與新報告的預設輸出目錄 | 亦為 `batch_battery.sh` 預設掃描來源 |
| `reports/reports/` | `batch_battery.sh` 預設重算報告的專屬輸出目錄 | 內含 `*_report.txt`（不可放非報告檔） |
| `reports/keep/` | 歷史保留樣本區：`reports/keep/<標準 key>/`（資料夾名 = 檔名的 key，有別名時為別名轉換後的標準 key），另有 `INDEX.tsv`（每個檔案的 sha256、大小、充電筆數與電量範圍） | 請用 `keep_battery.sh` 搬檔；`verify_battery_pipeline.py` 優先搜尋來源並檢查是否移錯；亦可用 `BASE_DIR` 指定重跑 |
| `.verify_baseline/` | 基準報告快照目錄 | 建議存放在專案目錄下；只有檢查全部通過才會存（`--force-baseline` 例外） |
| `.verify_samples.txt` | 固定樣本清單（`--pin-samples` 產生，選填） | 有此檔時 verify 只測清單內的樣本，基準比對不會因新資料而換樣本 |
| `old-reports/` | 暫時移出的舊報告隔離區 | 避免測試或比對時被舊檔干擾 |

---

## 二、 `dump_battery.sh`（v1.9.19）：裝置連線與資料擷取

### 腳本目的

透過無線或有線 ADB 連線多台測試裝置，擷取 `batterystats`、系統屬性與電池狀態（`props`、`battery`、`meta`），執行 `jobhist.py` 與 `battery.py` 產出分析報告，並依同裝置（`${SAFE_MODEL}_${SAFE_ID}`）遞迴搜尋含 `status: 2`（充電中）紀錄的其他 `*_battery.txt` 自動掛載 `--charge-file`（同名副本只掛一份，優先 `keep/`；與本場同名的副本不會被當成其他場次）。`jobhist.py` 一律帶 `--strict-mask`。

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

* **無線偵錯 port 改變的殘留項**：重開機或重新開關無線偵錯後 port 會變，adb 會留下舊 port 的 offline 項（例如 `192.168.1.140:37331` offline、新的 `192.168.1.140:44963` 在線）。腳本會把「IP 與某台在線裝置相同、port 不同」的 offline 項視為殘留，自動 `adb disconnect` 並顯示一次「已清除殘留舊 port」；該 IP 沒有任何在線連線的 offline 裝置才會保留。`r`（重連 offline）只對**port 沒變**的裝置有效（例如固定 5555）；port 已變請按 `c` 輸入新的 `IP:Port`。
* **沒有任何已連線裝置時**：在互動終端機會顯示 `c`（掃描預設 IP／手動輸入，Termux 連本機請輸入 `127.0.0.1:PORT`）、`r`（重連 offline）、`q`（離開）選單，不再直接結束；非互動執行（cron、管線）仍以結束代碼 1 回報。
* `--list-keys`：列出 `reports` 內各 key 的場數、充電檔數與別名轉換結果（不需連線裝置）。
* `--alias-suggest [舊IP ...] [--write]`：見「三之二」。
* `DEVICE_ALIAS`：別名檔路徑（預設為腳本所在資料夾下的 `device_alias.txt`）
* `OUT_DIR`：輸出目錄（預設為腳本所在資料夾下的 `reports`）
* `BATTERY_PY`／`JOBHIST_PY`／`EXTRACT_PY`：分析腳本路徑（預設在腳本所在資料夾；找不到時會明確提示，不再靜默略過）
* `DEFAULT_IPS`：預設掃描 IP 清單（空白分隔；**預設值以 `dump_battery.sh` 內的 `DEFAULT_IPS` 為準**，`--help` 會顯示目前生效值）
* `AUTO_SCAN_DEFAULT_IPS`：執行 `all` / `a` 時是否自動掃描預設 IP（`1` 為啟用，`0` 為停用）
* `CHARGE_SEARCH_DEPTH`：自動搜尋同裝置充電檔的遞迴深度（預設 `6`）
* `CHARGE_FILE_MAX`：自動掛載 `--charge-file` 的上限數量（預設 `10`，`0` 為不限）
* `KEEP_SERIAL_IN_NAME`：設為 `1` 可保留原始序號於檔名（預設以雜湊匿名代號呈現）

---

## 三、 `batch_battery.sh`（v1.1.1）：離線批次重跑報告

### 腳本目的

使用既有歷史原始檔（不需重新連線手機抓新資料），以新版 `battery.py` 批次重新產生分析報告並集中輸出到 `reports/reports/`，避免覆蓋舊報告。固定帶入 `-n 20 -m --merge-wl --strict-mask`，並自動配對同裝置的 `_battery.txt`、`_props.txt` 與含充電紀錄（`status: 2` / `status:2`）的其他 `_battery.txt`。同名副本（例如 `reports/` 與 `reports/keep/` 各有一份）只處理一份（優先 `keep/`），且內容不同時會警告。

### 常用指令

```bash
# 1. 預設執行：掃描腳本資料夾下的 reports（深度 6，自動排除 reports/reports），輸出至 reports/reports/（在哪個目錄執行都可以）
./batch_battery.sh

# 2. 只重跑歷史保留區（輸出會落在 reports/keep/reports/）
BASE_DIR="<腳本資料夾>/reports/keep" ./batch_battery.sh

# 3. 調整搜尋深度與每場最多掛載的充電檔數量（0 表示不限）
SEARCH_DEPTH=6 CHARGE_FILE_MAX=10 ./batch_battery.sh

# 4. 指定其他路徑的 battery.py
SCRIPT_PATH="/path/to/battery.py" ./batch_battery.sh
```

### 結束代碼說明

* `0`：全部場次成功
* `1 ~ 125`：失敗場數（上限 `125`）
* `250`：環境錯誤（找不到 `battery.py`、`BASE_DIR`、python，或 bash 低於 4，或無法建立輸出目錄）
* `251`：找不到任何 `*_raw.txt`

> v1.1.0 以前環境錯誤為 `2`、找不到 raw 為 `1`，與「失敗 2 場／1 場」撞號，v1.1.1 起已分開。

---

## 三之一、 `keep_battery.sh`（v1.1.0）：歷史保留區搬移

### 腳本目的

手動 `mv` 容易漏搬、移錯機型、或搬到無法被自動配對的位置。本腳本一次搬**同一場**的整組檔案（`_raw`、`_props`、`_battery`、`_extract`、`_report`、`_jobhist`），並在 `reports/keep/INDEX.tsv` 留下參考紀錄。

* **預設只預覽**，加 `--apply` 才真的搬。
* **預設搬「同一場的整組」**：即使只給其中一個檔案路徑，同場的 raw、props、extract、report、jobhist 也會一起搬。只想搬充電紀錄時用 `--charge-only`（等同 `--only battery`），其餘檔案留在原處；只搬 battery 時仍要求含 `status: 2` 充電紀錄。
* 目的地資料夾用**標準 key**（`device_alias.txt` 轉換後）：舊 key 與新 key 的檔案會放在同一個資料夾，**檔名不改**。
* 搬移方式為「複製 → 驗證 sha256 → 才刪原檔」，中途失敗不會遺失資料，也不會在保留區留下半組檔案。
* **不覆蓋**：目的地已有同名檔就整組拒絕。
* **`_meta.txt` 不搬**（含裝置真實序號）。
* 不完整的組預設拒絕（有 raw 但缺 props／battery；只有 battery 卻沒有 `status: 2` 充電紀錄），`--force` 才放行。
* 檔名必須符合 `機型_dev代號_YYYYMMDD_HHMMSS`，否則拒絕（搬進去也無法被自動配對）。

### 常用指令

```bash
# 1. 預覽（不動任何檔案）；可給前綴，或直接給該組的任一個檔案
./keep_battery.sh SM-M146B_dev123456_20261101_100000

# 2. 真的搬，並寫備註到 INDEX.tsv
./keep_battery.sh --apply --note "M146B 充電 20→80%" SM-M146B_dev123456_20261101_100000

# 3. 只搬充電檔（整場還有 raw 等一大堆檔案、不想整組搬時用這個；可一次給多個檔案）
./keep_battery.sh --apply --charge-only reports/SM-M146B_dev352722_20261201_225205_battery.txt

# 4. 一次搬多組（整組模式）
./keep_battery.sh --apply 前綴1 前綴2 前綴3

# 5. 搬錯了：安全搬回 reports/ 並從索引移除（預設只預覽；保留區檔案被改過會拒絕；會備份 INDEX.tsv.bak）
./keep_battery.sh --restore 前綴
./keep_battery.sh --apply --restore 前綴

# 6. 搬完立刻檢查有沒有移錯
python3 verify_battery_pipeline.py --check-only
```

### 保留區建議做法

* 充電用的 `_battery.txt` 很小，**永久保留**（用 `--charge-only` 搬）；`_raw.txt` 很大，只留代表性樣本，其餘靠 `_extract.txt`（見 Q4）。
* **不要手動搬進搬出保留區、也不要手動刪 `INDEX.tsv`**：用 `--restore` 搬回，索引會一起更新；手動搬出會讓 verify 報「INDEX.tsv 記錄的檔案不存在」。
* 保留區留在 `reports/` 底下，`dump_battery.sh` 與 `batch_battery.sh` 才會自動掛載其中的充電檔。
* 裝置 key 的來源與舊檔相容問題，見「三之二」。
* 手動搬檔後請跑 `python3 verify_battery_pipeline.py --check-only`；它會檢查檔名、整組是否齊全、所在資料夾與 key 是否相符、與 `reports/` 的同名副本、以及 `INDEX.tsv` 的 sha256。

---

## 三之二、 裝置 key 與舊檔處理

### 規則（`dump_battery.sh` v1.9.21 起）

* 檔名格式：`<機型>_<dev代號>_<YYYYMMDD_HHMMSS>_*.txt`；`機型_dev代號` 就是**裝置 key**，自動掛載充電檔（`--charge-file`）、`batch_battery.sh`、`verify_battery_pipeline.py` 都靠它判斷「是不是同一台裝置」。
* **dev 代號改以裝置序號計算**：依序讀 `ro.serialno` → `ro.boot.serialno`，取雜湊的前 6 碼。不論用 USB、Ubuntu 的區網 IP 或 Termux 的 `127.0.0.1` 連線，同一台手機都得到**同一個 key**；兩台同機型的手機也會得到不同 key。
* 序號讀不到、為 `unknown`／空值／全同字元／`0123456789ABCDEF` 等占位字串時，才退回舊做法（以連線位址計算），並印出警告；這種 key 無法與其他連線方式共用。
* 檔名只放雜湊；真實序號只出現在 `_meta.txt`（含序號，請勿分享，也不要放進保留區）。
* 舊做法（v1.9.20 以前）是以連線位址（去掉 port）計算：Ubuntu 的 `192.168.1.113` 與 Termux 的 `127.0.0.1` 會得到**不同的 key**，所以充電檔無法跨連線方式共用；同機型的多台手機各自在 Termux 連本機還會得到**相同的 key**（誤配風險）。

### 舊檔不會自動接上新 key：三種處理方式

| 方式 | 做法 | 建議 |
| --- | --- | --- |
| 1. 不處理 | 舊檔只會和「同一舊 key」的場次互相掛載（例如只在 Ubuntu 抓過的舊檔，仍能掛給 Ubuntu 的舊 key 場次，但不會掛給新 key 的場次） | 舊檔不重要時可用 |
| 2. **建立別名（建議）** | 在 `device_alias.txt` 寫 `舊key = 新key`；`dump_battery.sh`、`batch_battery.sh`、`keep_battery.sh`、`verify_battery_pipeline.py` 都會把兩者視為同一台 | **檔名完全不動**，可隨時加減，風險最低 |
| 3. 改檔名 | 把舊檔檔名中的 key 改成新 key | **不建議**：會破壞 `INDEX.tsv` 的檔名與 sha256 記錄、也無法復原；別名能做到同樣效果 |

### 建立別名的步驟（方式 2）

1. 先確認裝置已連線（Ubuntu 或 Termux 皆可），執行 `./dump_battery.sh --list-keys`，看目前 `reports` 內有哪些 key、各有幾場與幾份充電檔。
2. 執行 `./dump_battery.sh --alias-suggest`（預覽，不寫檔）：
   * 會顯示每台已連線裝置的**新 key**，並用「目前連線位址、`DEFAULT_IPS` 裡的每個 IP、`127.0.0.1`」算出可能的**舊 key**；有舊檔的才會列出建議行。
   * 舊檔來自已不在 `DEFAULT_IPS` 的 IP，可把舊 IP 當參數：`./dump_battery.sh --alias-suggest 192.168.1.50`。
* `--alias-suggest` **只列出「目前 `reports` 內有舊檔」的候選**：沒有舊檔的舊 key 不會被寫進 `device_alias.txt`，所以檔案內容可能比預期少（這是正常的）。每個環境（Ubuntu、各手機的 Termux）各自有自己的 `reports/` 與 `device_alias.txt`；要跨環境共用充電檔，需要把檔案複製過去，並在該環境重新執行 `--alias-suggest --write`（只會補不存在的行）。
3. 確認建議行正確後加 `--write`：`./dump_battery.sh --alias-suggest --write`（只會追加不存在的行，不會重複，也不會改既有行）。
4. 執行 `python3 verify_battery_pipeline.py --check-only`：檢查別名格式、衝突、循環，以及是否缺 `alias_lib.sh`。
5. 若有舊報告是在**沒有別名**時產生的（充電檔少掛了），用 `./batch_battery.sh` 重新產生 `reports/reports/` 的報告；`verify_battery_pipeline.py` 的基準若因此有差異，確認內容無誤後重存：`--save-baseline .verify_baseline`。

### 格式與注意事項

* 一行一筆：`舊key = 新key`，`#` 之後是註解；key 只可用英數、底線、減號。右邊是**標準 key**。
* 同一個舊 key 只能對應一個新 key（衝突的那行會被略過並警告）；可串接（A→B、B→C），最多追 8 層。
* **Termux 的舊 key 要特別小心**：舊做法下 Termux 連 `127.0.0.1`，所有同機型手機的舊 key 都相同。只有**同機型只有一台**時，這條別名才安全；有兩台以上同機型時，請只讓舊檔屬於其中一台的才建立別名。
* 已搬進保留區的舊檔不用移動：`verify_battery_pipeline.py` 的保留區檢查，資料夾名等於檔名 key **或**其標準 key 都算正確。
* 想知道某個舊 key 的檔案屬於哪一台：看同場的 `_meta.txt`（含 `serial=` 連線位址與 `model=`），或比對抓取時間。

### 範例（以 Termux 連 `127.0.0.1` 的舊檔為例）

```text
# 舊 key = 新 key（右邊為標準 key）
SM-M127F_dev182832 = SM-M127F_dev113914
SM-M146B_dev182832 = SM-M146B_dev824415
SM-T220_dev182832 = SM-T220_dev161122
21061119DG_dev182832 = 21061119DG_dev311181
```

> 上例的 `dev182832` 是 `127.0.0.1` 的雜湊（舊 Termux key）；右邊是各機序號的雜湊（新 key）。Ubuntu 以區網 IP 抓的舊檔，用 `--alias-suggest` 會依 `DEFAULT_IPS` 自動算出，不用手算。

---

## 四、 `verify_battery_pipeline.py`（v1.3.1）：自動化檢測與基準比對

### 腳本目的

在每次修改 `battery.py`、`dump_battery.sh`、`batch_battery.sh` 或 `keep_battery.sh` 後，自動完成檢查：

* **[0] 版號一致性檢查**：每支 `*.py`／`*.sh` 的檔頭版本、日期、變更紀錄第一筆必須等於程式內 `__version__`／`SCRIPT_VERSION`；並比對本手冊的版本對照表（只警告；漏列腳本也會警告）。
* **[0.5] 環境檢查**：列出缺少的指令（只提示，Termux／Ubuntu 會給對應安裝指令）。
* **[1] 語法與版本檢查**：檢查 `*.py`（`compile()`，不產生 `__pycache__`）、`*.sh`（`bash -n`）與 `battery.py -V`。
* **[1.5] 目錄邊界檢查**：檢查 `reports/reports/` 輸出內容（不可含非報告檔）；`reports/` 根目錄的 `*_report.txt` 是 `dump_battery.sh` 每次抓取的正常產出，只顯示份數。
* **[1.6] 裝置別名檢查**（`device_alias.txt`）：格式錯誤、同一舊 key 對應兩個新 key、循環、有別名檔卻缺 `alias_lib.sh`（shell 腳本會無聲忽略別名）皆視為錯誤；別名目標沒有任何檔案只提示。
* **[1.7] 保留區檢查**（`reports/keep`）：檔名格式、整組是否齊全、檔案所在資料夾與裝置 key（或其標準 key）是否相符（**防移錯**）、與 `reports/` 同名副本的內容是否相同、`INDEX.tsv` 的檔案存在與 sha256。
* **[2] 固定樣本執行與欄位檢查**：樣本預設為「每台裝置（別名視為同一台）取最新一份」（`--max-samples` 為台數上限），有 `.verify_samples.txt` 則只用清單內的；檢查必要段落、核心欄位格式、充電比值合理區間（`0.50~1.20`），以及報告標頭版本是否等於 `battery.py -V`。
* **[3] 批次報告交叉比對**與**基準快照比對（Baseline Diff）**：與 `reports/reports/`、`.verify_baseline` 對照，抓出非預期的內容變動。

**預設完全不寫檔**（測試報告只留在記憶體）；指定 `--out-dir` 才會落地，該資料夾無法建立時只警告。

### 常用指令

```bash
# 1. 完整檢查（不寫任何檔案；Termux 也可直接執行）
python3 verify_battery_pipeline.py

# 2. 只做環境、版號、語法、目錄邊界、保留區檢查（不跑樣本、不寫檔）
python3 verify_battery_pipeline.py --check-only

# 3. 固定樣本：把本次挑到的樣本寫入 .verify_samples.txt（之後基準比對樣本不會變）
python3 verify_battery_pipeline.py --pin-samples

# 4. 將目前通過的報告存為基準快照（有檢查未通過時會拒絕；--force-baseline 可強制）
python3 verify_battery_pipeline.py --save-baseline .verify_baseline

# 5. 清掉基準資料夾內「不在本次樣本」的舊報告（預設只提示，不刪檔）
python3 verify_battery_pipeline.py --save-baseline .verify_baseline --prune-baseline

# 6. 修改腳本後，與基準快照做差異比對
python3 verify_battery_pipeline.py --baseline-dir .verify_baseline

# 7. 需要保留測試報告時才指定輸出資料夾（須為可寫入的位置）
python3 verify_battery_pipeline.py --out-dir ./verify_out

# 8. 不自動掛載 --charge-file／調整每場最多掛載數（預設 10，與 batch_battery.sh 相同；0 = 不限）
python3 verify_battery_pipeline.py --no-charge-file
python3 verify_battery_pipeline.py --charge-max 10

# 9. 批次／基準比對只要有差異就視為失敗（預設只警告）
python3 verify_battery_pipeline.py --baseline-dir .verify_baseline --fail-on-diff

# 10. 查看版本
python3 verify_battery_pipeline.py -V
```

---

## 五、 建議的日常操作 SOP

1. **抓新資料與測試**：用 `bash dump_battery.sh` 或 `bash dump_battery.sh -i` 連線裝置並擷取資料（存於 `reports/`）。
2. **歷史樣本重算**：更新 `battery.py` 後，先跑 `./batch_battery.sh` 在 `reports/reports/` 產出重算報告。值得長期保留的場次用 `./keep_battery.sh --apply <前綴>` 搬進 `reports/keep/`。
3. **自動化驗收與定錨**：
   * 確認當前版本無誤時，執行 `python3 verify_battery_pipeline.py --save-baseline .verify_baseline` 存檔。
   * 之後每次修改腳本，執行 `python3 verify_battery_pipeline.py --baseline-dir .verify_baseline` 確認沒有改壞原有輸出。
4. **不依賴 `/tmp`**：`verify_battery_pipeline.py` 預設不寫檔，Termux 的 `/tmp` 唯讀也能執行；長期基準檔留在 `.verify_baseline`，要保留測試報告再用 `--out-dir` 指到可寫入的資料夾。基準資料夾內若累積舊報告，可用 `--prune-baseline` 清除。

---

## 六、 數據採集與歸檔最佳實務

1. **充電基準檔（`*_battery.txt`）的採集與留存**
   * **抓取時機**：針對 `Charge counter` 有縮放比例的機型（如 Samsung SM-M146B 實測 counter ÷ 電流積分 0.70–0.74，隨電量區段略有變動，不是固定常數），需在**充電進行中（建議電量 20% → 70% 穩定快充區間）且尚未拔掉充電線前**執行 `dump_battery.sh` 抓取。一旦拔線，`status` 會立刻轉為 `3`（放電），便無法作為充電積分依據。
   * **檔名規範**：`dump_battery.sh` 與 `batch_battery.sh` 會透過正規表達式 `^(.+)_[0-9]{8}_[0-9]{6}$` 比對同裝置檔案。將有效充電檔移入保留區時，**請用 `keep_battery.sh` 整組搬進 `reports/keep/<機型_dev代號>/`**，並保持原始 `機型_dev代號_YYYYMMDD_HHMMSS_battery.txt` 命名格式（勿在中間或尾端隨意插入額外文字），腳本即可自動識別並掛載；`INDEX.tsv` 會記錄每個檔案的 sha256 與充電筆數／電量範圍，`verify_battery_pipeline.py --check-only` 可檢查是否移錯。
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
   * 在腳本所在資料夾（與 `dump_battery.sh` 同一層）建立 `device_notes.txt`，每行寫入 `機型或IP|測試說明`（例如：`SM-M146B|充電80% 開電池保護 已 reset`），每次抓取時會自動寫入 `*_props.txt` 並印在報告標頭，避免事後忘記測試前提。
3. **抓取 `Job history` 逾時現場的技巧**
   * Android 的 `Job history` 環狀緩衝區僅保留最近約 50 筆紀錄。若要追查背景任務逾時，請在熄屏靜置待機 20～30 分鐘後、**不要點亮或解鎖螢幕**，直接從電腦端執行 `bash dump_battery.sh -j`，避免亮屏瞬間觸發的 Google Play 商店或同步任務把舊紀錄洗掉。

---

## 七、 常見問題與快速排解

* **Q1：無線 ADB 經常斷線或重啟後 Port 改變？**
  * 針對會自動關閉無線偵錯或重設 Port 的機型（如 Samsung M12 / M14），可先用 USB 線連接電腦執行一次 `adb -s <序號> tcpip 5555` 後拔線；之後 `dump_battery.sh` 會優先秒連 `5555` 固定埠，無需每次掃描 20,000 個埠。
* **Q2：互動模式執行選單 4（`meminfo`）出現 `DUMP TIMEOUT`？**
  * Samsung 機型在螢幕完全關閉進入深層休眠時會暫停回應 `meminfo`。腳本已內建自動等待 3 秒重試一次；若仍逾時，可先執行選單 `8)` 喚醒螢幕或選單 `12)` 解除強制 Doze 後再試。
* **Q3：需要把報告分享給外部 AI 分析時如何保護隱私？**
  * `dump_battery.sh` 與 `batch_battery.sh` 預設已開啟 `--strict-mask`（將所有 Email 遮蔽為 `[EMAIL]`；`jobhist.py` 自 `dump_battery.sh` v1.9.20 起也一律帶入）並隱藏區網 IP。**切勿分享 `*_meta.txt` 或未遮蔽的 `*_raw.txt`**（`*_meta.txt` 內含裝置真實硬體序號）。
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
