### Samsung Galaxy M14 電池與待機耗電分析

這份 `battery_extract v2.3.0` 摘要相當有分析價值，尤其是同時提供了 BatteryStats、App 耗電估算、Kernel Wakelock、Wakeup Reason 和 Battery History。

我的初步結論是：

整體電池運作

暫無明顯異常證據

* 待機期間有相當長的 Deep Idle 時間。

* 螢幕關閉耗電沒有明顯高於螢幕開啟耗電。

* Wi-Fi 的底層活動值得進一步調查。

* 電池容量估算出現 4500 / 6000 mAh 矛盾，不能直接判斷電池健康度。

* 部分系統與 App 喚醒鎖值得追蹤，但不能單憑累積時間認定為耗電元凶。

我會特別區分三件事：

* 直接證據：數據明確顯示的事實。

* 合理推論：數據支持，但還不能證明因果。

* 尚不能判定：需要原始 BatteryStats 或下一次對照測試。

### 一、整體電量消耗

測試總時間

### 28.49 小時

1 天 4 小時 29 分

總放電量

### 1229 mAh

電量下降 80% → 52%

螢幕開啟時間

### 3h 46m

總時間的 13.3%

螢幕關閉時間

### 24h 42m

總時間的 86.7%

### 1\. 螢幕開啟與關閉耗電

| 項目   | 放電量      | 佔總放電  |
| ---- | -------- | ----- |
| 螢幕開啟 | 657 mAh  | 53.5% |
| 螢幕關閉 | 572 mAh  | 46.5% |
| 合計   | 1229 mAh | 100%  |

換算每小時平均耗電：

| 狀態   | 時間       | 平均耗電       |
| ---- | -------- | ---------- |
| 螢幕開啟 | 3.78 小時  | 174 mAh/h  |
| 螢幕關閉 | 24.71 小時 | 23.1 mAh/h |

判斷：螢幕關閉耗電率約為螢幕開啟的 13.3%。

這個比例對一般使用情況而言沒有明顯異常。

不過要注意：螢幕關閉時間 24.7 小時中，仍包含 Wi-Fi、背景同步、推播及系統維護等活動，不等於手機完全睡眠。

### 2\. 待機耗電是否正常？

螢幕關閉平均：

23.1 \\text{ mAh/h}

若以 6000 mAh 電池作為計算基準：

23.1/6000 \\times100
=0.385\\%/h

也就是每小時約 0.39%。

這個數字不算特別漂亮，但也沒有嚴重待機漏電的直接證據。

值得注意的是：

* Light Idle：10 小時 19 分

* Full Idle：14 小時 4 分

* 最長 Full Idle：2 小時 51 分

這代表系統有進入較深層的閒置狀態，並不是整晚持續被應用程式阻止休眠。

我的評價：待機管理整體尚可，但 Wi-Fi 底層活動是目前最值得追查的地方。

### 二、最值得注意的問題：Wi-Fi 底層喚醒

這份數據中，我認為最值得研究的是這一組：

| Kernel Wake Lock  | 累積時間       |
| ----------------- | ---------- |
| hip4_wake_lock_tx | 7h 35m 54s |
| wlan_ma           | 2h 23m 44s |
| NETLINK           | 2m 9s      |
| wlan_mlme         | 27s        |
| wlan              | 14s        |

另外 Wakeup Reason：

| 喚醒原因                               | 累積時間       |
| ---------------------------------- | ---------- |
| Abort: hip4_wake_lock_tx + wlan_ma | 7h 22m 58s |
| Abort: wlan_ma                     | 1h 49m 31s |
| wlan_mbox_irq                      | 1h 9m 23s  |
| hip4_wake_lock_data                | 12m 34s    |
| hip4_wake_lock_tx                  | 8m 46s     |

需要進一步追蹤

這裡有一個很重要的技術細節：

Wake Lock 累積時間不等於 CPU 實際清醒時間，也不等於耗電時間。

例如：

* `hip4_wake_lock_tx` 可能涉及 Wi-Fi 傳輸相關的底層工作。

* `wlan_ma` 是 Wi-Fi 驅動相關的喚醒來源。

* `wlan_mbox_irq` 涉及 Wi-Fi / SoC 間的中斷或 mailbox 通訊。

這些名稱顯示 Wi-Fi 子系統活動頻繁，但無法直接證明 Wi-Fi 驅動故障。

### 為什麼我特別關注 hip4_wake_lock_tx？

因為它有：

* 93,806 次 Kernel Wake Lock。

* 累積 7 小時 35 分。

* 相關 Wakeup Reason 約 7 小時 22 分。

這個數字值得注意，但不能直接解讀成 CPU 被 Wi-Fi 喚醒了 7 小時。

尤其你的 Wi-Fi 統計：

* Wi-Fi 收到 371.14 MB。

* 傳送 235.61 MB。

* Rx 時間只有 9 分 19 秒。

* Tx 時間只有 62 ms。

* Wi-Fi Battery drain 只有 19.9 mAh。

這裡有一個值得研究的現象：

Wi-Fi 底層喚醒鎖累積時間很長，但 BatteryStats 估算的 Wi-Fi 耗電只有 19.9 mAh。

兩者並不矛盾，因為驅動層的喚醒鎖可能涉及等待、中斷、傳輸佇列及不同電源狀態，不能將時間直接換算成耗電量。

### 下一步應該怎麼查？

我建議不要先關閉 Wi-Fi，也不要直接限制 Google Play 服務。

先做一個對照測試：

* BatteryStats 重置。

* Wi-Fi 保持正常連線。

* 螢幕關閉 2 小時，不操作手機。

* 再擷取完整 BatteryStats。

* 比較 `hip4_wake_lock_tx`、`wlan_ma`、`wlan_mbox_irq` 的增加量。

最好再做一次相同條件的 Wi-Fi 關閉測試。

這樣才能比較 Wi-Fi 是否真的造成額外待機耗電，而不是只看到驅動程式活動頻繁。

### 三、電池容量：4500 mAh 與 6000 mAh 的矛盾

這是整份報告最需要小心解讀的部分。

### 容量資料對照

Estimated battery capacity

### 4500

mAh

Last learned capacity

### 6000

mAh

Rated capacity

### 5830

mAh

Typical capacity

### 6000

mAh

目前不能直接認定電池只剩 4500 mAh。

### 1\. 從 Battery History 反推容量

你的測試數據：

* 起始：80%，3600 mAh

* 結束：52%，2371 mAh

* 放電：1229 mAh

* 電量下降：28%

以電量百分比反推：

1229 \\div 0.28 = 4389\\text{ mAh}

這與 4500 mAh 相當接近。

另外，直接用兩個電量點計算：

3600 \\div 0.80 = 45002371 \\div 0.52 \\approx 4560

這三種計算結果都集中在約 4400～4560 mAh。

因此，這次 Battery History 的 charge counter 確實支持約 4500 mAh 的估算。

### 2\. 4500 mAh 是否代表電池老化？

如果以 6000 mAh 為基準：

4500 \\div 6000 \\times100=75\\%

如果以 5830 mAh 為基準：

4500 \\div 5830 \\times100\\approx77.2\\%

但這裡有一個重要限制：

BatteryStats 的 charge counter 是系統提供的電量估計，不是實驗室測得的實際滿充容量。

因此：

* 4500 mAh：本次電量數據支持的估算。

* 6000 mAh：系統學習容量或典型容量。

* 5830 mAh：報告採用的額定容量。

