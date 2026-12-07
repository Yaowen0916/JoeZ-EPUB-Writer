from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import atexit
import base64
import functools
import http.server
import io
import json
import os
from pathlib import Path
import queue
import re
import shutil
import tempfile
import threading
import tkinter as tk
import urllib.parse
import webbrowser
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
import zipfile

try:  # 套件模式：python run_writer.py
    from . import about
    from . import corpus
    from . import epub_builder as eng_build
    from . import exporters as eng_export
    from . import font_subset
    from . import import_rules
    from . import importers as eng_import
    from . import layout
    from . import models as eng_models
    from . import server as html_server
    from . import validator as eng_valid
except ImportError:  # 平面資料夾模式：python gui.py
    import about  # type: ignore
    import corpus  # type: ignore
    import epub_builder as eng_build  # type: ignore
    import exporters as eng_export  # type: ignore
    import font_subset  # type: ignore
    import import_rules  # type: ignore
    import importers as eng_import  # type: ignore
    import layout  # type: ignore
    import models as eng_models  # type: ignore
    import server as html_server  # type: ignore
    import validator as eng_valid  # type: ignore

CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".joez_epub_writer_config.json")
_TEMP_DIRS: List[str] = []


@atexit.register
def _cleanup_temp_dirs() -> None:
    for d in _TEMP_DIRS:
        shutil.rmtree(d, ignore_errors=True)


def load_config() -> Dict[str, str]:
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(cfg: Dict[str, str]) -> None:
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as fp:
            json.dump(cfg, fp, ensure_ascii=False, indent=2)
    except OSError:
        pass


FORMAT_CHOICES = {"woff": font_subset.FORMAT_WOFF, "woff2": font_subset.FORMAT_WOFF2, "維持原格式": font_subset.FORMAT_KEEP}
DEFAULT_FORMAT = "woff"


def _merge_chars(a: str, b: str) -> str:
    return "".join(sorted(set(a) | set(b)))


def _do_builds(state, modes: List[str], subset: bool, fmt: str, corpus_dir=None,
               skip_names: Tuple[str, ...] = (), progress=None) -> List["eng_build.BuiltEpub"]:
    """組裝 EPUB（可在背景執行緒呼叫）。

    subset=True：依全書實際用字縮減內嵌字型；內文字型＝全書用字，標題字型＝只有章名與各級標題的字。
    corpus_dir 有值：再合併該資料夾內其他書籍（EPUB/TXT/DOCX）的用字，讓多本書可以共用同一份字庫。
    """
    chars = title = None
    notes: List[str] = []
    if subset:
        chars, title = eng_build.collect_chars(state)
        if corpus_dir:
            own = len(chars)
            c = corpus.scan_corpus(corpus_dir, skip_names, progress)
            chars, title = _merge_chars(chars, c.chars), _merge_chars(title, c.title_chars)
            notes.append(f"合併字庫：納入 {len(c.ok_files)} 個檔案，內文用字 {own:,} → {len(chars):,}、標題用字 {len(title):,}")
            notes += [f"  　{f.name}（{f.chars:,} 字）" for f in c.ok_files]
            notes += [f"  　⚠ 略過 {f.name}：{f.error}" for f in c.files if f.error]
    built = [eng_build.build_epub(state, m, font_chars=chars, font_chars_title=title, font_format=fmt) for m in modes]
    if built and notes:
        built[0].font_report[:0] = notes
    return built


@dataclass
class ThemePalette:
    name: str
    label: str
    desc: str
    bg_app: str
    bg_panel: str
    bg_surface: str
    bg_input: str
    bg_accent: str
    bg_accent_hover: str
    bg_pill: str
    bg_banner: str
    fg_text: str
    fg_muted: str
    fg_accent_text: str
    fg_pill: str
    border: str
    select_bg: str
    select_fg: str
    ok: str
    warn: str
    err: str


THEMES: Dict[str, ThemePalette] = {
    "original": ThemePalette(
        name="original",
        label="原始",
        desc="白天、明亮環境，最接近一般文書軟體",
        bg_app="#f2f4f6",
        bg_panel="#ffffff",
        bg_surface="#fafbfc",
        bg_input="#ffffff",
        bg_accent="#0f6b6b",
        bg_accent_hover="#0b5252",
        bg_pill="#e3f1f1",
        bg_banner="#eef5f5",
        fg_text="#1d2433",
        fg_muted="#5f6b7a",
        fg_accent_text="#ffffff",
        fg_pill="#0f6b6b",
        border="#d9dee5",
        select_bg="#cde8e8",
        select_fg="#111827",
        ok="#1b7a43",
        warn="#9a6700",
        err="#b3261e",
    ),
    "sepia": ThemePalette(
        name="sepia",
        label="淺褐",
        desc="長時間閱讀稿件，降低白底的刺眼感",
        bg_app="#efe8dc",
        bg_panel="#f8f3e9",
        bg_surface="#f3ecdc",
        bg_input="#fbf7ee",
        bg_accent="#7c4d25",
        bg_accent_hover="#633c1b",
        bg_pill="#e5d8c5",
        bg_banner="#ebe0c8",
        fg_text="#2b241d",
        fg_muted="#6e6254",
        fg_accent_text="#fdfaf3",
        fg_pill="#5a3719",
        border="#d8cebe",
        select_bg="#e6d3ad",
        select_fg="#241a10",
        ok="#25693d",
        warn="#8a5a00",
        err="#a6261e",
    ),
    "charcoal": ThemePalette(
        name="charcoal",
        label="深灰",
        desc="夜間或昏暗環境，低眩光專注校稿",
        bg_app="#12151a",
        bg_panel="#1a1f27",
        bg_surface="#222834",
        bg_input="#14171c",
        bg_accent="#2dd4bf",
        bg_accent_hover="#14b8a6",
        bg_pill="#262f3d",
        bg_banner="#1e2530",
        fg_text="#e8edf5",
        fg_muted="#9aa6b8",
        fg_accent_text="#0f172a",
        fg_pill="#99f6e4",
        border="#2b3340",
        select_bg="#134e4a",
        select_fg="#ffffff",
        ok="#4ade80",
        warn="#fbbf24",
        err="#f87171",
    ),
    "ink": ThemePalette(
        name="ink",
        label="青墨",
        desc="沉靜雅緻的書卷氣質，適合細讀潤飾",
        bg_app="#0f171a",
        bg_panel="#162126",
        bg_surface="#1c2a30",
        bg_input="#111a1e",
        bg_accent="#26a69a",
        bg_accent_hover="#1e887e",
        bg_pill="#21353d",
        bg_banner="#19292f",
        fg_text="#e6f0f0",
        fg_muted="#8da3a8",
        fg_accent_text="#0b1517",
        fg_pill="#a7f3d0",
        border="#24353c",
        select_bg="#134e4a",
        select_fg="#ffffff",
        ok="#4ade80",
        warn="#fbbf24",
        err="#f87171",
    ),
}

THEME_ORDER = ["original", "sepia", "charcoal", "ink"]

FIELDS: List[Tuple[str, str]] = [
    ("title", "書名"),
    ("author", "作者"),
    ("publisher", "出版者"),
    ("pub_date", "出版日期 (YYYY-MM)"),
    ("version", "版次"),
    ("price", "定價"),
    ("isbn", "ISBN"),
    ("language", "語系 (zh-TW / ja / en)"),
    ("series", "系列名稱"),
    ("series_pos", "系列序號"),
    ("address", "出版者地址"),
    ("contact", "聯絡資訊"),
    ("copyright_decl", "版權宣告 ({YEAR})"),
    ("font_name", "字型名稱（選填）"),
    ("font_license", "字型授權（選填）"),
    ("subjects", "主題（逗號分隔）"),
]

ASSETS: List[Tuple[str, str]] = [
    ("cover", "封面圖 cover"),
    ("titleLogo", "書名頁 Logo"),
    ("pubLogo", "版權頁 Logo"),
    ("bg", "底圖 background"),
]

NO_FONT = "（不使用）"

# 書籍類型、繪本設定、多圖版面的顯示文字（內部存英文代碼）
BOOK_TYPE_NOVEL = "文字小說（流動版式，可調字級）"
BOOK_TYPE_PB = "繪本（固定版式，一張圖＝一頁）"
PB_DIR_LABELS = {"ltr": "左翻（由左向右，一般橫排書）", "rtl": "右翻（由右向左，直排書）"}
PB_FIT_LABELS = {"contain": "完整顯示（比例不同時留邊）", "cover": "填滿頁面（比例不同時裁切）"}
BG_FIT_LABELS = {"fill": "拉伸鋪滿（比例不同會變形）", "cover": "填滿並裁切（不變形，邊緣可能被切掉）"}
IMG_SIZE_LABELS = dict(eng_models.IMG_SIZE_LABELS)


def _code_of(labels: Dict[str, str], shown: str, default: str) -> str:
    for k, v in labels.items():
        if v == shown:
            return k
    return default


def _mode_tag(filename: str) -> str:
    return "繪本" if filename.endswith("繪本.epub") else ("直版" if filename.endswith("直版.epub") else "橫版")


def _natural_key(path: str) -> list:
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", os.path.basename(path))]


