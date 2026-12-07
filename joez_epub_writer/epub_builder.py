from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime, timezone
import html
import io
import os
import re
from typing import Dict, List, Tuple
import uuid
import zipfile

try:
    from .models import MARKER_LINE_RE, BuildOptions, ProjectState
    from . import font_subset
except ImportError:  # 單檔 / 平面資料夾執行時
    from models import MARKER_LINE_RE, BuildOptions, ProjectState  # type: ignore
    import font_subset  # type: ignore

MIME_MAP = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".woff": "font/woff",
    ".woff2": "font/woff2",
    ".otf": "application/vnd.ms-opentype",
    ".ttf": "application/font-sfnt",
    ".css": "text/css",
}

FONT_META = {
    ".woff": ("font/woff", "woff"),
    ".woff2": ("font/woff2", "woff2"),
    ".otf": ("application/vnd.ms-opentype", "opentype"),
    ".ttf": ("application/font-sfnt", "truetype"),
}

KNOWN_FONTS = {
    # 較長（較具體）的前綴放前面，先比對到先用；與網頁版 JoeZ_epub_Writer.html 的 KNOWN 表一致
    "genwanmin2tw": ("源雲明體 2.0 台灣版（GenWanMin2TW）", "採用開源授權，可以免費且合法地用於個人或商業販售的電子書中。"),
    "genyomin2tw": ("源樣明體 2.0 台灣版（GenYoMin2TW）", "採用開源授權，可以免費且合法地用於個人販售的電子書中，無需付費或強制標示來源。"),
    "sourcehanseriftw": ("思源宋體（SourceHanSerifTW）", "採用開源授權，完全允許用於個人或商業販售的電子書中，無需支付授權費，也不強制要求署名。"),
    "genyomin": ("源樣明體", "SIL Open Font License 1.1"),
    "genryumin": ("源流明體", "SIL Open Font License 1.1"),
    "genwanmin": ("源雲明體", "SIL Open Font License 1.1"),
    "jfopenhuninn": ("粉圓體", "SIL Open Font License 1.1"),
}

INLINE_TAGS = set("b strong i em u s code kbd samp sub sup small mark ruby rt rp".split())
TAG_RE = re.compile(r"<(\/?)([A-Za-z][A-Za-z0-9]*)\b[^<>]*?(\/?)>")

LW = r"[A-Za-z0-9]+(?:[’'\-./_][A-Za-z0-9]+)*"
LI = rf"[(\[{{\"“‘']*{LW}[)\]}}\"”’']*[.,!?;:]*"
LP = rf"{LI}(?:[ \u00a0]+(?:&amp;[ \u00a0]+)?{LI})*"
LTOK_RE = re.compile(rf"(&#?\w+;)|(<[^>]*>)|({LP})")

FRONT_CSS = """@page{margin:0}
:root,html,body{color-scheme:light;-apple-color-filter:none!important;writing-mode:horizontal-tb;-webkit-writing-mode:horizontal-tb;-epub-writing-mode:horizontal-tb;font-family:__F__;line-height:1.65;margin:0;padding:0;width:100%;min-height:100%;box-sizing:border-box;background-color:#fff!important;color:#111!important}
div.title-page-container,div.copyright-page,div.title-page-container *,div.copyright-page *{color:#111!important;-webkit-text-fill-color:#111!important}
div.title-page-container,div.copyright-page{position:relative;overflow:hidden;color-scheme:light;background-color:#fff!important;background-image:-webkit-linear-gradient(#fff,#fff),linear-gradient(#fff,#fff)!important;box-sizing:border-box;page-break-inside:avoid;break-inside:avoid}
img.front-bg-img{position:absolute;top:0;left:0;width:100%;height:100%;z-index:0;object-fit:fill;pointer-events:none}
div.title-page-top,div.title-page-middle,div.title-page-bottom,div.copyright-box,div.brand-logo,div.legal-notice{position:relative;z-index:1}
@media (prefers-color-scheme:dark){html,body,div.title-page-container,div.copyright-page,div.copyright-box{background-color:#fff!important}div.legal-notice{background-color:rgba(255,255,255,.65)!important}}
div.title-page-container{display:flex;flex-direction:column;justify-content:space-between;align-items:center;width:100%;min-height:96vh;padding:6% 8% 8% 8%;text-align:center}
div.title-page-top{margin-top:9vh;width:100%;display:flex;flex-direction:column;align-items:center}
div.title-page-top h1{align-self:center;max-width:100%;text-align:center!important;font-size:1.9em;font-weight:600;letter-spacing:.12em;margin:0 0 .6em 0;line-height:1.35;text-shadow:0 0 8px rgba(255,255,255,.95);overflow-wrap:break-word}
div.title-page-middle{margin-top:auto;margin-bottom:3vh;width:100%}
div.title-page-middle p.author{font-size:1.1em;letter-spacing:.1em;margin:0;text-indent:0;text-shadow:0 0 6px rgba(255,255,255,.95)}
div.title-page-bottom{margin-bottom:8vh;width:100%}
div.title-page-bottom div.brand-logo-title{margin-bottom:.5em;text-indent:0}
div.title-page-bottom div.brand-logo-title img{max-height:85px!important;height:85px!important;max-width:100%!important;width:auto!important;display:block;margin:0 auto}
div.title-page-bottom p.publisher{font-size:.95em;letter-spacing:.2em;margin:0;text-indent:0;text-shadow:0 0 6px rgba(255,255,255,.95)}
div.copyright-page{text-align:center;width:100%;min-height:96vh;padding:6% 8% 8% 8%;display:flex;flex-direction:column;justify-content:space-between;align-items:center}
div.copyright-box{text-align:left;display:block;width:100%;box-sizing:border-box;margin-top:.4em;font-size:.8em;line-height:1.55;border-top:1px dashed #999;border-bottom:1px dashed #999;background-color:#fff!important;padding:.7em .8em;border-radius:4px;overflow-wrap:break-word}
div.copyright-box p{text-indent:0;margin:.2em 0}
div.publisher-logo-block{display:block;width:100%;text-align:center;margin-top:.55em;margin-bottom:.2em;line-height:1}
div.publisher-logo-block img{max-height:42px!important;height:42px!important;max-width:100%!important;width:auto!important;display:block;margin:0 auto}
div.legal-notice{text-align:left;display:block;width:100%;box-sizing:border-box;margin-top:.25em;font-size:.72em;line-height:1.45;background-color:rgba(255,255,255,.65)!important;padding:.5em .7em;border-radius:4px}
div.legal-notice p{text-indent:0;margin:.35em 0}
div.cover-adaptive{position:relative;width:100%;height:92vh;margin:0;padding:0;display:flex;align-items:center;justify-content:center;page-break-inside:avoid;break-inside:avoid}
div.cover-adaptive img{width:100%;height:100%;max-width:100%;max-height:100%;object-fit:contain;display:block}
"""