三者來源不同，不能直接互相替代。

我的判斷：4500 mAh 值得持續觀察，但目前不足以確診電池健康度只有 75%。

另外，你的摘要還有一個值得檢查的差異：

* Computed drain：1228 mAh

* Actual drain：1620～1680 mAh

* History 實際 charge counter 差值：1229 mAh

Computed drain 與 History 幾乎一致，但 Actual drain 高出約 32～37%。

需要確認 battery_extract 的 `actual drain` 定義，不能將 1620～1680 mAh 當成已證實的實際放電量。

### 四、App 耗電排名

這部分因為 App 名稱已經遮蔽，我只能按照 UID 分析，不能猜測是哪個 App。

先看系統整體估算：

| 項目           | 估算耗電     |
| ------------ | -------- |
| CPU          | 631 mAh  |
| 螢幕           | 384 mAh  |
| Idle         | 454 mAh  |
| Wakelock     | 206 mAh  |
| Wi-Fi        | 19.9 mAh |
| Mobile Radio | 28.3 mAh |

注意：這些項目可能存在模型分攤與重疊，不能直接加總成實際電池放電量。

### 值得注意的 UID

| UID     | 主要特徵                 | 我的判斷     |
| ------- | -------------------- | -------- |
| u0a1338 | CPU 49.9、螢幕 67.9     | 使用量較高    |
| u0a280  | CPU 23.5、螢幕 77.3     | 主要是前景使用  |
| u0a1204 | Camera 24.6、CPU 23   | 相機使用     |
| u0a1362 | Video 18、Audio 7.23  | 影音使用     |
| u0a203  | 背景 CPU 6.38、FGS 15.9 | 值得檢查背景工作 |
| u0a221  | Wakelock 1.31、4 分鐘   | 值得檢查同步工作 |

其中 u0a203 有幾個值得留意的項目：

* `CollectionLib-SigCollector`：1 分 12 秒。

* `NetworkLocationScanner`：26 秒。

* `IntentOp`：22 秒。

* `*gms_scheduler*`：8 秒。

* `GCM_WORK`：7 秒，399 次。

但這裡必須特別提醒：

`GCM_WORK` 發生 399 次，不代表它造成大量耗電。總時間只有約 7.8 秒。

同樣地，u0a203 的感測器累積時間達 21 小時 55 分，也不能解讀成 CPU 持續運作近 22 小時。感測器計時與 CPU 清醒時間不是同一回事。

### 系統 UID 0 更值得關注

UID 0：

* CPU：80.8 mAh

* Wakelock：200 mAh

* Wakelock 時間：10 小時 13 分

這是本次報告中很值得注意的數據。

但 UID 0 通常涉及核心或系統層級工作，並不能直接指定某個 App。

這也與前面 Wi-Fi Kernel Wake Lock 的現象相呼應。

### 五、Partial Wakelock 分析

你的 Total partial wakelock time：

### 18 分 39 秒

以 28 小時 29 分的測試時間來看，累積時間比例約：

18.66 \\div 1709.3 \\times100
\\approx1.09\\%

這個數字相當低。

### 主要背景喚醒來源

| Wake Lock                       | 累積時間  | 次數  |
| ------------------------------- | ----- | --- |
| PollJobService                  | 2m59s | 4   |
| deviceidle_maint                | 2m13s | 32  |
| ImsService                      | 1m52s | 15  |
| UID u0a221 Job                  | 1m50s | 36  |
| UID u0a221 Sync                 | 1m50s | 32  |
| CollectionLib-SigCollector      | 1m12s | 28  |
| Prevent Sleep by AssistantDelay | 43s   | 178 |
| AnyMotionDetector               | 30s   | 7   |
| NetworkLocationScanner          | 26s   | 16  |

我的看法：

* `PollJobService` 雖然時間最高，但只有 4 次，不足以認定為異常。

* `deviceidle_maint` 是系統 Doze 維護工作，不應直接當成 App 耗電。

* `ImsService` 屬於通訊服務，這種短時間活動可以是正常現象。

* u0a221 的 Job 和 Sync 各約 1 分 50 秒，值得追查是否為同一個同步工作造成。

* `Prevent Sleep by AssistantDelay` 178 次，但總共不到 44 秒，暫時不是主要問題。

整體來說，App 層級的 Partial Wakelock 並沒有顯示出非常嚴重的背景喚醒問題。

這與 Kernel Wakelock 的長時間累積形成對比。

### 六、Wi-Fi 與行動網路狀態

### Wi-Fi

| 項目         | 數據        |
| ---------- | --------- |
| Wi-Fi 收到資料 | 371.14 MB |
| Wi-Fi 傳送資料 | 235.61 MB |
| Wi-Fi Scan | 23.7 秒    |
| Wi-Fi Rx   | 9 分 19 秒  |
| Wi-Fi Tx   | 62 毫秒     |
| Wi-Fi 估算耗電 | 19.9 mAh  |

訊號品質：

* Great：41.5%

* Good：56.7%

* Moderate：1.8%

Wi-Fi 訊號良好

Wi-Fi 掃描時間只有約 24 秒，訊號也大部分時間良好。

所以目前沒有證據顯示這次待機耗電是因為 Wi-Fi 訊號太弱、手機不斷搜尋基地台或頻繁掃描網路。

但 `Connectivity changes: 988` 值得注意。

這可能涉及網路連線請求、狀態轉換或相關統計事件，不能直接解讀為 Wi-Fi 斷線重連 988 次。

### 行動網路

| 項目                     | 數據        |
| ---------------------- | --------- |
| Cellular Sleep         | 98.1%     |
| Cellular Rx            | 20 分 40 秒 |
| Cellular kernel active | 11 分 34 秒 |
| Cellular Idle          | 12 分 27 秒 |
| Mobile Radio 耗電        | 28.3 mAh  |

行動網路整體處於相當長時間的 Sleep 狀態。

目前沒有明顯證據顯示行動網路是主要耗電來源。

### 七、Battery History 的異常速率

這部分我特別提醒，因為很容易讓 AI 誤判。

你提供的最後幾筆資料：

| 電量  | Charge Counter | 時間      |
| --- | -------------- | ------- |
| 56% | 2547 mAh       | +27.60h |
| 55% | 2515 mAh       | +27.83h |
| 54% | 2470 mAh       | +28.08h |
| 53% | 2425 mAh       | +28.27h |
| 52% | 2371 mAh       | +28.46h |

其中出現：

* 600 mAh/h

* 479 mAh/h

* 299 mAh/h

* 239 mAh/h

這些瞬間耗電率看起來很驚人，但不能當成手機真的以這種速度持續耗電。

原因是：

* Charge Counter 每次變化約 4～5 mAh。

* 取樣間隔非常短，有些只有 0.01 小時。

* 電量計數器可能以離散數值更新。

* 取樣時間太短，會放大計算誤差。

應該看長時間區間的平均值，而不是每一筆瞬間速率。

這次 28.46 小時的整體平均：

1229 \\div 28.46 \\approx43.2\\text{ mAh/h}

這才是比較有意義的平均放電速率。

另外，`Time on battery` 是 28 小時 29 分，但 `uptime` 只有 14 小時 18 分。

這是因為 Android 的 realtime 與 uptime 計算方式不同，手機進入 Suspend 時 realtime 繼續增加，而 uptime 不會等比例增加。不能把兩者差異解讀成手機重新開機或統計資料遺失。

### 八、最終評估

我將這次測試的結果整理如下：

