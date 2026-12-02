# JoeZ EPUB Writer — Python 桌面視窗版

完全使用 Python 3 標準庫（`tkinter`、`zipfile`、`xml.etree.ElementTree`、`difflib`、`re`、`json`）實作，無需額外安裝第三方套件即可直接執行。

## 執行方式

```bash
python run_writer.py
```

## 模組架構

- `joez_epub_writer/models.py`：書目 (`BookMeta`)、章節 (`Chapter`)、資源 (`AssetItem`) 與預設用語對照表。
- `joez_epub_writer/epub_builder.py`：EPUB 3 橫版 / 直版組裝引擎（含直排標點轉換 `……→︙`、`──→︱︱`、直中橫 `tcy`、內嵌字型 `@font-face` 與封面/書名頁/版權頁 CSS）。
- `joez_epub_writer/text_fixer.py`：文字整理引擎（跳過網址/ISBN/標籤、用語轉換、「猶如」隨機替換、引號與全形標點修正、年號去空格與 `difflib` 差異預覽）。
- `joez_epub_writer/importers.py`：支援批次匯入 `.txt`、`.html`、`.docx`（自動依「標題 1」拆章）、`.epub`、`.zip` 原稿包、`metadata.ini`、插圖與字型。
- `joez_epub_writer/exporters.py`：匯出 Word (`.docx`)、原稿資料夾備份 (`.zip`)、`metadata.ini` 與字型子集化用 `chars.txt`。
- `joez_epub_writer/validator.py`：ISBN-10 / ISBN-13 檢查碼驗證、EPUB 結構與路徑預檢，以及直接呼叫本機 `epubcheck.jar` 的 CLI 整合。
- `joez_epub_writer/storage.py`：本機 JSON 自動暫存（取代瀏覽器 IndexedDB）。
- `joez_epub_writer/gui.py`：`tkinter` 雙欄桌面操作介面與本機瀏覽器即時預覽。
