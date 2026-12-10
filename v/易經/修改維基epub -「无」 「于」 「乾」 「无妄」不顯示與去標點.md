以下整理成完整流程。先備份 EPUB，再分兩次用 Sigil 的「尋找與取代」處理；每次都確認搜尋範圍是**所有 HTML／XHTML 檔案**，並勾選「正規表示式」。

### 1. 把空的「无」 「于」 「乾」 「无妄」 佔位標籤換成文字

**尋找：**
```regex
<span\b[^>]*?typeof="mw:LanguageVariant"[^>]*?data-mw-variant="\{&quot;disabled&quot;:\{&quot;t&quot;:&quot;([^&quot;]+)&quot;\}\}"\s*\/>
```

**取代為：**
```text
\1
```

先用「尋找下一個」抽查幾處，確認找到的是空標籤，再按「全部取代」。你這本書中，這條規則找到 397 處。

---
> 統計 无257次 无妄1次 乾15次 于119次
```txt
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;无&quot;}}"/>
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;无妄&quot;}}"/>
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;乾&quot;}}"/>
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;于&quot;}}"/>
```

---
> 其他 10 次

```txt
<meta typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;周易/无妄&quot;},&quot;title&quot;:true}"/>
<meta typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;周易/乾&quot;},&quot;title&quot;:true}"/>
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;twoway&quot;:[{&quot;l&quot;:&quot;zh-hant&quot;,&quot;t&quot;:&quot;資訊&quot;},{&quot;l&quot;:&quot;zh-hans&quot;,&quot;t&quot;:&quot;信息&quot;}]}"/>
<meta typeof="mw:LanguageVariant" data-mw-variant="{&quot;add&quot;:true,&quot;twoway&quot;:[{&quot;l&quot;:&quot;*&quot;,&quot;t&quot;:&quot;乾&quot;}]}"/>
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;twoway&quot;:[{&quot;l&quot;:&quot;zh&quot;,&quot;t&quot;:&quot;本作品收錄於&quot;},{&quot;l&quot;:&quot;zh-hant&quot;,&quot;t&quot;:&quot;本作品收錄於&quot;},{&quot;l&quot;:&quot;zh-hans&quot;,&quot;t&quot;:&quot;本作品收录于&quot;}]}"/>
```

---
### 2. 移除指定的中文標點

**尋找：**
```regex
[「」，。！？；：]
```

**取代為：**留空。

先按「尋找下一個」檢查命中內容，再按「全部取代」。你測試時，這條規則能匹配 9,559 處；如果只改了 8 處，確認按的是「全部取代」，而不是單次「取代」，並確認搜尋範圍是所有 HTML／XHTML 檔案。

最後重新搜尋兩條規則確認結果，儲存 EPUB，再用閱讀器抽查。刪除標點會影響可讀性，建議先確認這正是你想要的效果。


---


## 三、Sigil 規則 1 剩下的 10 處

這 10 處不是同一種東西，**不要用同一條規則處理**。

| 類型 | 內容 | 建議 |
|---|---|---|
| `<meta>` 帶 `"title":true`（周易/无妄、周易/乾） | 頁面標題的轉換標記，本來就不顯示 | **不用補字**，可保留或刪除 |
| `<meta>` 帶 `"add":true`（乾） | 轉換規則的定義，不是正文 | **不要換成文字**，否則會多出一個「乾」 |
| `<span>` twoway：資訊／信息 | 正文被吃掉的字 | 取代為「資訊」 |
| `<span>` twoway：本作品收錄於／收录于 | 頁首版權說明被吃掉的字 | 取代為「本作品收錄於」 |

兩個 twoway span 用**純文字（關閉正規表示式）**逐條取代最安全：

```text
尋找：<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;twoway&quot;:[{&quot;l&quot;:&quot;zh-hant&quot;,&quot;t&quot;:&quot;資訊&quot;},{&quot;l&quot;:&quot;zh-hans&quot;,&quot;t&quot;:&quot;信息&quot;}]}"/>
取代：資訊
```

「本作品收錄於」那條，把尋找內容換成你貼的第五行即可，取代為「本作品收錄於」。

若要刪除所有 meta 標記（可選）：

```regex
<meta\b[^>]*typeof="mw:LanguageVariant"[^>]*\/>
```

取代為留空。**這條只刪 `<meta>`，不會碰 `<span>`**。

- **做完後驗證**：搜尋 `mw:LanguageVariant`，應剩 0 筆。
- **樣本不足**：你只貼了各類型 1 筆，如果剩下的 10 筆裡還有別的形態，貼出來我再補規則。

## 四、規則 2（去標點）檢查

- **你的正則語法正確**，「全部取代」只改 8 處，通常是 Look In 選成 Current File。
- **漏掉常見標點**：維基文庫的《彖傳》用的是**弧形引號 “ ”**（例如“既濟，亨”），你的規則只處理直角引號 「」，所以不會去掉。建議改成：

```regex
[「」『』“”‘’，。、！？；：（）《》〈〉…—]
```

- **去《》與〈〉會讓書名失去標示**，若想保留就從字元集中拿掉這兩個。
- **要先做的事**：先備份一份**有標點的 EPUB**。你這個研究的核心就是「亨小，利貞」與「亨，小利貞」的斷句差異，維基文庫編者的標點本身就是你要引用的版本資訊，去掉後就看不出來了。
- **執行順序**：規則 1 的正則不依賴標點，所以先後都可以；但去標點之後，我上面第三節的純文字尋找字串**不受影響**，因為它們是 ASCII 標點。
- **掃描 HTML 實體**：搜尋 `&#`，若有全形標點以實體形式存在（例如 `&#65292;`），上面的字元集抓不到。