| 評估項目             | 判斷        | 證據強度      |
| ---------------- | --------- | --------- |
| 整體待機耗電           | 尚可        | 直接數據      |
| 螢幕關閉耗電           | 約 0.39%/h | 直接數據＋容量假設 |
| Doze 休眠          | 表現良好      | 直接數據      |
| Partial Wakelock | 沒有明顯異常    | 直接數據      |
| Wi-Fi 驅動活動       | 值得追蹤      | 直接數據      |
| 行動網路耗電           | 暫無明顯異常    | 直接數據      |
| App 背景耗電         | 尚未發現明確元凶  | 部分資料      |
| 電池實際健康度          | 尚不能確定     | 證據不足      |

### 我認為最重要的三個發現

第一：待機表現沒有明顯失控。

螢幕關閉 24 小時多，平均耗電約 23.1 mAh/h。手機也確實有進入 Full Idle，最長接近 3 小時。

第二：Wi-Fi 驅動層活動非常值得研究。

`hip4_wake_lock_tx` 和 `wlan_ma` 的累積時間相當長，但 Wi-Fi 模型估算耗電只有 19.9 mAh。

這是下一次測試最值得觀察的地方。

第三：電池容量可能只有約 4500 mAh，但還不能定論。

本次 History 的電量與 Charge Counter 相互吻合，這比單純看系統的 Learned Capacity 更有參考價值。不過還需要多次測試，排除電量計數器校準及估算誤差。

### 九、我建議你下一步做的測試

不要一次改很多設定，否則無法找出原因。

優先順序：

第一優先：確認 Wi-Fi 底層喚醒

最值得調查

* 重置 BatteryStats。

* 螢幕關閉 2 小時。

* 比較 `hip4_wake_lock_tx`、`wlan_ma`、`wlan_mbox_irq`。

* 再以 Wi-Fi 關閉狀態做相同測試。

第二優先：確認電池容量

* 在相近溫度及電量區間測試。

* 記錄電量百分比與 Charge Counter。

* 比較多次測試的容量估算是否穩定。

第三優先：追蹤背景 App

* 取得完整 UID 對照表。

* 找出 u0a203、u0a221、u0a77 對應的 App。

* 檢查它們的 Job、Sync、Sensor 與 Wakelock。

### 十、我還想確認一個重要問題

這份資料有一個資訊會影響後續判斷：

這 28 小時 29 分的測試期間，手機是否一直連接 Wi-Fi，而且 SIM 卡有插入並開啟行動網路？

因為如果是 Wi-Fi 與 SIM 同時開啟，我們就可以進一步比較 Wi-Fi 驅動喚醒與行動網路通訊活動的關係。

另外，如果你能提供這份摘要所對應的完整 `raw.txt`，我可以進一步檢查被省略的 146 筆耗電項目、295 筆 Partial Wakelock，以及完整 Wakeup Reason，避免只憑排名前幾名就錯過真正的背景耗電來源。


---


了解。那我修正前面的分析：目前能取得的原始資料就是這段 Estimated power use，不能再假設後面還有完整的 UID 耗電明細。

這也代表我們應該把分析重點放在這些全域統計數字，而不是繼續追查不存在的原始欄位。

### 1\. 這組數據最重要的問題

| 項目           | mAh  | 性質       |
| ------------ | ---- | -------- |
| Screen       | 384  | 螢幕估算     |
| CPU          | 631  | CPU 估算   |
| Idle         | 454  | 閒置估算     |
| Wakelock     | 206  | 喚醒鎖估算    |
| Wi-Fi        | 19.9 | Wi-Fi 估算 |
| Mobile Radio | 28.3 | 行動網路估算   |

其中最值得注意的是：

* CPU 631 mAh

* Idle 454 mAh

* Wakelock 206 mAh

這三項都比 Wi-Fi 的 19.9 mAh 高得多。

因此，不能因為 `hip4_wake_lock_tx` 累積 7 小時，就認定 Wi-Fi 是主要耗電元凶。

### 2\. 為什麼 Computed drain 與 Actual drain 不同？

這是另一個關鍵。

| 數據                        | mAh  |
| ------------------------- | ---- |
| Computed drain            | 1228 |
| Actual drain 下限           | 1620 |
| Actual drain 上限           | 1680 |
| History charge counter 差值 | 1229 |

Computed drain 與 History 幾乎完全吻合。

但 Actual drain 高出約 392～452 mAh。

這表示 Android 的耗電模型與 Actual drain 使用的計算基礎並不一致。

目前不能判定哪個才是實際電池消耗量，也不能將兩者相加。

### 3\. 還有一個值得注意的數字

原始紀錄：

```text
Amount discharged while screen on: 15
Amount discharged while screen off: 13

Amount discharged permil while screen on: 153
Amount discharged permil while screen off: 118
```

這裡的 permil 是千分比。

換算：

* 螢幕開啟：15.3%

* 螢幕關閉：11.8%

這是 BatteryStats 的放電比例統計，不是每小時耗電率。

與前面 657 mAh、572 mAh 的估算模型也不是同一種統計口徑，不能混用。

### 4\. 我會如何修正這次結論？

目前最可靠的判斷：

* Battery History 的 1229 mAh 放電量可信度較高，但仍受電量計數器精度影響。

* Computed drain 1228 mAh 與 History 高度吻合。

* CPU 是耗電模型中最大的單一項目。

* Wi-Fi 的模型耗電並不高，雖然底層喚醒活動頻繁。

* 4500 mAh 是本次 History 推算的容量，不是已經確認的電池實際容量。

* Actual drain 1620～1680 mAh 的計算方式尚未釐清。

特別提醒：我前面提到的 Wi-Fi 是最值得追查的底層活動，不等於它是最主要的電池耗電來源。這兩件事必須分開。

以後分析這類 M14 數據，我會將「耗電量」與「喚醒活動」分成兩個獨立評估項目，避免把 Kernel Wakelock 時間直接當成電池消耗。


---

這份 v1.3.1 報告很有價值，因為它不只是重新列出 BatteryStats 數字，還加入了 電量百分比、charge counter、設定檔容量與功耗模型之間的單位一致性檢查。

我先說結論：報告的整體方向比單純把 1229 mAh 當成真實耗電、把 6000 mAh 當成電池實際容量更嚴謹；但其中仍有幾處推論寫得太肯定，尤其是「Discharge 是量測值」、Doze 耗電分項，以及 wakeup reason 的時間占比。 另外，這份報告揭露了一個重要問題：同一份資料中的 mAh 並非全部使用相同的容量基準。

### 一、最重要的問題：4500、6000 與 1229 mAh

報告中的數字可以整理成：

| 項目                | 數值         | 我的判讀               |
| ----------------- | ---------- | ------------------ |
| BatteryStats 估計容量 | 4500 mAh   | 系統估計值，未必是實測容量      |
| Learned capacity  | 6000 mAh   | 學習容量，與 4500 不一致    |
| Rated capacity    | 5830 mAh   | 電池設定檔參考值           |
| Typical capacity  | 6000 mAh   | 設定檔參考值             |
| Charge counter 起點 | 3600 mAh   | 以 80% 對應 4500 mAh  |
| Charge counter 終點 | 2371.5 mAh | 以 52% 對應約 4561 mAh |
| History 下降量       | 1229 mAh   | 與 counter 差值吻合     |

這裡有一個值得注意的細節：

* 起點：3600 ÷ 80% = 4500 mAh

* 終點：2371.5 ÷ 52% ≈ 4561 mAh