def make_thumb(data: bytes, maxw: int = 240, maxh: int = 300):
    """縮圖：有 Pillow 就用（jpg / png 都行）；沒有就只支援 PNG（tk 內建）；都不行回傳 None。"""
    try:
        from PIL import Image, ImageTk  # type: ignore

        im = Image.open(io.BytesIO(data))
        im.thumbnail((maxw, maxh))
        return ImageTk.PhotoImage(im)
    except Exception:
        pass
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            ph = tk.PhotoImage(data=base64.b64encode(data))
            f = max(1, -(-ph.width() // maxw), -(-ph.height() // maxh))
            return ph.subsample(f) if f > 1 else ph
    except Exception:
        pass
    return None

FIXOPTS: List[Tuple[str, str]] = [
    ("terms", "用語轉換"),
    ("simile", "「猶如」隨機替換"),
    ("star", "移除 **"),
    ("quote", "引號轉「」『』"),
    ("punct", "中文後標點全形"),
    ("space", "中英間去空格"),
    ("dots", "... → ……、-- → ——"),
    ("era", "日本年號去空格"),
]

SIMILE_LIST = ["猶如", "宛如", "如同", "好似", "好比", "彷彿", "似乎", "恰似", "猶似"]
WEEK_DAYS = "一二三四五六日"
TERMS_DEFAULT = "\n".join(
    [f"周{d}=週{d}" for d in WEEK_DAYS]
    + ["下周=下週", "上周=上週", "隔周=隔週", "幾周=幾週"]
    + [f"{d}周={d}週" for d in "一二三四五六七八九十"]
    + [
        "每周=每週",
        "裏=裡",
        "甚麼=什麼",
        "建櫻=建桜",
        "沈默=沉默",
        "沈重=沉重",
        "沈入=沉入",
        "沈澱=沉澱",
        "深沈=深沉",
        "人工智能=人工智慧",
        "接口=介面",
        "代碼=程式碼",
        "程序=程式",
        "數據=資料",
        "信息=資訊",
        "屏幕=螢幕",
        "網絡=網路",
        "影音=影片",
        "打印=列印",
        "激活=啟動",
        "數碼=數位",
        "優化=最佳化",
        "內核=核心",
        "概率=機率",
        "性能=效能",
        "在線=線上",
        "項目=專案",
        "運行=運作",
        "登錄=登入",
        "映射管=映像管",
        "循環泵=循環幫浦",
        "剪貼板=剪貼簿",
        "运轉=運轉",
        "规定=規定",
        "摩托車=機車",
        "地鐵=地下鐵",
        "啥=什麼",
        "剥落=剝落",
        "性價比=CP值",
        "咱=我們",
        "土豪式=暴發戶式",
        "賬單=帳單",
        "塑料凳=塑膠凳",
        "隨着=隨著",
        "端着=端著",
        "挣扎=掙扎",
        "抠=摳",
        "丧禮=喪禮",
        "合同=合約",
        "質量=品質",
        "複盤=檢討",
        "立馬=立刻",
        "打車=搭計程車",
        "套路=招數",
        "塑料=塑膠",
    ]
)

COPY_DEFAULT = "Copyright © {YEAR} WEN YAO. All rights reserved."


def next_month_str() -> str:
    now = datetime.now()
    y = now.year + (1 if now.month == 12 else 0)
    m = 1 if now.month == 12 else now.month + 1
    return f"{y:04d}-{m:02d}"


def decode_bytes(data: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "cp950", "big5"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def safe_filename(name: str, fallback: str = "book") -> str:
    s = re.sub(r'[\\/:*?"<>|]', "_", (name or "").strip())
    return s or fallback


def isbn_valid(raw_isbn: str) -> bool:
    code = re.sub(r"[^0-9Xx]", "", (raw_isbn or "").upper())
    if len(code) == 13 and code.isdigit():
        total = sum(int(ch) * (3 if idx % 2 else 1) for idx, ch in enumerate(code))
        return total % 10 == 0
    if len(code) == 10:
        if "X" in code[:-1]:
            return False
        total = 0
        for idx, ch in enumerate(code):
            val = 10 if ch == "X" else int(ch)
            total += val * (10 - idx)
        return total % 11 == 0
    return False


@dataclass
class AssetItem:
    name: str
    data: bytes
    path: str = ""


@dataclass
class ChapterItem:
    title: str
    kind: str = "chapter"
    body: str = ""
    imgs: List["eng_models.ChapterImage"] = field(default_factory=list)

    @property
    def char_count(self) -> int:
        return len(re.sub(r"\s+", "", eng_models.strip_markers(self.body or "")))

    def next_img_no(self) -> int:
        return max((im.n for im in self.imgs), default=0) + 1


# 「書目」欄位：匯入 .zip（整本代入）時會先歸零再放入 zip 內的版本；排版選項、整理規則等個人設定不動
META_FIELDS = ("title", "author", "publisher", "pub_date", "version", "price", "isbn", "language", "series", "series_pos",
               "address", "contact", "copyright_decl", "font_name", "font_license", "subjects", "summary",
               "bg_fit", "picture_book", "pb_size", "pb_dir", "pb_fit", "pb_bg", "pb_copy")


@dataclass
class BookProject:
    title: str = ""
    author: str = ""
    publisher: str = ""
    pub_date: str = field(default_factory=next_month_str)
    version: str = "第一版"
    price: str = "210"
    isbn: str = ""
    language: str = "zh-TW"
    series: str = ""
    series_pos: str = ""
    address: str = ""
    contact: str = ""
    copyright_decl: str = COPY_DEFAULT
    font_name: str = ""
    font_license: str = ""
    subjects: str = ""
    summary: str = ""
    bg_fit: str = "fill"          # 書名頁／版權頁底圖：fill 拉伸鋪滿｜cover 填滿並裁切
    picture_book: bool = False    # 繪本模式（固定版式 EPUB）
    pb_size: str = "auto"
    pb_dir: str = "ltr"
    pb_fit: str = "contain"
    pb_bg: str = "#ffffff"
    pb_copy: bool = True

    theme: str = "original"
    layout_mode: str = "橫排"
    toc_pos: str = "after_front_matter"
    latin_mode: str = "rotate"
    tcy_digits: int = 4
    last_backup: str = "尚未備份過"

    assets: Dict[str, AssetItem] = field(default_factory=dict)
    # 字型池：專案目錄內找到／手動加入的所有字型檔；assets["fontR"]＝內文字型、assets["fontB"]＝標題字型 是從池中挑的
    font_pool: Dict[str, AssetItem] = field(default_factory=dict)
    fix_opts: Dict[str, bool] = field(default_factory=lambda: {k: True for k, _ in FIXOPTS})
    terms_text: str = TERMS_DEFAULT

    chapters: List[ChapterItem] = field(default_factory=list)
    pages: List["eng_models.PageItem"] = field(default_factory=list)  # 繪本頁面
    current_idx: int = 0

    def ensure_chapters(self) -> None:
        if not self.chapters:
            self.chapters = [ChapterItem(title="第1章", kind="chapter", body="")]


def project_to_state(p: BookProject) -> "eng_models.ProjectState":
    """把 GUI 的 BookProject 轉成 EPUB 引擎使用的 ProjectState。"""
    em = eng_models
    meta = em.BookMeta(
        title=p.title, author=p.author, publisher=p.publisher, pub_date=p.pub_date,
        version=p.version, price=p.price, isbn=p.isbn, language=p.language or "zh-TW",
        series=p.series, series_pos=p.series_pos, address=p.address, contact=p.contact,
        copyright=p.copyright_decl or COPY_DEFAULT, font_name=p.font_name,
        font_license=p.font_license, subjects=p.subjects, summary=p.summary,
        bg_fit=p.bg_fit, picture_book=p.picture_book, pb_size=p.pb_size, pb_dir=p.pb_dir,
        pb_fit=p.pb_fit, pb_bg=p.pb_bg, pb_copy=p.pb_copy,
    )
    chapters = []
    n = 0
    for c in p.chapters:
        if c.kind == "chapter":
            n += 1
        chapters.append(
            em.Chapter(
                kind=c.kind, title=c.title, body=c.body,
                num=n if c.kind == "chapter" else None,
                imgs=[em.ChapterImage(n=im.n, name=im.name, data=im.data, alt=im.alt, cap=im.cap, size=im.size) for im in c.imgs],
            )
        )
    return em.ProjectState(
        meta=meta,
        chapters=chapters or [em.Chapter(title="第1章")],
        assets={k: em.AssetItem(v.name, v.data) for k, v in p.assets.items()},
        pages=[em.PageItem(pg.name, pg.data, pg.alt, pg.toc) for pg in p.pages],
        opts=em.BuildOptions(toc=p.toc_pos, latin=p.latin_mode, tcy=p.tcy_digits),
        terms=p.terms_text,
    )


class JoezEpubWriterGUI:
    def __init__(self, root: tk.Tk, project: Optional[BookProject] = None) -> None:
        self.root = root
        self.project = project or BookProject()
        self.project.ensure_chapters()
        self._undo_snapshot: Optional[Tuple[list, str]] = None

        self.root.title("JoeZ EPUB Writer — 離線電子書編輯器")
        self.root.geometry("1280x840")
        self.root.minsize(920, 620)

        self.style = ttk.Style(self.root)
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.meta_entries: Dict[str, tk.Entry] = {}
        self.asset_status_labels: Dict[str, tk.Label] = {}
        self.asset_preview_labels: Dict[str, tk.Label] = {}
        self.fix_vars: Dict[str, tk.BooleanVar] = {}
        self.themed_frames: List[tk.Frame] = []
        self.themed_labels: List[tk.Label] = []
        self.themed_entries: List[tk.Entry] = []
        self.themed_lists: List[tk.Listbox] = []
        self.themed_texts: List[tk.Text] = []
        self._thumb_refs: Dict[str, object] = {}
        self.out_accent_btns: List[tk.Button] = []
        self.out_plain_btns: List[tk.Button] = []
        self.out_checks: List[tk.Checkbutton] = []
        self.cfg = load_config()
        self._busy = False
        self._ini_font_hints: Dict[str, str] = {}
        wd = self.cfg.get("work_dir", "")
        self.work_dir: str = wd if wd and os.path.isdir(wd) else eng_valid.app_dir()
        self.dir_fonts: Dict[str, str] = {}   # font/（與根目錄）內的原始字型 {檔名: 路徑}（選用時才讀入）
        self.woff_fonts: Dict[str, str] = {}  # woff/ 內已縮減的字型庫
        self._server: Optional[http.server.ThreadingHTTPServer] = None
        self._server_dir = ""
        self.dir_sources: List[str] = []      # 工作資料夾內可納入字庫的 EPUB / TXT / DOCX
        self.html_editor: str = ""

        self._build_ui()
        self._load_project_to_ui()
        self.apply_theme(self.project.theme)
        self._load_chapter_to_editor(self.project.current_idx)
        self._auto_select_dir_fonts()
        self._refresh_all()

    def _reg_frame(self, f: tk.Frame) -> tk.Frame:
        self.themed_frames.append(f)
        return f

    def _reg_label(self, l: tk.Label) -> tk.Label:
        self.themed_labels.append(l)
        return l

    def _reg_entry(self, e: tk.Entry) -> tk.Entry:
        self.themed_entries.append(e)
        return e

    def _build_ui(self) -> None:
        self.outer = self._reg_frame(tk.Frame(self.root, padx=12, pady=10))
        self.outer.pack(fill=tk.BOTH, expand=True)

        # Header
        self.header_card = tk.Frame(self.outer, padx=14, pady=8, highlightthickness=1)
        self.header_card.pack(fill=tk.X, pady=(0, 8))

        left_hdr = self._reg_frame(tk.Frame(self.header_card))
        left_hdr.pack(side=tk.LEFT, fill=tk.X, expand=True)

        top_line = self._reg_frame(tk.Frame(left_hdr))
        top_line.pack(anchor="w")

        self.lbl_brand = tk.Label(top_line, text="JoeZ EPUB Writer", font=("Microsoft JhengHei UI", 14, "bold"))
        self.lbl_brand.pack(side=tk.LEFT)

        self.badge_title = tk.Label(
            top_line,
            text="未命名作品",
            font=("Microsoft JhengHei UI", 9, "bold"),
            padx=9,
            pady=2,
        )
        self.badge_title.pack(side=tk.LEFT, padx=(8, 8))

        self.lbl_saved_status = tk.Label(top_line, text="已就緒", font=("Microsoft JhengHei UI", 9))
        self.lbl_saved_status.pack(side=tk.LEFT)

        right_hdr = self._reg_frame(tk.Frame(self.header_card))
        right_hdr.pack(side=tk.RIGHT)

        self.lbl_theme_hint = tk.Label(right_hdr, text="配色：", font=("Microsoft JhengHei UI", 9))
        self.lbl_theme_hint.pack(side=tk.LEFT, padx=(0, 4))

        self.theme_buttons: Dict[str, tk.Button] = {}
        for key in THEME_ORDER:
            pal = THEMES[key]
            btn = tk.Button(
                right_hdr,
                text=pal.label,
                font=("Microsoft JhengHei UI", 9, "bold"),
                relief=tk.FLAT,
                padx=9,
                pady=3,
                cursor="hand2",
                command=lambda k=key: self.apply_theme(k),
            )
            btn.pack(side=tk.LEFT, padx=2)
            self.theme_buttons[key] = btn

        self.btn_cycle_theme = tk.Button(
            right_hdr,
            text="↻ 切換",
            font=("Microsoft JhengHei UI", 9, "bold"),
            relief=tk.FLAT,
            padx=9,
            pady=3,
            cursor="hand2",
            command=self.cycle_theme,
        )
        self.btn_cycle_theme.pack(side=tk.LEFT, padx=(6, 0))

        # Status banner
        self.banner_frame = tk.Frame(self.outer, padx=12, pady=6, highlightthickness=1)
        self.banner_frame.pack(fill=tk.X, pady=(0, 8))

        self.lbl_theme_desc = tk.Label(self.banner_frame, text="", font=("Microsoft JhengHei UI", 9))
        self.lbl_theme_desc.pack(side=tk.LEFT)

        self.lbl_stats_bar = tk.Label(self.banner_frame, text="", font=("Microsoft JhengHei UI", 9, "bold"))
        self.lbl_stats_bar.pack(side=tk.RIGHT)

        # Main PanedWindow
        self.body_paned = tk.PanedWindow(self.outer, orient=tk.HORIZONTAL, sashwidth=6, relief=tk.FLAT)
        self.body_paned.pack(fill=tk.BOTH, expand=True)

        self.left_card = tk.Frame(self.body_paned, padx=10, pady=10, highlightthickness=1, width=275)
        self.body_paned.add(self.left_card, minsize=230)

        left_top = self._reg_frame(tk.Frame(self.left_card))
        left_top.pack(fill=tk.X, pady=(0, 6))
        self.btn_add = tk.Button(left_top, text="+ 新增章節", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=4, command=self.add_chapter)
        self.btn_add.pack(side=tk.LEFT)
        self.btn_del = tk.Button(left_top, text="− 刪除章節", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=10, pady=4, command=self.delete_chapter)
        self.btn_del.pack(side=tk.LEFT, padx=(6, 0))
        self.lbl_ch_count = tk.Label(left_top, text="", font=("Microsoft JhengHei UI", 9))
        self.lbl_ch_count.pack(side=tk.RIGHT)

        self.chapter_listbox = tk.Listbox(
            self.left_card,
            font=("Microsoft JhengHei UI", 10),
            activestyle="none",
            relief=tk.FLAT,
            highlightthickness=1,
            bd=0,
        )
        self.chapter_listbox.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.chapter_listbox.bind("<<ListboxSelect>>", self._on_select_chapter)

        order_row = self._reg_frame(tk.Frame(self.left_card))
        order_row.pack(fill=tk.X)
        self.btn_up = tk.Button(order_row, text="▲ 上移", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, pady=4, command=self.move_up)
        self.btn_up.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 3))
        self.btn_down = tk.Button(order_row, text="▼ 下移", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, pady=4, command=self.move_down)
        self.btn_down.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(3, 0))

        # Right Notebook
        self.right_card = tk.Frame(self.body_paned, padx=10, pady=10, highlightthickness=1)
        self.body_paned.add(self.right_card, minsize=620)

        self.notebook = ttk.Notebook(self.right_card)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        self.tab_meta = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))
        self.tab_chap = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))
        self.tab_pages = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))
        self.tab_fix = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))
        self.tab_out = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))
        self.tab_about = self._reg_frame(tk.Frame(self.notebook, padx=28, pady=22))

        self.notebook.add(self.tab_meta, text="  書籍資訊與匯入  ")
        self.notebook.add(self.tab_chap, text="  章節編輯  ")
        self.notebook.add(self.tab_fix, text="  文字整理  ")
        self.notebook.add(self.tab_out, text="  檢查與匯出  ")
        self.notebook.add(self.tab_about, text="  關於  ")

        self._build_meta_tab()
        self._build_chap_tab()
        self._build_pages_tab()
        self._build_fix_tab()
        self._build_out_tab()
        self._build_about_tab()

    def _build_about_tab(self) -> None:
        """作者宣告與致謝（內容在 about.py）。"""
        f_title = ("Microsoft JhengHei UI", 14, "bold")
        f_head = ("Microsoft JhengHei UI", 11, "bold")
        f_body = ("Microsoft JhengHei UI", 10)

        def line(text: str, font=f_body, pady=(2, 2)) -> tk.Label:
            lbl = self._reg_label(tk.Label(self.tab_about, text=text, font=font, justify="left", anchor="w", wraplength=700))
            lbl.pack(anchor="w", pady=pady)
            return lbl

        line(about.IMAGE_GUIDE_TITLE, f_title, (0, 4))
        tbl = self._reg_frame(tk.Frame(self.tab_about))
        tbl.pack(anchor="w", fill=tk.X)
        heads = ("圖片", "建議尺寸（寬×高 px）", "格式與檔案", "備註")
        widths = (14, 24, 26, 60)
        for ci, (h, w) in enumerate(zip(heads, widths)):
            self._reg_label(tk.Label(tbl, text=h, font=("Microsoft JhengHei UI", 9, "bold"), width=w, anchor="w", justify="left")).grid(row=0, column=ci, sticky="nw", padx=2, pady=(0, 3))
        for ri, row_data in enumerate(about.IMAGE_GUIDE, 1):
            for ci, (cell, w) in enumerate(zip(row_data, widths)):
                self._reg_label(tk.Label(tbl, text=cell, font=("Microsoft JhengHei UI", 9, "bold" if ci == 0 else "normal"), width=w, anchor="nw", justify="left", wraplength=w * 9)).grid(row=ri, column=ci, sticky="nw", padx=2, pady=3)
        line(about.IMAGE_GUIDE_NOTE, ("Microsoft JhengHei UI", 9), (6, 18))
        line(f"作者 {about.NAME}", f_title, (0, 4))
        line(about.ROLE, ("Microsoft JhengHei UI", 10, "bold"))
        for t in about.STORY:
            line(t)
        line("", pady=(0, 0))
        for k, v in about.LINKS:
            row = self._reg_frame(tk.Frame(self.tab_about))
            row.pack(anchor="w")
            self._reg_label(tk.Label(row, text=f"{k}：", font=f_body)).pack(side=tk.LEFT)
            link = self._reg_label(tk.Label(row, text=v, font=f_body))
            link.pack(side=tk.LEFT)
            if re.match(r"^https?://", v, re.I):  # 填了網址就變成可點的連結
                link.configure(font=("Microsoft JhengHei UI", 10, "underline"), cursor="hand2")
                link.bind("<Button-1>", lambda _e, u=v: webbrowser.open(u))
        line("致謝", f_head, (22, 4))
        for t in about.THANKS:
            line(t)
        line(about.INVITE, pady=(10, 2))
        line(f"JoeZ EPUB Writer v{about.VERSION}", ("Microsoft JhengHei UI", 8), (22, 0))

    # Tab 1: Metadata, Import, Assets, Layout Options
    def _build_meta_tab(self) -> None:
        scroll_canvas = tk.Canvas(self.tab_meta, highlightthickness=0, bd=0)
        scrollbar = ttk.Scrollbar(self.tab_meta, orient=tk.VERTICAL, command=scroll_canvas.yview)
        self.meta_inner = self._reg_frame(tk.Frame(scroll_canvas))

        self.meta_inner.bind(
            "<Configure>",
            lambda _e: scroll_canvas.configure(scrollregion=scroll_canvas.bbox("all")),
        )
        win_id = scroll_canvas.create_window((0, 0), window=self.meta_inner, anchor="nw")
        scroll_canvas.bind(
            "<Configure>",
            lambda e: scroll_canvas.itemconfig(win_id, width=e.width),
        )
        scroll_canvas.configure(yscrollcommand=scrollbar.set)
        scroll_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # 書籍類型：文字小說（流動版式）／繪本（固定版式）
        type_box = self._reg_frame(tk.Frame(self.meta_inner, padx=10, pady=8, highlightthickness=1))
        type_box.pack(fill=tk.X, pady=(0, 10))
        self._reg_label(tk.Label(type_box, text="書籍類型", font=("Microsoft JhengHei UI", 10, "bold"))).pack(anchor="w", pady=(0, 4))
        trow = self._reg_frame(tk.Frame(type_box))
        trow.pack(anchor="w")
        self._reg_label(tk.Label(trow, text="類型：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.var_book_type = tk.StringVar(value=BOOK_TYPE_NOVEL)
        self.cmb_book_type = ttk.Combobox(trow, textvariable=self.var_book_type, state="readonly", width=40, values=[BOOK_TYPE_NOVEL, BOOK_TYPE_PB])
        self.cmb_book_type.pack(side=tk.LEFT, padx=(4, 0))
        self.cmb_book_type.bind("<<ComboboxSelected>>", self._on_book_type_change)
        self.pb_opts = self._reg_frame(tk.Frame(type_box))
        pg = self.pb_opts
        self._reg_label(tk.Label(pg, text="頁面尺寸（像素；auto＝依第一頁圖片大小）：", font=("Microsoft JhengHei UI", 9, "bold"))).grid(row=0, column=0, sticky="w", pady=3)
        self.ent_pb_size = self._reg_entry(tk.Entry(pg, width=16, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
        self.ent_pb_size.grid(row=0, column=1, sticky="w", padx=6, ipady=2)
        self._reg_label(tk.Label(pg, text="翻頁方向：", font=("Microsoft JhengHei UI", 9, "bold"))).grid(row=1, column=0, sticky="w", pady=3)
        self.var_pb_dir = tk.StringVar(value=PB_DIR_LABELS["ltr"])
        ttk.Combobox(pg, textvariable=self.var_pb_dir, state="readonly", width=34, values=list(PB_DIR_LABELS.values())).grid(row=1, column=1, sticky="w", padx=6)
        self._reg_label(tk.Label(pg, text="圖片填滿方式：", font=("Microsoft JhengHei UI", 9, "bold"))).grid(row=2, column=0, sticky="w", pady=3)
        self.var_pb_fit = tk.StringVar(value=PB_FIT_LABELS["contain"])
        ttk.Combobox(pg, textvariable=self.var_pb_fit, state="readonly", width=34, values=list(PB_FIT_LABELS.values())).grid(row=2, column=1, sticky="w", padx=6)
        self._reg_label(tk.Label(pg, text="留邊底色：", font=("Microsoft JhengHei UI", 9, "bold"))).grid(row=3, column=0, sticky="w", pady=3)
        bgrow = self._reg_frame(tk.Frame(pg))
        bgrow.grid(row=3, column=1, sticky="w", padx=6)
        self.ent_pb_bg = self._reg_entry(tk.Entry(bgrow, width=10, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
        self.ent_pb_bg.pack(side=tk.LEFT, ipady=2)
        tk.Button(bgrow, text="選色…", font=("Microsoft JhengHei UI", 8), relief=tk.FLAT, padx=8, pady=2, command=self._pick_pb_bg).pack(side=tk.LEFT, padx=(6, 0))
        self.var_pb_copy = tk.BooleanVar(value=True)
        chk_pc = tk.Checkbutton(pg, text="最後附一頁版權頁", variable=self.var_pb_copy, font=("Microsoft JhengHei UI", 9))
        chk_pc.grid(row=4, column=0, columnspan=2, sticky="w", pady=3)
        self.out_checks.append(chk_pc)
        self._reg_label(tk.Label(
            pg, justify="left", font=("Microsoft JhengHei UI", 8), wraplength=760,
            text="繪本模式：文字請畫在圖裡；頁面圖片到「繪本頁面」分頁加入，封面圖放在下方「圖片資源」。輸出是固定版式 EPUB（pre-paginated），"
                 "每頁一張圖。繪本模式不使用內嵌字型，也不使用章節、文字整理與 Word 匯出；備份用的原稿 .zip 只含繪本，不含工具裡原有的小說章節。",
        )).grid(row=5, column=0, columnspan=2, sticky="w", pady=(4, 0))

        # Import box
        imp_box = self._reg_frame(tk.Frame(self.meta_inner, padx=10, pady=8, highlightthickness=1))
        imp_box.pack(fill=tk.X, pady=(0, 10))
        self._reg_label(tk.Label(imp_box, text="匯入檔案 / 資料夾（.txt .html .docx .epub .zip .ini、圖片、字型）", font=("Microsoft JhengHei UI", 10, "bold"))).pack(anchor="w")
        self._reg_label(
            tk.Label(
                imp_box,
                text="支援 .docx（含「標題 1」自動拆章確認）、.epub 拆解回匯、.zip 原稿包、.ini 書目/插圖替代文字，以及封面與字型檔案。",
                font=("Microsoft JhengHei UI", 9),
            )
        ).pack(anchor="w", pady=(2, 6))

        imp_btns = self._reg_frame(tk.Frame(imp_box))
        imp_btns.pack(anchor="w")
        self.btn_imp_files = tk.Button(imp_btns, text="選擇檔案匯入", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=4, command=self.import_files_dialog)
        self.btn_imp_files.pack(side=tk.LEFT, padx=(0, 8))
        self.btn_imp_dir = tk.Button(imp_btns, text="選擇資料夾匯入", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=12, pady=4, command=self.import_folder_dialog)
        self.btn_imp_dir.pack(side=tk.LEFT)

        # Book & Copyright Metadata
        meta_box = self._reg_frame(tk.Frame(self.meta_inner, padx=10, pady=8, highlightthickness=1))
        meta_box.pack(fill=tk.X, pady=(0, 10))
        self._reg_label(tk.Label(meta_box, text="書目與版權", font=("Microsoft JhengHei UI", 10, "bold"))).pack(anchor="w", pady=(0, 6))

        grid_outer = self._reg_frame(tk.Frame(meta_box))
        grid_outer.pack(fill=tk.X)
        for idx, (key, label_txt) in enumerate(FIELDS):
            r = idx // 2
            c = (idx % 2) * 2
            self._reg_label(tk.Label(grid_outer, text=f"{label_txt}：", font=("Microsoft JhengHei UI", 9, "bold"))).grid(
                row=r, column=c, sticky="w", pady=3, padx=(0 if c == 0 else 12, 4)
            )
            ent = self._reg_entry(tk.Entry(grid_outer, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
            ent.grid(row=r, column=c + 1, sticky="ew", pady=3, ipady=2)
            self.meta_entries[key] = ent
        grid_outer.columnconfigure(1, weight=1)
        grid_outer.columnconfigure(3, weight=1)

        self._reg_label(tk.Label(meta_box, text="故事簡介（一行一段，會寫入書目 description 與簡介頁）：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(
            anchor="w", pady=(8, 3)
        )
        self.txt_summary = tk.Text(meta_box, height=4, font=("Microsoft JhengHei UI", 10), wrap=tk.WORD, relief=tk.FLAT, highlightthickness=1, padx=8, pady=6)
        self.txt_summary.pack(fill=tk.X, pady=(0, 6))

        save_row = self._reg_frame(tk.Frame(meta_box))
        save_row.pack(anchor="w")
        self.btn_save_meta = tk.Button(save_row, text="套用書目與設定", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=4, command=self._save_meta_from_ui)
        self.btn_save_meta.pack(side=tk.LEFT)
        self.lbl_meta_saved = self._reg_label(tk.Label(save_row, text="", font=("Microsoft JhengHei UI", 9, "bold")))
        self.lbl_meta_saved.pack(side=tk.LEFT, padx=(8, 0))

        # Assets
        asset_box = self._reg_frame(tk.Frame(self.meta_inner, padx=10, pady=8, highlightthickness=1))
        asset_box.pack(fill=tk.X, pady=(0, 10))
        self._reg_label(tk.Label(asset_box, text="圖片資源（封面 / Logo / 底圖）與內嵌字型", font=("Microsoft JhengHei UI", 10, "bold"))).pack(
            anchor="w", pady=(0, 6)
        )

        font_box = self._reg_frame(tk.Frame(asset_box))
        font_box.pack(fill=tk.X, pady=(0, 8))
        self.var_font_body = tk.StringVar(value=NO_FONT)
        self.var_font_title = tk.StringVar(value=NO_FONT)
        for r, (lbl, var, role) in enumerate((("內文字型", self.var_font_body, "fontR"), ("標題字型", self.var_font_title, "fontB"))):
            self._reg_label(tk.Label(font_box, text=lbl, font=("Microsoft JhengHei UI", 9, "bold"))).grid(row=r, column=0, sticky="w", padx=(6, 8), pady=2)
            cmb = ttk.Combobox(font_box, textvariable=var, state="readonly", width=42, values=[NO_FONT])
            cmb.grid(row=r, column=1, sticky="w", pady=2)
            cmb.bind("<<ComboboxSelected>>", lambda _e, k=role, v=var: self._on_font_select(k, v.get()))
            setattr(self, "cmb_font_body" if role == "fontR" else "cmb_font_title", cmb)
        tk.Button(font_box, text="加入字型檔…", font=("Microsoft JhengHei UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=2, command=self.add_font_files).grid(row=0, column=2, rowspan=2, padx=(10, 0))
        self.lbl_font_info = self._reg_label(tk.Label(font_box, text="", font=("Microsoft JhengHei UI", 8), justify="left"))
        self.lbl_font_info.grid(row=2, column=0, columnspan=3, sticky="w", padx=6, pady=(2, 0))

        asset_grid = self._reg_frame(tk.Frame(asset_box))
        asset_grid.pack(fill=tk.X)
        for idx, (akey, alabel) in enumerate(ASSETS):
            r = idx // 2
            c = idx % 2
            cell = self._reg_frame(tk.Frame(asset_grid, padx=6, pady=4))
            cell.grid(row=r, column=c, sticky="ew", padx=(0 if c == 0 else 8, 0), pady=2)
            asset_grid.columnconfigure(c, weight=1)

            self._reg_label(tk.Label(cell, text=alabel, font=("Microsoft JhengHei UI", 9, "bold"))).pack(anchor="w")
            st_lbl = self._reg_label(tk.Label(cell, text="尚未選擇", font=("Microsoft JhengHei UI", 9)))
            st_lbl.pack(anchor="w", pady=(1, 2))
            self.asset_status_labels[akey] = st_lbl

            pv_lbl = self._reg_label(tk.Label(cell, text="", font=("Microsoft JhengHei UI", 8)))
            pv_lbl.pack(anchor="w")
            self.asset_preview_labels[akey] = pv_lbl

            b_row = self._reg_frame(tk.Frame(cell))
            b_row.pack(anchor="w", pady=(3, 0))
            tk.Button(
                b_row,
                text="選檔",
                font=("Microsoft JhengHei UI", 8, "bold"),
                relief=tk.FLAT,
                padx=8,
                pady=2,
                command=lambda k=akey: self.pick_asset(k),
            ).pack(side=tk.LEFT, padx=(0, 4))
            tk.Button(
                b_row,
                text="移除",
                font=("Microsoft JhengHei UI", 8),
                relief=tk.FLAT,
                padx=8,
                pady=2,
                command=lambda k=akey: self.remove_asset(k),
            ).pack(side=tk.LEFT)

        bgrow2 = self._reg_frame(tk.Frame(asset_box))
        bgrow2.pack(fill=tk.X, pady=(6, 0))
        self._reg_label(tk.Label(bgrow2, text="底圖填滿方式（書名頁、版權頁）：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.var_bg_fit = tk.StringVar(value=BG_FIT_LABELS["fill"])
        ttk.Combobox(bgrow2, textvariable=self.var_bg_fit, state="readonly", width=38, values=list(BG_FIT_LABELS.values())).pack(side=tk.LEFT, padx=(4, 0))

        # Layout options
        opt_box = self._reg_frame(tk.Frame(self.meta_inner, padx=10, pady=8, highlightthickness=1))
        opt_box.pack(fill=tk.X)
        self._reg_label(tk.Label(opt_box, text="排版選項", font=("Microsoft JhengHei UI", 10, "bold"))).pack(anchor="w", pady=(0, 6))

        opt_row = self._reg_frame(tk.Frame(opt_box))
        opt_row.pack(fill=tk.X)

        self._reg_label(tk.Label(opt_row, text="目錄頁位置：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.toc_var = tk.StringVar(value=self.project.toc_pos)
        ttk.Combobox(
            opt_row,
            textvariable=self.toc_var,
            state="readonly",
            width=18,
            values=["after_front_matter", "front", "end", "none"],
        ).pack(side=tk.LEFT, padx=(4, 14))

        self._reg_label(tk.Label(opt_row, text="直排英文方向：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.latin_var = tk.StringVar(value=self.project.latin_mode)
        ttk.Combobox(
            opt_row,
            textvariable=self.latin_var,
            state="readonly",
            width=12,
            values=["rotate", "upright", "fullwidth"],
        ).pack(side=tk.LEFT, padx=(4, 14))

        self._reg_label(tk.Label(opt_row, text="直中橫位數：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.tcy_entry = self._reg_entry(tk.Entry(opt_row, width=6, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
        self.tcy_entry.pack(side=tk.LEFT, padx=(4, 0), ipady=2)

    # Tab 2: Chapter Editor
    def _build_chap_tab(self) -> None:
        nav_row = self._reg_frame(tk.Frame(self.tab_chap))
        nav_row.pack(fill=tk.X, pady=(0, 6))
        self.lbl_ch_stats = self._reg_label(tk.Label(nav_row, text="字數：0", font=("Microsoft JhengHei UI", 9, "bold")))
        self.lbl_ch_stats.pack(side=tk.LEFT)

        tk.Button(nav_row, text="刪除此章", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=8, pady=2, command=self.delete_chapter).pack(side=tk.RIGHT)
        tk.Button(nav_row, text="下一章", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=8, pady=2, command=self.next_chapter).pack(side=tk.RIGHT, padx=(0, 4))
        tk.Button(nav_row, text="上一章", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=8, pady=2, command=self.prev_chapter).pack(side=tk.RIGHT, padx=(0, 4))

        title_row = self._reg_frame(tk.Frame(self.tab_chap))
        title_row.pack(fill=tk.X, pady=(0, 6))
        self._reg_label(tk.Label(title_row, text="章節標題：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.entry_ch_title = self._reg_entry(tk.Entry(title_row, font=("Microsoft JhengHei UI", 10), relief=tk.FLAT, highlightthickness=1))
        self.entry_ch_title.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 10), ipady=3)
        self.entry_ch_title.bind("<KeyRelease>", self._on_chapter_field_change)

        self._reg_label(tk.Label(title_row, text="類型：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.kind_var = tk.StringVar(value="chapter")
        self.cmb_kind = ttk.Combobox(title_row, textvariable=self.kind_var, state="readonly", width=12, values=["preface", "chapter", "side", "epilogue"])
        self.cmb_kind.pack(side=tk.LEFT, padx=(4, 0))
        self.cmb_kind.bind("<<ComboboxSelected>>", self._on_chapter_field_change)

        fmt_row = self._reg_frame(tk.Frame(self.tab_chap))
        fmt_row.pack(fill=tk.X, pady=(0, 6))
        tk.Button(fmt_row, text="B 粗體", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=8, pady=2, command=lambda: self._wrap_tags("<b>", "</b>")).pack(side=tk.LEFT, padx=(0, 4))
        tk.Button(fmt_row, text="I 斜體", font=("Microsoft JhengHei UI", 9, "italic"), relief=tk.FLAT, padx=8, pady=2, command=lambda: self._wrap_tags("<i>", "</i>")).pack(side=tk.LEFT, padx=(0, 4))
        tk.Button(fmt_row, text="code", font=("Consolas", 9), relief=tk.FLAT, padx=8, pady=2, command=lambda: self._wrap_tags("<code>", "</code>")).pack(side=tk.LEFT, padx=(0, 4))
        tk.Button(fmt_row, text="整理多餘空行", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=8, pady=2, command=self.clean_blank_lines).pack(side=tk.LEFT, padx=(0, 8))
        self._reg_label(tk.Label(fmt_row, text="每一行是一個段落；空行 = 場景分隔", font=("Microsoft JhengHei UI", 8))).pack(side=tk.LEFT)

        self.txt_body = tk.Text(self.tab_chap, height=16, font=("Microsoft JhengHei UI", 11), wrap=tk.WORD, undo=True, relief=tk.FLAT, highlightthickness=1, padx=12, pady=10)
        self.txt_body.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        self.txt_body.bind("<<Modified>>", self._on_body_modified)

        self._build_chap_images()

    # ------------------------------------------------------------------
    # 書籍類型（文字小說／繪本）
    # ------------------------------------------------------------------
    def _apply_mode(self) -> None:
        """依 project.picture_book 切換分頁、左側章節清單與匯出按鈕。"""
        pb = bool(self.project.picture_book)
        cur = self.notebook.select()
        for t in list(self.notebook.tabs()):
            self.notebook.forget(t)
        tabs = [(self.tab_meta, "  書籍資訊與匯入  ")]
        tabs += [(self.tab_pages, "  繪本頁面  ")] if pb else [(self.tab_chap, "  章節編輯  "), (self.tab_fix, "  文字整理  ")]
        tabs += [(self.tab_out, "  檢查與匯出  "), (self.tab_about, "  關於  ")]
        for frame, text in tabs:
            self.notebook.add(frame, text=text)
        try:
            self.notebook.select(cur)
        except tk.TclError:
            self.notebook.select(self.tab_meta)
        shown = str(self.left_card) in [str(x) for x in self.body_paned.panes()]
        if pb and shown:
            self.body_paned.forget(self.left_card)
        elif not pb and not shown:
            self.body_paned.add(self.left_card, before=self.right_card, minsize=230)
        if pb:
            self.pb_opts.pack(fill=tk.X, pady=(8, 0))
            self.btn_epub_hor.configure(text="匯出 EPUB 繪本（固定版式）", command=lambda: self.export_epub("pb"))
            for b in (self.btn_epub_ver, self.btn_epub_both, self.btn_chars, self.btn_docx):
                b.pack_forget()
        else:
            if self.pb_opts.winfo_manager():
                self.pb_opts.pack_forget()
            self.btn_epub_hor.configure(text="匯出 EPUB 橫版", command=lambda: self.export_epub("hor"))
            if not self.btn_epub_ver.winfo_manager():
                self.btn_epub_ver.pack(side=tk.LEFT, padx=(0, 8), after=self.btn_epub_hor)
            if not self.btn_epub_both.winfo_manager():
                self.btn_epub_both.pack(side=tk.LEFT, padx=(0, 8), after=self.btn_epub_ver)
            for b in (self.btn_chars, self.btn_docx):
                if not b.winfo_manager():
                    b.pack(side=tk.LEFT, padx=(0, 8))

    def _adopt_picture_book(self, tmp: "eng_models.ProjectState") -> None:
        """把從繪本 EPUB 還原出的書目、封面與繪本設定放進目前專案。"""
        p, tm = self.project, tmp.meta
        for k in ("title", "author", "publisher", "pub_date", "language", "summary", "pb_size", "pb_dir", "pb_copy"):
            setattr(p, k, getattr(tm, k))
        p.picture_book = True
        if "cover" in tmp.assets:
            c = tmp.assets["cover"]
            p.assets["cover"] = AssetItem(name=c.name, data=c.data)

    def _on_book_type_change(self, _event: object = None) -> None:
        self._save_editor_to_chapter()
        self.project.picture_book = self.var_book_type.get() == BOOK_TYPE_PB
        self._apply_mode()
        self._refresh_all()
        if self.project.picture_book and any(c.char_count > 0 for c in self.project.chapters):
            self.lbl_saved_status.configure(text="已切換成繪本模式：小說章節仍保留在工具裡，但不會出現在繪本 EPUB 與繪本備份 zip")
        else:
            self.lbl_saved_status.configure(text="已切換書籍類型")

    def _pick_pb_bg(self) -> None:
        from tkinter import colorchooser

        res = colorchooser.askcolor(color=self.ent_pb_bg.get().strip() or "#ffffff", title="選擇留邊底色")
        if res and res[1]:
            self.ent_pb_bg.delete(0, tk.END)
            self.ent_pb_bg.insert(0, res[1])

    def _set_thumb(self, label: tk.Label, data: Optional[bytes], key: str) -> None:
        ph = make_thumb(data) if data else None
        if ph is None:
            label.configure(image="", text="（無預覽）" if data else "")
            self._thumb_refs.pop(key, None)
        else:
            label.configure(image=ph, text="")
            self._thumb_refs[key] = ph  # 保留參照，避免被回收而不顯示

    # ------------------------------------------------------------------
    # 章節多圖：內文獨立一行寫 [[圖N]] 就把第 N 張圖放在那裡；沒標記的圖依序放章末
    # ------------------------------------------------------------------
    def _build_chap_images(self) -> None:
        f9b = ("Microsoft JhengHei UI", 9, "bold")
        f8 = ("Microsoft JhengHei UI", 8)
        box = self._reg_frame(tk.Frame(self.tab_chap, padx=10, pady=6, highlightthickness=1))
        box.pack(fill=tk.X)
        top = self._reg_frame(tk.Frame(box))
        top.pack(fill=tk.X)
        self._reg_label(tk.Label(top, text="本章插圖（可放多張）：", font=f9b)).pack(side=tk.LEFT)
        for text, cmd in (
            ("＋ 加入圖片…", self.add_chapter_images), ("換圖…", self.swap_chapter_image), ("移除", self.remove_chapter_image),
            ("▲", lambda: self.move_chapter_image(-1)), ("▼", lambda: self.move_chapter_image(1)),
            ("插入到游標處", self.place_image_marker), ("自動平均放進內文", self.auto_place_images),
        ):
            tk.Button(top, text=text, font=f8, relief=tk.FLAT, padx=8, pady=2, command=cmd).pack(side=tk.LEFT, padx=(6, 0))
        mid = self._reg_frame(tk.Frame(box))
        mid.pack(fill=tk.X, pady=(6, 0))
        self.lst_imgs = tk.Listbox(mid, height=5, width=44, font=("Microsoft JhengHei UI", 9), activestyle="none", relief=tk.FLAT, highlightthickness=1, exportselection=False)
        self.lst_imgs.pack(side=tk.LEFT, fill=tk.Y)
        self.themed_lists.append(self.lst_imgs)
        self.lst_imgs.bind("<<ListboxSelect>>", lambda _e: self._show_img_detail())
        det = self._reg_frame(tk.Frame(mid))
        det.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 0))
        self._reg_label(tk.Label(det, text="版面：", font=f9b)).grid(row=0, column=0, sticky="w", pady=2)
        self.cmb_img_size = ttk.Combobox(det, state="readonly", width=24, values=list(IMG_SIZE_LABELS.values()))
        self.cmb_img_size.grid(row=0, column=1, sticky="w", pady=2)
        self.cmb_img_size.bind("<<ComboboxSelected>>", self._on_img_field_change)
        self._reg_label(tk.Label(det, text="替代文字（留白＝裝飾圖）：", font=f9b)).grid(row=1, column=0, sticky="w", pady=2)
        self.entry_img_alt = self._reg_entry(tk.Entry(det, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
        self.entry_img_alt.grid(row=1, column=1, sticky="ew", pady=2, ipady=2)
        self.entry_img_alt.bind("<KeyRelease>", self._on_img_field_change)
        self._reg_label(tk.Label(det, text="圖說（顯示在圖旁，可留白）：", font=f9b)).grid(row=2, column=0, sticky="w", pady=2)
        self.entry_img_cap = self._reg_entry(tk.Entry(det, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
        self.entry_img_cap.grid(row=2, column=1, sticky="ew", pady=2, ipady=2)
        self.entry_img_cap.bind("<KeyRelease>", self._on_img_field_change)
        det.columnconfigure(1, weight=1)
        self.lbl_img_thumb = self._reg_label(tk.Label(mid, text="", font=f8, width=16))
        self.lbl_img_thumb.pack(side=tk.RIGHT, padx=(10, 0))
        self._reg_label(tk.Label(
            box, font=f8, justify="left", anchor="w",
            text="在內文「獨立一行」寫 [[圖1]]，那張圖就會出現在該位置；沒有標記的圖會依序放在章末。按「插入到游標處」會自動寫好標記。",
        )).pack(anchor="w", pady=(4, 0))

    def _cur_ch(self) -> ChapterItem:
        return self.project.chapters[self.project.current_idx]

    def _selected_img(self):
        sel = self.lst_imgs.curselection()
        ch = self._cur_ch()
        if sel and 0 <= int(sel[0]) < len(ch.imgs):
            return ch.imgs[int(sel[0])]
        return None

    def _img_where(self, ch: ChapterItem, n: int) -> str:
        hits = eng_models.marker_numbers(ch.body).count(n)
        if not hits:
            return "未指定位置→章末"
        paras = 0
        at = 0
        for ln in (ch.body or "").splitlines():
            m = eng_models.MARKER_LINE_RE.match(ln)
            if m:
                if int(m.group(1)) == n:
                    at = paras
                    break
            elif ln.strip():
                paras += 1
        where = "放在章首" if at < 1 else "放在第 " + str(at) + " 段後"
        return where + ("（標記重複，只有第一個有效）" if hits > 1 else "")

    def _refresh_img_list(self, select_n: Optional[int] = None) -> None:
        if not self.project.chapters:
            return
        ch = self._cur_ch()
        cur_im = self._selected_img()
        keep = select_n if select_n is not None else (cur_im.n if cur_im is not None else None)
        self.lst_imgs.delete(0, tk.END)
        for im in ch.imgs:
            self.lst_imgs.insert(tk.END, f"圖{im.n}　{im.name}　{self._img_where(ch, im.n)}")
        idx = next((i for i, im in enumerate(ch.imgs) if im.n == keep), 0 if ch.imgs else -1)
        if idx >= 0:
            self.lst_imgs.selection_set(idx)
        self._show_img_detail()

    def _show_img_detail(self) -> None:
        im = self._selected_img()
        self.cmb_img_size.set(IMG_SIZE_LABELS.get(im.size, IMG_SIZE_LABELS["auto"]) if im else "")
        self.entry_img_alt.delete(0, tk.END)
        self.entry_img_cap.delete(0, tk.END)
        if im:
            self.entry_img_alt.insert(0, im.alt or "")
            self.entry_img_cap.insert(0, im.cap or "")
        self._set_thumb(self.lbl_img_thumb, im.data if im else None, "chimg")

    def _on_img_field_change(self, _event: object = None) -> None:
        im = self._selected_img()
        if im is None:
            return
        im.size = _code_of(IMG_SIZE_LABELS, self.cmb_img_size.get(), "auto")
        im.alt = self.entry_img_alt.get().strip()
        im.cap = self.entry_img_cap.get().strip()

    def _set_body(self, text: str, cursor_line: int) -> None:
        self.txt_body.delete("1.0", tk.END)
        self.txt_body.insert("1.0", text)
        self.txt_body.mark_set(tk.INSERT, f"{cursor_line}.end")
        self.txt_body.see(tk.INSERT)
        self._on_chapter_field_change()

    def add_chapter_images(self) -> None:
        paths = filedialog.askopenfilenames(title="選擇本章插圖（可多選）", filetypes=[("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")])
        if paths:
            self._add_chapter_images_from(list(paths))

    def _add_chapter_images_from(self, paths: List[str]) -> int:
        ch = self._cur_ch()
        n = ch.next_img_no() - 1
        added = 0
        for pth in sorted(paths, key=_natural_key):
            if not pth.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            with open(pth, "rb") as fh:
                data = fh.read()
            n += 1
            added += 1
            ch.imgs.append(eng_models.ChapterImage(n=n, name=os.path.basename(pth), data=data))
        if added:
            self._refresh_img_list(select_n=n)
            self._refresh_listbox(keep_selection=True)
            self.lbl_saved_status.configure(text=f"已加入 {added} 張圖片" + ("，可用「自動平均放進內文」或「插入到游標處」安排位置" if added > 1 else ""))
        return added

    def swap_chapter_image(self) -> None:
        im = self._selected_img()
        if im is None:
            return
        pth = filedialog.askopenfilename(title="換成新圖片", filetypes=[("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")])
        if not pth:
            return
        with open(pth, "rb") as fh:
            im.data = fh.read()
        im.name = os.path.basename(pth)
        self._refresh_img_list(select_n=im.n)

    def remove_chapter_image(self) -> None:
        im = self._selected_img()
        if im is None:
            return
        if not messagebox.askyesno("移除插圖", f"移除圖{im.n}？內文裡的 [[圖{im.n}]] 標記也會一併移除。"):
            return
        ch = self._cur_ch()
        ch.imgs = [x for x in ch.imgs if x.n != im.n]
        keep: List[str] = []
        for ln in self.txt_body.get("1.0", "end-1c").split("\n"):
            m = eng_models.MARKER_LINE_RE.match(ln)
            if not (m and int(m.group(1)) == im.n):
                keep.append(ln)
        self._set_body("\n".join(keep), 1)
        self._refresh_img_list()

    def move_chapter_image(self, delta: int) -> None:
        im = self._selected_img()
        if im is None:
            return
        ch = self._cur_ch()
        i = ch.imgs.index(im)
        j = i + delta
        if 0 <= j < len(ch.imgs):
            ch.imgs[i], ch.imgs[j] = ch.imgs[j], ch.imgs[i]
            self._refresh_img_list(select_n=im.n)

    def place_image_marker(self) -> None:
        """把選取的圖放到游標處：在游標所在行的前或後插入獨立一行的 [[圖N]]（已有標記則移動）。"""
        im = self._selected_img()
        if im is None:
            return
        lines = self.txt_body.get("1.0", "end-1c").split("\n")
        line_no, col = (int(x) for x in self.txt_body.index(tk.INSERT).split("."))
        ins = line_no - 1 if col == 0 else line_no
        keep: List[str] = []
        for k, ln in enumerate(lines):
            m = eng_models.MARKER_LINE_RE.match(ln)
            if m and int(m.group(1)) == im.n:
                if k < ins:
                    ins -= 1
            else:
                keep.append(ln)
        keep.insert(ins, f"[[圖{im.n}]]")
        self._set_body("\n".join(keep), ins + 1)
        self._refresh_img_list(select_n=im.n)
        self.lbl_saved_status.configure(text=f"已在內文第 {ins + 1} 行放入 [[圖{im.n}]]")

    def auto_place_images(self) -> None:
        """把還沒指定位置的圖平均放進內文段落之間（之後可再用「插入到游標處」微調）。"""
        ch = self._cur_ch()
        have = set(eng_models.marker_numbers(self.txt_body.get("1.0", "end-1c")))
        todo = [im for im in ch.imgs if im.n not in have]
        if not todo:
            self.lbl_saved_status.configure(text="每張圖都已經指定位置了" if ch.imgs else "這章還沒有圖片")
            return
        lines = self.txt_body.get("1.0", "end-1c").split("\n")
        paras = [i for i, ln in enumerate(lines) if ln.strip() and not eng_models.MARKER_LINE_RE.match(ln)]
        if not paras:
            self.lbl_saved_status.configure(text="這章沒有內文，圖片會放在章末")
            return
        k = len(todo)
        plan = []
        for j, im in enumerate(todo):
            t = ((j + 1) * len(paras)) // (k + 1)
            plan.append((0 if t < 1 else paras[t - 1] + 1, j, im))
        for at, _j, im in sorted(plan, key=lambda x: (-x[0], -x[1])):
            lines.insert(at, f"[[圖{im.n}]]")
        self._set_body("\n".join(lines), 1)
        self._refresh_img_list()
        self.lbl_saved_status.configure(text=f"已把 {k} 張圖平均放進內文，可再用「插入到游標處」微調")

    # ------------------------------------------------------------------
    # 繪本頁面：一張圖＝一頁（文字畫在圖裡）
    # ------------------------------------------------------------------
    def _build_pages_tab(self) -> None:
        f9b = ("Microsoft JhengHei UI", 9, "bold")
        f8 = ("Microsoft JhengHei UI", 8)
        top = self._reg_frame(tk.Frame(self.tab_pages))
        top.pack(fill=tk.X, pady=(0, 6))
        self._reg_label(tk.Label(top, text="繪本頁面（一張圖＝一頁；文字請畫在圖裡）", font=("Microsoft JhengHei UI", 10, "bold"))).pack(side=tk.LEFT)
        self.lbl_pg_count = self._reg_label(tk.Label(top, text="", font=f8))
        self.lbl_pg_count.pack(side=tk.RIGHT)
        btns = self._reg_frame(tk.Frame(self.tab_pages))
        btns.pack(fill=tk.X, pady=(0, 6))
        for text, cmd in (
            ("＋ 加入頁面圖片…（可多選）", self.add_pages), ("換圖…", self.swap_page), ("移除", self.remove_page),
            ("▲ 上移", lambda: self.move_page(-1)), ("▼ 下移", lambda: self.move_page(1)),
        ):
            tk.Button(btns, text=text, font=f8, relief=tk.FLAT, padx=8, pady=3, command=cmd).pack(side=tk.LEFT, padx=(0, 6))
        body = self._reg_frame(tk.Frame(self.tab_pages))
        body.pack(fill=tk.BOTH, expand=True)
        self.lst_pages = tk.Listbox(body, width=40, font=("Microsoft JhengHei UI", 9), activestyle="none", relief=tk.FLAT, highlightthickness=1, exportselection=False)
        self.lst_pages.pack(side=tk.LEFT, fill=tk.Y)
        self.themed_lists.append(self.lst_pages)
        self.lst_pages.bind("<<ListboxSelect>>", lambda _e: self._show_page_detail())
        right = self._reg_frame(tk.Frame(body))
        right.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(12, 0))
        self.lbl_pg_thumb = self._reg_label(tk.Label(right, text="", font=f8))
        self.lbl_pg_thumb.pack(anchor="w")
        self._reg_label(tk.Label(right, text="替代文字（把這頁圖裡的文字打在這裡，視障讀者才讀得到）：", font=f9b)).pack(anchor="w", pady=(8, 2))
        self.txt_pg_alt = tk.Text(right, height=5, font=("Microsoft JhengHei UI", 10), wrap=tk.WORD, relief=tk.FLAT, highlightthickness=1, padx=8, pady=6)
        self.txt_pg_alt.pack(fill=tk.X)
        self.themed_texts.append(self.txt_pg_alt)
        self.txt_pg_alt.bind("<KeyRelease>", self._on_page_field_change)
        self._reg_label(tk.Label(right, text="目錄標題（選填；沒填的頁不列入目錄，第 1 頁固定列為「開始閱讀」）：", font=f9b)).pack(anchor="w", pady=(8, 2))
        self.entry_pg_toc = self._reg_entry(tk.Entry(right, font=("Microsoft JhengHei UI", 10), relief=tk.FLAT, highlightthickness=1))
        self.entry_pg_toc.pack(fill=tk.X, ipady=3)
        self.entry_pg_toc.bind("<KeyRelease>", self._on_page_field_change)
        self._reg_label(tk.Label(
            right, font=f8, justify="left", anchor="w", wraplength=520,
            text="一次選很多張時會依檔名排序（2 會排在 10 前面）。封面圖請放在「書籍資訊與匯入 → 圖片資源」，會自動成為第 1 頁。",
        )).pack(anchor="w", pady=(10, 0))

    def _selected_page(self):
        sel = self.lst_pages.curselection()
        if sel and 0 <= int(sel[0]) < len(self.project.pages):
            return self.project.pages[int(sel[0])]
        return None

    def _refresh_page_list(self, select: Optional[int] = None) -> None:
        pages = self.project.pages
        cur = self.lst_pages.curselection()
        keep = select if select is not None else (int(cur[0]) if cur else 0)
        self.lst_pages.delete(0, tk.END)
        for i, pg in enumerate(pages, 1):
            mark = "✔替代文字" if (pg.alt or "").strip() else "（無替代文字）"
            toc = f"　目錄：{pg.toc}" if (pg.toc or "").strip() else ""
            self.lst_pages.insert(tk.END, f"第 {i} 頁　{pg.name}　{mark}{toc}")
        if pages:
            self.lst_pages.selection_set(max(0, min(keep, len(pages) - 1)))
        self.lbl_pg_count.configure(text=f"共 {len(pages)} 頁" + ("（封面另計）" if "cover" in self.project.assets else "（尚未放封面圖）"))
        self._show_page_detail()

    def _show_page_detail(self) -> None:
        pg = self._selected_page()
        self.txt_pg_alt.delete("1.0", tk.END)
        self.entry_pg_toc.delete(0, tk.END)
        if pg:
            self.txt_pg_alt.insert("1.0", pg.alt or "")
            self.entry_pg_toc.insert(0, pg.toc or "")
        self._set_thumb(self.lbl_pg_thumb, pg.data if pg else None, "pgimg")

    def _on_page_field_change(self, _event: object = None) -> None:
        pg = self._selected_page()
        if pg is None:
            return
        pg.alt = self.txt_pg_alt.get("1.0", "end-1c").strip()
        pg.toc = self.entry_pg_toc.get().strip()
        sel = self.lst_pages.curselection()
        if sel:
            self._refresh_page_list(select=int(sel[0]))

    def add_pages(self) -> None:
        paths = filedialog.askopenfilenames(title="選擇頁面圖片（可多選）", filetypes=[("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")])
        if paths:
            self._add_pages_from(list(paths))

    def _add_pages_from(self, paths: List[str]) -> int:
        added = 0
        for pth in sorted(paths, key=_natural_key):
            if not pth.lower().endswith((".png", ".jpg", ".jpeg")):
                continue
            with open(pth, "rb") as fh:
                self.project.pages.append(eng_models.PageItem(name=os.path.basename(pth), data=fh.read()))
            added += 1
        if added:
            self._refresh_page_list(select=len(self.project.pages) - 1)
            self._refresh_stats_bar()
            self.lbl_saved_status.configure(text=f"已加入 {added} 頁")
        return added

    def swap_page(self) -> None:
        pg = self._selected_page()
        if pg is None:
            return
        pth = filedialog.askopenfilename(title="換成新圖片", filetypes=[("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")])
        if not pth:
            return
        with open(pth, "rb") as fh:
            pg.data = fh.read()
        pg.name = os.path.basename(pth)
        self._refresh_page_list()

    def remove_page(self) -> None:
        sel = self.lst_pages.curselection()
        if not sel:
            return
        i = int(sel[0])
        if not messagebox.askyesno("移除頁面", f"移除第 {i + 1} 頁？"):
            return
        self.project.pages.pop(i)
        self._refresh_page_list(select=i)
        self._refresh_stats_bar()

    def move_page(self, delta: int) -> None:
        sel = self.lst_pages.curselection()
        if not sel:
            return
        i = int(sel[0])
        j = i + delta
        if 0 <= j < len(self.project.pages):
            pgs = self.project.pages
            pgs[i], pgs[j] = pgs[j], pgs[i]
            self._refresh_page_list(select=j)

    # Tab 3: Text Fix
    def _build_fix_tab(self) -> None:
        opts_row = self._reg_frame(tk.Frame(self.tab_fix))
        opts_row.pack(fill=tk.X, pady=(0, 6))
        for k, lbl in FIXOPTS:
            var = tk.BooleanVar(value=self.project.fix_opts.get(k, True))
            self.fix_vars[k] = var
            cb = tk.Checkbutton(opts_row, text=lbl, variable=var, font=("Microsoft JhengHei UI", 9))
            cb.pack(side=tk.LEFT, padx=(0, 10))

        act_row = self._reg_frame(tk.Frame(self.tab_fix))
        act_row.pack(fill=tk.X, pady=(0, 8))
        self._reg_label(tk.Label(act_row, text="範圍：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.fix_scope_var = tk.StringVar(value="cur")
        ttk.Combobox(act_row, textvariable=self.fix_scope_var, state="readonly", width=16, values=["cur", "all"]).pack(side=tk.LEFT, padx=(4, 10))

        tk.Button(act_row, text="預覽差異", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=3, command=self.preview_text_fix).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(act_row, text="套用整理", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=10, pady=3, command=self.apply_text_fix).pack(side=tk.LEFT, padx=(0, 6))
        tk.Button(act_row, text="復原上一次", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=10, pady=3, command=self.undo_text_fix).pack(side=tk.LEFT)

        self._reg_label(tk.Label(self.tab_fix, text="用語對照表（格式：舊詞=新詞，空白或換行分隔）：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(anchor="w", pady=(0, 3))
        self.txt_terms = tk.Text(self.tab_fix, height=7, font=("Consolas", 9), wrap=tk.WORD, relief=tk.FLAT, highlightthickness=1, padx=8, pady=6)
        self.txt_terms.pack(fill=tk.X, pady=(0, 8))

        self._reg_label(tk.Label(self.tab_fix, text="差異與執行紀錄：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(anchor="w", pady=(0, 3))
        self.txt_fix_log = tk.Text(self.tab_fix, height=10, font=("Consolas", 9), wrap=tk.WORD, relief=tk.FLAT, highlightthickness=1, padx=8, pady=6)
        self.txt_fix_log.pack(fill=tk.BOTH, expand=True)
        self.txt_fix_log.insert("1.0", "尚未執行。")

    # Tab 4: Check & Export
    def _build_out_tab(self) -> None:
        font_b = ("Microsoft JhengHei UI", 9, "bold")
        font_n = ("Microsoft JhengHei UI", 9)
        font_s = ("Microsoft JhengHei UI", 8)
        head = ("Microsoft JhengHei UI", 10, "bold")

        def mk(parent: tk.Frame, text: str, cmd, accent: bool = False) -> tk.Button:
            b = tk.Button(parent, text=text, font=font_b if accent else font_n, relief=tk.FLAT, padx=12, pady=5, command=cmd)
            b.pack(side=tk.LEFT, padx=(0, 8))
            (self.out_accent_btns if accent else self.out_plain_btns).append(b)
            return b

        # --- 工作資料夾 ---
        self._reg_label(tk.Label(self.tab_out, text="工作資料夾（字型、書籍、epubcheck.jar、HTML 版放這裡）", font=head)).pack(anchor="w")
        wd_row = self._reg_frame(tk.Frame(self.tab_out))
        wd_row.pack(fill=tk.X, pady=(2, 0))
        self.lbl_work_dir = self._reg_label(tk.Label(wd_row, text="", font=font_n))
        self.lbl_work_dir.pack(side=tk.LEFT, padx=(0, 10))
        mk(wd_row, "更換…", self.choose_work_dir)
        mk(wd_row, "重新掃描", self._refresh_out_options)
        mk(wd_row, "建立標準資料夾", self.create_standard_dirs)
        self.lbl_work_info = self._reg_label(tk.Label(self.tab_out, text="", font=font_s, justify="left"))
        self.lbl_work_info.pack(anchor="w", pady=(0, 6))

        # --- EPUB 輸出 ---
        self._reg_label(tk.Label(self.tab_out, text="EPUB 輸出", font=head)).pack(anchor="w")
        epub_row = self._reg_frame(tk.Frame(self.tab_out))
        epub_row.pack(fill=tk.X, pady=(2, 4))
        self.epub_row = epub_row
        self.btn_epub_hor = mk(epub_row, "匯出 EPUB 橫版", lambda: self.export_epub("hor"), True)
        self.btn_epub_ver = mk(epub_row, "匯出 EPUB 直版", lambda: self.export_epub("ver"), True)
        self.btn_epub_both = mk(epub_row, "兩種都匯出…", lambda: self.export_epub("both"), True)
        self.btn_epubcheck = mk(epub_row, "EPUBCheck 驗證", self.run_epubcheck)
        self.var_autocheck = tk.BooleanVar(value=bool(self.cfg.get("auto_check", True)))
        self.chk_autocheck = tk.Checkbutton(epub_row, text="匯出後自動驗證", variable=self.var_autocheck, command=self._save_font_prefs, font=font_n)
        self.out_checks.append(self.chk_autocheck)
        # 找不到 epubcheck.jar（或 Java）時顯示的提醒列
        self.ec_row = self._reg_frame(tk.Frame(self.tab_out))
        self.lbl_ec_hint = self._reg_label(tk.Label(self.ec_row, text="", font=font_s, justify="left"))
        self.lbl_ec_hint.pack(side=tk.LEFT, padx=(0, 10))
        self.btn_ec_download = mk(self.ec_row, "下載 EPUBCheck", lambda: webbrowser.open("https://github.com/w3c/epubcheck/releases/latest"))
        self.btn_java_download = mk(self.ec_row, "下載 Java", lambda: webbrowser.open("https://adoptium.net/"))

        # --- 字型縮減（工作資料夾或專案裡有字型才顯示） ---
        sub_row = self._reg_frame(tk.Frame(self.tab_out))
        self.sub_row = sub_row
        ft_ok = font_subset.available()
        self.var_subset = tk.BooleanVar(value=bool(self.cfg.get("font_subset", True)) and ft_ok)
        self.var_union = tk.BooleanVar(value=bool(self.cfg.get("font_union", False)))
        self.var_fmt = tk.StringVar(value=self.cfg.get("font_format", DEFAULT_FORMAT))
        if self.var_fmt.get() not in FORMAT_CHOICES:
            self.var_fmt.set(DEFAULT_FORMAT)
        r1 = self._reg_frame(tk.Frame(sub_row))
        r1.pack(fill=tk.X)
        chk = tk.Checkbutton(r1, text="匯出 EPUB 時依實際用字縮減內嵌字型", variable=self.var_subset, command=self._save_font_prefs, font=font_n, state=tk.NORMAL if ft_ok else tk.DISABLED)
        chk.pack(side=tk.LEFT, padx=(0, 10))
        self.out_checks.append(chk)
        self._reg_label(tk.Label(r1, text="輸出格式：", font=font_n)).pack(side=tk.LEFT)
        cmb = ttk.Combobox(r1, textvariable=self.var_fmt, state="readonly", width=10, values=list(FORMAT_CHOICES))
        cmb.pack(side=tk.LEFT, padx=(2, 10))
        cmb.bind("<<ComboboxSelected>>", lambda _e: self._save_font_prefs())
        self._reg_label(tk.Label(r1, text=font_subset.status_text(), font=font_s)).pack(side=tk.LEFT)
        r2 = self._reg_frame(tk.Frame(sub_row))
        r2.pack(fill=tk.X)
        self.chk_union = tk.Checkbutton(r2, text="合併字庫：納入工作資料夾內其他書籍的用字", variable=self.var_union, command=self._save_font_prefs, font=font_n)
        self.chk_union.pack(side=tk.LEFT, padx=(0, 10))
        self.out_checks.append(self.chk_union)
        self.lbl_union_info = self._reg_label(tk.Label(r2, text="", font=font_s))
        self.lbl_union_info.pack(side=tk.LEFT)
        r3 = self._reg_frame(tk.Frame(sub_row))
        r3.pack(fill=tk.X, pady=(4, 0))
        mk(r3, "試算字型大小…", self.estimate_font_sizes)
        mk(r3, "批次縮減資料夾字型…", self.batch_subset_fonts)

        # --- 預覽：改用 HTML 版 ---
        self._reg_label(tk.Label(self.tab_out, text="預覽（請用 HTML 版；這裡不另做預覽）", font=head)).pack(anchor="w", pady=(8, 0))
        self._reg_label(
            tk.Label(
                self.tab_out, font=font_s, justify="left", anchor="w",
                text=(
                    "HTML 版的「預覽」分頁直接用實際打包的 XHTML 與 CSS 顯示橫排與直排，比這裡自己拼的展示更接近閱讀器。\n"
                    "① 按「匯出預覽用 zip」存檔（含章節、封面、書目；不含字型，所以很小，預覽會用系統字型）。\n"
                    "② 按「開啟 HTML 版」（會自動用本機伺服器開啟），在「書籍資訊 → 匯入」把這個 zip 拖進去（或按「選擇檔案」）。\n"
                    "③ 切到「預覽」分頁，檢查橫排與直排的排版。\n"
                    "④ 確認沒問題，回到這裡：匯出 EPUB（會縮減字型）→ EPUBCheck 驗證。\n"
                    "※ 用「開啟 HTML 版」時，HTML 版會自動載入 woff/ 字型庫（依 manifest.json 的內文／標題設定）；直接雙擊 html 檔則讀不到本機字型。"
                ),
            )
        ).pack(anchor="w", pady=(2, 4))
        pv_row = self._reg_frame(tk.Frame(self.tab_out))
        pv_row.pack(fill=tk.X, pady=(0, 6))
        mk(pv_row, "匯出預覽用 zip（不含字型）", lambda: self.export_folder_zip(preview=True), True)
        self.btn_open_html = mk(pv_row, "開啟 HTML 版（本機伺服器）", self.open_html_editor)
        self.lbl_html_hint = self._reg_label(tk.Label(pv_row, text="", font=font_s))

        self._reg_label(tk.Label(self.tab_out, text="⚠ 本工具的「執行檢查」只是預檢，不能取代 EPUBCheck。上架（Pubu、Readmoo、Kobo、Apple Books）前請務必用 EPUBCheck 驗證。", font=font_n)).pack(anchor="w", pady=(0, 6))

        self._reg_label(tk.Label(self.tab_out, text="檢查與其他匯出", font=head)).pack(anchor="w")
        top_btns = self._reg_frame(tk.Frame(self.tab_out))
        top_btns.pack(fill=tk.X, pady=(2, 8))
        mk(top_btns, "執行檢查", self.run_check, True)
        mk(top_btns, "匯出原稿資料夾 (.zip)", self.export_folder_zip, True)
        mk(top_btns, "匯出 metadata.ini", self.export_metadata_ini)
        self.btn_chars = mk(top_btns, "匯出 chars.txt", self.export_chars_txt)
        self.btn_docx = mk(top_btns, "匯出 Word (.docx)", self.export_docx_text)

        self.lbl_check_summary = self._reg_label(tk.Label(self.tab_out, text="", font=("Microsoft JhengHei UI", 9, "bold")))
        self.lbl_check_summary.pack(anchor="w", pady=(0, 4))

        self.txt_check_out = tk.Text(self.tab_out, height=12, font=("Consolas", 9), wrap=tk.WORD, relief=tk.FLAT, highlightthickness=1, padx=10, pady=8)
        self.txt_check_out.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        danger_row = self._reg_frame(tk.Frame(self.tab_out))
        danger_row.pack(anchor="w")
        tk.Button(danger_row, text="清空重設專案", font=font_n, relief=tk.FLAT, padx=10, pady=4, command=self.reset_project).pack(side=tk.LEFT)

        self._ec_jar = ""
        self.notebook.bind("<<NotebookTabChanged>>", lambda _e: self._refresh_out_options())
        self._refresh_out_options()

    # Project <-> UI
    def _load_project_to_ui(self) -> None:
        m = self.project
        for k, ent in self.meta_entries.items():
            ent.delete(0, tk.END)
            ent.insert(0, str(getattr(m, k, "") or ""))
        self.txt_summary.delete("1.0", tk.END)
        self.txt_summary.insert("1.0", m.summary or "")
        self.toc_var.set(m.toc_pos)
        self.latin_var.set(m.latin_mode)
        self.tcy_entry.delete(0, tk.END)
        self.tcy_entry.insert(0, str(m.tcy_digits))
        self.var_book_type.set(BOOK_TYPE_PB if m.picture_book else BOOK_TYPE_NOVEL)
        self.ent_pb_size.delete(0, tk.END)
        self.ent_pb_size.insert(0, m.pb_size or "auto")
        self.var_pb_dir.set(PB_DIR_LABELS.get(m.pb_dir, PB_DIR_LABELS["ltr"]))
        self.var_pb_fit.set(PB_FIT_LABELS.get(m.pb_fit, PB_FIT_LABELS["contain"]))
        self.ent_pb_bg.delete(0, tk.END)
        self.ent_pb_bg.insert(0, m.pb_bg or "#ffffff")
        self.var_pb_copy.set(bool(m.pb_copy))
        self.var_bg_fit.set(BG_FIT_LABELS.get(m.bg_fit, BG_FIT_LABELS["fill"]))
        self.txt_terms.delete("1.0", tk.END)
        self.txt_terms.insert("1.0", m.terms_text or TERMS_DEFAULT)
        for k, var in self.fix_vars.items():
            var.set(bool(m.fix_opts.get(k, True)))
        self._refresh_assets_ui()
        self._apply_mode()
        self._refresh_page_list()

    def _save_meta_from_ui(self) -> None:
        m = self.project
        for k, ent in self.meta_entries.items():
            setattr(m, k, ent.get().strip())
        m.summary = self.txt_summary.get("1.0", "end-1c")
        m.picture_book = self.var_book_type.get() == BOOK_TYPE_PB
        m.pb_size = self.ent_pb_size.get().strip() or "auto"
        m.pb_dir = _code_of(PB_DIR_LABELS, self.var_pb_dir.get(), "ltr")
        m.pb_fit = _code_of(PB_FIT_LABELS, self.var_pb_fit.get(), "contain")
        bgc = self.ent_pb_bg.get().strip()
        m.pb_bg = bgc if re.fullmatch(r"#[0-9a-fA-F]{6}", bgc) else "#ffffff"
        m.pb_copy = bool(self.var_pb_copy.get())
        m.bg_fit = _code_of(BG_FIT_LABELS, self.var_bg_fit.get(), "fill")
        m.toc_pos = self.toc_var.get()
        m.latin_mode = self.latin_var.get()
        try:
            m.tcy_digits = max(0, int(self.tcy_entry.get().strip() or "0"))
        except ValueError:
            m.tcy_digits = 4
        m.terms_text = self.txt_terms.get("1.0", "end-1c")
        for k, var in self.fix_vars.items():
            m.fix_opts[k] = bool(var.get())
        self.lbl_meta_saved.configure(text="已套用")
        self.lbl_saved_status.configure(text="已更新設定")
        self._refresh_stats_bar()

    def _pool_add(self, item: AssetItem) -> None:
        self.project.font_pool[item.name] = item

    def _scan_work_dir(self) -> None:
        wd = self.work_dir
        self.dir_fonts = font_subset.scan_fonts(layout.font_dirs(wd))
        self.woff_fonts = {n: pth for n, pth in font_subset.scan_fonts(layout.woff_dir(wd)).items() if n not in self.dir_fonts}
        self.dir_sources = corpus.list_sources(layout.book_dirs(wd))
        self.html_editor = html_server.find_html_editor(wd)

    def _font_path(self, name: str) -> str:
        return self.dir_fonts.get(name) or self.woff_fonts.get(name) or ""

    def create_standard_dirs(self) -> None:
        made = layout.ensure_dirs(self.work_dir)
        self._refresh_assets_ui()
        lines = "\n".join(f"  {n}/　{layout.DIR_PURPOSE[n]}" for n in layout.ALL_DIRS)
        messagebox.showinfo("標準資料夾", (f"已建立：{'、'.join(made)}\n\n" if made else "標準資料夾都已存在。\n\n") + lines)

    def _select_dir_font(self, role: str, name: str) -> bool:
        """選用字型：已在字型池就直接用；否則從工作資料夾讀入（只有被選用的才讀，不會一次載入全部）。"""
        item = self.project.font_pool.get(name)
        if item is None:
            path = self._font_path(name)
            if not path:
                return False
            with open(path, "rb") as fh:
                item = AssetItem(name=name, data=fh.read(), path=path)
            self._pool_add(item)
        self.project.assets[role] = item
        return True

    def _auto_select_dir_fonts(self) -> None:
        """還沒選字型、工作資料夾又有字型時，依偏好自動選內文字型與標題字型（可在下拉改成「（不使用）」）。"""
        self._scan_work_dir()
        pool = list(self.dir_fonts) or list(self.woff_fonts)  # 有原始字型就用原始字型（依本書用字重新縮減）；只有 woff 字型庫才用它
        if "fontR" in self.project.assets or "fontB" in self.project.assets or not pool:
            return
        body, title = font_subset.pick_default_fonts(pool)
        picked = [n for r, n in (("fontR", body), ("fontB", title)) if n and self._select_dir_font(r, n)]
        if picked:
            self._refresh_assets_ui()
            self.lbl_saved_status.configure(text="已自動選用工作資料夾內的字型")

    def choose_work_dir(self) -> None:
        folder = filedialog.askdirectory(title="選擇工作資料夾", initialdir=self.work_dir)
        if not folder:
            return
        self.work_dir = folder
        self.cfg["work_dir"] = folder
        save_config(self.cfg)
        self._auto_select_dir_fonts()
        self._refresh_assets_ui()

    def _refresh_font_selectors(self) -> None:
        pool = self.project.font_pool
        for k in ("fontR", "fontB"):  # 已選用的字型一定要在池中
            it = self.project.assets.get(k)
            if it is not None and it.name not in pool:
                pool[it.name] = it
        names = [NO_FONT] + sorted(set(pool) | set(self.dir_fonts) | set(self.woff_fonts))
        for cmb, var, k in ((self.cmb_font_body, self.var_font_body, "fontR"), (self.cmb_font_title, self.var_font_title, "fontB")):
            cmb.configure(values=names)
            it = self.project.assets.get(k)
            var.set(it.name if it is not None else NO_FONT)
        total = len(set(pool) | set(self.dir_fonts) | set(self.woff_fonts))
        if total:
            self.lbl_font_info.configure(text=f"可選字型 {total} 個（font/ {len(self.dir_fonts)}、woff/ {len(self.woff_fonts)}、已載入 {len(pool)}）。內文字型用於內文；標題字型只用在章名與各級標題。")
        else:
            self.lbl_font_info.configure(text="尚未偵測到字型檔。把字型放進工作資料夾的 font/（到「檢查與匯出」可建立標準資料夾），或按「加入字型檔…」。")

    def _on_font_select(self, role: str, name: str) -> None:
        if name == NO_FONT or not self._select_dir_font(role, name):
            self.project.assets.pop(role, None)
        self._refresh_out_options()

    def add_font_files(self) -> None:
        paths = filedialog.askopenfilenames(title="加入字型檔", filetypes=[("字型檔案", "*.woff *.woff2 *.otf *.ttf"), ("所有檔案", "*.*")])
        added: List[str] = []
        for pth in paths:
            with open(pth, "rb") as fh:
                self._pool_add(AssetItem(name=os.path.basename(pth), data=fh.read(), path=pth))
            added.append(os.path.basename(pth))
        if added:
            self._refresh_assets_ui()
            self.lbl_saved_status.configure(text=f"已加入 {len(added)} 個字型")

    def _refresh_assets_ui(self) -> None:
        self._refresh_font_selectors()
        self._refresh_out_options()
        for k, _lbl in ASSETS:
            item = self.project.assets.get(k)
            st_lbl = self.asset_status_labels[k]
            pv_lbl = self.asset_preview_labels[k]
            if not item:
                st_lbl.configure(text="尚未選擇")
                pv_lbl.configure(text="")
            else:
                st_lbl.configure(text=f"{item.name} ({len(item.data):,} bytes)")
                pv_lbl.configure(text=item.path or "已載入記憶體")

    # Asset & Chapter Image operations
    def pick_asset(self, key: str) -> None:
        ftypes = [("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")]
        path = filedialog.askopenfilename(title="選擇資源檔案", filetypes=ftypes)
        if not path:
            return
        with open(path, "rb") as f:
            data = f.read()
        self.project.assets[key] = AssetItem(name=os.path.basename(path), data=data, path=path)
        self._refresh_assets_ui()
        self.lbl_saved_status.configure(text=f"已載入 {os.path.basename(path)}")

    def remove_asset(self, key: str) -> None:
        if key in self.project.assets:
            del self.project.assets[key]
        self._refresh_assets_ui()

    # Import (.txt, .html, .htm, .docx, .epub, .zip, .ini, images, fonts)
    def import_files_dialog(self) -> None:
        paths = filedialog.askopenfilenames(
            title="選擇要匯入的檔案",
            filetypes=[
                ("支援的稿件與資源", "*.txt *.html *.htm *.docx *.epub *.zip *.ini *.png *.jpg *.jpeg *.woff *.woff2 *.otf *.ttf"),
                ("所有檔案", "*.*"),
            ],
        )
        if paths:
            self._import_paths(list(paths))

    def import_folder_dialog(self) -> None:
        folder = filedialog.askdirectory(title="選擇原稿或章節資料夾")
        if not folder:
            return
        collected: List[str] = []
        for root_dir, _dirs, files in os.walk(folder):
            for fn in sorted(files):
                if fn.startswith(".") or fn.lower() in ("thumbs.db", "desktop.ini"):
                    continue
                collected.append(os.path.join(root_dir, fn))
        if collected:
            self._import_paths(collected)

    def _parse_metadata_ini_text(self, text: str) -> None:
        key_map = {
            "書名": "title",
            "作者": "author",
            "author": "author",
            "出版者": "publisher",
            "出版日期": "pub_date",
            "版次": "version",
            "定價": "price",
            "ISBN": "isbn",
            "language": "language",
            "系列": "series",
            "系列名稱": "series",
            "系列序號": "series_pos",
            "系列順序": "series_pos",
            "版權": "copyright_decl",
            "出版者地址": "address",
            "聯絡資訊": "contact",
            "字型名稱": "font_name",
            "字型授權": "font_license",
            "主題": "subjects",
            "簡介": "summary",
            "底圖填滿": "bg_fit",
            "繪本": "picture_book",
            "頁面尺寸": "pb_size",
            "翻頁方向": "pb_dir",
            "填滿方式": "pb_fit",
            "背景色": "pb_bg",
            "附版權頁": "pb_copy",
        }
        subjects_list: List[str] = []
        in_summary = False
        sum_lines: List[str] = []

        for raw in text.splitlines():
            s = raw.strip()
            if not in_summary:
                hint = font_subset.match_font_hint(s)  # font：檔名 / fontB：檔名
                if hint:
                    self._ini_font_hints[hint[0]] = hint[1]
                    continue
            if "：" in s:
                k_raw, v_raw = s.split("：", 1)
                k_clean = k_raw.strip()
                v_clean = v_raw.strip()
                if k_clean in key_map:
                    if in_summary:
                        self.project.summary = "\n".join(sum_lines).strip()
                        in_summary = False
                        sum_lines = []
                    target = key_map[k_clean]
                    if target == "subjects":
                        if v_clean:
                            subjects_list.append(v_clean)
                    elif target == "summary":
                        in_summary = True
                        if v_clean:
                            sum_lines.append(v_clean)
                    elif target in ("picture_book", "pb_copy"):
                        setattr(self.project, target, v_clean.lower() in ("1", "true", "yes", "是"))
                    else:
                        setattr(self.project, target, v_clean)
                    continue
            if in_summary:
                sum_lines.append(raw.rstrip())

        if in_summary:
            self.project.summary = "\n".join(sum_lines).strip()
        if subjects_list:
            self.project.subjects = ", ".join(subjects_list)

    @staticmethod
    def _kind_of_title(title: str) -> str:
        """章名 → 章節種類（與 HTML 版 kindOf 相同）。"""
        n = re.search(r"\d+", title)
        if "序" in title or (n is not None and int(n.group(0)) == 0):
            return "preface"
        if re.search(r"後記|跋", title):
            return "epilogue"
        if re.search(r"番外|外傳", title):
            return "side"
        return "chapter"

    def _extract_docx_chapters_or_text(self, data: bytes, stem: str) -> Tuple[List[ChapterItem], Optional[str]]:
        import io

        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            if "word/document.xml" not in zf.namelist():
                raise ValueError("找不到 word/document.xml")
            doc_xml = zf.read("word/document.xml")
            styles_xml = zf.read("word/styles.xml") if "word/styles.xml" in zf.namelist() else None

        w_ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        h1_style_ids = set()
        if styles_xml:
            s_root = ET.fromstring(styles_xml)
            for st in s_root.findall(f".//{w_ns}style"):
                sid = st.get(f"{w_ns}styleId") or ""
                nm_el = st.find(f"{w_ns}name")
                ol_el = st.find(f"{w_ns}outlineLvl")
                nm = (nm_el.get(f"{w_ns}val") if nm_el is not None else "") or ""
                ol = (ol_el.get(f"{w_ns}val") if ol_el is not None else "") or ""
                if re.match(r"^(heading ?1|標題 ?1|标题 ?1)$", nm.strip(), re.I) or ol == "0":
                    h1_style_ids.add(sid)

        d_root = ET.fromstring(doc_xml)
        body_el = d_root.find(f"{w_ns}body")
        blocks: List[Tuple[bool, str]] = []
        if body_el is not None:
            for p in body_el.findall(f"{w_ns}p"):
                texts = [t.text or "" for t in p.findall(f".//{w_ns}t")]
                line = "".join(texts).strip()
                if not line:
                    continue
                pPr = p.find(f"{w_ns}pPr")
                is_h1 = False
                if re.fullmatch(r"[＊*]|＊＊＊|\*\*\*|\*\s\*\s\*", line):
                    blocks.append((False, ""))  # 匯出時空行會寫成「＊」，讀回來還原成空行
                    continue
                if pPr is not None:
                    pStyle = pPr.find(f"{w_ns}pStyle")
                    outline = pPr.find(f"{w_ns}outlineLvl")
                    sid = (pStyle.get(f"{w_ns}val") if pStyle is not None else "") or ""
                    ol = (outline.get(f"{w_ns}val") if outline is not None else "") or ""
                    if sid in h1_style_ids or ol == "0":
                        is_h1 = True
                blocks.append((is_h1, line))

        h1_count = sum(1 for h, _ in blocks if h)
        if h1_count >= 2:
            chs: List[ChapterItem] = []
            mode: Optional[str] = None
            cur_ch: Optional[ChapterItem] = None
            sum_lines: List[str] = []
            ch_lines_by_id: Dict[int, List[str]] = {}
            for is_h1, txt in blocks:
                if is_h1:
                    cur_ch = None
                    if re.match(r"^(目錄|目次|contents|table of contents)$", txt, re.I):
                        mode = "skip"
                        continue
                    if txt == "故事簡介":
                        mode = "sum"
                        continue
                    mode = "ch"
                    cur_ch = ChapterItem(title=txt, kind=self._kind_of_title(txt), body="")
                    chs.append(cur_ch)
                    ch_lines = []
                    ch_lines_by_id[id(cur_ch)] = ch_lines
                else:
                    if mode == "ch" and cur_ch is not None:
                        ch_lines_by_id[id(cur_ch)].append(txt)
                    elif mode == "sum":
                        sum_lines.append(txt)
            for c in chs:
                c.body = "\n".join(ch_lines_by_id[id(c)]).strip()
            return chs, ("\n".join(sum_lines).strip() if sum_lines else None)

        full_text = "\n".join(t for _, t in blocks)
        clean_t = re.sub(r"^\d+[._\-、\s]+", "", stem).strip() or stem
        return [ChapterItem(title=clean_t, kind="chapter", body=full_text)], None

    def _extract_epub_chapters(self, data: bytes) -> List[ChapterItem]:
        import io
        from html.parser import HTMLParser

        class SimpleTextExtractor(HTMLParser):
            def __init__(self) -> None:
                super().__init__()
                self.lines: List[str] = []
                self.buf: List[str] = []
                self.title_text: str = ""
                self._in_heading = False
                self._heading_buf: List[str] = []
                self._cap = False  # 圖說（div.caption／figcaption）不是內文

            def handle_starttag(self, tag: str, attrs) -> None:
                t = tag.lower()
                classes = (dict(attrs).get("class") or "").split()
                if t == "figcaption" or (t == "div" and "caption" in classes):
                    self._cap = True
                    return
                if t in ("h1", "h2", "h3"):
                    self._in_heading = True
                    self._heading_buf = []
                elif t in ("p", "div", "br", "li", "blockquote"):
                    if self.buf:
                        joined = "".join(self.buf).strip()
                        if joined:
                            self.lines.append(joined)
                        self.buf = []

            def handle_endtag(self, tag: str) -> None:
                t = tag.lower()
                if self._cap and t in ("div", "figcaption"):
                    self._cap = False
                    return
                if t in ("h1", "h2", "h3") and self._in_heading:
                    self._in_heading = False
                    ht = "".join(self._heading_buf).strip()
                    if ht and not self.title_text:
                        self.title_text = ht
                    self._heading_buf = []
                elif t in ("p", "div", "li", "blockquote"):
                    if self.buf:
                        joined = "".join(self.buf).strip()
                        if joined:
                            self.lines.append(joined)
                        self.buf = []

            def handle_data(self, data_str: str) -> None:
                if self._cap:
                    return
                if self._in_heading:
                    self._heading_buf.append(data_str)
                else:
                    self.buf.append(data_str)

            def finish(self) -> Tuple[str, str]:
                if self.buf:
                    joined = "".join(self.buf).strip()
                    if joined:
                        self.lines.append(joined)
                    self.buf = []
                return self.title_text, "\n".join(self.lines).strip()

        chapters: List[ChapterItem] = []
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            names = [n for n in zf.namelist() if n.lower().endswith((".xhtml", ".html", ".htm"))]
            skip_re = re.compile(r"(^|/)(nav|toc|cover|title_page|copyright|intro)\.(xhtml|html?)$", re.I)
            idx = 0
            for n in sorted(names):
                if skip_re.search(n):
                    continue
                idx += 1
                raw_html = decode_bytes(zf.read(n))
                parser = SimpleTextExtractor()
                parser.feed(raw_html)
                t_head, body_txt = parser.finish()
                title = t_head or f"第{idx}章"
                chapters.append(ChapterItem(title=title, kind="chapter", body=body_txt))
        return chapters

    def _merge_docx(self, docx_chapters: List[ChapterItem], summary: Optional[str]) -> str:
        """Word 匯入＝逐章取代：只動內容有變的章節，Word 檔裡沒有的章節完全不動（規則見 import_rules.py）。"""
        if not any(c.char_count > 0 for c in self.project.chapters):
            self.project.chapters = docx_chapters
            self.project.current_idx = 0
            if summary:
                self.project.summary = summary
            return f"（Word 匯入 {len(docx_chapters)} 章）"
        plan = import_rules.plan_merge(self.project.chapters, docx_chapters)
        if plan.changes == 0:
            return "（Word 內容和目前的章節一樣，沒有任何變更）"
        if not messagebox.askyesno("Word 逐章取代", import_rules.describe(plan)):
            return "（Word 逐章取代已取消）"
        import_rules.apply_merge(self.project.chapters, plan)
        if summary:
            self.project.summary = summary
        return "（" + import_rules.summary_text(plan) + "）"

    def _import_paths(self, paths: List[str]) -> None:
        import io

        raw_entries: List[Tuple[str, bytes]] = []
        for p in paths:
            ext = os.path.splitext(p)[1].lower()
            with open(p, "rb") as f:
                content = f.read()
            if ext == ".zip":
                try:
                    with zipfile.ZipFile(io.BytesIO(content), "r") as zf:
                        for info in zf.infolist():
                            if info.is_dir():
                                continue
                            bname = os.path.basename(info.filename)
                            if not bname or bname.startswith(".") or info.filename.startswith("__MACOSX/"):
                                continue
                            raw_entries.append((bname, zf.read(info.filename)))
                except zipfile.BadZipFile:
                    messagebox.showwarning("匯入提醒", f"{os.path.basename(p)} 不是有效的 ZIP 檔案。")
            else:
                raw_entries.append((os.path.basename(p), content))

        self._sync_from_ui()  # 編輯器裡還沒存回章節的文字，也要納入比對
        self._ini_font_hints = {}
        # .zip＝整本代入：書目與圖片先歸零，再放入 zip 內的版本；取消時還原。Word＝逐章取代（見 _merge_docx）。
        has_zip = any(os.path.splitext(p)[1].lower() == ".zip" for p in paths)
        snap_assets = dict(self.project.assets)
        snap_pages = list(self.project.pages)
        snap_meta = {k: getattr(self.project, k) for k in META_FIELDS}
        keep_fonts = {k: self.project.assets[k] for k in ("fontR", "fontB") if k in self.project.assets}
        if has_zip:
            defaults = BookProject()
            for k in META_FIELDS:
                setattr(self.project, k, getattr(defaults, k))
            self.project.assets = {}
            self.project.pages = []
        font_batch: Dict[str, AssetItem] = {}
        imported_chapters: List[ChapterItem] = []
        docx_chapters: List[ChapterItem] = []
        docx_target = imported_chapters if has_zip else docx_chapters
        images_by_stem: Dict[str, AssetItem] = {}
        inis_by_stem: Dict[str, str] = {}  # 圖片同名 .ini 的原文（替代文字／圖說／版面／目錄標題）
        pages_new: List[eng_models.PageItem] = []
        pages_loose = False
        pend_summary: Optional[str] = None
        notes: List[str] = []

        for fname, data in raw_entries:
            ext = os.path.splitext(fname)[1].lower()
            stem = os.path.splitext(fname)[0]
            lo = stem.lower()
            try:
                if ext == ".ini":
                    txt = decode_bytes(data)
                    if lo in ("metadata", "index"):
                        self._parse_metadata_ini_text(txt)
                    else:
                        inis_by_stem[stem] = txt
                elif ext in (".png", ".jpg", ".jpeg"):
                    asset = AssetItem(name=fname, data=data)
                    if lo == "cover":
                        self.project.assets["cover"] = asset
                    elif lo == "background":
                        self.project.assets["bg"] = asset
                    elif lo == "joez":
                        self.project.assets["titleLogo"] = asset
                    elif lo in ("wenyao", "logo"):
                        self.project.assets["pubLogo"] = asset
                    else:
                        images_by_stem[stem] = asset
                elif ext in font_subset.FONT_EXTS:
                    font_batch[fname] = AssetItem(name=fname, data=data)
            except Exception as exc:
                notes.append(f"{fname}：{exc}")

        # 字型：metadata.ini 的 font（內文）/ fontB（標題）優先，沒指定的才依檔名判斷
        for hinted in self._ini_font_hints.values():  # ini 指定的字型不在這次匯入、但在工作資料夾裡 → 從資料夾讀入
            base = os.path.basename(hinted)
            hpath = self._font_path(base) if base else ""
            if hpath and base not in font_batch:
                with open(hpath, "rb") as fh:
                    font_batch[base] = AssetItem(name=base, data=fh.read(), path=hpath)
        if font_batch or self._ini_font_hints:
            for item in font_batch.values():
                self._pool_add(item)  # 資料夾內所有字型都進字型池，之後可從下拉選單改選
            assigned, font_notes = font_subset.assign_fonts(font_batch, self._ini_font_hints, self.project.assets)
            self.project.assets.update(assigned)
            notes.extend(font_notes)
        if has_zip and not font_batch and not self._ini_font_hints:
            self.project.assets.update(keep_fonts)  # zip 沒帶字型（例如預覽用 zip）就沿用目前已選的字型

        for fname, data in raw_entries:
            ext = os.path.splitext(fname)[1].lower()
            stem = os.path.splitext(fname)[0]
            lo = stem.lower()
            try:
                if ext == ".epub":
                    if eng_import.is_picture_book_epub(data):  # 固定版式繪本：還原成頁面
                        tmp_state = eng_models.ProjectState()
                        eng_import.import_picture_book_epub(data, tmp_state)
                        self._adopt_picture_book(tmp_state)
                        pages_new = list(tmp_state.pages)
                        continue
                    imported_chapters.extend(self._extract_epub_chapters(data))
                elif ext == ".docx":
                    if fname.startswith("~$"):
                        continue
                    chs, s_txt = self._extract_docx_chapters_or_text(data, stem)
                    if len(chs) >= 2:
                        preview_lines = "\n".join(
                            f"  {i + 1}. {c.title}（{c.char_count} 字）" for i, c in enumerate(chs[:15])
                        )
                        if len(chs) > 15:
                            preview_lines += f"\n  …還有 {len(chs) - 15} 章"
                        ok = messagebox.askyesno(
                            "確認 Word 章節切分",
                            f"「{fname}」依「標題 1」偵測到 {len(chs)} 章：\n\n{preview_lines}\n\n是否依此切分匯入？",
                        )
                        if ok:
                            docx_target.extend(chs)
                            if s_txt:
                                pend_summary = s_txt
                        else:
                            clean_t = re.sub(r"^\d+[._\-、\s]+", "", stem).strip() or stem
                            docx_target.append(ChapterItem(title=clean_t, kind="chapter", body="\n".join(c.body for c in chs)))
                    else:
                        docx_target.extend(chs)
                elif ext in (".txt", ".html", ".htm"):
                    if lo in ("metadata", "index", "author", "isbn", "version", "chars"):
                        if lo in ("metadata", "index"):
                            self._parse_metadata_ini_text(decode_bytes(data))
                        continue
                    txt = decode_bytes(data)
                    if ext in (".html", ".htm"):
                        txt = re.sub(r"<style[\s\S]*?</style>", "", txt, flags=re.I)
                        txt = re.sub(r"<script[\s\S]*?</script>", "", txt, flags=re.I)
                        txt = re.sub(r"<br\s*/?>", "\n", txt, flags=re.I)
                        txt = re.sub(r"</p\s*>", "\n", txt, flags=re.I)
                        txt = re.sub(r"<[^>]+>", "", txt)
                        txt = re.sub(r"\n{3,}", "\n\n", txt).strip()
                    else:
                        txt = txt.replace("\r\n", "\n").replace("\r", "\n").strip()
                    clean_t = re.sub(r"^\d+[._\-、\s]+", "", stem).strip() or stem
                    kind = "preface" if "序" in clean_t else ("epilogue" if re.search(r"後記|跋", clean_t) else ("side" if re.search(r"番外|外傳", clean_t) else "chapter"))
                    imported_chapters.append(
                        ChapterItem(
                            title=clean_t,
                            kind=kind,
                            body=txt,
                            imgs=eng_import.group_chapter_images(stem, images_by_stem, inis_by_stem),
                        )
                    )
            except Exception as exc:
                notes.append(f"{fname}：{exc}")

        def restore() -> None:
            self.project.assets = snap_assets
            self.project.pages = snap_pages
            for k, v in snap_meta.items():
                setattr(self.project, k, v)

        # 繪本頁面：頁_001.png …（有 .ini 就帶入替代文字與目錄標題）；繪本模式下拖入的散圖依檔名排序加入
        if not pages_new:
            pages_new = eng_import.collect_pages(images_by_stem, inis_by_stem)
        if not pages_new and self.project.picture_book and not has_zip:
            loose = sorted((a for st, a in images_by_stem.items() if not eng_import.PAGE_STEM_RE.match(st)), key=lambda a: _natural_key(a.name))
            pages_new = [eng_models.PageItem(name=a.name, data=a.data) for a in loose]
            pages_loose = bool(pages_new)

        if has_zip and not imported_chapters and not pages_new:
            restore()
            messagebox.showwarning("匯入提醒", "壓縮檔內沒有章節檔（.txt / .html / .docx / .epub）或繪本頁面，未做任何變更。")
            self._refresh_all()
            return
        if pages_new:
            if has_zip and (snap_pages or any(c.char_count > 0 for c in self.project.chapters)):
                if not messagebox.askyesno(
                    "整本代入",
                    "匯入繪本資料夾 .zip 會「整本換掉」目前的書（頁面、封面、書目）。\n\n"
                    f"上次備份：{self.project.last_backup}\n建議先匯出目前的 .zip 備份。\n\n按「是」整本換掉；按「否」放棄這次匯入。",
                ):
                    restore()
                    self._load_project_to_ui()
                    self._refresh_all()
                    self.lbl_saved_status.configure(text="已取消匯入")
                    return
            if pages_loose:
                self.project.pages.extend(pages_new)
            else:
                self.project.pages = pages_new
            if has_zip and not imported_chapters:
                self.project.chapters = [ChapterItem(title="第1章", kind="chapter", body="")]
                self.project.current_idx = 0
        if imported_chapters:
            if pend_summary:
                self.project.summary = pend_summary
            has_existing = any(c.char_count > 0 for c in self.project.chapters)
            if has_zip:
                if has_existing and not messagebox.askyesno(
                    "整本代入",
                    f"匯入原稿資料夾 .zip 會「整本換掉」目前的書：\n章節（{len(imported_chapters)} 章）、插圖、封面與其他圖片、書目，"
                    f"都換成 zip 內的版本{'、字型' if (font_batch or self._ini_font_hints) else '（字型沿用目前已選的）'}。\n\n"
                    f"上次備份：{self.project.last_backup}\n建議先匯出目前的 .zip 備份。\n\n按「是」整本換掉；按「否」放棄這次匯入。",
                ):
                    restore()
                    self._load_project_to_ui()
                    self._refresh_all()
                    self.lbl_saved_status.configure(text="已取消匯入")
                    return
                self.project.chapters = imported_chapters
            elif has_existing:
                replace_it = messagebox.askyesno(
                    "匯入章節方式",
                    f"目前已有章節內容。\n按「是」＝取代為匯入的 {len(imported_chapters)} 章；\n按「否」＝附加在現有章節後面。",
                )
                if replace_it:
                    self.project.chapters = imported_chapters
                else:
                    self.project.chapters.extend(imported_chapters)
            else:
                self.project.chapters = imported_chapters
            self.project.current_idx = 0
        dx_msg = self._merge_docx(docx_chapters, pend_summary) if docx_chapters else ""

        self._load_project_to_ui()
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_all()
        n_pg = f"已匯入 {len(pages_new)} 頁" if pages_new and not imported_chapters else f"已匯入 {len(imported_chapters)} 章"
        self.lbl_saved_status.configure(text=f"{n_pg}{dx_msg}")
        if notes:
            messagebox.showwarning("匯入提醒", "\n".join(notes))

    # Chapter actions
    def _load_chapter_to_editor(self, idx: int) -> None:
        if not self.project.chapters:
            return
        idx = max(0, min(idx, len(self.project.chapters) - 1))
        self.project.current_idx = idx
        ch = self.project.chapters[idx]

        self.entry_ch_title.delete(0, tk.END)
        self.entry_ch_title.insert(0, ch.title)
        self.kind_var.set(ch.kind)

        self.txt_body.delete("1.0", tk.END)
        self.txt_body.insert("1.0", ch.body)
        self.txt_body.edit_modified(False)

        self._refresh_img_list()
        self._update_chapter_word_count()

    def _save_editor_to_chapter(self) -> None:
        if not self.project.chapters:
            return
        ch = self.project.chapters[self.project.current_idx]
        ch.title = self.entry_ch_title.get().strip() or f"第{self.project.current_idx + 1}章"
        ch.kind = self.kind_var.get()
        ch.body = self.txt_body.get("1.0", "end-1c")

    def _on_chapter_field_change(self, _event: object = None) -> None:
        self._save_editor_to_chapter()
        self._update_chapter_word_count()
        self._refresh_listbox(keep_selection=True)
        self._refresh_stats_bar()
        if hasattr(self, "lst_imgs"):
            self._refresh_img_list()  # 內文裡的 [[圖N]] 變動時，更新各圖「放在哪」的狀態

    def _on_body_modified(self, _event: object = None) -> None:
        if self.txt_body.edit_modified():
            self.txt_body.edit_modified(False)
            self._on_chapter_field_change()

    def _on_select_chapter(self, _event: object = None) -> None:
        sel = self.chapter_listbox.curselection()
        if not sel:
            return
        target = int(sel[0])
        if target != self.project.current_idx:
            self._save_editor_to_chapter()
            self._load_chapter_to_editor(target)
            self._refresh_listbox(keep_selection=True)

    def _update_chapter_word_count(self) -> None:
        cnt = self.project.chapters[self.project.current_idx].char_count
        self.lbl_ch_stats.configure(text=f"字數：{cnt:,}")

    def _wrap_tags(self, open_t: str, close_t: str) -> None:
        try:
            start = self.txt_body.index(tk.SEL_FIRST)
            end = self.txt_body.index(tk.SEL_LAST)
            sel = self.txt_body.get(start, end)
            self.txt_body.delete(start, end)
            self.txt_body.insert(start, f"{open_t}{sel}{close_t}")
        except tk.TclError:
            self.txt_body.insert(tk.INSERT, f"{open_t}{close_t}")
        self._on_chapter_field_change()

    def clean_blank_lines(self) -> None:
        txt = self.txt_body.get("1.0", "end-1c")
        cleaned = re.sub(r"\n{3,}", "\n\n", txt).strip()
        self.txt_body.delete("1.0", tk.END)
        self.txt_body.insert("1.0", cleaned)
        self._on_chapter_field_change()

    def add_chapter(self) -> None:
        self._save_editor_to_chapter()
        n = len(self.project.chapters) + 1
        self.project.chapters.append(ChapterItem(title=f"第{n}章", kind="chapter", body=""))
        self.project.current_idx = len(self.project.chapters) - 1
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_all()

    def delete_chapter(self) -> None:
        if len(self.project.chapters) <= 1:
            messagebox.showinfo("提示", "至少需保留一章。")
            return
        idx = self.project.current_idx
        ch = self.project.chapters[idx]
        if not messagebox.askyesno("確認刪除", f"確定刪除「{ch.title or '(無標題)'}」？"):
            return
        self.project.chapters.pop(idx)
        self.project.current_idx = min(idx, len(self.project.chapters) - 1)
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_all()

    def prev_chapter(self) -> None:
        if self.project.current_idx > 0:
            self._save_editor_to_chapter()
            self._load_chapter_to_editor(self.project.current_idx - 1)
            self._refresh_listbox(keep_selection=True)

    def next_chapter(self) -> None:
        if self.project.current_idx < len(self.project.chapters) - 1:
            self._save_editor_to_chapter()
            self._load_chapter_to_editor(self.project.current_idx + 1)
            self._refresh_listbox(keep_selection=True)

    def move_up(self) -> None:
        idx = self.project.current_idx
        if idx <= 0:
            return
        self._save_editor_to_chapter()
        chs = self.project.chapters
        chs[idx - 1], chs[idx] = chs[idx], chs[idx - 1]
        self.project.current_idx = idx - 1
        self._refresh_listbox(keep_selection=True)

    def move_down(self) -> None:
        idx = self.project.current_idx
        if idx >= len(self.project.chapters) - 1:
            return
        self._save_editor_to_chapter()
        chs = self.project.chapters
        chs[idx + 1], chs[idx] = chs[idx], chs[idx + 1]
        self.project.current_idx = idx + 1
        self._refresh_listbox(keep_selection=True)

    # Text Fix logic
    def _apply_fix_rules(self, text: str, opts: Dict[str, bool], terms_raw: str) -> str:
        import random

        t = text.replace("\r\n", "\n").replace("\r", "\n")
        if opts.get("terms"):
            for token in re.split(r"\s+", terms_raw.strip()):
                if "=" in token:
                    old_w, new_w = token.split("=", 1)
                    if old_w:
                        t = t.replace(old_w, new_w)
        if opts.get("simile"):
            t = re.sub(r"猶如", lambda _m: random.choice(SIMILE_LIST), t)
        if opts.get("star"):
            t = t.replace("**", "")

        out_lines: List[str] = []
        for line in t.split("\n"):
            if not line.strip():
                out_lines.append("")
                continue
            if eng_models.MARKER_LINE_RE.match(line):  # [[圖N]] 位置標記原樣保留
                out_lines.append(line.strip())
                continue
            cur_l = line
            if opts.get("quote"):
                cur_l = cur_l.replace("“", "「").replace("”", "」").replace('"', "」").replace("‘", "『").replace("『", "『").replace("’", "』")
            cur_l = cur_l.replace("(", "（").replace(")", "）")
            if opts.get("punct"):
                cur_l = re.sub(r"([\u4e00-\u9fff]),(?=[\u4e00-\u9fff])", r"\1，", cur_l)
                cur_l = re.sub(r"([\u4e00-\u9fff]):", r"\1：", cur_l)
                cur_l = re.sub(r"([\u4e00-\u9fff]);", r"\1；", cur_l)
                cur_l = re.sub(r"([\u4e00-\u9fff])\?", r"\1？", cur_l)
                cur_l = re.sub(r"([\u4e00-\u9fff])!", r"\1！", cur_l)
                cur_l = re.sub(r"([\u4e00-\u9fff])\.(?=\s|$)", r"\1。", cur_l)
            if opts.get("space"):
                cur_l = re.sub(r"([\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff])[ \t]+(?=[A-Za-z0-9])", r"\1", cur_l)
                cur_l = re.sub(r"([A-Za-z0-9])[ \t]+(?=[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff])", r"\1", cur_l)
            if opts.get("dots"):
                cur_l = re.sub(r"\.{3,6}", "……", cur_l)
                cur_l = re.sub(r"-{2,}", "——", cur_l)
            if opts.get("era"):
                cur_l = re.sub(r"(昭和|平成|令和|大正|明治)\s*(\d{1,2})\s*年", lambda m: f"{m.group(1)}{int(m.group(2))}年", cur_l)
            out_lines.append(cur_l)

        joined = "\n".join(out_lines)
        return re.sub(r"\n{3,}", "\n\n", joined)

    def _collect_fix_targets(self) -> List[Tuple[str, str, str, str]]:
        self._save_editor_to_chapter()
        opts = {k: bool(var.get()) for k, var in self.fix_vars.items()}
        terms_raw = self.txt_terms.get("1.0", "end-1c")
        scope_all = self.fix_scope_var.get() == "all"
        items: List[Tuple[str, str, str]] = []
        if scope_all:
            for idx, ch in enumerate(self.project.chapters):
                items.append((f"ch:{idx}", ch.title or f"第{idx+1}章", ch.body or ""))
            items.append(("sum", "故事簡介", self.project.summary or ""))
        else:
            ch = self.project.chapters[self.project.current_idx]
            items.append((f"ch:{self.project.current_idx}", ch.title or f"第{self.project.current_idx+1}章", ch.body or ""))

        changed: List[Tuple[str, str, str, str]] = []
        for key, label, orig in items:
            fixed = self._apply_fix_rules(orig, opts, terms_raw)
            if fixed != orig:
                changed.append((key, label, orig, fixed))
        return changed

    def preview_text_fix(self) -> None:
        changed = self._collect_fix_targets()
        self.txt_fix_log.delete("1.0", tk.END)
        if not changed:
            self.txt_fix_log.insert("1.0", "沒有需要修改的內容。")
            return
        lines: List[str] = [f"預覽：{len(changed)} 個項目有差異\n"]
        shown = 0
        for _k, label, orig, fixed in changed:
            lines.append(f"=== {label} ===")
            a_lines = orig.split("\n")
            b_lines = fixed.split("\n")
            for idx in range(max(len(a_lines), len(b_lines))):
                al = a_lines[idx] if idx < len(a_lines) else None
                bl = b_lines[idx] if idx < len(b_lines) else None
                if al != bl:
                    if shown < 120:
                        if al is not None:
                            lines.append(f"  － {al}")
                        if bl is not None:
                            lines.append(f"  ＋ {bl}")
                        shown += 1
        if shown >= 120:
            lines.append("…僅顯示前 120 處行差異，套用時會完整處理。")
        self.txt_fix_log.insert("1.0", "\n".join(lines))

    def apply_text_fix(self) -> None:
        changed = self._collect_fix_targets()
        if not changed:
            self.txt_fix_log.delete("1.0", tk.END)
            self.txt_fix_log.insert("1.0", "沒有需要修改的內容。")
            return
        self._undo_snapshot = (
            [(c.title, c.kind, c.body, list(c.imgs)) for c in self.project.chapters],
            self.project.summary,
        )
        for key, _label, _orig, fixed in changed:
            if key == "sum":
                self.project.summary = fixed
            elif key.startswith("ch:"):
                c_idx = int(key.split(":", 1)[1])
                self.project.chapters[c_idx].body = fixed

        self.txt_summary.delete("1.0", tk.END)
        self.txt_summary.insert("1.0", self.project.summary or "")
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_all()
        self.txt_fix_log.delete("1.0", tk.END)
        self.txt_fix_log.insert("1.0", f"已套用整理：修改 {len(changed)} 個項目（可按「復原上一次」）。")

    def undo_text_fix(self) -> None:
        if not self._undo_snapshot:
            messagebox.showinfo("提示", "沒有可復原的動作。")
            return
        ch_snap, sum_snap = self._undo_snapshot
        self.project.chapters = [ChapterItem(title=t, kind=k, body=b, imgs=list(im)) for t, k, b, im in ch_snap]
        self.project.summary = sum_snap
        self._undo_snapshot = None
        self.txt_summary.delete("1.0", tk.END)
        self.txt_summary.insert("1.0", self.project.summary or "")
        self._load_chapter_to_editor(min(self.project.current_idx, len(self.project.chapters) - 1))
        self._refresh_all()
        self.txt_fix_log.delete("1.0", tk.END)
        self.txt_fix_log.insert("1.0", "已復原上一次文字整理。")

    # Check & Export
    def run_check(self) -> None:
        """完整預檢：書目欄位 + 兩種版型的 XML 結構與 EPUB 規格預檢（與 validator.py 共用）。"""
        self._sync_from_ui()
        state = project_to_state(self.project)
        try:
            results, nchars = eng_valid.run_full_check(state)
        except Exception as exc:  # 建置失敗也要讓使用者看到原因
            self.txt_check_out.delete("1.0", tk.END)
            self.txt_check_out.insert("1.0", f"[✖ 錯誤] 檢查時發生例外：{exc}")
            self.lbl_check_summary.configure(text="檢查失敗")
            return
        mark = {"ok": "[✔ 通過]", "wn": "[⚠ 提醒]", "er": "[✖ 錯誤]"}
        cnt = {"ok": 0, "wn": 0, "er": 0}
        lines: List[str] = []
        for level, msg in results:
            cnt[level] = cnt.get(level, 0) + 1
            lines.append(f"{mark.get(level, '[?]')} {msg}")
        subset_on, _fmt = self._subset_settings()
        for role, label in (("fontR", "內文"), ("fontB", "標題")):
            it = self.project.assets.get(role)
            if it is not None and len(it.data) > 1_000_000:
                if subset_on:
                    lines.append(f"[✔ 通過] {label}字型「{it.name}」{font_subset.fmt_size(len(it.data))}，匯出 EPUB 時會依實際用字縮減")
                else:
                    cnt["wn"] += 1
                    lines.append(f"[⚠ 提醒] {label}字型「{it.name}」{font_subset.fmt_size(len(it.data))} 將完整內嵌；建議勾選「依實際用字縮減內嵌字型」")
        total_chars = sum(c.char_count for c in self.project.chapters)
        if self.project.picture_book:
            scope = f"繪本共 {len(self.project.pages)} 頁"
        else:
            scope = f"全書共 {len(self.project.chapters)} 章 · {total_chars:,} 字"
        self.lbl_check_summary.configure(
            text=(
                f"檢查結果：{cnt['ok']} 通過 / {cnt['wn']} 提醒 / {cnt['er']} 錯誤｜"
                f"{scope}｜用字 {nchars:,} 個不重複字元"
            )
        )
        self.txt_check_out.delete("1.0", tk.END)
        self.txt_check_out.insert("1.0", "\n".join(lines))

    # ------------------------------------------------------------------
    # EPUB 輸出 / 預覽 / EPUBCheck
    # ------------------------------------------------------------------
    def _sync_from_ui(self) -> None:
        self._save_meta_from_ui()
        self._save_editor_to_chapter()

    def _prepare_export(self) -> bool:
        """匯出前的把關：書名必填；ISBN 有填但檢查碼錯誤時詢問是否繼續。"""
        self._sync_from_ui()
        p = self.project
        if not p.title.strip():
            messagebox.showerror("無法匯出", "尚未填寫書名，請先到「書籍資訊」填寫。")
            return False
        if p.picture_book and not p.pages:
            messagebox.showerror("無法匯出", "繪本還沒有任何頁面，請先到「繪本頁面」加入圖片。")
            return False
        ci = re.sub(r"[^0-9X]", "", (p.isbn or "").upper())
        if ci and not eng_valid.isbn_valid(ci):
            return messagebox.askyesno("ISBN 可能有誤", f"ISBN「{p.isbn}」位數或檢查碼不正確。\n仍要繼續匯出嗎？")
        return True

    # --- 背景工作（縮減大型 CJK 字型可能要數秒，不能讓畫面凍結） ---
    def _run_bg(self, status: str, job, done, progress: bool = False) -> None:
        """在背景執行緒跑 job（縮減大型 CJK 字型要數秒～數分鐘，不能讓畫面凍結），完成後在主執行緒呼叫 done(結果, 例外)。
        progress=True 時 job 會收到一個 report(文字) 函式，用來更新畫面上的進度。"""
        if self._busy:
            return
        self._busy = True
        self.lbl_saved_status.configure(text=status)
        self.lbl_check_summary.configure(text=status)
        q: "queue.Queue" = queue.Queue()

        def worker() -> None:
            try:
                res = job(lambda msg: q.put(("p", msg))) if progress else job()
                q.put(("r", (res, None)))
            except Exception as exc:  # noqa: BLE001
                q.put(("r", (None, exc)))

        def poll() -> None:  # 主執行緒輪詢，避免從背景執行緒操作 tkinter
            finished = None
            try:
                while True:
                    kind, val = q.get_nowait()
                    if kind == "p":
                        self.lbl_check_summary.configure(text=val)
                    else:
                        finished = val
                        break
            except queue.Empty:
                pass
            if finished is None:
                self.root.after(200, poll)
                return
            self._busy = False
            done(*finished)

        threading.Thread(target=worker, daemon=True).start()
        self.root.after(200, poll)

    def _refresh_out_options(self) -> None:
        """依工作資料夾與專案現況決定哪些選項可用。"""
        if not hasattr(self, "sub_row"):
            return
        self._scan_work_dir()
        wd = self.work_dir
        jar = eng_valid.find_local_epubcheck(wd)
        java = shutil.which("java")
        kinds: Dict[str, int] = {}
        for pth in self.dir_sources:
            ext = os.path.splitext(pth)[1].lower().lstrip(".")
            kinds[ext] = kinds.get(ext, 0) + 1
        src_txt = "、".join(f"{k} {v}" for k, v in sorted(kinds.items())) or "無"
        html_txt = f"✔ {os.path.basename(self.html_editor)}" if self.html_editor else "✘"
        has_dirs = [d for d in layout.ALL_DIRS if os.path.isdir(layout.sub(wd, d))]
        dir_txt = "" if len(has_dirs) == len(layout.ALL_DIRS) else "　（尚缺標準資料夾，可按「建立標準資料夾」）"
        self.lbl_work_dir.configure(text=wd)
        self.lbl_work_info.configure(
            text=(
                f"font/ 字型 {len(self.dir_fonts)}｜woff/ 字型庫 {len(self.woff_fonts)}｜books/ 書籍 {len(self.dir_sources)}（{src_txt}）"
                f"｜epubcheck.jar {'✔' if jar else '✘'}｜HTML 版 {html_txt}{dir_txt}"
            )
        )

        # 字型縮減列：有字型（資料夾、字型池、已選用）才顯示
        has_font = bool(self.dir_fonts) or bool(self.woff_fonts) or bool(self.project.font_pool) or any(k in self.project.assets for k in ("fontR", "fontB"))
        shown = bool(self.sub_row.winfo_manager())
        if has_font and not shown:
            self.sub_row.pack(fill=tk.X, pady=(0, 4), after=self.epub_row)
        elif not has_font and shown:
            self.sub_row.pack_forget()
        n_src = len(self.dir_sources)
        self.chk_union.configure(state=tk.NORMAL if n_src else tk.DISABLED)
        if not n_src:
            self.var_union.set(False)
            self.lbl_union_info.configure(text="（books/ 內沒有其他 EPUB／TXT／DOCX）")
        else:
            self.lbl_union_info.configure(text=f"（{n_src} 個來源；TXT 只提供內文用字，不提供標題用字）")

        # EPUBCheck：有 epubcheck.jar 且有 Java 才開放；否則提醒下載
        self._ec_jar = jar if (jar and java) else ""
        if self._ec_jar:
            self.ec_row.pack_forget()
            if not self.btn_epubcheck.winfo_manager():
                self.btn_epubcheck.pack(side=tk.LEFT, padx=(0, 8))
            if not self.chk_autocheck.winfo_manager():
                self.chk_autocheck.pack(side=tk.LEFT)
        else:
            self.btn_epubcheck.pack_forget()
            self.chk_autocheck.pack_forget()
            need = []
            if not jar:
                need.append("epubcheck.jar：下載 epubcheck-x.x.x.zip，解壓縮後把整個資料夾（需含 lib）放進 tools/")
            if not java:
                need.append("Java 11 以上：EPUBCheck 需要 Java 才能執行")
            self.lbl_ec_hint.configure(text="要啟用 EPUBCheck 驗證，還缺：\n  " + "\n  ".join(need))
            if jar:
                self.btn_ec_download.pack_forget()
            elif not self.btn_ec_download.winfo_manager():
                self.btn_ec_download.pack(side=tk.LEFT, padx=(0, 8))
            if java:
                self.btn_java_download.pack_forget()
            elif not self.btn_java_download.winfo_manager():
                self.btn_java_download.pack(side=tk.LEFT, padx=(0, 8))
            if not self.ec_row.winfo_manager():
                self.ec_row.pack(fill=tk.X, pady=(0, 4), after=self.epub_row)

        # HTML 版
        if self.html_editor:
            self.lbl_html_hint.pack_forget()
            if not self.btn_open_html.winfo_manager():
                self.btn_open_html.pack(side=tk.LEFT, padx=(0, 8))
        else:
            self.btn_open_html.pack_forget()
            self.lbl_html_hint.configure(text="把 JoeZ_epub_Writer.html 放進工作資料夾，即可一鍵開啟")
            if not self.lbl_html_hint.winfo_manager():
                self.lbl_html_hint.pack(side=tk.LEFT)

    def _save_font_prefs(self) -> None:
        self.cfg["font_subset"] = bool(self.var_subset.get())
        self.cfg["font_union"] = bool(self.var_union.get())
        self.cfg["font_format"] = self.var_fmt.get()
        self.cfg["auto_check"] = bool(self.var_autocheck.get())
        save_config(self.cfg)

    def _subset_settings(self) -> Tuple[bool, str]:
        has_font = any(k in self.project.assets for k in ("fontR", "fontB"))
        on = bool(self.var_subset.get()) and font_subset.available() and has_font
        return on, FORMAT_CHOICES.get(self.var_fmt.get(), font_subset.FORMAT_KEEP)

    def _output_dir(self) -> str:
        path = layout.output_dir(self.work_dir)
        return path if os.path.isdir(path) else self.work_dir  # 還沒建立 output/ 就用工作資料夾，不擅自建資料夾

    def _check_files(self, paths: List[str]) -> None:
        jar = self._ec_jar

        def job(progress) -> List[Tuple[str, str]]:
            out: List[Tuple[str, str]] = []
            for i, pth in enumerate(paths, 1):
                progress(f"EPUBCheck 驗證 {i}/{len(paths)}：{os.path.basename(pth)}")
                out.append((os.path.basename(pth), eng_valid.run_epubcheck_cli(pth, jar)))
            return out

        def done(res, err) -> None:
            if err is not None:
                messagebox.showerror("驗證失敗", f"執行 EPUBCheck 時發生錯誤：\n{err}")
                return
            self._show_epubcheck(res)

        self._run_bg("EPUBCheck 驗證中…", job, done, progress=True)

    def _union_args(self) -> Tuple[Optional[List[str]], Tuple[str, ...]]:
        """合併字庫的設定：(要讀的資料夾清單 books/ → 根目錄，或 None, 要略過的檔名)。只有勾選合併、縮減啟用、且有來源時才會合併。"""
        on = bool(self.var_union.get()) and bool(self.var_subset.get()) and bool(self.dir_sources)
        skip = tuple(f"{eng_build.safe_filename(self.project.title)}_{t}.epub" for t in ("橫版", "直版", "繪本"))  # 本書自己先前輸出的檔不算
        return (layout.book_dirs(self.work_dir) if on else None), skip

    def _ensure_server(self) -> int:
        """在工作資料夾啟動本機伺服器（只綁 127.0.0.1），讓 HTML 版能讀 woff/ 字型庫。"""
        if self._server is not None and self._server_dir == self.work_dir:
            return self._server.server_address[1]
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
            self._server = None
        self._server = html_server.start_server(self.work_dir)
        self._server_dir = self.work_dir
        return self._server.server_address[1]

    def open_html_editor(self) -> None:
        if not self.html_editor or not os.path.isfile(self.html_editor):
            messagebox.showinfo("找不到 HTML 版", "請把 JoeZ_epub_Writer.html 放進工作資料夾。")
            return
        try:
            port = self._ensure_server()
        except OSError as exc:
            messagebox.showerror("無法啟動本機伺服器", f"{exc}\n\n仍可直接雙擊 html 檔開啟，只是讀不到本機字型庫。")
            return
        url = html_server.html_url(self._server, self.html_editor)
        webbrowser.open(url)
        self.lbl_saved_status.configure(text=f"已開啟 HTML 版：{url}")

    def _selected_fonts(self) -> List[Tuple[str, AssetItem]]:
        return [(k, self.project.assets[k]) for k in ("fontR", "fontB") if k in self.project.assets]

    def estimate_font_sizes(self) -> None:
        """試算：選用的字型在「只有本書」與「合併字庫」兩種用字範圍下，各會縮到多大。"""
        if self._busy:
            return
        self._sync_from_ui()
        if not font_subset.available():
            messagebox.showwarning("無法縮減字型", font_subset.status_text())
            return
        fonts = self._selected_fonts()
        if not fonts:
            messagebox.showinfo("沒有選用字型", "請先在「書籍資訊」選擇內文字型或標題字型。")
            return
        state = project_to_state(self.project)
        fmt = FORMAT_CHOICES.get(self.var_fmt.get(), font_subset.FORMAT_WOFF)
        sources = list(self.dir_sources)
        folder = layout.book_dirs(self.work_dir)
        skip = self._union_args()[1]

        def job(progress):
            own_all, own_title = eng_build.collect_chars(state)
            scopes = [("只有本書", own_all, own_title, None)]
            if sources:
                progress("讀取其他書籍的用字…")
                c = corpus.scan_corpus(folder, skip, progress)
                scopes.append((f"合併字庫（{len(c.ok_files)} 個來源）", _merge_chars(own_all, c.chars), _merge_chars(own_title, c.title_chars), c))
            rows = []
            for label, a, t, _c in scopes:
                for role, item in fonts:
                    progress(f"試算：{label}／{item.name}")
                    r = font_subset.subset_font(item.data, item.name, t if role == "fontB" else a, fmt)
                    rows.append((label, "標題" if role == "fontB" else "內文", item.name, len(a if role != "fontB" else t), r))
            return rows

        def done(rows, err) -> None:
            if err is not None:
                messagebox.showerror("試算失敗", str(err))
                return
            lines = [f"輸出格式：{self.var_fmt.get()}（實際匯出時會用同樣設定，結果相同）", ""]
            last = None
            for label, role, name, n, r in rows:
                if label != last:
                    lines.append(f"【{label}】")
                    last = label
                lines.append(f"  {role}字型 {name}：{font_subset.fmt_size(r.before)} → {font_subset.fmt_size(r.after)}（{n:,} 字）" + (f"　⚠ {r.skipped}" if r.skipped else ""))
            totals: Dict[str, int] = {}
            for label, _role, _name, _n, r in rows:
                totals[label] = totals.get(label, 0) + r.after
            lines += [""] + [f"{lb} 合計：{font_subset.fmt_size(v)}" for lb, v in totals.items()]
            self.txt_check_out.delete("1.0", tk.END)
            self.txt_check_out.insert("1.0", "\n".join(lines))
            self.lbl_check_summary.configure(text="字型大小試算完成")

        self._run_bg("試算字型大小中…", job, done, progress=True)

    def batch_subset_fonts(self) -> None:
        """批次縮減：把 font/（與專案字型池）內的字型依用字縮減，輸出到 woff/，並寫入 manifest.json 與 chars.txt。
        woff/ 是 HTML 版自動載入字型的位置；manifest.json 記錄哪個是內文字型、哪個是標題字型。"""
        if self._busy:
            return
        self._sync_from_ui()
        if not font_subset.available():
            messagebox.showwarning("無法縮減字型", font_subset.status_text())
            return
        woff_dir = layout.woff_dir(self.work_dir)
        sources: Dict[str, Optional[str]] = dict(self.dir_fonts)  # 檔名 -> 路徑（None 表示只在記憶體的字型池）
        for name, it in self.project.font_pool.items():
            path = getattr(it, "path", None) or None
            if path and os.path.abspath(os.path.dirname(path)) == os.path.abspath(woff_dir):
                continue  # 已經是 woff/ 內縮減過的字型，不再縮減
            sources.setdefault(name, path)
        if not sources:
            messagebox.showinfo("沒有字型", "font/ 內沒有字型檔（.otf .ttf .woff .woff2）。請先把原始字型放進 font/。")
            return
        union_dir, skip = self._union_args()
        fmt = FORMAT_CHOICES.get(self.var_fmt.get(), font_subset.FORMAT_WOFF)
        scope = "本書加上 books/ 內其他書籍" if union_dir else "只有本書"
        if not messagebox.askyesno("批次縮減字型", f"將縮減 {len(sources)} 個字型（用字範圍：{scope}）\n輸出到：{woff_dir}\n輸出格式：{self.var_fmt.get()}\n\n大型字型每個可能要數秒到數十秒，確定開始？"):
            return
        state = project_to_state(self.project)
        pool = dict(self.project.font_pool)
        body_name = self.project.assets["fontR"].name if "fontR" in self.project.assets else ""
        title_name = self.project.assets["fontB"].name if "fontB" in self.project.assets else ""
        if not body_name and not title_name:
            body_name, title_name = (n or "" for n in font_subset.pick_default_fonts(list(sources)))
        corpus_dir = union_dir

        def job(progress):
            os.makedirs(woff_dir, exist_ok=True)
            chars, title = eng_build.collect_chars(state)
            if corpus_dir:
                c = corpus.scan_corpus(corpus_dir, skip, progress)
                chars, title = _merge_chars(chars, c.chars), _merge_chars(title, c.title_chars)
            lines = [f"用字範圍：{scope}，內文用字 {len(chars):,}、標題用字 {len(title):,}", ""]
            entries = []
            for i, (name, path) in enumerate(sources.items(), 1):
                progress(f"縮減字型 {i}/{len(sources)}：{name}")
                try:
                    if name in pool:
                        data = pool[name].data
                    else:
                        with open(path, "rb") as fh:
                            data = fh.read()
                    use = title if name == title_name else chars  # 目前選為標題字型的，只保留標題用字
                    r = font_subset.subset_font(data, name, use, fmt)
                    out_name = os.path.splitext(name)[0] + r.ext
                    with open(os.path.join(woff_dir, out_name), "wb") as fh:
                        fh.write(r.data)
                    role = "body" if name == body_name else ("title" if name == title_name else "")
                    entries.append({"file": out_name, "source": name, "role": role, "bytes": len(r.data)})
                    lines.append(font_subset.describe(out_name, r) + {"body": "（內文）", "title": "（標題）", "": ""}[role])
                except Exception as exc:  # noqa: BLE001  單一字型失敗不影響其他
                    lines.append(f"{name}：失敗（{exc}）")
            # 給 HTML 版讀的清單，以及可檢視的字元表
            manifest = {"version": 1, "created": datetime.now().isoformat(timespec="seconds"), "scope": scope,
                        "chars": len(chars), "title_chars": len(title), "fonts": entries}
            with open(os.path.join(woff_dir, layout.MANIFEST_NAME), "w", encoding="utf-8") as fh:
                json.dump(manifest, fh, ensure_ascii=False, indent=2)
            with open(os.path.join(woff_dir, "chars.txt"), "w", encoding="utf-8") as fh:
                fh.write(chars)
            with open(os.path.join(woff_dir, "chars_title.txt"), "w", encoding="utf-8") as fh:
                fh.write(title)
            lines += ["", f"完成 {len(entries)}/{len(sources)} 個字型；已寫入 {layout.MANIFEST_NAME}、chars.txt、chars_title.txt。"]
            return lines

        def done(lines, err) -> None:
            if err is not None:
                messagebox.showerror("批次縮減失敗", str(err))
                return
            self.txt_check_out.delete("1.0", tk.END)
            self.txt_check_out.insert("1.0", "\n".join(lines))
            self.lbl_check_summary.configure(text=lines[-1])
            self._refresh_assets_ui()
            messagebox.showinfo("批次縮減完成", lines[-1] + f"\n\n輸出位置：{woff_dir}\nHTML 版（用「開啟 HTML 版」）會自動載入這裡的字型。")

        self._run_bg("批次縮減字型中…", job, done, progress=True)

    def _report_build(self, built_list: List["eng_build.BuiltEpub"], paths: List[str]) -> None:
        lines = ["已匯出："] + [f"  {pp}（{font_subset.fmt_size(os.path.getsize(pp))}）" for pp in paths]
        if built_list and built_list[0].font_report:
            lines += ["", "字型縮減："] + [f"  {ln}" for ln in built_list[0].font_report]
        warns = [f"[{_mode_tag(b.filename)}] {w}" for b in built_list for w in b.warnings]
        if warns:
            lines += ["", f"建置提醒（{len(warns)} 項）："] + [f"  ⚠ {w}" for w in warns]
        lines += ["", "上架前請務必再用「EPUBCheck 驗證」確認 0 errors。"]
        self.txt_check_out.delete("1.0", tk.END)
        self.txt_check_out.insert("1.0", "\n".join(lines))
        self.lbl_check_summary.configure(text=f"EPUB 已匯出 {len(paths)} 個檔案｜{len(warns)} 項建置提醒")
        self.lbl_saved_status.configure(text="EPUB 已匯出")
        detail = "\n".join(warns[:8]) + ("\n…" if len(warns) > 8 else "")
        fonts = ("\n\n字型縮減：\n" + "\n".join(built_list[0].font_report)) if built_list and built_list[0].font_report else ""
        messagebox.showinfo(
            "EPUB 匯出完成",
            "\n".join(paths) + fonts + (f"\n\n有 {len(warns)} 項提醒：\n{detail}" if warns else "") + "\n\n上架前請務必再用 EPUBCheck 驗證。",
        )

    def export_epub(self, mode: str) -> None:
        """mode: 'hor' 橫版 / 'ver' 直版 / 'both' 兩種都匯出 / 'pb' 繪本（固定版式）。"""
        if self._busy or not self._prepare_export():
            return
        modes = ["hor", "ver"] if mode == "both" else [mode]
        folder = target = ""
        if mode == "both":
            folder = filedialog.askdirectory(title="選擇 EPUB 輸出資料夾", initialdir=self._output_dir())
            if not folder:
                return
        else:
            suffix = {"ver": "直版", "pb": "繪本"}.get(mode, "橫版")
            fname = f"{eng_build.safe_filename(self.project.title)}_{suffix}.epub"
            target = filedialog.asksaveasfilename(
                title="匯出 EPUB", initialfile=fname, initialdir=self._output_dir(), defaultextension=".epub",
                filetypes=[("EPUB 電子書", "*.epub"), ("所有檔案", "*.*")],
            )
            if not target:
                return
        state = project_to_state(self.project)
        subset, fmt = self._subset_settings()
        union_dir, skip = self._union_args()
        if mode == "pb":  # 繪本不內嵌字型，不需縮減／合併字庫
            subset, union_dir = False, None

        def done(built, err) -> None:
            if err is not None:
                messagebox.showerror("建置失敗", f"組裝 EPUB 時發生錯誤：\n{err}")
                return
            paths: List[str] = []
            for b in built:
                dest = os.path.join(folder, b.filename) if folder else target
                b.save(dest)
                paths.append(dest)
            self._report_build(built, paths)
            if self._ec_jar and self.var_autocheck.get():  # 匯出後順便驗證剛存好的檔案
                self._check_files(paths)

        self._run_bg(
            "正在組裝 EPUB，縮減字型中…" if subset else "正在組裝 EPUB…",
            lambda progress: _do_builds(state, modes, subset, fmt, union_dir, skip, progress),
            done,
            progress=True,
        )

    def run_epubcheck(self) -> None:
        if self._busy:
            return
        self._sync_from_ui()
        if not shutil.which("java"):
            messagebox.showwarning("找不到 Java", "EPUBCheck 需要 Java 11 以上版本。\n請先安裝 Java，並確認 java 指令可在命令列使用。")
            return
        self._refresh_out_options()
        jar = self._ec_jar
        if not jar:
            messagebox.showwarning("無法執行 EPUBCheck", "請把 epubcheck.jar 放在程式資料夾（或其下的 epubcheck-x.x.x 資料夾），並安裝 Java 11 以上。")
            return

        state = project_to_state(self.project)
        subset, fmt = self._subset_settings()
        union_dir, skip = self._union_args()
        tmp = tempfile.mkdtemp(prefix="joez_check_")
        _TEMP_DIRS.append(tmp)

        def job(progress) -> List[Tuple[str, str]]:
            # 驗證的是「實際會輸出的檔案」，所以縮減字型與合併字庫的設定也一併套用
            built = _do_builds(state, ["pb"] if state.meta.picture_book else ["hor", "ver"], subset, fmt, union_dir, skip, progress)
            out: List[Tuple[str, str]] = []
            for b in built:
                path = os.path.join(tmp, b.filename)
                b.save(path)
                tag = _mode_tag(b.filename)
                out.append((tag, eng_valid.run_epubcheck_cli(path, jar)))
            return out

        def done(res, err) -> None:
            self.btn_epubcheck.configure(state=tk.NORMAL, text="EPUBCheck 驗證")
            if err is not None:
                messagebox.showerror("驗證失敗", f"執行 EPUBCheck 時發生錯誤：\n{err}")
                return
            self._show_epubcheck(res)

        self.btn_epubcheck.configure(state=tk.DISABLED, text="驗證中…")
        self._run_bg("EPUBCheck 執行中，請稍候…", job, done, progress=True)

    def _show_epubcheck(self, results: List[Tuple[str, str]]) -> None:
        self._busy = False
        self.btn_epubcheck.configure(state=tk.NORMAL, text="EPUBCheck 驗證")
        sums: List[str] = []
        lines: List[str] = []
        for tag, text in results:
            summary = eng_valid.summarize_epubcheck(text)
            sums.append(f"{tag}：{summary}")
            lines.append(f"===== {tag} =====")
            lines.append(summary)
            body = [ln for ln in text.splitlines() if not ln.startswith("Picked up JAVA_TOOL_OPTIONS")]
            lines.append("\n".join(body).strip())
            lines.append("")
        self.lbl_check_summary.configure(text="EPUBCheck｜" + "　".join(sums))
        self.txt_check_out.delete("1.0", tk.END)
        self.txt_check_out.insert("1.0", "\n".join(lines))

    def _build_metadata_ini(self, with_fonts: bool = True) -> str:
        m = self.project
        year_match = re.search(r"(\d{4})", m.pub_date or "")
        yr = year_match.group(1) if year_match else str(datetime.now().year)
        cpy = (m.copyright_decl or COPY_DEFAULT).replace("{YEAR}", yr)
        rows = [
            f"書名：{m.title}",
            f"作者：{m.author}",
            f"出版者：{m.publisher}",
            f"出版日期：{m.pub_date}",
            f"版次：{m.version}",
            f"定價：{m.price}",
            f"ISBN：{m.isbn}",
            f"language：{m.language}",
        ]
        for k_lbl, val in [
            ("系列", m.series),
            ("系列序號", m.series_pos),
            ("版權", cpy),
            ("出版者地址", m.address),
            ("聯絡資訊", m.contact),
            ("字型名稱", m.font_name),
            ("字型授權", m.font_license),
        ]:
            if (val or "").strip():
                rows.append(f"{k_lbl}：{val.strip()}")
        if with_fonts:
            rows.extend(font_subset.font_ini_lines(m.assets))  # font：內文字型檔名 / fontB：標題字型檔名
        if m.bg_fit == "cover":
            rows.append("底圖填滿：cover")
        if m.picture_book:
            rows += [
                "繪本：1",
                f"頁面尺寸：{m.pb_size or 'auto'}",
                f"翻頁方向：{m.pb_dir or 'ltr'}",
                f"填滿方式：{m.pb_fit or 'contain'}",
                f"背景色：{m.pb_bg or '#ffffff'}",
                f"附版權頁：{'1' if m.pb_copy else '0'}",
            ]
        for subj in re.split(r"[,，\n]", m.subjects or ""):
            if subj.strip():
                rows.append(f"主題：{subj.strip()}")
        rows.append("簡介：")
        rows.append(m.summary or "")
        return "\n".join(rows) + "\n"

    def export_metadata_ini(self) -> None:
        self._save_meta_from_ui()
        path = filedialog.asksaveasfilename(title="匯出 metadata.ini", initialfile="metadata.ini", defaultextension=".ini", filetypes=[("INI 檔案", "*.ini"), ("所有檔案", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8-sig") as f:
            f.write(self._build_metadata_ini())
        messagebox.showinfo("匯出完成", f"已儲存 {path}")

    def export_chars_txt(self) -> None:
        self._sync_from_ui()
        # 與 EPUB 實際輸出一致：涵蓋書名頁 / 版權頁固定文字、目錄，以及直排轉換後的符號（︙ ︱）
        chars, title = eng_build.collect_chars(project_to_state(self.project))
        path = filedialog.asksaveasfilename(title="匯出 chars.txt", initialfile="chars.txt", defaultextension=".txt", filetypes=[("文字檔", "*.txt"), ("所有檔案", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(chars)
        title_path = os.path.join(os.path.dirname(path), "chars_title.txt")
        with open(title_path, "w", encoding="utf-8") as f:
            f.write(title)
        messagebox.showinfo(
            "匯出完成",
            f"chars.txt：{len(chars)} 個不重複字元（內文字型用）\nchars_title.txt：{len(title)} 個字元（標題字型用：章名與各級標題）\n\n已存到：{os.path.dirname(path)}",
        )

    def export_docx_text(self) -> None:
        """匯出 Word：章名用「標題 1」、含目錄與故事簡介，與 HTML 版相同；改完再匯入時，可由 Word 逐章取代。"""
        self._save_meta_from_ui()
        self._save_editor_to_chapter()
        path = filedialog.asksaveasfilename(
            title="匯出 Word 稿件",
            initialfile=f"{safe_filename(self.project.title)}.docx",
            defaultextension=".docx",
            filetypes=[("Word 文件", "*.docx"), ("所有檔案", "*.*")],
        )
        if not path:
            return
        with open(path, "wb") as fh:
            fh.write(eng_export.export_docx_bytes(project_to_state(self.project)))
        messagebox.showinfo("匯出完成", f"已匯出：{path}\n\n改完後把 Word 檔匯入回來，會依章名逐章取代，只動有變的章節。")

    def export_folder_zip(self, preview: bool = False) -> None:
        """匯出原稿資料夾 zip。preview=True 為「預覽用」：不含字型（檔案小），拿去 HTML 版的「書籍資訊 → 匯入」即可預覽。"""
        self._save_meta_from_ui()
        self._save_editor_to_chapter()
        default_name = f"{safe_filename(self.project.title)}_{'預覽用' if preview else '原稿'}.zip"
        path = filedialog.asksaveasfilename(title="匯出預覽用 .zip" if preview else "匯出原稿資料夾 .zip", initialfile=default_name, defaultextension=".zip", filetypes=[("ZIP 壓縮檔", "*.zip"), ("所有檔案", "*.*")])
        if not path:
            return
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("metadata.ini", self._build_metadata_ini(with_fonts=not preview).encode("utf-8-sig"))
            asset_name_map = {"cover": "cover", "bg": "background", "titleLogo": "Joez", "pubLogo": "WenYao"}
            for akey, base_nm in asset_name_map.items():
                aitem = self.project.assets.get(akey)
                if aitem:
                    ext = os.path.splitext(aitem.name)[1] or ".png"
                    zf.writestr(f"{base_nm}{ext}", aitem.data)
            written_fonts = set()
            for fitem in ([] if preview else list(self.project.font_pool.values()) + [self.project.assets[k] for k in ("fontR", "fontB") if k in self.project.assets]):
                if fitem.name not in written_fonts:
                    written_fonts.add(fitem.name)
                    zf.writestr(fitem.name, fitem.data)
            if self.project.picture_book:  # 繪本：只有頁面（頁_001.png ＋ 有資料才寫的 .ini）
                for pname, pdata in eng_export.page_files(project_to_state(self.project)):
                    zf.writestr(pname, pdata)
            for idx, ch in enumerate([] if self.project.picture_book else self.project.chapters, 1):
                prefix = "00" if ch.kind == "preface" else f"{idx:02d}"
                clean_t = safe_filename(ch.title or f"第{idx}章")
                if ch.kind == "preface" and "序" not in clean_t:
                    clean_t = "【序】" + clean_t
                elif ch.kind == "side" and not re.search(r"番外|外傳", clean_t):
                    clean_t = "【番外】" + clean_t
                elif ch.kind == "epilogue" and not re.search(r"後記|跋", clean_t):
                    clean_t = "【後記】" + clean_t
                base_ch = f"{prefix}_{clean_t}"
                body_crlf = (ch.body or "").replace("\r\n", "\n").replace("\n", "\r\n")
                zf.writestr(f"{base_ch}.txt", ("\ufeff" + body_crlf).encode("utf-8"))
                for iname, idata in eng_export.chapter_image_files(base_ch, ch):  # 第1張＝同名；第N張＝.圖N；有資訊才寫 .ini
                    zf.writestr(iname, idata)

        self.project.last_backup = datetime.now().strftime("%Y-%m-%d %H:%M")
        self._refresh_stats_bar()
        messagebox.showinfo("備份完成", f"已匯出原稿資料夾：\n{path}")

    def reset_project(self) -> None:
        if not messagebox.askyesno("確認清空", f"目前備份狀態：{self.project.last_backup}\n確定要清空所有書籍資訊、章節與資源嗎？"):
            return
        self.project = BookProject()
        self.project.ensure_chapters()
        self._undo_snapshot = None
        self._load_project_to_ui()
        self._load_chapter_to_editor(0)
        self._auto_select_dir_fonts()
        self._refresh_all()

    # Theme & Refresh
    def cycle_theme(self) -> None:
        idx = THEME_ORDER.index(self.project.theme) if self.project.theme in THEME_ORDER else 0
        self.apply_theme(THEME_ORDER[(idx + 1) % len(THEME_ORDER)])

    def apply_theme(self, theme_name: str) -> None:
        pal = THEMES.get(theme_name, THEMES["original"])
        self.project.theme = pal.name

        self.root.configure(bg=pal.bg_app)
        self.body_paned.configure(bg=pal.bg_app)

        for f in self.themed_frames:
            f.configure(bg=pal.bg_panel)
        for card in [self.header_card, self.left_card, self.right_card]:
            card.configure(bg=pal.bg_panel, highlightbackground=pal.border, highlightcolor=pal.border)
        for l in self.themed_labels:
            l.configure(bg=pal.bg_panel, fg=pal.fg_text)

        self.lbl_brand.configure(bg=pal.bg_panel, fg=pal.fg_text)
        self.badge_title.configure(bg=pal.bg_pill, fg=pal.fg_pill)
        self.lbl_saved_status.configure(bg=pal.bg_panel, fg=pal.fg_muted)
        self.lbl_theme_hint.configure(bg=pal.bg_panel, fg=pal.fg_muted)
        self.lbl_ch_count.configure(bg=pal.bg_panel, fg=pal.fg_muted)
        self.lbl_ch_stats.configure(bg=pal.bg_panel, fg=pal.ok)

        self.banner_frame.configure(bg=pal.bg_banner, highlightbackground=pal.border, highlightcolor=pal.border)
        self.lbl_theme_desc.configure(bg=pal.bg_banner, fg=pal.fg_text)
        self.lbl_stats_bar.configure(bg=pal.bg_banner, fg=pal.fg_pill)

        for key, btn in self.theme_buttons.items():
            active = key == pal.name
            btn.configure(
                bg=pal.bg_accent if active else pal.bg_pill,
                fg=pal.fg_accent_text if active else pal.fg_pill,
                activebackground=pal.bg_accent_hover,
                activeforeground=pal.fg_accent_text,
            )
        self.btn_cycle_theme.configure(bg=pal.bg_accent, fg=pal.fg_accent_text, activebackground=pal.bg_accent_hover, activeforeground=pal.fg_accent_text)

        for b in [self.btn_up, self.btn_down, self.btn_del, self.btn_imp_dir]:
            b.configure(bg=pal.bg_pill, fg=pal.fg_pill, activebackground=pal.bg_surface, activeforeground=pal.fg_text)
        for c in self.out_checks:
            c.configure(bg=pal.bg_panel, fg=pal.fg_text, selectcolor=pal.bg_input, activebackground=pal.bg_panel, activeforeground=pal.fg_text, disabledforeground=pal.fg_muted)
        for b in self.out_plain_btns:
            b.configure(bg=pal.bg_pill, fg=pal.fg_pill, activebackground=pal.bg_surface, activeforeground=pal.fg_text)
        for b in self.out_accent_btns:
            b.configure(bg=pal.bg_accent, fg=pal.fg_accent_text, activebackground=pal.bg_accent_hover, activeforeground=pal.fg_accent_text)
        for b in [self.btn_add, self.btn_imp_files, self.btn_save_meta]:
            b.configure(bg=pal.bg_accent, fg=pal.fg_accent_text, activebackground=pal.bg_accent_hover, activeforeground=pal.fg_accent_text)

        self.chapter_listbox.configure(
            bg=pal.bg_input,
            fg=pal.fg_text,
            selectbackground=pal.select_bg,
            selectforeground=pal.select_fg,
            highlightbackground=pal.border,
            highlightcolor=pal.border,
        )
        for lb in self.themed_lists:
            lb.configure(bg=pal.bg_input, fg=pal.fg_text, selectbackground=pal.select_bg, selectforeground=pal.select_fg, highlightbackground=pal.border, highlightcolor=pal.border)
        for tx in self.themed_texts:
            tx.configure(bg=pal.bg_input, fg=pal.fg_text, insertbackground=pal.fg_text, selectbackground=pal.select_bg, selectforeground=pal.select_fg, highlightbackground=pal.border, highlightcolor=pal.bg_accent)
        for e in self.themed_entries:
            e.configure(bg=pal.bg_input, fg=pal.fg_text, insertbackground=pal.fg_text, highlightbackground=pal.border, highlightcolor=pal.bg_accent)
        for t in [self.txt_summary, self.txt_body, self.txt_terms, self.txt_fix_log, self.txt_check_out]:
            t.configure(
                bg=pal.bg_input,
                fg=pal.fg_text,
                insertbackground=pal.fg_text,
                selectbackground=pal.select_bg,
                selectforeground=pal.select_fg,
                highlightbackground=pal.border,
                highlightcolor=pal.bg_accent,
            )

        self.style.configure("TNotebook", background=pal.bg_panel, borderwidth=0)
        self.style.configure("TNotebook.Tab", background=pal.bg_pill, foreground=pal.fg_pill, padding=[10, 5], font=("Microsoft JhengHei UI", 9, "bold"))
        self.style.map("TNotebook.Tab", background=[("selected", pal.bg_accent)], foreground=[("selected", pal.fg_accent_text)])

        self.lbl_theme_desc.configure(text=f"目前配色：【{pal.label}】— {pal.desc}")

    def _refresh_listbox(self, keep_selection: bool = False) -> None:
        kind_zh = {"preface": "序", "chapter": "正文", "side": "番外", "epilogue": "後記"}
        self.chapter_listbox.delete(0, tk.END)
        for i, ch in enumerate(self.project.chapters, 1):
            k_str = kind_zh.get(ch.kind, "正文")
            img_str = f" · {len(ch.imgs)}圖" if ch.imgs else ""
            self.chapter_listbox.insert(tk.END, f"{i:02d}. {ch.title or '(無標題)'} [{k_str} · {ch.char_count}字{img_str}]")
        if self.project.chapters:
            idx = max(0, min(self.project.current_idx, len(self.project.chapters) - 1))
            self.chapter_listbox.selection_set(idx)
            if not keep_selection:
                self.chapter_listbox.see(idx)

    def _refresh_stats_bar(self) -> None:
        title_str = self.project.title.strip() or "未命名作品"
        self.badge_title.configure(text=title_str)
        total_chars = sum(ch.char_count for ch in self.project.chapters)
        ch_len = len(self.project.chapters)
        self.lbl_ch_count.configure(text=f"{ch_len} 章")
        if self.project.picture_book:
            scope = f"繪本共 {len(self.project.pages)} 頁"
        else:
            scope = f"共 {ch_len} 章 · 合計 {total_chars:,} 字"
        self.lbl_stats_bar.configure(text=f"《{title_str}》｜{scope}｜備份：{self.project.last_backup}")

    def _refresh_all(self) -> None:
        self._refresh_out_options()
        self._refresh_listbox()
        if hasattr(self, "lst_pages"):
            self._refresh_page_list()
        self._update_chapter_word_count()
        self._refresh_stats_bar()


def main() -> None:
    root = tk.Tk()
    JoezEpubWriterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()