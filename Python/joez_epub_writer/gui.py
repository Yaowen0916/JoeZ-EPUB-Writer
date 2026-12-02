from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
import zipfile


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
    ("fontR", "內嵌字型：一般體"),
    ("fontB", "內嵌字型：粗體"),
]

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
    alt: str = ""
    img: Optional[AssetItem] = None

    @property
    def char_count(self) -> int:
        return len(re.sub(r"\s+", "", self.body or ""))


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

    theme: str = "original"
    layout_mode: str = "橫排"
    toc_pos: str = "after_front_matter"
    latin_mode: str = "rotate"
    tcy_digits: int = 4
    last_backup: str = "尚未備份過"

    assets: Dict[str, AssetItem] = field(default_factory=dict)
    fix_opts: Dict[str, bool] = field(default_factory=lambda: {k: True for k, _ in FIXOPTS})
    terms_text: str = TERMS_DEFAULT

    chapters: List[ChapterItem] = field(default_factory=list)
    current_idx: int = 0

    def ensure_chapters(self) -> None:
        if not self.chapters:
            self.chapters = [ChapterItem(title="第1章", kind="chapter", body="")]


class JoezEpubWriterGUI:
    def __init__(self, root: tk.Tk, project: Optional[BookProject] = None) -> None:
        self.root = root
        self.project = project or BookProject()
        self.project.ensure_chapters()
        self._undo_snapshot: Optional[Tuple[List[Tuple[str, str, str, str, Optional[AssetItem]]], str]] = None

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

        self._build_ui()
        self._load_project_to_ui()
        self.apply_theme(self.project.theme)
        self._load_chapter_to_editor(self.project.current_idx)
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
        self.tab_fix = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))
        self.tab_out = self._reg_frame(tk.Frame(self.notebook, padx=10, pady=10))

        self.notebook.add(self.tab_meta, text="  書籍資訊與匯入  ")
        self.notebook.add(self.tab_chap, text="  章節編輯  ")
        self.notebook.add(self.tab_fix, text="  文字整理  ")
        self.notebook.add(self.tab_out, text="  檢查與匯出  ")

        self._build_meta_tab()
        self._build_chap_tab()
        self._build_fix_tab()
        self._build_out_tab()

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
        self._reg_label(tk.Label(asset_box, text="圖片與字型資源（封面 / Logo / 底圖 / 內嵌字型）", font=("Microsoft JhengHei UI", 10, "bold"))).pack(
            anchor="w", pady=(0, 6)
        )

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

        ill_box = self._reg_frame(tk.Frame(self.tab_chap, padx=10, pady=6, highlightthickness=1))
        ill_box.pack(fill=tk.X)
        self._reg_label(tk.Label(ill_box, text="本章插圖：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.lbl_ch_img = self._reg_label(tk.Label(ill_box, text="尚未選擇圖片", font=("Microsoft JhengHei UI", 9)))
        self.lbl_ch_img.pack(side=tk.LEFT, padx=(4, 8))
        tk.Button(ill_box, text="選圖", font=("Microsoft JhengHei UI", 8, "bold"), relief=tk.FLAT, padx=8, pady=2, command=self.pick_chapter_image).pack(side=tk.LEFT, padx=(0, 4))
        tk.Button(ill_box, text="移除", font=("Microsoft JhengHei UI", 8), relief=tk.FLAT, padx=8, pady=2, command=self.remove_chapter_image).pack(side=tk.LEFT, padx=(0, 10))

        self._reg_label(tk.Label(ill_box, text="替代文字（留白＝裝飾圖）：", font=("Microsoft JhengHei UI", 9, "bold"))).pack(side=tk.LEFT)
        self.entry_ch_alt = self._reg_entry(tk.Entry(ill_box, font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, highlightthickness=1))
        self.entry_ch_alt.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(4, 0), ipady=2)
        self.entry_ch_alt.bind("<KeyRelease>", self._on_chapter_field_change)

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
        top_btns = self._reg_frame(tk.Frame(self.tab_out))
        top_btns.pack(fill=tk.X, pady=(0, 8))

        tk.Button(top_btns, text="執行檢查", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=5, command=self.run_check).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(top_btns, text="匯出原稿資料夾 (.zip)", font=("Microsoft JhengHei UI", 9, "bold"), relief=tk.FLAT, padx=12, pady=5, command=self.export_folder_zip).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(top_btns, text="匯出 metadata.ini", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=10, pady=5, command=self.export_metadata_ini).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(top_btns, text="匯出 chars.txt", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=10, pady=5, command=self.export_chars_txt).pack(side=tk.LEFT, padx=(0, 8))
        tk.Button(top_btns, text="匯出 Word (.docx)", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=10, pady=5, command=self.export_docx_text).pack(side=tk.LEFT)

        self.lbl_check_summary = self._reg_label(tk.Label(self.tab_out, text="", font=("Microsoft JhengHei UI", 9, "bold")))
        self.lbl_check_summary.pack(anchor="w", pady=(0, 4))

        self.txt_check_out = tk.Text(self.tab_out, height=16, font=("Consolas", 9), wrap=tk.WORD, relief=tk.FLAT, highlightthickness=1, padx=10, pady=8)
        self.txt_check_out.pack(fill=tk.BOTH, expand=True, pady=(0, 8))

        danger_row = self._reg_frame(tk.Frame(self.tab_out))
        danger_row.pack(anchor="w")
        tk.Button(danger_row, text="清空重設專案", font=("Microsoft JhengHei UI", 9), relief=tk.FLAT, padx=10, pady=4, command=self.reset_project).pack(side=tk.LEFT)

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
        self.txt_terms.delete("1.0", tk.END)
        self.txt_terms.insert("1.0", m.terms_text or TERMS_DEFAULT)
        for k, var in self.fix_vars.items():
            var.set(bool(m.fix_opts.get(k, True)))
        self._refresh_assets_ui()

    def _save_meta_from_ui(self) -> None:
        m = self.project
        for k, ent in self.meta_entries.items():
            setattr(m, k, ent.get().strip())
        m.summary = self.txt_summary.get("1.0", "end-1c")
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

    def _refresh_assets_ui(self) -> None:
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
        is_font = key.startswith("font")
        ftypes = [("字型檔案", "*.woff *.woff2 *.otf *.ttf"), ("所有檔案", "*.*")] if is_font else [("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")]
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

    def pick_chapter_image(self) -> None:
        path = filedialog.askopenfilename(title="選擇本章插圖", filetypes=[("圖片檔案", "*.png *.jpg *.jpeg"), ("所有檔案", "*.*")])
        if not path:
            return
        with open(path, "rb") as f:
            data = f.read()
        ch = self.project.chapters[self.project.current_idx]
        ch.img = AssetItem(name=os.path.basename(path), data=data, path=path)
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_listbox(keep_selection=True)

    def remove_chapter_image(self) -> None:
        ch = self.project.chapters[self.project.current_idx]
        ch.img = None
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_listbox(keep_selection=True)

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
        }
        subjects_list: List[str] = []
        in_summary = False
        sum_lines: List[str] = []

        for raw in text.splitlines():
            s = raw.strip()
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
                    else:
                        setattr(self.project, target, v_clean)
                    continue
            if in_summary:
                sum_lines.append(raw.rstrip())

        if in_summary:
            self.project.summary = "\n".join(sum_lines).strip()
        if subjects_list:
            self.project.subjects = ", ".join(subjects_list)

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
                    cur_ch = ChapterItem(title=txt, kind="chapter", body="")
                    chs.append(cur_ch)
                else:
                    if mode == "ch" and cur_ch is not None:
                        cur_ch.body = (cur_ch.body + "\n" + txt).strip()
                    elif mode == "sum":
                        sum_lines.append(txt)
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

            def handle_starttag(self, tag: str, attrs) -> None:
                t = tag.lower()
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

        imported_chapters: List[ChapterItem] = []
        images_by_stem: Dict[str, AssetItem] = {}
        alts_by_stem: Dict[str, str] = {}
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
                        first_line = next((ln.strip() for ln in txt.splitlines() if ln.strip()), "")
                        alts_by_stem[stem] = first_line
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
                elif ext in (".woff", ".woff2", ".otf", ".ttf"):
                    is_bold = bool(re.search(r"(^|[^A-Za-z])(b|bold|bd|heavy|black)([^A-Za-z]|$)", stem, re.I))
                    self.project.assets["fontB" if is_bold else "fontR"] = AssetItem(name=fname, data=data)
            except Exception as exc:
                notes.append(f"{fname}：{exc}")

        for fname, data in raw_entries:
            ext = os.path.splitext(fname)[1].lower()
            stem = os.path.splitext(fname)[0]
            lo = stem.lower()
            try:
                if ext == ".epub":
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
                            imported_chapters.extend(chs)
                            if s_txt:
                                pend_summary = s_txt
                        else:
                            clean_t = re.sub(r"^\d+[._\-、\s]+", "", stem).strip() or stem
                            imported_chapters.append(ChapterItem(title=clean_t, kind="chapter", body="\n".join(c.body for c in chs)))
                    else:
                        imported_chapters.extend(chs)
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
                            img=images_by_stem.get(stem),
                            alt=alts_by_stem.get(stem, ""),
                        )
                    )
            except Exception as exc:
                notes.append(f"{fname}：{exc}")

        if imported_chapters:
            if pend_summary:
                self.project.summary = pend_summary
            has_existing = any(c.char_count > 0 for c in self.project.chapters)
            if has_existing:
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

        self._load_project_to_ui()
        self._load_chapter_to_editor(self.project.current_idx)
        self._refresh_all()
        self.lbl_saved_status.configure(text=f"已匯入 {len(imported_chapters)} 章")
        if notes:
            messagebox.showwarning("部分檔案匯入失敗", "\n".join(notes))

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

        self.lbl_ch_img.configure(text=ch.img.name if ch.img else "尚未選擇圖片")
        self.entry_ch_alt.delete(0, tk.END)
        self.entry_ch_alt.insert(0, ch.alt or "")
        self._update_chapter_word_count()

    def _save_editor_to_chapter(self) -> None:
        if not self.project.chapters:
            return
        ch = self.project.chapters[self.project.current_idx]
        ch.title = self.entry_ch_title.get().strip() or f"第{self.project.current_idx + 1}章"
        ch.kind = self.kind_var.get()
        ch.body = self.txt_body.get("1.0", "end-1c")
        ch.alt = self.entry_ch_alt.get().strip()

    def _on_chapter_field_change(self, _event: object = None) -> None:
        self._save_editor_to_chapter()
        self._update_chapter_word_count()
        self._refresh_listbox(keep_selection=True)
        self._refresh_stats_bar()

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
            [(c.title, c.kind, c.body, c.alt, c.img) for c in self.project.chapters],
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
        self.project.chapters = [ChapterItem(title=t, kind=k, body=b, alt=a, img=im) for t, k, b, a, im in ch_snap]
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
        self._save_meta_from_ui()
        self._save_editor_to_chapter()
        m = self.project
        msgs: List[str] = []
        ok_cnt = 0
        warn_cnt = 0
        err_cnt = 0

        if not m.title.strip():
            err_cnt += 1
            msgs.append("[✖ 錯誤] 尚未填寫書名")
        else:
            ok_cnt += 1
            msgs.append(f"[✔ 通過] 書名：{m.title}")

        clean_isbn = re.sub(r"[^0-9Xx]", "", (m.isbn or "").upper())
        if not clean_isbn:
            warn_cnt += 1
            msgs.append("[⚠ 提醒] ISBN 尚未填寫（版權頁將顯示「待取得ISBN後補上」）")
        elif len(clean_isbn) not in (10, 13):
            err_cnt += 1
            msgs.append("[✖ 錯誤] ISBN 位數不正確（應為 10 或 13 碼）")
        elif not isbn_valid(clean_isbn):
            err_cnt += 1
            msgs.append(f"[✖ 錯誤] ISBN 檢查碼不正確（{m.isbn}）")
        else:
            ok_cnt += 1
            msgs.append("[✔ 通過] ISBN 位數與檢查碼正確")

        if "cover" not in m.assets:
            warn_cnt += 1
            msgs.append("[⚠ 提醒] 沒有封面圖")
        if not (m.summary or "").strip():
            warn_cnt += 1
            msgs.append("[⚠ 提醒] 沒有故事簡介")
        if "fontR" not in m.assets and "fontB" not in m.assets:
            warn_cnt += 1
            msgs.append("[⚠ 提醒] 沒有內嵌字型")

        titles = [c.title for c in m.chapters]
        if len(set(titles)) < len(titles):
            warn_cnt += 1
            msgs.append("[⚠ 提醒] 有重複的章節標題")

        for i, c in enumerate(m.chapters, 1):
            if not (c.body or "").strip():
                warn_cnt += 1
                msgs.append(f"[⚠ 提醒] 第 {i} 章「{c.title}」沒有內容")
            if c.img and not (c.alt or "").strip():
                warn_cnt += 1
                msgs.append(f"[⚠ 提醒] 「{c.title}」的插圖沒有替代文字（將視為裝飾圖）")

        total_chars = sum(c.char_count for c in m.chapters)
        self.lbl_check_summary.configure(
            text=f"檢查結果：{ok_cnt} 通過 / {warn_cnt} 提醒 / {err_cnt} 錯誤｜全書共 {len(m.chapters)} 章 · {total_chars:,} 字"
        )
        self.txt_check_out.delete("1.0", tk.END)
        self.txt_check_out.insert("1.0", "\n".join(msgs))

    def _build_metadata_ini(self) -> str:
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
        self._save_meta_from_ui()
        self._save_editor_to_chapter()
        pool = set(self.project.title or "") | set(self.project.author or "") | set(self.project.publisher or "") | set(self.project.summary or "")
        for ch in self.project.chapters:
            pool.update(ch.title or "")
            pool.update(ch.body or "")
            pool.update(ch.alt or "")
        chars = "".join(sorted(c for c in pool if ord(c) >= 32 or c == "\n"))
        path = filedialog.asksaveasfilename(title="匯出 chars.txt", initialfile="chars.txt", defaultextension=".txt", filetypes=[("文字檔", "*.txt"), ("所有檔案", "*.*")])
        if not path:
            return
        with open(path, "w", encoding="utf-8") as f:
            f.write(chars)
        messagebox.showinfo("匯出完成", f"已匯出 {len(chars)} 個不重複字元至 {path}")

    def export_docx_text(self) -> None:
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
        title_txt = self.project.title or "未命名作品"
        lines: List[str] = [title_txt, ""]
        if (self.project.summary or "").strip():
            lines.extend(["故事簡介", self.project.summary.strip(), ""])
        for ch in self.project.chapters:
            lines.append(ch.title or "(無標題)")
            lines.append("")
            lines.append(ch.body or "")
            lines.append("")
        content = "\n".join(lines).strip() + "\n"

        w_ns = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
        paras_xml: List[str] = []
        for ln in content.splitlines():
            escaped = ln.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            paras_xml.append(f'<w:p><w:r><w:t xml:space="preserve">{escaped}</w:t></w:r></w:p>')

        doc_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<w:document xmlns:w="{w_ns}"><w:body>{"".join(paras_xml)}</w:body></w:document>'
        )
        ct_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>"
        )
        rels_xml = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
            "</Relationships>"
        )
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("[Content_Types].xml", ct_xml.encode("utf-8"))
            zf.writestr("_rels/.rels", rels_xml.encode("utf-8"))
            zf.writestr("word/document.xml", doc_xml.encode("utf-8"))
        messagebox.showinfo("匯出完成", f"已儲存 {path}")

    def export_folder_zip(self) -> None:
        self._save_meta_from_ui()
        self._save_editor_to_chapter()
        default_name = f"{safe_filename(self.project.title)}_原稿.zip"
        path = filedialog.asksaveasfilename(title="匯出原稿資料夾 .zip", initialfile=default_name, defaultextension=".zip", filetypes=[("ZIP 壓縮檔", "*.zip"), ("所有檔案", "*.*")])
        if not path:
            return
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("metadata.ini", self._build_metadata_ini().encode("utf-8-sig"))
            asset_name_map = {"cover": "cover", "bg": "background", "titleLogo": "Joez", "pubLogo": "WenYao"}
            for akey, base_nm in asset_name_map.items():
                aitem = self.project.assets.get(akey)
                if aitem:
                    ext = os.path.splitext(aitem.name)[1] or ".png"
                    zf.writestr(f"{base_nm}{ext}", aitem.data)
            for fkey in ("fontR", "fontB"):
                fitem = self.project.assets.get(fkey)
                if fitem:
                    zf.writestr(fitem.name, fitem.data)
            for idx, ch in enumerate(self.project.chapters, 1):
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
                if ch.img:
                    iext = os.path.splitext(ch.img.name)[1] or ".jpg"
                    zf.writestr(f"{base_ch}{iext}", ch.img.data)
                    if (ch.alt or "").strip():
                        zf.writestr(f"{base_ch}.ini", ("\ufeff" + ch.alt.strip() + "\r\n").encode("utf-8"))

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
            img_str = " · 插圖" if ch.img else ""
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
        self.lbl_stats_bar.configure(
            text=f"《{title_str}》｜共 {ch_len} 章 · 合計 {total_chars:,} 字｜備份：{self.project.last_backup}"
        )

    def _refresh_all(self) -> None:
        self._refresh_listbox()
        self._update_chapter_word_count()
        self._refresh_stats_bar()


def main() -> None:
    root = tk.Tk()
    JoezEpubWriterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()