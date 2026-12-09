以下整理成完整流程。先備份 EPUB，再分兩次用 Sigil 的「尋找與取代」處理；每次都確認搜尋範圍是**所有 HTML／XHTML 檔案**，並勾選「正規表示式」。

### 1. 把空的「无」佔位標籤換成文字

**尋找：**
```regex
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;无&quot;}}"/>
```

**取代為：**
```text
无
```

先用「尋找下一個」抽查幾處，確認找到的是空標籤，再按「全部取代」。你這本書中，這條規則找到 257 處。

**尋找：**
```regex
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;于&quot;}}"/>
```

**取代為：**
```text
于
```

先用「尋找下一個」抽查幾處，確認找到的是空標籤，再按「全部取代」。你這本書中，這條規則找到 119 處。


**尋找：**
```regex
<span typeof="mw:LanguageVariant" data-mw-variant="{&quot;disabled&quot;:{&quot;t&quot;:&quot;乾&quot;}}"/>
```

**取代為：**
```text
乾
```

先用「尋找下一個」抽查幾處，確認找到的是空標籤，再按「全部取代」。你這本書中，這條規則找到 15 處。



### 2. 移除指定的中文標點

**尋找：**
```regex
[「」，。！？；：]
```

**取代為：**留空。

先按「尋找下一個」檢查命中內容，再按「全部取代」。你測試時，這條規則能匹配 9,559 處；如果只改了 8 處，確認按的是「全部取代」，而不是單次「取代」，並確認搜尋範圍是所有 HTML／XHTML 檔案。

最後重新搜尋兩條規則確認結果，儲存 EPUB，再用閱讀器抽查。刪除標點會影響可讀性，建議先確認這正是你想要的效果。