BOX_CSS = """.record-box{border:1.5px solid #666;background-color:rgba(128,128,128,.08);padding:1.2em;margin:1.5em 0;border-radius:6px}
.record-header{border-bottom:1px dashed #888;padding-bottom:.6em;margin-bottom:.8em;font-weight:bold}
.section-title{font-weight:bold;margin-top:.8em;display:block}
.ai-note{margin-top:1em;padding:.8em 1em;border-left:3px solid #5a7d9a;background-color:rgba(90,125,154,.1)}
.tag-marker{font-family:monospace;opacity:.7;font-size:.9em}
"""

H_CSS = """@page{margin:5% 8%}
body{font-family:__F__;line-height:1.75;margin:0;padding:0;text-align:justify}
h2{font-size:1.6em;margin-top:1.5em;margin-bottom:1em;text-align:center;border-bottom:1px solid #ccc;padding-bottom:.3em}
p{text-indent:2em;margin-top:0;margin-bottom:.45em;word-wrap:break-word;overflow-wrap:break-word}
p.scene-break{text-indent:0;margin:0;height:1.1em}
ul{line-height:2}
div.illustration{text-align:center;margin-top:1.5em;margin-bottom:1.2em;text-indent:0;page-break-inside:avoid}
div.illustration img{max-width:100%;max-height:75vh;height:auto;border-radius:4px}
div.illustration.sm img{max-width:50%;max-height:40vh}
div.illustration.md img{max-width:75%;max-height:60vh}
div.illustration.full{margin:0;page-break-before:always;break-before:page;page-break-after:always;break-after:page}
div.illustration.full img{max-width:100%;max-height:92vh;border-radius:0}
div.caption{text-indent:0;text-align:center;font-size:.85em;margin-top:.5em;color:#555}
""" + BOX_CSS

V_CSS = """@page{margin:3% 4%}
html,body{writing-mode:vertical-rl;-webkit-writing-mode:vertical-rl;-epub-writing-mode:vertical-rl;text-orientation:upright;-webkit-text-orientation:upright;font-family:__F__;line-height:1.75;margin:0;padding:0;text-align:justify}
h2{font-size:1.6em;margin-right:1em;margin-left:.5em;padding-bottom:.5em;border-bottom:1px solid #ccc;text-align:center}
p{text-indent:2em;margin-left:.45em;margin-right:0;word-wrap:break-word;overflow-wrap:break-word}
p.scene-break{text-indent:0;margin:0;width:1.1em}
div.illustration{text-align:center;margin-right:1.5em;margin-left:1.5em;text-indent:0;page-break-inside:avoid}
div.illustration img{max-height:75vh;width:auto;writing-mode:horizontal-tb}
div.illustration.sm img{max-height:40vh}
div.illustration.md img{max-height:60vh}
div.illustration.full{margin:0;page-break-before:always;break-before:page;page-break-after:always;break-after:page}
div.illustration.full img{max-height:92vh;border-radius:0}
div.caption{text-indent:0;text-align:center;font-size:.85em;margin-right:.6em;color:#555}
span.tcy{text-combine-upright:all;-webkit-text-combine:horizontal;-epub-text-combine:horizontal;text-indent:0}
span.lat{letter-spacing:-.25em;padding-bottom:.25em;text-indent:0}
span.latin-rotate{text-orientation:mixed;-webkit-text-orientation:mixed;-epub-text-orientation:mixed;text-combine-upright:none;-webkit-text-combine:none;text-indent:0;letter-spacing:0;white-space:normal;word-wrap:break-word;overflow-wrap:break-word}
span.latin-upright{text-orientation:upright;-webkit-text-orientation:upright;-epub-text-orientation:upright}
""" + BOX_CSS

CODE_CSS = """b,strong{font-weight:bold}
i,em{font-style:italic}
code,kbd,samp{font-family:monospace,__F__;font-size:.92em;white-space:normal!important;-webkit-hyphens:none;hyphens:none;word-wrap:break-word;overflow-wrap:break-word;text-indent:0;background-color:rgba(128,128,128,.12);padding:.1em .3em;border-radius:3px;-webkit-box-decoration-break:clone;box-decoration-break:clone}
p.code-line{text-indent:0;text-align:start;word-wrap:break-word;overflow-wrap:break-word;background-color:rgba(128,128,128,.12);padding:.1em .7em;padding-block:.1em;padding-inline:.7em;border-radius:4px;margin-block-start:0;margin-block-end:0}
p.code-line+p.code-line{border-top-left-radius:0;border-top-right-radius:0}
p.code-line:has(+p.code-line){border-bottom-left-radius:0;border-bottom-right-radius:0}
p.code-line+p:not(.code-line){margin-block-start:.6em}
p.code-line code{background-color:transparent;padding:0;border-radius:0}
"""

TOC_CSS = """h2 a.toc-title-link,h2 a.toc-title-link:link,h2 a.toc-title-link:visited{color:inherit;text-decoration:none}
html.toc-page,html.toc-page body{writing-mode:horizontal-tb!important;-webkit-writing-mode:horizontal-tb!important;-epub-writing-mode:horizontal-tb!important;text-orientation:mixed!important;-webkit-text-orientation:mixed!important}
ul.toc-list,nav ol{list-style-type:none;padding:0;margin:0;line-height:2}
ul.toc-list li,nav ol li{margin:.2em .5em;text-indent:0}
ul.toc-list a,nav ol a{text-decoration:none;color:inherit}
"""


def ext_of(name: str) -> str:
    return os.path.splitext(name)[1].lower()


def sniff_image_ext(data: bytes, fallback: str = ".jpg") -> str:
    """依檔案內容判斷圖片真實格式，避免副檔名與內容不符（EPUBCheck OPF-029）。"""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    return fallback


def img_ext(item, fallback: str = ".jpg") -> str:
    """圖片資源的實際副檔名：優先看內容，其次看檔名。"""
    by_name = ext_of(item.name)
    if by_name == ".jpeg":
        by_name = ".jpg"
    return sniff_image_ext(item.data, by_name if by_name in (".png", ".jpg") else fallback)


def stem_of(name: str) -> str:
    return os.path.splitext(name)[0]


def safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name or "book")


def mime_of(name: str) -> str:
    return MIME_MAP.get(ext_of(name), "application/octet-stream")


