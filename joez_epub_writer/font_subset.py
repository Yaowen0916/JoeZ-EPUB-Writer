"""字型縮減（subset）：依 EPUB 實際用字，只保留需要的字形。

需要第三方套件 fonttools；輸出 woff2 另需 brotli。
未安裝時 `available()` 回傳 False，EPUB 仍可輸出，只是內嵌完整字型。
"""
from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import io
import os
import re
from typing import Any, Dict, List, Optional, Tuple

try:
    from fontTools import subset as _ft_subset
    from fontTools.ttLib import TTFont as _TTFont

    _HAS_FT = True
except Exception:  # pragma: no cover
    _HAS_FT = False

try:
    import brotli as _brotli  # noqa: F401

    _HAS_BROTLI = True
except Exception:  # pragma: no cover
    _HAS_BROTLI = False

FORMAT_KEEP = "keep"
FORMAT_WOFF = "woff"
FORMAT_WOFF2 = "woff2"

# 這些字元一律保留：空白、不換行空白、全形空白
ALWAYS_KEEP = " \u00a0\u3000"


def available() -> bool:
    return _HAS_FT


def woff2_available() -> bool:
    return _HAS_FT and _HAS_BROTLI


def status_text() -> str:
    if not _HAS_FT:
        return "未安裝 fonttools，無法縮減字型（pip install fonttools brotli）"
    if not _HAS_BROTLI:
        return "已安裝 fonttools；未安裝 brotli，無法讀寫 woff2（pip install brotli）"
    return "fonttools 與 brotli 皆可用"


@dataclass
class SubsetResult:
    data: bytes
    ext: str                      # 輸出副檔名（含點）
    before: int                   # 原始大小（bytes）
    after: int                    # 縮減後大小（bytes）
    kept_chars: int               # 實際保留的字元數
    missing: str = ""             # 字型本身沒有、但書中用到的字元
    skipped: str = ""             # 未縮減的原因（有值代表回傳原檔）
    notes: List[str] = field(default_factory=list)

    @property
    def ratio(self) -> float:
        return (self.after / self.before) if self.before else 1.0


_cache: Dict[Tuple[str, str, str], SubsetResult] = {}


def _flavor_of(ext: str) -> Optional[str]:
    return {".woff": "woff", ".woff2": "woff2"}.get(ext)


def _clean_chars(chars: str) -> str:
    return "".join(sorted({c for c in chars + ALWAYS_KEEP if ord(c) >= 32 or c == "\n"} - {"\n"}))


def fmt_size(n: int) -> str:
    if n >= 1024 * 1024:
        return f"{n / 1024 / 1024:.2f} MB"
    return f"{n / 1024:.1f} KB"


def subset_font(data: bytes, filename: str, chars: str, out_format: str = FORMAT_KEEP) -> SubsetResult:
    """把字型縮減成只含 chars 的版本。失敗時回傳原檔並在 skipped 說明原因。"""
    ext_in = os.path.splitext(filename)[1].lower()
    before = len(data)
    chars = _clean_chars(chars)

    def passthrough(reason: str) -> SubsetResult:
        return SubsetResult(data, ext_in, before, before, 0, skipped=reason)

    if not _HAS_FT:
        return passthrough("未安裝 fonttools")
    if ext_in not in (".ttf", ".otf", ".woff", ".woff2"):
        return passthrough(f"不支援的字型格式 {ext_in}")
    if (ext_in == ".woff2" or out_format == FORMAT_WOFF2) and not _HAS_BROTLI:
        return passthrough("需要 brotli 才能處理 woff2（pip install brotli）")

    if out_format == FORMAT_WOFF:
        ext_out, flavor = ".woff", "woff"
    elif out_format == FORMAT_WOFF2:
        ext_out, flavor = ".woff2", "woff2"
    else:
        ext_out, flavor = ext_in, _flavor_of(ext_in)

    key = (hashlib.sha1(data).hexdigest(), hashlib.sha1(chars.encode("utf-8")).hexdigest(), ext_out)
    if key in _cache:
        return _cache[key]

    try:
        font = _TTFont(io.BytesIO(data), lazy=True)
        cmap = font.getBestCmap() or {}
        missing = "".join(c for c in chars if ord(c) not in cmap and c not in ALWAYS_KEEP)

        opts = _ft_subset.Options()
        opts.layout_features = ["*"]       # 保留 vert / vrt2 等直排字形替換
        opts.name_IDs = ["*"]
        opts.name_legacy = True
        opts.notdef_outline = True
        opts.glyph_names = False
        opts.hinting = False               # 電子書不需要 hinting，可再縮小
        opts.legacy_kern = True
        opts.desubroutinize = True         # CFF（.otf）展開子程序：實測 woff 再小約 15%，woff2 約 9%
        opts.canonical_order = True
        opts.recalc_bounds = True
        opts.recalc_timestamp = True
        opts.drop_tables += ["DSIG"]
        opts.flavor = flavor

        sub = _ft_subset.Subsetter(opts)
        sub.populate(text=chars)
        sub.subset(font)
        font.flavor = flavor               # None = 一般 ttf/otf；"woff" / "woff2" = 壓縮封裝
        buf = io.BytesIO()
        font.save(buf)
        out = buf.getvalue()
        font.close()
    except Exception as exc:
        return passthrough(f"縮減失敗：{exc}")

    res = SubsetResult(out, ext_out, before, len(out), len(chars) - len(missing), missing=missing)
    _cache[key] = res
    return res


