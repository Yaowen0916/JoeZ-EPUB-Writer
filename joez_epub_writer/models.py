from __future__ import annotations
from dataclasses import dataclass, field, asdict
from datetime import datetime
import json
import uuid
from typing import Dict, List, Optional


COPY_DEFAULT = "Copyright © {YEAR} WEN YAO. All rights reserved."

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
class Chapter:
    id: str = field(default_factory=lambda: "c" + uuid.uuid4().hex[:8])
    kind: str = "chapter"  # preface | chapter | side | epilogue
    title: str = ""
    body: str = ""
    num: Optional[int] = None
    stem: str = ""
    img: Optional[AssetItem] = None
    alt: str = ""

    @property
    def char_count(self) -> int:
        return len("".join(self.body.split()))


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
