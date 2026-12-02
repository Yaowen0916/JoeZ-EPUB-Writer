from __future__ import annotations
from dataclasses import dataclass
from datetime import datetime, timezone
import html
import io
import os
import re
from typing import Dict, List, Tuple
import uuid
import zipfile

from .models import BuildOptions, ProjectState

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
""" + BOX_CSS

V_CSS = """@page{margin:3% 4%}
html,body{writing-mode:vertical-rl;-webkit-writing-mode:vertical-rl;-epub-writing-mode:vertical-rl;text-orientation:upright;-webkit-text-orientation:upright;font-family:__F__;line-height:1.75;margin:0;padding:0;text-align:justify}
h2{font-size:1.6em;margin-right:1em;margin-left:.5em;padding-bottom:.5em;border-bottom:1px solid #ccc;text-align:center}
p{text-indent:2em;margin-left:.45em;margin-right:0;word-wrap:break-word;overflow-wrap:break-word}
p.scene-break{text-indent:0;margin:0;width:1.1em}
div.illustration{text-align:center;margin-right:1.5em;margin-left:1.5em;text-indent:0;page-break-inside:avoid}
div.illustration img{max-height:75vh;width:auto;writing-mode:horizontal-tb}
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


def render_lines(lines: List[str], vert: bool, opts: BuildOptions, label: str, warnings: List[str]) -> str:
    out: List[str] = []
    open_stack: List[str] = []
    last_blank = False
    sb = '<p class="scene-break">&#160;</p>\n'

    for idx, raw in enumerate(lines, 1):
        s = raw.strip()
        if not s:
            if open_stack:
                unclosed = "><".join(open_stack)
                warnings.append(f"【{label}】第 {idx} 行附近：標籤 <{unclosed}> 沒有關閉，已自動補齊")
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
        warnings.append(f"【{label}】第 {len(lines)} 行附近：標籤 <{unclosed}> 沒有關閉，已自動補齊")
    return "".join(out)


def font_notice(state: ProjectState, warnings: List[str]) -> str:
    f = state.assets.get("fontR") or state.assets.get("fontB")
    if not f:
        return ""
    noise = re.compile(r"^(b|bold|bd|heavy|black|r|regular|rg|normal|book|subset|sub|woff|woff2)$", re.I)
    stem = stem_of(f.name)
    tokens = [t for t in re.split(r"[-_ .]+", stem) if t and not noise.match(t)]
    rn = "-".join(tokens) or stem
    norm = re.sub(r"[^a-z]", "", rn.lower())
    zh, lic = "", ""
    for k, (a, b) in KNOWN_FONTS.items():
        if norm.startswith(k):
            zh, lic = a, b
            break
    dn = state.meta.font_name or (f"{zh}（{rn}）" if zh else rn)
    lic = state.meta.font_license or lic
    if not lic:
        warnings.append(f"無法判斷字型「{rn}」的授權，版權頁只註明「開源授權」；請填寫「字型授權」欄位")
    clause = f"依 {lic} 授權" if lic else "依其開源授權條款"
    return f"本書內文使用開源字型「{dn}」，{clause}內嵌於本電子書；字型著作權屬原字型作者所有。"


@dataclass
class BuiltEpub:
    files: List[Tuple[str, bytes]]
    file_map: Dict[str, bytes]
    warnings: List[str]
    pages: List[Tuple[str, str]]
    filename: str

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


def build_epub(state: ProjectState, mode: str = "hor") -> BuiltEpub:
    vert = mode == "ver"
    m = state.meta
    assets = state.assets
    opts = state.opts
    warnings: List[str] = []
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
    bold_override = ""

    def font_face(fam: str, rel_path: str, weight: str, ext: str) -> str:
        return (
            f"@font-face{{font-family:'{fam}';"
            f"src:url('../{rel_path}') format('{FONT_META[ext][1]}');"
            f"font-weight:{weight};font-style:normal}}\n"
        )

    if "fontR" in assets:
        fr = assets["fontR"]
        ext = ext_of(fr.name)
        p = "fonts/embedded_font_regular" + ext
        add(p, fr.data, FONT_META[ext][0], "font_r")
        ff += font_face("EmbeddedCustomFont", p, "normal", ext)
        f_h = "'EmbeddedCustomFont',sans-serif"
        f_v = "'EmbeddedCustomFont',serif"

    if "fontB" in assets:
        fb = assets["fontB"]
        ext = ext_of(fb.name)
        p = "fonts/embedded_font_bold" + ext
        add(p, fb.data, FONT_META[ext][0], "font_b")
        if "fontR" in assets:
            ff += font_face("EmbeddedCustomFont", p, "bold", ext)
        else:
            ff += font_face("EmbeddedBoldFont", p, "bold", ext)
            bold_override = (
                "\nstrong,b,h1,h2,h3,h4,h5,h6,.record-header,.section-title"
                "{font-family:'EmbeddedBoldFont',sans-serif;font-weight:bold}\n"
            )

    hcss = ff + H_CSS.replace("__F__", f_h) + bold_override + TOC_CSS + CODE_CSS.replace("__F__", f_h)
    vcss = ff + V_CSS.replace("__F__", f_v) + bold_override + TOC_CSS + CODE_CSS.replace("__F__", f_v)
    add("style/style.css", vcss if vert else hcss, "text/css", "css_main")
    if vert:
        add("style/toc.css", hcss, "text/css", "css_toc")
    toc_css = "style/toc.css" if vert else "style/style.css"
    add("style/front_matter.css", ff + FRONT_CSS.replace("__F__", f_h) + bold_override, "text/css", "css_front")

    bg_tag = ""
    if "bg" in assets:
        bg = assets["bg"]
        p = "images/background" + ext_of(bg.name)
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
        p = "cover" + ext_of(cov.name)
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
        p = "images/title_logo" + ext_of(tl.name)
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
        p = "images/copyright_logo" + ext_of(pl.name)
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
        ch_html += render_lines((ch.body or "").splitlines(), vert, opts, ctitle, warnings)
        if ch.img:
            img_cnt += 1
            p = f"images/illust_{img_cnt:03d}{ext_of(ch.img.name) or '.jpg'}"
            add(p, ch.img.data, mime_of(p), f"img_{img_cnt}")
            if re.match(r"^第.+[章回節]", ctitle):
                lab = ctitle
            elif ch.num and ch.num > 0 and ch.kind == "chapter":
                lab = f"第{ch.num}章 {ctitle}"
            else:
                lab = ctitle
            alt = (ch.alt or "").strip()
            if alt:
                full_alt = esc_attr((lab + " " + alt).strip())
                ch_html += f'<div class="illustration"><img src="{p}" alt="{full_alt}"/></div>\n'
            else:
                ch_html += f'<div class="illustration"><img src="{p}" alt="" role="presentation"/></div>\n'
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
    )


def used_chars(state: ProjectState) -> str:
    base = set(
        """，。、；：？！「」『』（）《》〈〉【】—…·．・"'()[]{}<>-_~!@#$%^&*+=/\\|;:,.? \n"""
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
    )
    for mode in ("hor", "ver"):
        b = build_epub(state, mode)
        for name, raw in b.files:
            if name.endswith(".xhtml"):
                plain = re.sub(r"<[^>]+>", "", raw.decode("utf-8", errors="ignore"))
                base.update(plain)
    return "".join(sorted(ch for ch in base if ord(ch) >= 32 or ch == "\n"))