def esc_attr(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


def esc_text(s: str) -> str:
    s = re.sub(r"&(?!(?:#\d+|#[xX][0-9A-Fa-f]+|[A-Za-z][A-Za-z0-9]*);)", "&amp;", s)
    return s.replace("<", "&lt;").replace(">", "&gt;")


def parse_inline(line: str, open_stack: List[str]) -> Tuple[str, List[str]]:
    st = list(open_stack)
    out = [f"<{t}>" for t in st]
    pos = 0
    for m in TAG_RE.finditer(line):
        out.append(esc_text(line[pos : m.start()]))
        pos = m.end()
        closing = m.group(1) == "/"
        name = m.group(2).lower()
        self_close = m.group(3) == "/"
        if name == "br":
            if not closing:
                out.append("<br/>")
        elif name in INLINE_TAGS:
            if self_close:
                continue
            if not closing:
                st.append(name)
                out.append(f"<{name}>")
            elif name in st:
                idx = len(st) - 1 - st[::-1].index(name)
                above = st[idx + 1 :]
                out.extend(f"</{t}>" for t in reversed(above))
                out.append(f"</{name}>")
                out.extend(f"<{t}>" for t in above)
                del st[idx]
    out.append(esc_text(line[pos:]))
    out.extend(f"</{t}>" for t in reversed(st))
    return "".join(out), st


def _to_fullwidth(s: str) -> str:
    tbl = {".": "．", "-": "－", "'": "＇"}
    res = []
    for ch in s:
        if "A" <= ch <= "Z" or "a" <= ch <= "z" or "0" <= ch <= "9":
            res.append(chr(ord(ch) + 0xFEE0))
        else:
            res.append(tbl.get(ch, ch))
    return "".join(res)


def wrap_latin(text: str, opts: BuildOptions) -> str:
    def _repl(m: re.Match) -> str:
        if m.group(1) or m.group(2):
            return m.group(0)
        tok = m.group(3)
        if not re.search(r"[A-Za-z]", tok) and opts.tcy > 0 and re.fullmatch(rf"\d{{1,{opts.tcy}}}", tok):
            return f'<span class="tcy">{tok}</span>'
        if opts.latin == "upright":
            return f'<span class="latin-upright">{tok}</span>'
        if opts.latin == "fullwidth":
            conv = re.sub(
                r"&#?\w+;|[^&]+|&",
                lambda x: x.group(0) if x.group(0).startswith("&") else _to_fullwidth(x.group(0)),
                tok,
            )
            return f'<span class="lat">{conv}</span>'
        return f'<span class="latin-rotate">{tok}</span>'

    return LTOK_RE.sub(_repl, text)


def fix_vertical(text: str, vert: bool, opts: BuildOptions) -> str:
    if not vert:
        return text
    text = re.sub(r"……|…", "︙", text)
    text = re.sub(r"──|—", lambda m: "︱︱" if m.group(0) == "──" else "︱", text)
    return wrap_latin(text, opts)


def render_lines(lines: List[str], vert: bool, opts: BuildOptions, label: str, warnings: List[str], offset: int = 0) -> str:
    out: List[str] = []
    open_stack: List[str] = []
    last_blank = False
    sb = '<p class="scene-break">&#160;</p>\n'

    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s:
            if open_stack:
                unclosed = "><".join(open_stack)
                warnings.append(f"【{label}】第 {idx + offset} 行附近：標籤 <{unclosed}> 沒有關閉，已自動補齊")
                open_stack = []
            if not last_blank:
                out.append(sb)
                last_blank = True
            continue
        inner, open_stack = parse_inline(s, open_stack)
        vis = re.sub(r"<[^>]+>", "", inner).replace("&#160;", " ").replace("&nbsp;", " ").strip()
        if not vis:
            if re.search(r"<\s*br\b|<\s*p\b[^>]*>\s*<\/\s*p\s*>", s, re.I):
                out.append(sb)
                last_blank = True
            continue
        inner = re.sub(r"^((?:<\w+>)*)(?:\s*<br\/>)+", r"\1", inner)
        inner = re.sub(r"(?:<br\/>\s*)+((?:<\/\w+>)*)$", r"\1", inner)
        is_code = bool(re.fullmatch(r"<code>(?:(?!<\/?code>).)*<\/code>", inner, re.S))
        cls_attr = ' class="code-line"' if is_code else ""
        out.append(f"<p{cls_attr}>{fix_vertical(inner, vert, opts)}</p>\n")
        last_blank = False

    if open_stack:
        unclosed = "><".join(open_stack)
        warnings.append(f"【{label}】第 {len(lines) + offset} 行附近：標籤 <{unclosed}> 沒有關閉，已自動補齊")
    return "".join(out)


def split_body(body: str) -> List[Tuple[str, object]]:
    """把內文依 [[圖N]] 標記行切開：[("txt", [行...]), ("img", N), ("txt", [...]), ...]（文字段與標記交替）。"""
    segs: List[Tuple[str, object]] = []
    cur: List[str] = []
    for line in (body or "").splitlines():
        m = MARKER_LINE_RE.match(line)
        if m:
            segs.append(("txt", cur))
            segs.append(("img", int(m.group(1))))
            cur = []
        else:
            cur.append(line)
    segs.append(("txt", cur))
    return segs


def render_figure(im, path: str, label: str, vert: bool, opts: BuildOptions) -> str:
    """章節插圖的 XHTML。版面 auto 時輸出與舊版（一章一圖）完全相同。"""
    alt = (im.alt or "").strip()
    cap = (im.cap or "").strip()
    sz = f" {im.size}" if im.size in ("sm", "md", "full") else ""
    if alt:
        img = f'<img src="{path}" alt="{esc_attr((label + " " + alt).strip())}"/>'
    else:
        img = f'<img src="{path}" alt="" role="presentation"/>'
    cap_html = f'\n<div class="caption">{fix_vertical(esc_text(cap), vert, opts)}</div>' if cap else ""
    return f'<div class="illustration{sz}">{img}{cap_html}</div>\n'


def image_dims(data: bytes):
    """讀 PNG / JPEG 的像素尺寸 (寬, 高)；讀不到回傳 None。"""
    try:
        if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
            return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
        if data[:3] == b"\xff\xd8\xff":
            i = 2
            while i + 9 < len(data):
                if data[i] != 0xFF:
                    i += 1
                    continue
                mk = data[i + 1]
                if mk == 0xFF:
                    i += 1
                    continue
                if 0xC0 <= mk <= 0xCF and mk not in (0xC4, 0xC8, 0xCC):
                    return int.from_bytes(data[i + 7 : i + 9], "big"), int.from_bytes(data[i + 5 : i + 7], "big")
                if mk in (0xD8, 0x01) or 0xD0 <= mk <= 0xD7:
                    i += 2
                    continue
                i += 2 + int.from_bytes(data[i + 2 : i + 4], "big")
    except Exception:
        pass
    return None


def pb_size(state: ProjectState) -> Tuple[int, int]:
    """繪本頁面尺寸：meta.pb_size 寫了 WxH 就用；auto 則依第一頁（沒有頁面時用封面）的像素大小。"""
    m = re.fullmatch(r"\s*(\d{3,5})\s*[x×*]\s*(\d{3,5})\s*", state.meta.pb_size or "", re.I)
    if m:
        return int(m.group(1)), int(m.group(2))
    src = state.pages[0] if state.pages else state.assets.get("cover")
    d = image_dims(src.data) if src is not None else None
    return d if d and d[0] > 0 and d[1] > 0 else (1200, 1600)


def _font_info(item, name_override: str, lic_override: str, warnings: List[str]) -> Tuple[str, str]:
    """回傳 (顯示名稱, 授權)；授權無法判斷時加入提醒。"""
    noise = re.compile(r"^(b|bold|bd|heavy|black|r|regular|rg|normal|book|l|light|el|extralight|m|medium|sb|semibold|h|subset|sub|woff|woff2)$", re.I)
    stem = stem_of(item.name)
    tokens = [t for t in re.split(r"[-_ .]+", stem) if t and not noise.match(t)]
    rn = "-".join(tokens) or stem
    norm = re.sub(r"[^a-z0-9]", "", rn.lower())
    zh, lic = "", ""
    for k, (a, b) in KNOWN_FONTS.items():
        if norm.startswith(k):
            zh, lic = a, b
            break
    dn = name_override or ((zh if "（" in zh else f"{zh}（{rn}）") if zh else rn)
    lic = lic_override or lic
    if not lic:
        warnings.append(f"無法判斷字型「{rn}」的授權，版權頁只註明「開源授權」；請填寫「字型授權」欄位")
    return dn, lic


def _license_clause(lic: str) -> str:
    """授權若已是整句（採用／依／以 開頭）就原樣使用，否則補成「依 X 授權」。回傳的都是完整子句，後面可直接接分號。"""
    t = (lic or "").strip().rstrip("。.")
    if not t:
        return "依其開源授權條款"
    return t if re.match(r"^(採用|依|以)", t) else f"依 {t} 授權"


def font_notice(state: ProjectState, warnings: List[str]) -> str:
    """版權頁的字型聲明。沒有指定任何字型就不產生。

    meta.font_name / font_license 套用在內文字型（只有標題字型時則套用在標題字型）。
    """
    body, title = state.assets.get("fontR"), state.assets.get("fontB")
    if not body and not title:
        return ""
    m = state.meta
    end = "著作權屬原字型作者所有。"
    if body and title:
        bn, bl = _font_info(body, m.font_name, m.font_license, warnings)
        tn, tl = _font_info(title, "", "", warnings)
        if tn == bn:
            return f"本書使用開源字型「{bn}」，{_license_clause(bl)}；字型內嵌於本電子書，{end}"
        if bl == tl:
            return f"本書內文與標題分別使用開源字型「{bn}」與「{tn}」，{_license_clause(bl)}；字型內嵌於本電子書，{end}"
        return (
            f"本書內文使用開源字型「{bn}」，{_license_clause(bl)}；"
            f"標題使用開源字型「{tn}」，{_license_clause(tl)}；字型內嵌於本電子書，{end}"
        )
    if body:
        bn, bl = _font_info(body, m.font_name, m.font_license, warnings)
        return f"本書內文使用開源字型「{bn}」，{_license_clause(bl)}；字型內嵌於本電子書，{end}"
    tn, tl = _font_info(title, m.font_name, m.font_license, warnings)
    return f"本書標題使用開源字型「{tn}」，{_license_clause(tl)}；字型內嵌於本電子書，{end}"


@dataclass
class BuiltEpub:
    files: List[Tuple[str, bytes]]
    file_map: Dict[str, bytes]
    warnings: List[str]
    pages: List[Tuple[str, str]]
    filename: str
    font_report: List[str] = field(default_factory=list)

    def to_bytes(self) -> bytes:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            # EPUB 規範要求 mimetype 必須為第一個檔案且不壓縮 (ZIP_STORED)
            name0, data0 = self.files[0]
            zf.writestr(name0, data0, compress_type=zipfile.ZIP_STORED)
            for name, data in self.files[1:]:
                zf.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
        return buf.getvalue()

    def save(self, path: str) -> None:
        with open(path, "wb") as fp:
            fp.write(self.to_bytes())


def build_epub(
    state: ProjectState,
    mode: str = "hor",
    font_chars: str | None = None,
    font_format: str = "keep",
    font_chars_title: str | None = None,
) -> BuiltEpub:
    """組裝 EPUB。font_chars 有值時，內嵌字型會依這些字元縮減（subset）。

    font_format：keep（維持原格式）/ woff / woff2。
    font_chars_title：標題字型專用的字元（章名、各級標題）；沒給就與內文字型相同。

    字型分工：assets["fontR"] = 內文字型；assets["fontB"] = 標題字型（獨立字型家族，套用在章名與各級標題）。
    """
    if mode == "pb" or state.meta.picture_book:
        return build_picture_book(state)
    vert = mode == "ver"
    m = state.meta
    assets = state.assets
    opts = state.opts
    warnings: List[str] = []
    font_report: List[str] = []
    oebps_files: List[Tuple[str, bytes]] = []
    manifest: List[Dict[str, str]] = []
    spine: List[Dict[str, str]] = []
    pages: List[Tuple[str, str]] = []
    lang = m.language or "zh-TW"

    def add(href: str, data: bytes | str, mt: str, item_id: str, props: str = "") -> None:
        raw = data.encode("utf-8") if isinstance(data, str) else data
        oebps_files.append(("OEBPS/" + href, raw))
        manifest.append({"id": item_id, "href": href, "mt": mt, "pr": props})

    ff = ""
    f_h = "sans-serif"
    f_v = "serif"
    has_title_font = False

    def font_face(fam: str, rel_path: str, weight: str, ext: str) -> str:
        return (
            f"@font-face{{font-family:'{fam}';"
            f"src:url('../{rel_path}') format('{FONT_META[ext][1]}');"
            f"font-weight:{weight};font-style:normal}}\n"
        )

    def prepare_font(item, label: str, chars: str | None) -> Tuple[bytes, str]:
        """回傳 (字型資料, 副檔名)；有 chars 時先縮減。"""
        if chars is None:
            return item.data, ext_of(item.name)
        res = font_subset.subset_font(item.data, item.name, chars, font_format)
        font_report.append(font_subset.describe(f"{label}（{item.name}）", res))
        return res.data, res.ext

    if "fontR" in assets:
        fr = assets["fontR"]
        fr_data, ext = prepare_font(fr, "內文字型", font_chars)
        p = "fonts/embedded_font_body" + ext
        add(p, fr_data, FONT_META[ext][0], "font_body")
        ff += font_face("EmbeddedCustomFont", p, "normal", ext)
        f_h = "'EmbeddedCustomFont',sans-serif"
        f_v = "'EmbeddedCustomFont',serif"

    if "fontB" in assets:
        fb = assets["fontB"]
        fb_data, ext = prepare_font(fb, "標題字型", font_chars if font_chars_title is None else font_chars_title)
        p = "fonts/embedded_font_title" + ext
        add(p, fb_data, FONT_META[ext][0], "font_title")
        ff += font_face("EmbeddedTitleFont", p, "normal", ext)
        has_title_font = True

    def title_override(fallback: str) -> str:
        """標題字型：套用在章名與各級標題；字重固定 normal，避免閱讀器在字型上再疊一層假粗體。"""
        if not has_title_font:
            return ""
        return (
            "\nh1,h2,h3,h4,h5,h6,.record-header,.section-title,div.title-page-top h1"
            f"{{font-family:'EmbeddedTitleFont',{fallback};font-weight:normal}}\n"
        )

    ov_h, ov_v = title_override(f_h), title_override(f_v)

    hcss = ff + H_CSS.replace("__F__", f_h) + ov_h + TOC_CSS + CODE_CSS.replace("__F__", f_h)
    vcss = ff + V_CSS.replace("__F__", f_v) + ov_v + TOC_CSS + CODE_CSS.replace("__F__", f_v)
    add("style/style.css", vcss if vert else hcss, "text/css", "css_main")
    if vert:
        add("style/toc.css", hcss, "text/css", "css_toc")
    toc_css = "style/toc.css" if vert else "style/style.css"
    bg_css = "\nimg.front-bg-img{object-fit:cover}\n" if m.bg_fit == "cover" else ""
    add("style/front_matter.css", ff + FRONT_CSS.replace("__F__", f_h) + ov_h + bg_css, "text/css", "css_front")

    bg_tag = ""
    if "bg" in assets:
        bg = assets["bg"]
        p = "images/background" + img_ext(bg)
        add(p, bg.data, mime_of(p), "bg_img")
        bg_tag = f'<img class="front-bg-img" src="{p}" alt="" role="presentation"/>\n'

    def xhtml_doc(title: str, body: str, css: str, cls: str = "") -> str:
        c_attr = f' class="{cls}"' if cls else ""
        return (
            '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
            f'lang="{esc_attr(lang)}" xml:lang="{esc_attr(lang)}"{c_attr}>\n'
            f'<head><meta charset="utf-8"/><title>{esc_attr(title)}</title>'
            f'<link rel="stylesheet" type="text/css" href="{css}"/></head>\n'
            f"<body{c_attr}>\n{body}</body>\n</html>"
        )

    def add_page(file: str, item_id: str, title: str, body: str, css: str, cls: str = "", linear: str = "") -> None:
        add(file, xhtml_doc(title, body, css, cls), "application/xhtml+xml", item_id)
        spine.append({"id": item_id, "lin": linear})
        pages.append((file, title))

    au = esc_attr(m.author)
    pu = esc_attr(m.publisher)
    ti = esc_attr(m.title)
    dk = "ibooks-dark-theme-use-custom-text-color"
    a_t = (m.author.strip() + "著作") if m.author.strip() else ""
    p_t = (m.publisher.strip() + "出版") if m.publisher.strip() else ""
    img_alt = lambda a: f'alt="{esc_attr(a)}"' if a else 'alt="" role="presentation"'
    toc_links: List[Tuple[str, str]] = []

    if "cover" in assets:
        cov = assets["cover"]
        p = "cover" + img_ext(cov)
        add(p, cov.data, mime_of(p), "cover_img", "cover-image")
        add_page(
            "cover.xhtml",
            "cover",
            "封面",
            f'<div class="cover-adaptive"><img src="{p}" {img_alt(a_t + p_t)}/></div>\n',
            "style/front_matter.css",
        )

    tlogo = ""
    if "titleLogo" in assets:
        tl = assets["titleLogo"]
        p = "images/title_logo" + img_ext(tl)
        add(p, tl.data, mime_of(p), "title_logo")
        tlogo = f'<div class="brand-logo-title"><img src="{p}" {img_alt(a_t)} height="85"/></div>'

    author_p = f'<p class="author">{au} 著作</p>' if m.author.strip() else ""
    pub_p = f'<p class="publisher">{pu} 出版</p>' if m.publisher.strip() else ""
    title_body = (
        f'<div class="title-page-container {dk}">\n'
        f"{bg_tag}"
        f'<div class="title-page-top"><h1>{ti}</h1></div>\n'
        f'<div class="title-page-middle">{author_p}</div>\n'
        f'<div class="title-page-bottom">{tlogo}{pub_p}</div>\n'
        "</div>\n"
    )
    add_page("title_page.xhtml", "title_page", "書名頁", title_body, "style/front_matter.css", dk)
    toc_links.append(("title_page.xhtml", "書名頁"))

    plogo = ""
    if "pubLogo" in assets:
        pl = assets["pubLogo"]
        p = "images/copyright_logo" + img_ext(pl)
        add(p, pl.data, mime_of(p), "copyright_logo")
        plogo = f'<div class="publisher-logo-block"><img src="{p}" {img_alt(p_t)} height="42"/></div>\n'

    isbn_disp = (m.isbn or "").strip() or "待取得ISBN後補上"
    fn_text = font_notice(state, warnings)
    row = lambda k, v: f"<p><strong>{k}</strong>{v}</p>\n"
    nav_link = (
        '<p class="nav-link" style="text-indent:0;text-align:center;font-size:.8em;margin-top:1.5em">'
        '<a href="nav.xhtml">導覽目錄</a></p>\n'
        if opts.toc == "none"
        else ""
    )

    copy_p = f"<p>{esc_attr(m.rendered_copyright)}</p>" if m.copyright.strip() else ""
    fn_p = f"<p>{esc_attr(fn_text)}</p>\n" if fn_text else ""
    cp_body = (
        f'<div class="copyright-page {dk}">\n'
        f"{bg_tag}"
        '<div class="copyright-box">\n'
        f"{row('書名：', ti)}"
        f"{row('作者：', au) if m.author.strip() else ''}"
        f"{row('聯絡資訊：', esc_attr(m.contact)) if m.contact else ''}"
        f"{row('出版日期：', esc_attr(m.pub_date))}"
        f"{row('版 次：', esc_attr(m.version))}"
        f"{row('檔案格式：', 'EPUB')}"
        f"{row('定 價：', esc_attr(m.price))}"
        f"{row('ISBN：', esc_attr(isbn_disp))}"
        f"{row('版權聲明：', '本書受著作權法保護。未經著作權人事先書面授權，不得以任何形式重製、散布、改作或公開傳輸本書全部或部分內容；法律另有規定者除外。')}"
        f"{copy_p}\n"
        f"{row('出版者：', pu) if m.publisher.strip() else ''}"
        f"{row('出版者地址：', esc_attr(m.address)) if m.address else ''}"
        f"{plogo}"
        "</div>\n"
        '<div class="legal-notice"><p>本書為文學創作。書中所提及之真實地名、品牌、商標或產品名稱，僅為營造時代氛圍與生活情境之合理引用，其商標權與著作權均歸屬於原權利人所有，非代表相關品牌之贊助、認可或合作。書中人物、情節及事件如與現實人物或事件雷同，純屬巧合。</p>\n'
        f"{fn_p}{nav_link}"
        "</div>\n"
        "</div>\n"
    )
    add_page("copyright.xhtml", "copyright", "版權與作者資訊", cp_body, "style/front_matter.css", dk)
    toc_links.append(("copyright.xhtml", "版權與作者資訊"))

    nav_idx = len(spine)
    if (m.summary or "").strip():
        sum_html = "<h2>故事簡介</h2>\n"
        for para in m.summary.split("\n"):
            if para.strip():
                inner, _ = parse_inline(para.strip(), [])
                sum_html += f"<p>{fix_vertical(inner, vert, opts)}</p>\n"
        add_page("intro.xhtml", "intro", "故事簡介", sum_html, "style/style.css")
        toc_links.append(("intro.xhtml", "故事簡介"))

    img_cnt = 0
    for idx, ch in enumerate(state.chapters):
        ctitle = ch.title or f"第{idx + 1}章"
        ch_html = f"<h2>{fix_vertical(esc_text(ctitle), vert, opts)}</h2>\n"
        if re.match(r"^第.+[章回節]", ctitle):
            lab = ctitle
        elif ch.num and ch.num > 0 and ch.kind == "chapter":
            lab = f"第{ch.num}章 {ctitle}"
        else:
            lab = ctitle
        by_n = {im.n: im for im in ch.imgs}
        used_n: set = set()

        def put_figure(im) -> str:
            nonlocal img_cnt
            img_cnt += 1
            fp = f"images/illust_{img_cnt:03d}{img_ext(im)}"
            add(fp, im.data, mime_of(fp), f"img_{img_cnt}")
            return render_figure(im, fp, lab, vert, opts)

        segs = split_body(ch.body)
        ln = 0
        for k, (kind_, val) in enumerate(segs):
            if kind_ == "img":
                im = by_n.get(val)  # type: ignore[arg-type]
                if im is not None and val not in used_n:
                    used_n.add(val)  # type: ignore[arg-type]
                    ch_html += put_figure(im)
                ln += 1
                continue
            seg_lines = list(val)  # type: ignore[arg-type]
            off = ln
            ln += len(seg_lines)
            if k > 0 and segs[k - 1][0] == "img":  # 標記前後的空行不算場景分隔
                while seg_lines and not seg_lines[0].strip():
                    seg_lines.pop(0)
                    off += 1
            if k < len(segs) - 1:
                while seg_lines and not seg_lines[-1].strip():
                    seg_lines.pop()
            ch_html += render_lines(seg_lines, vert, opts, ctitle, warnings, off)
        for im in ch.imgs:  # 沒有標記的圖：依序放章末
            if im.n not in used_n:
                ch_html += put_figure(im)
        fname = f"chap_{idx + 1:03d}.xhtml"
        add_page(fname, f"chap_{idx + 1}", ctitle, ch_html, "style/style.css")
        toc_links.append((fname, ctitle))

    li_html = "".join(f'<li><a href="{f}">{esc_attr(t)}</a></li>\n' for f, t in toc_links)
    add(
        "nav.xhtml",
        xhtml_doc("目錄", f'<nav epub:type="toc" id="toc"><h2>目錄</h2>\n<ol>\n{li_html}</ol></nav>\n', toc_css),
        "application/xhtml+xml",
        "nav",
        "nav",
    )
    spine.append({"id": "nav", "lin": "no"})

    if opts.toc != "none":
        add_page(
            "toc.xhtml",
            "toc",
            "目錄",
            f'<h2><a class="toc-title-link" href="nav.xhtml">目錄</a></h2>\n<ul class="toc-list">\n{li_html}</ul>\n',
            toc_css,
            "toc-page",
        )
        toc_sp = spine.pop()
        toc_pg = pages.pop()
        nav_sp = spine.pop()
        if opts.toc == "front":
            spine.insert(0, toc_sp)
            pages.insert(0, toc_pg)
        elif opts.toc == "end":
            spine.append(toc_sp)
            pages.append(toc_pg)
        else:
            spine.insert(nav_idx, toc_sp)
            pages.insert(nav_idx, toc_pg)
        spine.append(nav_sp)

    clean_isbn = re.sub(r"[^0-9X]", "", (m.isbn or "").upper())
    if len(clean_isbn) in (10, 13):
        uid = f"urn:isbn:{clean_isbn}"
    else:
        uid = f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_DNS, f'{m.title}_{m.author}_{mode}')}"

    ncx_points = "".join(
        f'<navPoint id="np{i + 1}" playOrder="{i + 1}"><navLabel><text>{esc_attr(t)}</text></navLabel><content src="{f}"/></navPoint>\n'
        for i, (f, t) in enumerate(toc_links)
    )
    ncx_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
        f'<head><meta name="dtb:uid" content="{uid}"/></head>'
        f"<docTitle><text>{ti}</text></docTitle><navMap>\n{ncx_points}</navMap></ncx>"
    )
    add("toc.ncx", ncx_xml, "application/x-dtbncx+xml", "ncx")

    md = re.search(r"(\d{4})[年\-](\d{1,2})", m.pub_date or "")
    if md:
        iso_date = f"{md.group(1)}-{int(md.group(2)):02d}-01"
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", m.pub_date or ""):
        iso_date = m.pub_date
    else:
        iso_date = datetime.now().strftime("%Y-%m-%d")

    meta_xml = (
        f'<dc:identifier id="bookid">{uid}</dc:identifier>\n'
        f"<dc:title>{ti}</dc:title>\n"
        f"<dc:language>{esc_attr(lang)}</dc:language>\n"
    )
    if m.author.strip():
        meta_xml += f"<dc:creator>{au}</dc:creator>\n"
    if m.publisher.strip():
        meta_xml += f"<dc:publisher>{pu}</dc:publisher>\n"
    meta_xml += f"<dc:date>{iso_date}</dc:date>\n"
    if (m.summary or "").strip():
        clean_desc = esc_attr(re.sub(r"\s+", " ", m.summary).strip())
        meta_xml += f"<dc:description>{clean_desc}</dc:description>\n"
    for subj in re.split(r"[,，\n]", m.subjects or ""):
        if subj.strip():
            meta_xml += f"<dc:subject>{esc_attr(subj.strip())}</dc:subject>\n"
    if (m.series or "").strip():
        meta_xml += f'<meta property="belongs-to-collection" id="coll1">{esc_attr(m.series.strip())}</meta>\n'
        meta_xml += '<meta refines="#coll1" property="collection-type">series</meta>\n'
        if (m.series_pos or "").strip():
            meta_xml += f'<meta refines="#coll1" property="group-position">{esc_attr(m.series_pos.strip())}</meta>\n'
    mod_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta_xml += f'<meta property="dcterms:modified">{mod_ts}</meta>\n'
    if "cover" in assets:
        meta_xml += '<meta name="cover" content="cover_img"/>\n'

    man_lines = []
    for it in manifest:
        pr_attr = f' properties="{it["pr"]}"' if it["pr"] else ""
        man_lines.append(f'<item id="{it["id"]}" href="{it["href"]}" media-type="{it["mt"]}"{pr_attr}/>')
    man_xml = "\n".join(man_lines)

    sp_lines = []
    for sp in spine:
        lin_attr = f' linear="{sp["lin"]}"' if sp["lin"] else ""
        sp_lines.append(f'<itemref idref="{sp["id"]}"{lin_attr}/>')
    sp_xml = "\n".join(sp_lines)

    dir_attr = ' page-progression-direction="rtl"' if vert else ""
    opf_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{esc_attr(lang)}">\n'
        f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n{meta_xml}</metadata>\n'
        f"<manifest>\n{man_xml}\n</manifest>\n"
        f'<spine toc="ncx"{dir_attr}>\n{sp_xml}\n</spine>\n</package>'
    )

    container_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>'
        "</container>"
    )

    all_files: List[Tuple[str, bytes]] = [
        ("mimetype", b"application/epub+zip"),
        ("META-INF/container.xml", container_xml.encode("utf-8")),
        ("OEBPS/content.opf", opf_xml.encode("utf-8")),
        *oebps_files,
    ]
    file_map = {k: v for k, v in all_files}
    suffix = "直版" if vert else "橫版"
    return BuiltEpub(
        files=all_files,
        file_map=file_map,
        warnings=warnings,
        pages=pages,
        filename=f"{safe_filename(m.title)}_{suffix}.epub",
        font_report=font_report,
    )