def describe(name: str, res: SubsetResult) -> str:
    if res.skipped:
        return f"{name}：未縮減（{res.skipped}），維持完整字型 {fmt_size(res.before)}"
    pct = res.ratio * 100
    line = f"{name}：{fmt_size(res.before)} → {fmt_size(res.after)}（剩 {pct:.1f}%），保留 {res.kept_chars:,} 字"
    if res.missing:
        shown = res.missing[:30] + ("…" if len(res.missing) > 30 else "")
        line += f"；字型缺少 {len(res.missing)} 個書中用字：{shown}"
    return line


# ----------------------------------------------------------------------
# metadata.ini 的 font / fontB：記錄「內文字型」與「標題字型」各自使用哪個字型檔
# ----------------------------------------------------------------------
FONT_EXTS = (".woff", ".woff2", ".otf", ".ttf")
_BOLD_RE = re.compile(r"(^|[^A-Za-z])(b|bold|bd|heavy|black)([^A-Za-z]|$)", re.I)
_INI_FONT_RE = re.compile(r"^(fontB|font)\s*[:：]\s*(.*)$", re.I)


def match_font_hint(line: str) -> Optional[Tuple[str, str]]:
    """若這一行是 `font：檔名` 或 `fontB：檔名`，回傳 (資源鍵, 檔名)；否則回傳 None。"""
    m = _INI_FONT_RE.match(line.strip())
    if not m:
        return None
    role = "fontB" if m.group(1).lower() == "fontb" else "fontR"
    return role, m.group(2).strip()


def font_ini_lines(assets: Dict[str, Any]) -> List[str]:
    """產生要寫進 metadata.ini 的 font / fontB 行（沒有對應字型就不寫）。"""
    out: List[str] = []
    for role, key in (("fontR", "font"), ("fontB", "fontB")):
        item = assets.get(role)
        if item is not None and getattr(item, "name", ""):
            out.append(f"{key}：{item.name}")
    return out


def assign_fonts(batch: Dict[str, Any], hints: Dict[str, str], current: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
    """從這次匯入的字型檔（字型池）挑出預設的內文字型（fontR）與標題字型（fontB）。

    batch：{檔名: 資源}；hints：ini 的 `font：` / `fontB：` 指定的檔名；current：目前專案已選的字型。
    ini 指定優先；沒指定的才依檔名判斷（含 bold / bd / heavy / black 視為標題字型，其餘為內文字型）。
    其餘字型仍留在字型池，可從下拉選單自行改選。回傳 (要設定的 {fontR/fontB: 資源}, 提醒訊息)。
    """
    assigned: Dict[str, Any] = {}
    notes: List[str] = []
    claimed: set = set()
    lower = {n.lower(): n for n in batch}
    for role, name in hints.items():
        if not name:
            continue
        key = os.path.basename(name).lower()
        if key in lower:
            assigned[role] = batch[lower[key]]
            claimed.add(lower[key])
        else:
            cur = current.get(role)
            if not (cur is not None and getattr(cur, "name", "").lower() == key):
                label = "fontB（標題字型）" if role == "fontB" else "font（內文字型）"
                notes.append(f"metadata.ini 指定 {label}：{name}，但這次匯入的檔案裡沒有這個字型檔")
    for fname, item in batch.items():
        if fname in claimed:
            continue
        stem = os.path.splitext(fname)[0]
        role = "fontB" if _BOLD_RE.search(stem) else "fontR"
        if role not in assigned and role not in current:
            assigned[role] = item
    return assigned, notes


# ----------------------------------------------------------------------
# 資料夾內的字型：掃描與預設挑選
# ----------------------------------------------------------------------
# 內文字型偏好：Regular 優先，再依字重由重到輕；標題字型偏好：Bold／SemiBold／Heavy
BODY_PREFS = [f"{fam}-{w}" for w in ("R", "Regular", "M", "Medium", "L", "Light", "EL", "ExtraLight")
              for fam in ("GenYoMin2TW", "GenWanMin2TW", "SourceHanSerifTW")]
TITLE_PREFS = ["GenYoMin2TW-B", "GenWanMin2TW-SB", "SourceHanSerifTW-Bold", "GenYoMin2TW-SB", "SourceHanSerifTW-SemiBold",
               "GenYoMin2TW-H", "SourceHanSerifTW-Heavy"]


def scan_fonts(folders) -> Dict[str, str]:
    """資料夾內的字型檔 {檔名: 完整路徑}（不含子資料夾；不讀檔案內容）。
    folders 可以是單一路徑或依優先順序排列的多個路徑；同檔名以先出現的為準。"""
    if isinstance(folders, str):
        folders = [folders]
    out: Dict[str, str] = {}
    for folder in folders:
        if not folder or not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            full = os.path.join(folder, name)
            if name in out or name.startswith("."):
                continue
            if os.path.isfile(full) and os.path.splitext(name)[1].lower() in FONT_EXTS:
                out[name] = full
    return out


def pick_default_fonts(names: List[str]) -> Tuple[Optional[str], Optional[str]]:
    """從檔名挑預設的 (內文字型, 標題字型)。標題字型優先挑與內文同系列的。"""
    by_stem = {os.path.splitext(n)[0].lower(): n for n in names}
    body = next((by_stem[p.lower()] for p in BODY_PREFS if p.lower() in by_stem), None)
    if body is None:  # 沒有偏好清單內的字型：挑第一個不像標題字型的
        body = next((n for n in names if not _BOLD_RE.search(os.path.splitext(n)[0])), None)
    fam = os.path.splitext(body)[0].split("-")[0].lower() if body else ""
    prefs = sorted(TITLE_PREFS, key=lambda p: 0 if p.lower().startswith(fam) and fam else 1)
    title = next((by_stem[p.lower()] for p in prefs if p.lower() in by_stem), None)
    if title is None:
        title = next((n for n in names if _BOLD_RE.search(os.path.splitext(n)[0]) and n != body), None)
    return body, title
