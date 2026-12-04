from __future__ import annotations
import difflib
import random
import re
from typing import List, Tuple
from .models import FixOptions

SIMILE_POOL = ["猶如", "宛如", "如同", "好似", "好比", "彷彿", "似乎", "恰似", "猶似"]
CJK_RANGE = r"\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff"
HAN_RANGE = r"\u4e00-\u9fff"

PROTECT_RE = re.compile(
    r"https?://[^\s]+|www\.[^\s]+|[\w.-]+@[\w.-]+\.\w+|ISBN[\s:：]*[\d\-Xx]+|<[^>]+>|&[a-zA-Z0-9#]+;"
)


def fix_text(text: str, opts: FixOptions, terms_text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    protected: List[str] = []

    def _stash(m: re.Match) -> str:
        protected.append(m.group(0))
        return f"\uE000{len(protected) - 1}\uE001"

    text = PROTECT_RE.sub(_stash, text)

    if opts.terms:
        for token in terms_text.split():
            if "=" in token:
                old, new = token.split("=", 1)
                if old:
                    text = text.replace(old, new)

    if opts.simile:
        text = re.sub(r"猶如", lambda _: random.choice(SIMILE_POOL), text)

    if opts.star:
        text = text.replace("**", "")

    out_lines: List[str] = []
    for line in text.split("\n"):
        if not line.strip():
            out_lines.append("")
            continue
        if opts.quote:
            line = (
                line.replace("“", "「")
                .replace("”", "」")
                .replace('"', "」")
                .replace("‘", "『")
                .replace("’", "』")
            )
        line = line.replace("(", "（").replace(")", "）")
        if opts.punct:
            line = re.sub(rf"([{HAN_RANGE}]),(?=[{HAN_RANGE}])", r"\1，", line)
            line = re.sub(rf"([{HAN_RANGE}]):", r"\1：", line)
            line = re.sub(rf"([{HAN_RANGE}]);", r"\1；", line)
            line = re.sub(rf"([{HAN_RANGE}])\?", r"\1？", line)
            line = re.sub(rf"([{HAN_RANGE}])!", r"\1！", line)
            line = re.sub(rf"([{HAN_RANGE}])\.(?=\s|$)", r"\1。", line)
        if opts.space:
            line = re.sub(rf"([{CJK_RANGE}])[ \t]+(?=[A-Za-z0-9])", r"\1", line)
            line = re.sub(rf"([A-Za-z0-9])[ \t]+(?=[{CJK_RANGE}])", r"\1", line)
        if opts.dots:
            line = re.sub(r"\.{3,6}", "……", line)
            line = re.sub(r"-{2,}", "——", line)
        if opts.era:
            line = re.sub(
                r"(昭和|平成|令和|大正|明治)\s*(\d{1,2})\s*年",
                lambda m: f"{m.group(1)}{int(m.group(2))}年",
                line,
            )
        out_lines.append(line)

    result = re.sub(r"\n{3,}", "\n\n", "\n".join(out_lines))
    return re.sub(r"\uE000(\d+)\uE001", lambda m: protected[int(m.group(1))], result)


def compute_diff_lines(before: str, after: str) -> List[Tuple[str, str]]:
    a_lines = before.split("\n")
    b_lines = after.split("\n")
    matcher = difflib.SequenceMatcher(None, a_lines, b_lines)
    diffs: List[Tuple[str, str]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        span = max(i2 - i1, j2 - j1)
        for k in range(span):
            old_l = a_lines[i1 + k] if i1 + k < i2 else ""
            new_l = b_lines[j1 + k] if j1 + k < j2 else ""
            diffs.append((old_l, new_l))
    return diffs
