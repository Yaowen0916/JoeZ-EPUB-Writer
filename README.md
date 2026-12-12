<div align="center">

# JoeZ EPUB Writer

### 小說作者的出版前快速驗收工具

**改完，丟進來，10 秒看到成果。**

![Offline](https://img.shields.io/badge/Offline-離線可用-0f6b6b)
![HTML](https://img.shields.io/badge/HTML_版-免安裝-teal)
![EPUB 3](https://img.shields.io/badge/EPUB-3-7c4d25)
![Vertical](https://img.shields.io/badge/直排-橫排皆可-2b241d)

</div>

不是寫作軟體，也不取代 Word。Word 負責寫稿、改稿、校對；這裡負責搭骨架、調順序、看成果、匯出 EPUB。

在 Word 改到第 8 次，卻不知道這本書在閱讀器上長什麼樣子——這個工具就是為了解決這一件事。

<!-- TODO: 放現行版截圖（書籍資訊／章節編輯／預覽／檢查與匯出）。repo 裡 .old_version/ 的截圖是舊版，建議重拍。 -->

## 快速開始

下載整個 repo，不要只拿單一個 HTML。

**只想編輯和預覽（免安裝）**

用瀏覽器開啟 `JoeZ_epub_Writer_Beta2.html` 就能用。匯入章節、切到「預覽」，直排／橫排、手機／平板／6 吋電子紙都能看，也能匯出 EPUB。限制：不會自動載入字型庫，匯出的 EPUB 進瀏覽器下載資料夾。

**完整流程（字型縮減＋EPUBCheck）**

需要 Python；字型縮減另需 `pip install fonttools brotli`，EPUBCheck 另需 Java。

```text
python run_writer.py --html   # 啟動本機伺服器並開啟 HTML 版（字型庫自動載入）
python run_writer.py          # Python 版視窗（字型、EPUB 輸出、EPUBCheck）
```

Windows 可雙擊 `!start_html.bat`（HTML 版）或 `!start.bat`（Python 版），或直接用 `EPUBWriter.exe`。

建議流程：先在這裡建好章節順序和目錄結構 → 匯出 Word 去寫稿 → 改完把 Word 或原稿 `.zip` 拖回來預覽 → Python 版匯出 EPUB → EPUBCheck 驗證 0 errors 再上架。

## 兩個版本，分工不同

| | HTML 版 | Python 版 |
|---|---|---|
| 角色 | 編輯、預覽、文字整理 | 字型庫、EPUB 輸出、EPUBCheck |
| 安裝 | 免安裝，瀏覽器開就能用 | 需要 Python |
| 直排／橫排預覽 | ✅ 唯一的預覽（用實際打包的 XHTML 與 CSS） | ❌ 不做預覽 |
| 字型縮減、合併字庫 | ❌ | ✅ |
| 一鍵 EPUBCheck | ❌（只提供指令） | ✅（`tools/` 有 epubcheck 且有 Java 時） |

兩個版本共用同一份資料夾約定，Word／`.zip` 匯入規則相同。

## 核心功能

- **Word 往返**：`.docx` 匯入是逐章取代，只動有變的章節，沒動過的一個字都不變；兩個以上「標題 1」會先列清單讓你確認拆章。適合平常小修、校對。
- **原稿 `.zip` 整本代入**：章節、圖片、書目一次換成 zip 裡的版本，取消可還原。適合備份、換電腦、整本重整。一句話：小修用 Word 取代，整本用 `.zip` 代入。
- **直排／橫排預覽與輸出**：直排英文方向（橫躺／直立／轉全形）、純數字「直中橫」位數可調；橫版、直版 EPUB 都能匯出。
- **文字整理**：用語轉換、引號轉「」『』、標點全形化、`...` → `……`、`--` → `——`，對照表可自行增刪。先預覽差異，確認後才套用，可復原上一次。
- **一章多圖**：內文獨立一行寫 `[[圖1]]` 指定位置；每張圖可設版面（小／中／內文寬／滿版）、替代文字、圖說。
- **繪本模式**：固定版式 EPUB，一張圖一頁，頁面尺寸、翻頁方向、填滿方式可調；每頁填替代文字，視障讀者才讀得到。
- **字型庫**：Python 版依本書實際用字縮減內嵌字型（內文／標題分開算），可合併多本書用字共用一份字庫；HTML 版用 http 開啟時自動載入 `woff/` 字型庫。
- **檢查與匯出**：ISBN 檢查碼、空白章節、重複標題、插圖替代文字、XML 合法性、manifest／spine／連結預檢；匯出 EPUB、Word、原稿 `.zip`、`metadata.ini`、`chars.txt`。

完整功能細節與版本變化見 [CHANGELOG](CHANGELOG.md)。

## 資料夾約定

整套這樣放，不要把 HTML 單獨丟在桌面：

```text
工作資料夾/
├── run_writer.py     # Python 版入口；加 --html 開 HTML 版
├── lib/              # Python 版程式
├── font/             # 原始字型（原料，Python 讀來縮減）
├── woff/             # 縮減後字型庫（成品，HTML 自動載入）
├── books/            # 其他書籍，合併字庫用
├── output/           # Python 版匯出的 EPUB
├── tools/            # epubcheck，正式驗證用
└── JoeZ_epub_Writer_Beta2.html   # HTML 版 (用這就夠了)
```

原始字型和縮減後字型分開，不會誤把幾十 MB 的大字型塞進 EPUB。換電腦只要搬整個資料夾。

## 常見問題

**可以取代 Word 嗎？**
不行，也不打算。這裡搭骨架、調順序、看成果；Word 寫內容、改句子、校對。

**字型為什麼沒有自動載入？**
要用 http 開（`python run_writer.py --html` 或 `!start_html.bat`），直接雙擊 `file://` 不會載入。`woff/` 裡要有縮減後的字型；HTML 不載入 `font/` 的原始 `.otf`／`.ttf`。專案裡已有字型時不會覆蓋。

**Python 版有預覽嗎？**
沒有。Python 版匯出預覽用 zip，拖進 HTML 版看。

**檢查都通過就能上架嗎？**
不行。本工具是預檢，不是正式驗證。上架前請用 EPUBCheck 驗證，0 errors、warnings 逐項確認。

**稿子會被上傳嗎？**
不會。離線運作，本機伺服器只綁 `127.0.0.1`。編輯自動暫存在瀏覽器 IndexedDB，暫存依網址分開，請固定一種開法；每次重要修改後匯出原稿 `.zip` 當備份，清掉瀏覽器資料才不會丟稿。

**字型授權？**
只用可合法內嵌的字型，建議 OFL 開源字型（源樣明體、源雲明體、粉圓體等）。縮減後的字型是修改版，授權若限制保留原名，上架前請確認。

## 作者

JoeZ，小說作者／獨立出版人。一個人寫小說，寫完自己排版、獨自出書；這個工具就是為了解決自己的痛點寫的。

用 AI 協作開發。想法是我的，痛點也是我的，AI 幫我把想法變成真的能用的工具。如果你也用這個工具出了書，歡迎跟我說一聲。

## 授權

程式碼授權以 repo 內實際發布的授權為準。字型、封面、書籍內容的著作權屬於各自的權利人，請勿將未經授權的字型或圖片內嵌上架。