兩個點都落在約 4500 mAh 的量級，支持這個 counter 很可能是以約 4500 mAh 的固定換算基準呈現。

但這只能支持「counter 的數值尺度與 4500 mAh 相符」，不能證明電池真實滿充容量就是 4500 mAh。

同樣地，不能因為 Learned capacity 是 6000 mAh，就判定電池實際容量是 6000 mAh。

### 二、報告中有一個推論需要修正：Discharge 不一定已被證明是「量測值」

報告寫道：

> Discharge 與 charge counter 下降量一致（差 +0 mAh）：Discharge 是量測值。

前半句有根據，後半句推論過頭。

這兩個數字確實吻合：

* History：3600 − 2371 ≈ 1229 mAh

* Discharge：1229 mAh

* 功耗模型 Computed drain：1228 mAh

這表示三個統計結果在數值上高度一致。但數值一致不等於三者都是獨立測量，更不能證明 Discharge 一定是獨立的物理量測值。它們可能使用相同的電量計數來源，或使用互相依賴的換算與分攤方式。

我會把報告這句改成：

> Discharge、Battery History charge counter 下降量及 Computed drain 三者相差僅 1 mAh，顯示它們在本次統計中高度一致；但因資料來源可能共用或互相依賴，不能據此證明 Discharge 是獨立實測值，也不能單獨證明功耗模型準確。

### 1620–1680 mAh 的解釋

這份報告已經正確指出，1620–1680 mAh 是用 6000 mAh 設定檔容量乘上 27–28% 電量級距換算而來。

因此：

* 1229 mAh：以約 4500 mAh 的 counter 尺度呈現。

* 1620–1680 mAh：以 6000 mAh 設定檔尺度換算。

兩者比例約為 1.33 倍，正好接近 6000 ÷ 4500。

所以這裡不是能直接判斷「電池實際耗電多出 400 mAh」，而是兩套容量基準不同，不能直接比較絕對 mAh。

報告提出需要含充電段的 `battery.txt` 來驗證，這是合理方向。不過還要注意：即使有充電段，也要確認充電前後的電量計數、充電電流、充入電量及電量百分比變化是否能建立一致的換算關係；單純看到充電百分比上升，仍不能直接當成精確的實際充入 mAh。

### 三、亮屏與熄屏耗電率：可以參考，但不是實驗室實測值

| 指標             | 亮屏          | 熄屏         |
| -------------- | ----------- | ---------- |
| 分攤放電量          | 657 mAh     | 572 mAh    |
| 時間             | 3.78 小時     | 24.71 小時   |
| 平均耗電率          | 173.7 mAh/h | 23.2 mAh/h |
| 以 4500 mAh 為基準 | 3.86%/h     | 0.51%/h    |

這組數字適合用來觀察本次使用情境下的亮屏、熄屏差異。亮屏平均耗電率約為熄屏的 7.5 倍。

但要注意兩點：

* 657 與 572 mAh 是 BatteryStats 的分類分攤值，不應直接視為外部電流表測得的實際耗電。

* 以 4500 mAh 換算的 `%/h` 是較適合跨次比較的統一尺度，但仍受 counter 換算方式及統計分類影響。

熄屏 0.51%/h 是這次測試最值得保留的指標之一。 它比單看某個 wakelock 累積幾小時更適合拿來比較不同測試的待機表現。

不過，這次測試的熄屏期間 CPU uptime 為 10.53 小時，占熄屏時間 42.6%。這表示系統在熄屏期間有相當多的 CPU 運作時間，值得追蹤；但不能直接解讀成手機有 42.6% 的時間完全沒有進入睡眠，也不能據此認定某個 App 在背景持續執行。

### 四、我認為報告最需要修正的地方：Doze 耗電

報告寫：

* Light doze：302 mAh

* Deep doze：225 mAh

* 合計：527 mAh

這裡有一個明顯的資料一致性問題。

同一份摘要的整體資料又寫：

* Doze discharge：0

* 元件耗電中的 Idle：454 mAh

* Light idling：10.32 小時

* Full idling：14.07 小時

這幾個數字不能直接視為同一種統計。

尤其是 Light doze 302 mAh + Deep doze 225 mAh = 527 mAh，與 `Doze discharge = 0` 不一致。也不能只因為手機在 light/full idle 狀態，就把該狀態下的全部放電分配給 Doze。

我會將這一節標為：

需要核對原始欄位

在確認 302、225 mAh 的計算來源之前，不應向使用者宣稱「淺睡與深睡總共耗電 527 mAh」。

較可靠的表述是：手機本次累積 light/full idle 時間很長，但目前資料不足以確認各自的真實耗電量。

### 五、Wi-Fi：底層活動很多，但目前仍不能判定它是主要耗電元凶

這份報告的 Wi-Fi 數據相當值得注意：

| 項目            | 數值               |
| ------------- | ---------------- |
| Kernel active | 23.51 小時         |
| 控制器睡眠         | 85.7%            |
| 控制器閒置         | 13.8%            |
| 控制器接收         | 0.5%             |
| 掃描時間          | 23.7 秒           |
| Wi-Fi 驅動回報耗電  | 19.9 mAh         |
| 收／送資料量        | 371.14／235.61 MB |

這裡最重要的是分清楚兩件事：

A. Wi-Fi 底層活動頻繁

* `hip4_wake_lock_tx`：455.9 分鐘、93,806 次。

* `wlan_ma`：143.7 分鐘、39,164 次。

* `wlan`：163,069 次，但累積時間只有 14.6 秒。

這表示 Wi-Fi 驅動／韌體相關的喚醒活動確實頻繁。尤其 `hip4_wake_lock_tx` 和 `wlan_ma`，值得列入後續觀察。

B. Wi-Fi 耗電量

驅動回報的 Wi-Fi 耗電只有 19.9 mAh，約占本次 Discharge 的 1.6%。

因此，不能因為 `hip4_wake_lock_tx` 累積 455.9 分鐘，就說 Wi-Fi 消耗了大量電量。Kernel wakelock 的累積時間不等於 CPU 實際清醒時間，更不等於硬體耗電時間。

另外，Kernel active 23.51 小時與控制器睡眠 85.7% 看起來矛盾，其實不一定。它們屬於不同層次的統計，不能直接拿來互相抵銷或推算。

### Wakeup reason 的時間也要小心解讀

報告的前三項包括：

* `hip4_wake_lock_tx wlan_ma`：443 分鐘。

* `wlan_ma`：109.5 分鐘。

* `goodix_fp_irq`：102.1 分鐘、10 次。

這些時間不能當成「該硬體讓 CPU 持續清醒了這麼久」。依報告自己的註解，它們是喚醒後到再次睡眠的牆上時間，可能包含後續亮屏操作。

特別是 `goodix_fp_irq`，雖然累積 102.1 分鐘，但只有 10 次，可能有部分時間包含指紋喚醒後的正常使用。不能把它解讀為指紋感測器持續耗電 102 分鐘。

因此，我會將這一節的結論寫成：

> Wi-Fi 驅動相關喚醒活動頻繁，是本次值得追蹤的系統行為；但 Wi-Fi 驅動耗電估算僅 19.9 mAh，現有證據不足以認定 Wi-Fi 是本次待機耗電的主要來源。

### 六、UID 耗電排名：這次終於能看到較有用的 App 分攤線索

這份 v1.3.1 比前一版摘要多列出了 UID Top 20，這是很有用的進步。