def build_picture_book(state: ProjectState) -> BuiltEpub:
    """繪本（固定版式 EPUB 3）：一張圖＝一頁，文字畫在圖裡；每頁有替代文字，可選目錄標題。

    輸出 rendition:layout=pre-paginated，每頁一個 XHTML、viewport 寫入頁面尺寸；
    封面（assets["cover"]）是第 1 頁，最後可附版權頁。不使用內嵌字型。
    """
    m = state.meta
    assets = state.assets
    warnings: List[str] = []
    oebps_files: List[Tuple[str, bytes]] = []
    manifest: List[Dict[str, str]] = []
    spine: List[Dict[str, str]] = []
    pages: List[Tuple[str, str]] = []
    toc_links: List[Tuple[str, str]] = []
    lang = m.language or "zh-TW"
    rtl = m.pb_dir == "rtl"
    fit = "cover" if m.pb_fit == "cover" else "contain"
    bg = m.pb_bg if re.fullmatch(r"#[0-9a-fA-F]{6}", m.pb_bg or "") else "#ffffff"
    pw, ph = pb_size(state)
    ti = esc_attr(m.title or "未命名繪本")
    au = esc_attr(m.author)
    pu = esc_attr(m.publisher)

    def add(href: str, data: bytes | str, mt: str, item_id: str, props: str = "") -> None:
        raw = data.encode("utf-8") if isinstance(data, str) else data
        oebps_files.append(("OEBPS/" + href, raw))
        manifest.append({"id": item_id, "href": href, "mt": mt, "pr": props})

    def xp(title: str, body: str) -> str:
        return (
            '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
            f'lang="{esc_attr(lang)}" xml:lang="{esc_attr(lang)}">\n'
            f'<head><meta charset="utf-8"/><title>{esc_attr(title)}</title>'
            f'<meta name="viewport" content="width={pw}, height={ph}"/>'
            '<link rel="stylesheet" type="text/css" href="style/pb.css"/></head>\n'
            f"<body>\n{body}</body>\n</html>"
        )

    def page(file: str, item_id: str, title: str, body: str) -> None:
        add(file, xp(title, body), "application/xhtml+xml", item_id)
        spine.append({"id": item_id, "lin": ""})
        pages.append((file, title))

    fs = max(14, round(pw / 36))
    css = (
        f"html,body{{margin:0;padding:0;width:{pw}px;height:{ph}px;overflow:hidden;background-color:{bg}}}\n"
        f"div.pg{{position:relative;width:{pw}px;height:{ph}px;overflow:hidden}}\n"
        f"div.pg img{{display:block;width:{pw}px;height:{ph}px;object-fit:{fit}}}\n"
        f"div.copy{{box-sizing:border-box;width:{pw}px;height:{ph}px;padding:8%;background-color:#fff;color:#111;"
        f'font-family:"PingFang TC","Noto Sans TC","Microsoft JhengHei",sans-serif;font-size:{fs}px;line-height:1.7}}\n'
        "div.copy p{margin:0 0 .8em}\n"
    )
    add("style/pb.css", css, "text/css", "css_pb")

    if "cover" in assets:
        cov = assets["cover"]
        cp = "images/cover" + img_ext(cov)
        add(cp, cov.data, mime_of(cp), "cover_img", "cover-image")
        page("cover.xhtml", "cover", "封面", f'<div class="pg"><img src="{cp}" alt="{ti} 封面"/></div>\n')
        toc_links.append(("cover.xhtml", "封面"))

    for i, pg in enumerate(state.pages):
        n = f"{i + 1:03d}"
        ip = f"images/page_{n}{img_ext(pg)}"
        add(ip, pg.data, mime_of(ip), f"pimg_{n}")
        alt = (pg.alt or "").strip()
        alt_attr = f'alt="{esc_attr(alt)}"' if alt else 'alt="" role="presentation"'
        fname = f"page_{n}.xhtml"
        page(fname, f"page_{n}", f"第 {i + 1} 頁", f'<div class="pg"><img src="{ip}" {alt_attr}/></div>\n')
        tt = (pg.toc or "").strip()
        if tt:
            toc_links.append((fname, tt))
        elif i == 0:
            toc_links.append((fname, "開始閱讀"))

    if m.pb_copy:
        isbn_disp = (m.isbn or "").strip() or "待取得ISBN後補上"

        def row(k: str, v: str) -> str:
            return f"<p><strong>{k}</strong>{v}</p>\n"

        copy_p = f"<p>{esc_attr(m.rendered_copyright)}</p>\n" if (m.copyright or "").strip() else ""
        body = (
            '<div class="copy">\n'
            f"{row('書名：', ti)}"
            f"{row('作者：', au) if m.author.strip() else ''}"
            f"{row('聯絡資訊：', esc_attr(m.contact)) if m.contact else ''}"
            f"{row('出版日期：', esc_attr(m.pub_date))}"
            f"{row('版 次：', esc_attr(m.version))}"
            f"{row('檔案格式：', 'EPUB（固定版式）')}"
            f"{row('定 價：', esc_attr(m.price))}"
            f"{row('ISBN：', esc_attr(isbn_disp))}"
            f"{row('版權聲明：', '本書受著作權法保護。未經著作權人事先書面授權，不得以任何形式重製、散布、改作或公開傳輸本書全部或部分內容；法律另有規定者除外。')}"
            f"{copy_p}"
            f"{row('出版者：', pu) if m.publisher.strip() else ''}"
            f"{row('出版者地址：', esc_attr(m.address)) if m.address else ''}"
            "</div>\n"
        )
        page("copyright.xhtml", "copyright", "版權與作者資訊", body)
        toc_links.append(("copyright.xhtml", "版權與作者資訊"))

    li_html = "".join(f'<li><a href="{f}">{esc_attr(t)}</a></li>\n' for f, t in toc_links)
    add(
        "nav.xhtml",
        (
            '<?xml version="1.0" encoding="utf-8"?>\n<!DOCTYPE html>\n'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" '
            f'lang="{esc_attr(lang)}" xml:lang="{esc_attr(lang)}">\n'
            '<head><meta charset="utf-8"/><title>目錄</title></head>\n'
            f'<body>\n<nav epub:type="toc" id="toc"><h1>目錄</h1>\n<ol>\n{li_html}</ol></nav>\n</body>\n</html>'
        ),
        "application/xhtml+xml",
        "nav",
        "nav",
    )

    clean_isbn = re.sub(r"[^0-9X]", "", (m.isbn or "").upper())
    uid = f"urn:isbn:{clean_isbn}" if len(clean_isbn) in (10, 13) else f"urn:uuid:{uuid.uuid5(uuid.NAMESPACE_DNS, f'{m.title}_{m.author}_pb')}"
    ncx_points = "".join(
        f'<navPoint id="np{i + 1}" playOrder="{i + 1}"><navLabel><text>{esc_attr(t)}</text></navLabel><content src="{f}"/></navPoint>\n'
        for i, (f, t) in enumerate(toc_links)
    )
    add(
        "toc.ncx",
        '<?xml version="1.0" encoding="utf-8"?>\n<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">'
        f'<head><meta name="dtb:uid" content="{uid}"/></head><docTitle><text>{ti}</text></docTitle><navMap>\n{ncx_points}</navMap></ncx>',
        "application/x-dtbncx+xml",
        "ncx",
    )

    md = re.search(r"(\d{4})[年\-](\d{1,2})", m.pub_date or "")
    if md:
        iso_date = f"{md.group(1)}-{int(md.group(2)):02d}-01"
    elif re.fullmatch(r"\d{4}-\d{2}-\d{2}", m.pub_date or ""):
        iso_date = m.pub_date
    else:
        iso_date = datetime.now().strftime("%Y-%m-%d")

    meta_xml = (
        f'<dc:identifier id="bookid">{uid}</dc:identifier>\n<dc:title>{ti}</dc:title>\n<dc:language>{esc_attr(lang)}</dc:language>\n'
    )
    if m.author.strip():
        meta_xml += f"<dc:creator>{au}</dc:creator>\n"
    if m.publisher.strip():
        meta_xml += f"<dc:publisher>{pu}</dc:publisher>\n"
    meta_xml += f"<dc:date>{iso_date}</dc:date>\n"
    if (m.summary or "").strip():
        clean_desc = re.sub(r"\s+", " ", m.summary).strip()
        meta_xml += f"<dc:description>{esc_attr(clean_desc)}</dc:description>\n"
    for subj in re.split(r"[,，\n]", m.subjects or ""):
        if subj.strip():
            meta_xml += f"<dc:subject>{esc_attr(subj.strip())}</dc:subject>\n"
    if (m.series or "").strip():
        meta_xml += f'<meta property="belongs-to-collection" id="coll1">{esc_attr(m.series.strip())}</meta>\n'
        meta_xml += '<meta refines="#coll1" property="collection-type">series</meta>\n'
        if (m.series_pos or "").strip():
            meta_xml += f'<meta refines="#coll1" property="group-position">{esc_attr(m.series_pos.strip())}</meta>\n'
    mod_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta_xml += (
        '<meta property="rendition:layout">pre-paginated</meta>\n'
        '<meta property="rendition:orientation">auto</meta>\n'
        '<meta property="rendition:spread">none</meta>\n'
        '<meta name="fixed-layout" content="true"/>\n'
        f'<meta name="original-resolution" content="{pw}x{ph}"/>\n'
        f'<meta property="dcterms:modified">{mod_ts}</meta>\n'
    )
    if "cover" in assets:
        meta_xml += '<meta name="cover" content="cover_img"/>\n'

    man_xml = "\n".join(
        f'<item id="{it["id"]}" href="{it["href"]}" media-type="{it["mt"]}"' + (f' properties="{it["pr"]}"' if it["pr"] else "") + "/>"
        for it in manifest
    )
    sp_xml = "\n".join(f'<itemref idref="{sp["id"]}"/>' for sp in spine)
    dir_attr = ' page-progression-direction="rtl"' if rtl else ""
    opf_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        f'<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="bookid" xml:lang="{esc_attr(lang)}">\n'
        f'<metadata xmlns:dc="http://purl.org/dc/elements/1.1/">\n{meta_xml}</metadata>\n'
        f"<manifest>\n{man_xml}\n</manifest>\n"
        f'<spine toc="ncx"{dir_attr}>\n{sp_xml}\n</spine>\n</package>'
    )
    container_xml = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
        '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>'
        "</container>"
    )
    all_files: List[Tuple[str, bytes]] = [
        ("mimetype", b"application/epub+zip"),
        ("META-INF/container.xml", container_xml.encode("utf-8")),
        ("OEBPS/content.opf", opf_xml.encode("utf-8")),
        *oebps_files,
    ]
    return BuiltEpub(
        files=all_files,
        file_map={k: v for k, v in all_files},
        warnings=warnings,
        pages=pages,
        filename=f"{safe_filename(m.title)}_繪本.epub",
        font_report=[],
    )


