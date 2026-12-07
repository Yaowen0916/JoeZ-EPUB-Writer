from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime
import json
import re
import uuid
from typing import Dict, List, Optional


COPY_DEFAULT = "Copyright © {YEAR} WEN YAO. All rights reserved."

# ── 多圖：內文裡「獨立一行」寫 [[圖N]]，就把第 N 張圖放在那個位置；沒有標記的圖依序放章末 ──
MARKER_LINE_RE = re.compile(r"^\s*\[\[圖\s*(\d+)\]\]\s*$")
MARKER_ANY_RE = re.compile(r"^[ \t]*\[\[圖\s*\d+\]\][ \t]*$", re.M)
IMG_SIZES = ("auto", "sm", "md", "full")
IMG_SIZE_LABELS = {"auto": "內文寬度", "sm": "小圖（約 50%）", "md": "中圖（約 75%）", "full": "滿版（獨立一頁）"}
IMG_SIZE_INI = {"auto": "內文寬", "sm": "小", "md": "中", "full": "滿版"}  # .ini 的「版面：」寫法


def marker_numbers(body: str) -> List[int]:
    """內文裡出現的 [[圖N]] 標記號碼（依出現順序，可能重複）。"""
    out: List[int] = []
    for line in (body or "").splitlines():
        m = MARKER_LINE_RE.match(line)
        if m:
            out.append(int(m.group(1)))
    return out


def strip_markers(body: str) -> str:
    """去掉 [[圖N]] 標記行（算字數、比對 Word 內容時用）。"""
    return MARKER_ANY_RE.sub("", body or "")

DEFAULT_TERMS = """周一=週一
周二=週二
周三=週三
周四=週四
周五=週五
周六=週六
周日=週日
下周=下週
上周=上週
隔周=隔週
幾周=幾週
一周=一週
二周=二週
三周=三週
四周=四週
五周=五週
六周=六週
七周=七週
八周=八週
九周=九週
十周=十週
每周=每週
裏=裡
甚麼=什麼
建櫻=建桜
沈默=沉默
沈重=沉重
沈入=沉入
沈澱=沉澱
深沈=深沉
人工智能=人工智慧
接口=介面
代碼=程式碼
程序=程式
數據=資料
信息=資訊
屏幕=螢幕
網絡=網路
影音=影片
打印=列印
激活=啟動
數碼=數位
優化=最佳化
內核=核心
概率=機率
性能=效能
在線=線上
項目=專案
運行=運作
登錄=登入
映射管=映像管
循環泵=循環幫浦
剪貼板=剪貼簿
运轉=運轉
规定=規定
摩托車=機車
地鐵=地下鐵
啥=什麼
剥落=剝落
性價比=CP值
咱=我們
土豪式=暴發戶式
賬單=帳單
塑料凳=塑膠凳
隨着=隨著
端着=端著
挣扎=掙扎
抠=摳
丧禮=喪禮
合同=合約
質量=品質
複盤=檢討
立馬=立刻
打車=搭計程車
套路=招數
塑料=塑膠"""


def next_month_str() -> str:
    now = datetime.now()
    y, m = now.year, now.month + 1
    if m > 12:
        y += 1
        m = 1
    return f"{y}-{m:02d}"


@dataclass
class AssetItem:
    name: str
    data: bytes


@dataclass
class ChapterImage:
    """一張章節插圖。n＝圖號（穩定，內文用 [[圖n]] 指定位置）。"""
    n: int = 1
    name: str = ""
    data: bytes = b""
    alt: str = ""
    cap: str = ""
    size: str = "auto"  # auto | sm | md | full


@dataclass
class PageItem:
    """繪本的一頁：一張圖＝一頁（文字畫在圖裡）。"""
    name: str
    data: bytes
    alt: str = ""
    toc: str = ""


@dataclass
class Chapter:
    id: str = field(default_factory=lambda: "c" + uuid.uuid4().hex[:8])
    kind: str = "chapter"  # preface | chapter | side | epilogue
    title: str = ""
    body: str = ""
    num: Optional[int] = None
    stem: str = ""
    imgs: List[ChapterImage] = field(default_factory=list)

    @property
    def char_count(self) -> int:
        return len("".join(strip_markers(self.body).split()))

    def next_img_no(self) -> int:
        return max((im.n for im in self.imgs), default=0) + 1


@dataclass
class BookMeta:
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
    copyright: str = COPY_DEFAULT
    font_name: str = ""
    font_license: str = ""
    subjects: str = ""
    summary: str = ""
    bg_fit: str = "fill"            # 書名頁／版權頁底圖：fill 拉伸鋪滿｜cover 填滿並裁切
    picture_book: bool = False      # 繪本模式（固定版式 EPUB）
    pb_size: str = "auto"           # auto＝依第一頁圖片大小；或 "1200x1600"
    pb_dir: str = "ltr"             # ltr 左翻｜rtl 右翻
    pb_fit: str = "contain"         # contain 完整顯示｜cover 填滿裁切
    pb_bg: str = "#ffffff"          # 留邊底色
    pb_copy: bool = True            # 最後附版權頁

    @property
    def pub_year(self) -> str:
        import re
        m = re.search(r"(\d{4})", self.pub_date or "")
        return m.group(1) if m else str(datetime.now().year)

    @property
    def rendered_copyright(self) -> str:
        return (self.copyright or "").replace("{YEAR}", self.pub_year)


@dataclass
class BuildOptions:
    toc: str = "after_front_matter"  # after_front_matter | front | end | none
    latin: str = "rotate"            # rotate | upright | fullwidth
    tcy: int = 4


@dataclass
class FixOptions:
    terms: bool = True
    simile: bool = True
    star: bool = True
    quote: bool = True
    punct: bool = True
    space: bool = True
    dots: bool = True
    era: bool = True


@dataclass
class ProjectState:
    meta: BookMeta = field(default_factory=BookMeta)
    chapters: List[Chapter] = field(default_factory=lambda: [Chapter(title="第1章")])
    assets: Dict[str, AssetItem] = field(default_factory=dict)
    pages: List[PageItem] = field(default_factory=list)
    opts: BuildOptions = field(default_factory=BuildOptions)
    fix: FixOptions = field(default_factory=FixOptions)
    terms: str = DEFAULT_TERMS
    cur_id: str = ""
    theme_idx: int = 0
    last_backup: float = 0.0

    def __post_init__(self):
        if not self.cur_id and self.chapters:
            self.cur_id = self.chapters[0].id

    @property
    def current_chapter(self) -> Chapter:
        for ch in self.chapters:
            if ch.id == self.cur_id:
                return ch
        return self.chapters[0]