| 排名  | UID     | 估算耗電      | 主要分項                   |
| --- | ------- | --------- | ---------------------- |
| 1   | u0a1338 | 121.0 mAh | 螢幕 67.9、CPU 49.9       |
| 2   | u0a280  | 101.0 mAh | 螢幕 77.3、CPU 23.5       |
| 3   | u0a1204 | 78.7 mAh  | 相機 24.6、CPU 23、螢幕 22.1 |
| 4   | u0a1362 | 77.0 mAh  | 螢幕 36.2、影片 18、CPU 12.9 |
| 5   | u0a1348 | 64.9 mAh  | 螢幕 38.6、CPU 26.1       |
| 6   | u0a205  | 57.5 mAh  | 螢幕 34.9、CPU 19.5       |
| 7   | u0a288  | 47.1 mAh  | 螢幕 34.8、CPU 11.3       |
| 8   | u0a1330 | 40.7 mAh  | 螢幕 24.6、CPU 16.1       |
| 9   | u0a203  | 30.0 mAh  | CPU 22.3、感測器 3.52      |

這裡我會特別提醒：

* `u0a1338`、`u0a280` 排名高，主要是螢幕與 CPU 分攤，不代表它們一定在熄屏時大量耗電。

* `u0a1204` 有相機耗電分攤，較可能與實際使用相機的情境有關，但仍不能只靠 UID 推斷是哪個 App。

* `u0a203` 雖然出現在 Partial Wake Lock 排名中，但其 wakelock 分攤只有 1.04 mAh，不能把它當成本次主要背景耗電元凶。

目前這份報告沒有列出 UID 對應的 package name，所以還不能把 `u0a1338` 直接說成某個 App。

重要：UID 耗電是模型估算，不是 App 電池實測值。 特別是螢幕、CPU 的分攤，不能直接用來判定背景耗電。

### 七、元件耗電排名：不能把 631 mAh 的 CPU 當成 CPU 真正獨立消耗量

| 元件           | 模型估算     | 報告中的比例 |
| ------------ | -------- | ------ |
| CPU          | 631 mAh  | 51.3%  |
| Idle         | 454 mAh  | 36.9%  |
| Screen       | 384 mAh  | 31.2%  |
| Wakelock     | 206 mAh  | 16.8%  |
| Sensors      | 31.1 mAh | 2.5%   |
| Mobile radio | 28.3 mAh | 2.3%   |
| Wi-Fi        | 19.9 mAh | 1.6%   |

這些分項加起來是 1810 mAh，已經超過 Discharge 1229 mAh。

所以報告自己註明「分類重疊，不可直接加總」是正確的。

我會再補充一個容易誤解的地方：

* CPU 631 mAh 不等於 CPU 獨立實際耗電。

* Idle 454 mAh 不等於手機在閒置時漏掉 454 mAh。

* Wakelock 206 mAh 不等於所有 wakelock 真正造成 206 mAh 的額外耗電。

這些是系統功耗模型對不同元件或活動的估算分攤，可能存在重疊。

因此，這份報告的元件排名只能用來看模型認為哪些類別較突出，不能拿來直接找出真正的耗電元凶。

### 八、電池健康與保護設定：目前不能據此判斷健康度

報告列出：

* `BSOH=100`

* `ASOC=100`

* `FirstUseDate=20241008`

* `cycle_count=0`

* `mProtectBatteryMode=1`

* `mFullCapacityEnable=false`

* `BATTERY_CHANGED protection=0`

* `settings.protect_battery=1`

這些資料有參考價值，但不能直接得出「電池健康度 100%」或「目前正在 80% 保護充電」的結論。

尤其 `cycle_count=0` 可能是未回報，不代表實際沒有充電循環。

保護設定的多個欄位也不完全一致，而且有些是設定值或歷史值，不是即時狀態。報告把它們標示為「不能單獨代表目前狀態」是正確的。

另外，`current_avg` 只有 20 筆取樣，中位數 45 mA，不能用這 20 筆推算 28.49 小時的平均耗電率。

### 九、v1.3.1 報告的整體評分

| 分析項目                    | 我的評價 |
| ----------------------- | ---- |
| 裝置與統計時間窗                |      |
| 4500／6000 容量差異          |      |
| Counter 與 Discharge 一致性 |      |
| 宣稱 Discharge 是量測值       |      |
| 亮屏／熄屏耗電率                |      |
| Light／Deep doze 耗電      |      |
| Wi-Fi kernel wakelock   |      |
| Wakeup reason 時間        |      |
| UID 耗電排名                |      |
| 元件耗電排名                  |      |
| 電池健康度                   |      |

### 十、對這台 M14 本次測試的最終判斷

我會把結論分成三種證據等級：

直接數據支持

* 本次統計時間約 28.49 小時。

* 螢幕關閉約 24.71 小時，亮屏約 3.78 小時。

* History counter 下降約 1229 mAh。

* Partial wakelock 累計約 18.7 分鐘，沒有顯示出長時間 Partial Wake Lock 的明顯異常。

* Wi-Fi 驅動回報耗電約 19.9 mAh。

* Wi-Fi 相關 kernel wakelock 活動頻繁。

合理推論，但尚未證實

* Counter 的固定換算尺度約為 4500 mAh。

* 熄屏期間 CPU 運作時間偏長，值得追蹤其活動來源。

* Wi-Fi 底層活動可能是熄屏期間系統活動的一部分，但目前無法證明它造成明顯額外耗電。

* CPU 是功耗模型中最大的分項，但不能將 631 mAh 當成 CPU 的獨立實測耗電。

目前不能判定

* 電池真實滿充容量究竟是 4500、5830 還是 6000 mAh。

* 電池是否已經老化。

* Light／Deep doze 是否真的分別耗電 302／225 mAh。

* Wi-Fi 是否為待機耗電的主要原因。

* 哪一個具體 App 是背景耗電元凶。

### 我最建議修改 v1.3.1 的三個地方

* 修正 Doze 耗電的來源與判定：如果 `Doze discharge=0`，就不要同時把 Light／Deep doze 的估算 mAh 當成已確認的 Doze 放電量；應標示計算來源及不一致警告。

* 修正 Discharge 的證據描述：將「Discharge 是量測值」改成「與 History counter 下降量高度一致，但無法證明是獨立實測」。

* 修正 Wakeup reason 的欄位名稱：不要使用容易讓人誤以為是 CPU 清醒時間的「占總 CPU uptime」；可改成「喚醒後至再次睡眠的累計時間／CPU uptime」，並註明可能重疊、包含亮屏使用。

我的總結： v1.3.1 已經比單純列出 BatteryStats 排名更有分析價值，尤其是容量基準與 UID 分攤。但它目前仍有一個重要缺陷：部分模型估算被轉述成了實際耗電。只要修正上述三處，就能大幅降低使用者被錯誤數字誤導的風險。

下一步最值得做的是修改報告產生器的判讀規則，而不是再增加更多排行榜。


---

這份資料值得看，而且比單純看 Partial Wakelock 更能回答一個問題：哪些 App 在背景被 Android JobScheduler 安排工作、執行多久，以及是否有工作持續未結束。

先講結論：

目前看不出有哪個 App 因 JobScheduler 長時間執行而成為明顯的待機耗電元凶。 比較值得注意的是 Samsung Cloud 同步、Samsung Apps、Gmail，以及最後一筆尚未結束的 Gmail 工作。不過，這些紀錄反映的是工作排程活動，不是直接的耗電量。

### 一、Job history：最近真正執行的工作