_TITLE_TAG_RE = re.compile(r"<(h[1-6])\b[^>]*>(.*?)</\1>", re.S | re.I)
_TITLE_CLASS_RE = re.compile(r'<(\w+)\b[^>]*class="[^"]*\b(?:record-header|section-title)\b[^"]*"[^>]*>(.*?)</\1>', re.S | re.I)


def _plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def collect_chars(state: ProjectState) -> Tuple[str, str]:
    """回傳 (全書用字, 標題用字)。

    標題用字 = 會套用標題字型的文字：章名與各級標題（h1~h6，含書名頁、目錄、故事簡介標題）。
    """
    base = set(
        """，。、；：？！「」『』（）《》〈〉【】—…·．・"'()[]{}<>-_~!@#$%^&*+=/\\|;:,.? \n"""
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    )
    title: set = set()
    for mode in (("pb",) if state.meta.picture_book else ("hor", "ver")):
        b = build_epub(state, mode)
        for name, raw in b.files:
            if not name.endswith(".xhtml"):
                continue
            doc = raw.decode("utf-8", errors="ignore")
            base.update(_plain(doc))
            for m in _TITLE_TAG_RE.finditer(doc):
                title.update(_plain(m.group(2)))
            for m in _TITLE_CLASS_RE.finditer(doc):
                title.update(_plain(m.group(2)))

    def clean(chars: set) -> str:
        return "".join(sorted(ch for ch in chars if ord(ch) >= 32 or ch == "\n"))

    return clean(base), clean({c for c in title if not c.isspace()})


def used_chars(state: ProjectState) -> str:
    return collect_chars(state)[0]
