import os
import zipfile
from bs4 import BeautifulSoup

epub_file = "周易_fixed_patched_trad.epub"  # 請修改為你的 epub 檔名
output_file = "周易_fixed_patched_trad.epub_for_claude.md"

with zipfile.ZipFile(epub_file, 'r') as z:
    # 篩選所有 html/xhtml 檔案並依路徑排序
    html_files = sorted([f for f in z.namelist() if f.endswith(('.xhtml', '.html'))])
    
    with open(output_file, 'w', encoding='utf-8') as out:
        for file_path in html_files:
            content = z.read(file_path).decode('utf-8', errors='ignore')
            soup = BeautifulSoup(content, 'html.parser')
            
            # 取得純文字並清理多餘空行
            text = soup.get_text(separator='\n')
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            clean_text = '\n'.join(lines)
            
            # 寫入原始檔名標記與內文
            out.write(f"\n\n========================================\n")
            out.write(f"## 檔案：{file_path}\n")
            out.write(f"========================================\n\n")
            out.write(clean_text + "\n")

print(f"完成！已輸出至 {output_file}")