這一區只有 3 筆符合「至少 10 秒」的紀錄。

| 工作                                  | 執行時間   | 結果               |
| ----------------------------------- | ------ | ---------------- |
| Samsung Browser Beta / S Cloud Sync | 60.1 秒 | 正常呼叫 jobFinished |
| Gmail email provider                | 11.7 秒 | 正常呼叫 jobFinished |
| Gmail email provider                | 尚未結束   | 目前只看到開始紀錄        |

### 1\. Samsung Browser Beta / S Cloud Sync

```text
60.1 秒
@SyncManager@com.sec.android.app.sbrowser.beta.scloudsync/com.osp.app.signin:android
app called jobFinished
```

這表示一個與 Samsung Browser Beta、Samsung Cloud 同步相關的工作執行約 60 秒，最後由 App 呼叫 `jobFinished()`。

這是正常的工作結束方式，不能單憑 60 秒判斷它異常。

但值得注意的是：它與下面 Quota Saved sessions 中的 Samsung Cloud 60.1 秒紀錄時間接近，可能是同一次或同一批工作活動，不能直接當成兩次耗電。

### 2\. Gmail 工作

```text
11.7 秒
com.google.android.gm.email.provider
```

Gmail 的郵件同步工作執行 11.7 秒後正常結束。

另外還有一筆：

```text
未結束
8.8 秒前開始
```

這表示擷取紀錄時還沒有看到 STOP，不代表它已經卡住。

可能情況包括：

* 工作仍在正常執行。

* 工作尚未完成，稍後才結束。

* 擷取時剛好落在工作開始與結束之間。

* STOP 紀錄未被這段資料收錄。

8.8 秒尚不足以判定 Gmail 工作異常。

### 二、Quota 的 Saved sessions：不是 App 耗電排行榜

這一區容易被誤讀。它主要呈現 Android JobScheduler 的背景工作配額活動紀錄，觀察哪些套件使用了多少背景工作時間。

其中：

* `REG`：一般排程工作（Regular Job）。

* `EJ`：加速工作（Expedited Job）。

* `<0>`：Android 使用者 0 的工作。

* `<10>`：Android 使用者 10 的工作，可能是另一個使用者設定檔或工作設定檔。

* `3 個 bg job`：該 session 涉及的背景工作數量，不代表 3 個工作同時執行。

### 值得注意的紀錄

| 套件             | 類型  | Session 時間 | 涉及工作 |
| -------------- | --- | ---------- | ---- |
| Samsung Apps   | REG | 2.4 分鐘     | 3 個  |
| Samsung Apps   | REG | 60.2 秒     | 1 個  |
| Samsung Cloud  | REG | 60.1 秒     | 1 個  |
| Google Play 商店 | REG | 29.2 秒     | 5 個  |
| Google Play 商店 | EJ  | 17.4 秒     | 2 個  |
| Samsung 裝置安全   | REG | 16.9 秒     | 3 個  |
| Gmail          | REG | 15.4 秒     | 1 個  |

這些時間代表 JobScheduler 的 session／配額活動時間，不是 CPU 連續滿載時間，也不是 wakelock 持有時間，更不是耗電量。

例如 Samsung Apps 的 2.4 分鐘，不能直接解讀成手機有 2.4 分鐘一直被它喚醒。

另外，`elapsed 1421269070→1421416010` 這種數字是 elapsed realtime 時間基準，不是一般日期時間。它主要用來定位 session 的起訖，不能直接拿數字當成 Unix 時間戳。

### 三、Quota 套件彙總：這一區最適合看長期背景工作頻率

這區涵蓋約 1439 分鐘，接近 24 小時，而且不受前面「至少 10 秒」篩選影響。

依累計 session 執行時間排序

| 套件               | 累計時間   | Session | BG jobs | 單次最長   |
| ---------------- | ------ | ------- | ------- | ------ |
| Gmail            | 7.6 分鐘 | 63      | 105     | 15.4 秒 |
| Samsung Apps     | 4.4 分鐘 | 7       | 9       | 2.4 分鐘 |
| Samsung Cloud    | 78.9 秒 | 13      | 18      | 60.1 秒 |
| Google Play 商店   | 78.7 秒 | 25      | 38      | 29.2 秒 |
| Google 搜尋        | 40.8 秒 | 62      | 103     | 5.8 秒  |
| Google 訊息        | 39.5 秒 | 105     | 131     | 3.0 秒  |
| LINE             | 32.1 秒 | 13      | 27      | 6.6 秒  |
| Samsung 系統服務 SCS | 20.9 秒 | 23      | 25      | 4.7 秒  |

### 1\. Gmail：次數多，但單次短

Gmail 有：

* 63 次 session

* 105 個背景工作

* 累計 7.6 分鐘

* 單次最長 15.4 秒

這代表 Gmail 確實有頻繁的背景工作，但大多數工作時間很短。

如果把 7.6 分鐘除以約 24 小時，平均每小時約 19 秒的累計 session 時間。這個數字不能當作 CPU 每小時運作 19 秒的精確值，但足以說明：工作次數不少，總時間卻不長。

結合之前 BatteryStats 中 Gmail 相關的 Partial Wakelock 累計約 1.8 分鐘、UID u0a221 總估算耗電約 8.8 mAh，現有資料沒有顯示 Gmail 是主要待機耗電元凶。

### 2\. Samsung Apps：單次工作最值得注意

Samsung Apps 累計 4.4 分鐘，其中單次最長 2.4 分鐘。

這是目前列表中最長的單次 session。

但它只有 7 次 session、9 個背景工作，因此比較像少數較長的工作，而不是大量頻繁喚醒。

值得觀察，但還不能稱為異常。

### 3\. Samsung Cloud：有週期性同步活動

13 次 session、18 個背景工作，累計 78.9 秒，單次最長 60.1 秒。

這種情況可能與同步資料、帳戶服務或雲端工作有關。

如果你平常沒有使用 Samsung Cloud 同步，可以把它列入後續觀察；但僅憑這些資料，沒有必要直接停用服務。

### 4\. Google Play 商店：一般工作與加速工作都有

* REG：78.7 秒。

* EJ：21.9 秒。

* 合計約 100.6 秒。

這是兩種工作類型的累計時間，並非代表 Play 商店持續執行約 100 秒。

目前數值不突出。

### 5\. LINE：沒有顯示大量或長時間的 Job 工作

LINE：

* 13 次 session

* 27 個背景工作

* 累計 32.1 秒

* 單次最長 6.6 秒

這表示本次 JobScheduler 紀錄中，LINE 的工作時間不長。

但這不能證明 LINE 的 FCM 推播、網路連線或鎖屏來電通知一定正常；JobScheduler 只是 Android 背景工作的其中一種機制，不能涵蓋所有推播活動。

### 四、這份資料與前面的 BatteryStats 如何交叉判讀？

我會把它們分成三種不同問題：

| 資料來源               | 能回答的問題            | 不能直接回答的問題    |
| ------------------ | ----------------- | ------------ |
| Job history        | 哪些工作開始、結束、執行多久    | 實際耗電多少       |
| Quota sessions     | 哪些 App 頻繁使用背景工作配額 | CPU 是否持續清醒   |
| Partial Wakelock   | App 持有 CPU 喚醒鎖多久  | 單靠時間判定耗電多少   |
| UID power estimate | 系統估算各 UID 的耗電分攤   | App 真正的物理耗電量 |

例如，如果某個 App 同時出現：

* Quota session 很頻繁。

