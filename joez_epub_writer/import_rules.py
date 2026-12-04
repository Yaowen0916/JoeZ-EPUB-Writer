"""匯入規則（與 HTML 版 docxMerge 相同的行為）。

Word（.docx）匯入＝逐章取代：只動內容有變的章節，Word 檔裡沒有的章節完全不動，新章節插在前一章之後。
比對順序：先看章名（忽略空白與【序】等前綴）；章名對不上時，看「第 N 章／回」的 N 是否相同。
內容比較忽略標籤與空白（Word 匯入本來就不帶 <b> 等標記，所以沒改動的章節保留原樣、標記不會被洗掉）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
import re
from typing import Any, List, Optional

_CN = {"零": 0, "一": 1, "二": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9}
_NO_RE = re.compile(r"第\s*([0-9零一二三四五六七八九十]+)\s*[章回話话集]")
_BARE_RE = re.compile(r"[^\s第0-9零一二三四五六七八九十章回話话集]")


def _cn2n(x: str) -> int:
    if x.isdigit():
        return int(x)
    if "十" in x:
        a, b = x.split("十", 1)
        return (_CN[a] if a else 1) * 10 + (_CN[b] if b else 0)
    n = 0
    for ch in x:
        n = n * 10 + _CN.get(ch, 0)
    return n


def chapter_no(title: str) -> Optional[int]:
    m = _NO_RE.search(title or "")
    return _cn2n(m.group(1)) if m else None


def norm_title(t: str) -> str:
    return re.sub(r"\s+", "", re.sub(r"^【(序|番外|後記)】", "", t or "")).lower()


def plain_norm(t: str) -> str:
    t = re.sub(r"<br\s*/?>", "\n", t or "", flags=re.I)
    return re.sub(r"\s+", "", re.sub(r"<[^>]+>", "", t))


@dataclass
class Step:
    new: Any                      # Word 內的章節
    old: Optional[Any] = None     # 比對到的現有章節（None＝新增）
    by_no: bool = False           # 是靠「第 N 章」比對到的（章名不同）
    same: bool = False            # 內容沒變


@dataclass
class MergePlan:
    steps: List[Step] = field(default_factory=list)
    untouched: int = 0

    @property
    def replaced(self) -> List[Step]:
        return [s for s in self.steps if s.old is not None and not s.same]

    @property
    def same(self) -> List[Step]:
        return [s for s in self.steps if s.old is not None and s.same]

    @property
    def added(self) -> List[Step]:
        return [s for s in self.steps if s.old is None]

    @property
    def changes(self) -> int:
        return len(self.replaced) + len(self.added)


def plan_merge(existing: List[Any], incoming: List[Any]) -> MergePlan:
    """existing / incoming 的元素需有 title、body、kind 屬性。"""
    used: set = set()
    plan = MergePlan()
    for c in incoming:
        old = next((x for x in existing if id(x) not in used and norm_title(x.title) == norm_title(c.title)), None)
        by_no = False
        if old is None and c.kind == "chapter":
            n = chapter_no(c.title)
            if n is not None:
                old = next((x for x in existing if id(x) not in used and x.kind == "chapter" and chapter_no(x.title) == n), None)
                by_no = old is not None
        if old is not None:
            used.add(id(old))
        plan.steps.append(Step(c, old, by_no, old is not None and plain_norm(old.body) == plain_norm(c.body)))
    plan.untouched = len(existing) - len(used)
    return plan


def describe(plan: MergePlan) -> str:
    def names(steps: List[Step]) -> str:
        out = "\n".join("  ・" + (s.old.title if s.old is not None else s.new.title) for s in steps[:10])
        return out + (f"\n  …還有 {len(steps) - 10} 章" if len(steps) > 10 else "")

    msg = "Word 逐章取代（只動有變的章節）：\n\n"
    if plan.replaced:
        msg += f"取代 {len(plan.replaced)} 章：\n{names(plan.replaced)}\n\n"
    if plan.same:
        msg += f"內容沒變、保留原樣：{len(plan.same)} 章\n\n"
    if plan.added:
        msg += f"新增 {len(plan.added)} 章（插在前一章之後）：\n{names(plan.added)}\n\n"
    msg += f"Word 檔裡沒有、完全不動：{plan.untouched} 章\n\n是否套用？"
    return msg


def apply_merge(chapters: List[Any], plan: MergePlan) -> None:
    """就地修改 chapters。"""
    last: Optional[Any] = None
    for st in plan.steps:
        if st.old is not None:
            if not st.same:
                st.old.body = st.new.body
                bare = not _BARE_RE.search(st.new.title or "")  # Word 標題只有「第2章」這種編號時，保留原本章名
                if norm_title(st.old.title) != norm_title(st.new.title) and not (st.by_no and bare):
                    st.old.title = st.new.title
            last = st.old
        else:
            at = (chapters.index(last) + 1) if last is not None else (0 if st.new.kind == "preface" else len(chapters))
            chapters.insert(at, st.new)
            last = st.new


def summary_text(plan: MergePlan) -> str:
    return f"Word 取代 {len(plan.replaced)} 章、新增 {len(plan.added)} 章、保留 {len(plan.same) + plan.untouched} 章"