* Job history 經常出現長時間工作。

* Partial Wakelock 也很長。

* UID CPU 耗電估算偏高。

* 息屏測試期間耗電率也明顯升高。

這樣才比較有理由懷疑它是背景耗電來源。

反過來，如果只有 Job 次數多，但每次只有幾秒、Partial Wakelock 很短，就不應該只因為工作次數多而認定它耗電。

### 五、這份報告我會怎麼下結論？

目前沒有明顯異常證據

* Gmail 工作頻率較高，但單次執行短，累計時間不算長。

* Samsung Apps 有一次 2.4 分鐘的較長工作，值得留意，但沒有證據顯示持續異常。

* Samsung Cloud 有同步活動，但總時間約 79 秒。

* Google Play 商店的工作活動量不突出。

* LINE 的 Job 工作總時間只有 32.1 秒，沒有顯示長時間 Job 執行問題。

* Gmail 最後一筆 8.8 秒尚未結束，不足以認定工作卡住。

目前最重要的結論：這份資料沒有指出明確的背景耗電元凶。 它比較像是一份背景工作活動清單，而不是耗電診斷結果。

### 六、我建議報告產生器再增加三個分析功能

* Job 與 Partial Wakelock 關聯：依時間區間比對同一 UID 的 Job 執行與 Partial Wakelock，避免把不同時間的累計數字當成同一事件。

* 未結束 Job 追蹤：只將超過合理時間仍未結束的工作標示為可疑，並保留「可能只是擷取時尚未結束」的說明。

* 按套件合併不同使用者：例如 `u0a203` 和 `u10a203` 分開列出，同時提供合併總覽，避免工作設定檔或 Secure Folder 造成重複判讀。

我尤其建議第一項：把 Job 開始、Job 結束、Partial Wakelock 開始／結束、螢幕狀態及 Wi-Fi 活動放在同一條時間線上。

這樣才有機會回答你真正關心的問題：手機息屏後，究竟是哪個背景工作觸發活動、持續多久，以及它是否伴隨 CPU 喚醒。



---


處理時間為 45s

這份資料比前面的 BatteryStats 摘要更接近手機電池管理服務的底層狀態。它最有價值的地方是：可以同時觀察當下電池狀態、電量計數器、電流、溫度、三星電池保護設定，以及實際插拔電源的時間紀錄。

先講我的整體判斷：

* 擷取當下手機確實正在放電，電池溫度約 30.5°C，電壓 3.872V。

* Charge counter 與電量百分比仍然呈現約 4500 mAh 的換算尺度，與前面那份報告的觀察一致。

* 三星的電池保護欄位顯示設定值為 80%，但不能單靠這份快照認定擷取當下保護功能正在介入。

* `BSOH=100`、`ASOC=100` 是系統回報的健康相關指標，不等於實測電池容量仍有 100%。

* 這份資料有一段很有用的連續電量紀錄，可以進一步估算特定時段的平均放電速度。

### 一、擷取當下的電池狀態

目前電量

### 52%

Charge counter

### 2371.5

mAh

電池電壓

### 3.872 V

目前電流

### -132 mA

正在放電

電池溫度

### 30.5°C

電源狀態

未連接充電器

Battery status

3：Discharging

Battery health

2：Good

電池是否存在

是

這些欄位的意思：

| 欄位                      | 解讀                   |
| ----------------------- | -------------------- |
| AC powered: false       | 沒有 AC 電源             |
| USB powered: false      | 沒有 USB 供電            |
| Wireless powered: false | 沒有無線充電               |
| status: 3               | 正在放電                 |
| health: 2               | Android 回報健康狀態為 Good |
| voltage: 3872           | 3872 mV              |
| temperature: 305        | 30.5°C               |
| current now: -132       | 當下電流約 -132 mA        |

這個快照沒有顯示過熱、低電壓或正在充電的異常。 不過，單一時間點只能說明擷取當下的狀態，不能代表整段測試期間。

`LED Charging: true` 和 `LED Low Battery: true` 看起來與其他欄位不一致。這兩個是三星內部服務的 LED 狀態欄位，不能直接當成實際正在充電或低電量的證據；目前應以 `AC/USB/Wireless powered`、`status` 和 `level` 為準。

### 二、Charge counter：再次支持約 4500 mAh 的換算尺度

這次的數字很有參考價值：

```text
level: 52
Charge counter: 2371500
```

Samsung 這裡的 counter 單位是 μAh，因此：

2371500\\div1000=2371.5\\text{ mAh}

以電量百分比反推：

2371.5\\div0.52\\approx4561\\text{ mAh}

但要注意，Android 的 `level` 是整數百分比，並非精確到小數點，所以 4561 mAh 只是用顯示的 52% 反推的結果。

前面你提供的資料還有：

* 80% 時：3600 mAh

* 52% 時：2371.5 mAh

這些數字支持 counter 使用約 4500 mAh 的固定換算尺度。

我的判斷：這份資料進一步支持「Battery Service 的 charge counter 不是直接使用 6000 mAh 學習容量換算」這個推論。

但它仍不能證明電池實際滿充容量是 4500 mAh。要判斷真實容量，還需要受控的完整充放電測試或可靠的容量測量。

### 三、電流紀錄：不要把單筆電流當成平均耗電

你提供的電流資料有兩種：

* `current now: -132`：擷取當下的電流。

* `current_avg: -45、-1297、-155...`：各次 BatteryChanged 事件所回報的平均電流欄位。

負數代表放電方向。

比較值得注意的是：

```text
17:34:21  current_avg: -1297
17:35:19  current_avg: -155
```

`-1297 mA` 看起來很高，但它只是一筆取樣，不能解讀成手機連續 20 分鐘都以 1297 mA 放電。

我們可以用前後兩筆 counter 交叉檢查：

| 時間區間                | Counter 變化 | 時間     | 區間平均放電      |
| ------------------- | ---------- | ------ | ----------- |
| 17:14:47 → 17:34:21 | 36 mAh     | 19分35秒 | 約 110 mAh/h |
| 17:34:21 → 17:35:19 | 4.5 mAh    | 57秒    | 約 283 mAh/h |
| 17:35:19 → 17:48:14 | 36 mAh     | 12分56秒 | 約 167 mAh/h |

這裡也要注意：counter 以 4.5 mAh 為一個更新級距，短時間內只要多跳一格，換算出來的 mAh/h 就會突然變大。

因此，57 秒的 283 mAh/h 不適合當成真正的持續耗電率。

### 比較有意義的長時間區間

從 11 月 30 日 16:56:16 到 21:57:17：

* Counter：2781 → 2385 mAh

* 下降：396 mAh

* 經過：約 5 小時 1 分鐘

* 平均：約 79 mAh/h

若使用最後快照的 2371.5 mAh，計算至約 22:03：

* 下降：409.5 mAh

* 經過：約 5 小時 7 分鐘

* 平均：約 80 mAh/h

這個區間的平均放電速度高於前面整份 BatteryStats 的 43.2 mAh/h。

但這不代表手機突然異常耗電，因為兩者統計時間窗不同，而且這 5 小時內包含多少亮屏、使用 App、相機或其他活動，目前沒有足夠資料。

比較合理的解讀是：這 5 小時的整體放電速度較高，值得搭配當時的螢幕使用紀錄判斷，而不是直接歸咎於背景耗電。

### 四、溫度紀錄：目前看起來正常，但有逐漸升高

從 BatteryChanged 記錄：

| 時間    | 電池溫度   |
| ----- | ------ |
| 16:56 | 24.4°C |
| 17:34 | 23.6°C |
| 18:28 | 22.2°C |
| 19:37 | 22.2°C |
| 20:30 | 25.6°C |
| 21:22 | 25.7°C |
| 21:36 | 28.6°C |
| 21:49 | 29.9°C |
| 21:57 | 30.9°C |
| 最後快照  | 30.5°C |

溫度後段逐漸升高，但最高只有約 31°C，沒有顯示明顯過熱。

另外：

```text
mSavedBatteryMaxTemp: 416
mSavedBatteryMaxCurrent: 3727
```

通常可分別理解為歷史保存的最高電池溫度約 41.6°C，以及最高電流約 3727 mA。

這兩個是歷史最大值，不是目前溫度或目前電流，也沒有附上發生時間，因此不能據此認定這次測試曾經過熱。

### 五、三星電池保護：設定值與目前狀態要分開

這段很重要：

```text
SEC_FEATURE_BATTERY_FULL_CAPACITY: true
mFullCapacityEnable: false

mProtectBatteryMode: 1
mProtectionThreshold: 80
mMaximumProtectionThreshold: 80

mLtcHighThreshold: 95
mLtcHighSocDuration: 10080
mLtcReleaseThreshold: 75

[Not Battery Adaptive Protect Mode]
```

可以這樣解讀：

| 欄位                                     | 意義                           |
| -------------------------------------- | ---------------------------- |
| SEC_FEATURE_BATTERY_FULL_CAPACITY=true | 韌體具備相關電池容量功能                 |
| mFullCapacityEnable=false              | 該功能目前沒有啟用                    |
| mProtectBatteryMode=1                  | 電池保護模式的內部模式值                 |
| mProtectionThreshold=80                | 保護門檻設定為 80%                  |
| mMaximumProtectionThreshold=80         | 最大保護門檻為 80%                  |
| mLtcHighThreshold=95                   | LTC 相關高電量門檻                  |
| mLtcHighSocDuration=10080              | 10080 分鐘，即 7 天               |
| mLtcReleaseThreshold=75                | LTC 相關解除門檻                   |
| Not Battery Adaptive Protect Mode      | 此次回報不是 Adaptive Protect Mode |

這裡有一個容易混淆的地方：

`mProtectBatteryMode=1` 不代表手機當下正在充電，也不代表目前電池正被限制在 80%。

因為同時還有：

```text
AC powered: false
status: 3
protection: 0
```

也就是擷取當下沒有接電，正在放電，而且 BatteryChanged 回報的 protection 為 0。

我會將結論寫成：

手機保護門檻設定為 80%，但這份快照不能證明擷取當下保護功能正在介入。

### 歷史上是否真的有 80% 保護行為？

你提供的 EventLog 有：

```text
11-18 19:35:29 85 => 80
11-18 19:35:29 80 => 80
```

這確實值得注意，因為它與 80% 保護門檻相符。

但這兩筆紀錄本身還不足以證明是保護功能主動截斷充電，也可能涉及電量狀態更新或其他三星內部處理。

另外，11 月 29 日：

```text
14:50 ACTION_POWER_CONNECTED
17:33 ACTION_POWER_DISCONNECTED
```

插電約 2 小時 43 分鐘，之後拔除。這與前面 BatteryStats 從 80% 開始計算的紀錄時間相接近。

### 六、電池健康相關欄位

```text
battery FirstUseDate: [20241008]
mSavedBatteryAsoc: [100]
mSavedBatteryUsage: [21675]
mSavedFullStatusDuration: unsupported

BSOH: 100.000
ASOC: 100
cycle_count: 0
battery IcAuthenticationResults: [false]
```

逐項看：

| 欄位                            | 解讀                                 |
| ----------------------------- | ---------------------------------- |
| FirstUseDate                  | 2024-10-08，系統記錄的首次使用日期             |
| ASOC 100                      | Samsung 保存的容量狀態指標為 100             |
| BSOH 100                      | Samsung 保存的電池健康指標為 100             |
| SavedBatteryUsage 21675       | 三星內部累積使用資料，單位及換算方式不明               |
| cycle_count 0                 | 可能是未回報，不能當成實際循環數為零                 |
| IcAuthenticationResults false | 電池 IC 驗證欄位回報 false，但不能單獨判定電池故障或非原廠 |

尤其要注意：

ASOC 100、BSOH 100 與 BatteryStats 的 4500 mAh 估計值不是同一種資料。

它們可以同時存在，並不代表彼此矛盾。

但也不能用 ASOC 100 直接推論電池仍有原始設計容量的 100%。

### 七、其他事件紀錄的意義

### BATTERY_LOW 與 BATTERY_OKAY

```text
11-29 10:59:05 BATTERY_LOW
11-29 14:50:11 ACTION_POWER_CONNECTED
11-29 15:26:23 BATTERY_OKAY
```

這表示：

* 11 月 29 日 10:59 系統進入低電量狀態。

* 14:50 接上電源。

* 15:26 電量回升到系統認定的正常門檻，發出 BATTERY_OKAY。

這是正常的 Android 電量事件流程，不能解讀成電池故障。

### 11 月 17 日頻繁插拔

```text
12:59:31 CONNECTED
12:59:45 DISCONNECTED

13:00:16 CONNECTED
13:00:26 DISCONNECTED

13:01:07 CONNECTED
13:01:25 DISCONNECTED

13:01:48 CONNECTED
13:02:02 DISCONNECTED
```

這表示短時間內有四次接電及拔電事件。

可能是使用者測試充電、接頭接觸或充電線反覆插拔，但只憑事件紀錄不能判斷是接觸不良。

如果平常沒有這樣操作，才值得進一步觀察是否有充電線、接頭或充電器不穩定的情況。

### 八、整份資料的最終判斷

| 關注項目           | 判斷  |
| -------------- | --- |
| 當下是否正常放電       |     |
| 當下電池溫度         |     |
| 當下電池健康回報       |     |
| Counter 換算尺度   |     |
| 80% 保護設定       |     |
| 當下是否正在保護充電     |     |
| 電池實際容量         |     |
| 電池健康度是否真的 100% |     |
| 電池 IC 驗證是否異常   |     |
| 本次是否有過熱        |     |

### 九、我建議你以後分析這類 Battery Service 資料時，優先保留五組欄位

* 電量與 counter：`level`、`charge counter`、`voltage`。

* 電流：`current now`、`current_avg`。

* 溫度：`temperature`、`mSavedBatteryMaxTemp`。

* 保護狀態：`mProtectBatteryMode`、`mProtectionThreshold`、`protection`、`mFullCapacityEnable`。

* 歷史事件：`ACTION_POWER_CONNECTED`、`ACTION_POWER_DISCONNECTED`、`BATTERY_LOW`、`BATTERY_OKAY`。

這五組搭配 BatteryStats，就能比較完整地觀察電池使用情況。

我的整體結論： 目前沒有明顯證據顯示你的 M14 電池管理系統有異常。最值得繼續追蹤的反而是 4500 mAh counter 尺度與 6000 mAh learned capacity 的差異，以及三星保護模式的實際啟用狀態。這兩件事都不能只靠單次快照定論。

另外，這份紀錄的 `mSavedBatteryUsage=21675` 和 `DischargeLevelData=21345` 很值得在未來版本的解析器中保留原始值，但不要自行換算成循環次數或耗電 mAh，因為目前沒有足夠資料確認其單位。


