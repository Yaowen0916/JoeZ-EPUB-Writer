from __future__ import annotations
import html
import io
import re
import zipfile
from typing import List, Tuple

try:
    from .epub_builder import ext_of, safe_filename
    from .importers import build_ini, image_ini_text, page_ini_text
    from .models import MARKER_LINE_RE, Chapter, ProjectState
except ImportError:  # 平面資料夾執行時
    from epub_builder import ext_of, safe_filename  # type: ignore
    from importers import build_ini, image_ini_text, page_ini_text  # type: ignore
    from models import MARKER_LINE_RE, Chapter, ProjectState  # type: ignore

WNS_ATTR = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
XML_HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'


def _xe(s: str) -> str:
    return html.escape(str(s or ""), quote=False)


def _docx_runs(line: str) -> str:
    tag_re = re.compile(r"<(\/?)([A-Za-z][A-Za-z0-9]*)\b[^<>]*?(\/?)>")
    fmt = {"b": False, "i": False, "c": False}
    pos = 0
    out: List[str] = []

    def emit(txt: str) -> None:
        if not txt:
            return
        pr = ""
        if fmt["c"]:
            pr += '<w:rStyle w:val="JoeZCode"/>'
        if fmt["b"]:
            pr += "<w:b/>"
        if fmt["i"]:
            pr += "<w:i/>"
        pr_xml = f"<w:rPr>{pr}</w:rPr>" if pr else ""
        out.append(f'<w:r>{pr_xml}<w:t xml:space="preserve">{_xe(txt)}</w:t></w:r>')

    for m in tag_re.finditer(line):
        emit(line[pos : m.start()])
        pos = m.end()
        closing = m.group(1) == "/"
        nm = m.group(2).lower()
        if nm == "br":
            if not closing:
                out.append("<w:r><w:br/></w:r>")
        elif nm in ("b", "strong"):
            fmt["b"] = not closing
        elif nm in ("i", "em"):
            fmt["i"] = not closing
        elif nm in ("code", "kbd", "samp"):
            fmt["c"] = not closing
    emit(line[pos:])
    return "".join(out)


def export_docx_bytes(state: ProjectState) -> bytes:
    dmark = '<w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>＊</w:t></w:r></w:p>'

    def p_xml(text: str, style: str = "") -> str:
        st = f'<w:pPr><w:pStyle w:val="{style}"/></w:pPr>' if style else ""
        return f'<w:p>{st}<w:r><w:t xml:space="preserve">{_xe(text)}</w:t></w:r></w:p>'

    body = (
        p_xml(state.meta.title or "未命名書籍", "Title")
        + p_xml("目錄", "Heading1")
        + '<w:p><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
        + '<w:r><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h \\z \\u </w:instrText></w:r>'
        + '<w:r><w:fldChar w:fldCharType="separate"/></w:r>'
        + "<w:r><w:t>（開啟後若目錄是空的，請按 F9 更新功能變數）</w:t></w:r>"
        + '<w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>'
        + '<w:p><w:r><w:br w:type="page"/></w:r></w:p>'
    )

    if (state.meta.summary or "").strip():
        body += p_xml("故事簡介", "Heading1")
        plain_sum = re.sub(r"<[^>]+>", "", re.sub(r"<br\s*\/?>", "\n", state.meta.summary, flags=re.I))
        for ln in plain_sum.splitlines():
            if ln.strip():
                body += p_xml(ln.strip())

    for ch in state.chapters:
        body += p_xml(ch.title or "(無標題)", "Heading1")
        out_ch: List[str] = []
        blank = False
        for raw in (ch.body or "").splitlines():
            s = raw.strip()
            if not s:
                blank = True
                continue
            if MARKER_LINE_RE.match(raw):  # [[圖N]] 位置標記不進 Word
                continue
            if blank and out_ch:
                out_ch.append(dmark)
            blank = False
            out_ch.append(f"<w:p>{_docx_runs(s)}</w:p>")
        body += "".join(out_ch)

    def sty(sid: str, name: str, extra: str) -> str:
        return f'<w:style w:type="paragraph" w:styleId="{sid}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:qFormat/>{extra}</w:style>'

    entries: List[Tuple[str, str]] = [
        (
            "[Content_Types].xml",
            XML_HDR
            + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            + '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            + '<Default Extension="xml" ContentType="application/xml"/>'
            + '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            + '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
            + '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/></Types>',
        ),
        (
            "_rels/.rels",
            XML_HDR
            + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>',
        ),
        (
            "word/_rels/document.xml.rels",
            XML_HDR
            + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            + '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            + '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/></Relationships>',
        ),
        ("word/settings.xml", XML_HDR + f'<w:settings {WNS_ATTR}><w:updateFields w:val="true"/></w:settings>'),
        (
            "word/styles.xml",
            XML_HDR
            + f"<w:styles {WNS_ATTR}><w:docDefaults><w:rPrDefault><w:rPr>"
            + '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="PMingLiU"/><w:sz w:val="24"/><w:lang w:val="en-US" w:eastAsia="zh-TW"/>'
            + '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="120" w:line="360" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
            + '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>'
            + sty("Title", "Title", '<w:pPr><w:jc w:val="center"/></w:pPr><w:rPr><w:b/><w:sz w:val="48"/></w:rPr>')
            + sty("Heading1", "heading 1", '<w:next w:val="Normal"/><w:pPr><w:keepNext/><w:spacing w:before="360" w:after="160"/><w:outlineLvl w:val="0"/></w:pPr><w:rPr><w:b/><w:sz w:val="36"/></w:rPr>')
            + '<w:style w:type="character" w:styleId="JoeZCode"><w:name w:val="JoeZ Code"/><w:rPr><w:rFonts w:ascii="Courier New" w:hAnsi="Courier New" w:eastAsia="Courier New" w:cs="Courier New"/><w:shd w:val="clear" w:color="auto" w:fill="EDEDED"/></w:rPr></w:style>'
            + "</w:styles>",
        ),
        (
            "word/document.xml",
            XML_HDR
            + f"<w:document {WNS_ATTR}><w:body>{body}"
            + '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/></w:sectPr>'
            + "</w:body></w:document>",
        ),
    ]

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, xml_str in entries:
            zf.writestr(name, xml_str.encode("utf-8"))
    return buf.getvalue()


def chapter_image_files(stem: str, ch: Chapter) -> List[Tuple[str, bytes]]:
    """一章的插圖檔：第 1 張＝「章名.png」（與舊版一章一圖相同），第 N 張＝「章名.圖N.png」；有資訊才寫同名 .ini。"""
    out: List[Tuple[str, bytes]] = []
    for im in ch.imgs:
        base = stem if im.n == 1 else f"{stem}.圖{im.n}"
        out.append((base + (ext_of(im.name) or ".jpg"), im.data))
        ini = image_ini_text(im)
        if ini:
            out.append((base + ".ini", ini.encode("utf-8-sig")))
    return out


def page_files(state: ProjectState) -> List[Tuple[str, bytes]]:
    """繪本頁面檔：頁_001.png、頁_001.ini（有替代文字或目錄標題才寫）。"""
    out: List[Tuple[str, bytes]] = []
    for i, pg in enumerate(state.pages, 1):
        base = f"頁_{i:03d}"
        out.append((base + (ext_of(pg.name) or ".jpg"), pg.data))
        ini = page_ini_text(pg)
        if ini:
            out.append((base + ".ini", ini.encode("utf-8-sig")))
    return out


def export_source_zip_bytes(state: ProjectState) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("metadata.ini", build_ini(state).encode("utf-8-sig"))
        for key, base_name in [("cover", "cover"), ("bg", "background"), ("titleLogo", "Joez"), ("pubLogo", "WenYao")]:
            if key in state.assets:
                item = state.assets[key]
                zf.writestr(base_name + ext_of(item.name), item.data)
        for key in ("fontR", "fontB"):
            if key in state.assets:
                item = state.assets[key]
                zf.writestr(item.name, item.data)
        if state.meta.picture_book:  # 繪本：只有頁面（不含小說章節）
            for name, data in page_files(state):
                zf.writestr(name, data)
            return_now = True
        else:
            return_now = False
        for idx, ch in enumerate([] if return_now else state.chapters):
            t = safe_filename(ch.title or "chapter")
            if ch.kind == "preface" and "序" not in t:
                t = "【序】" + t
            elif ch.kind == "side" and not re.search(r"番外|外傳", t):
                t = "【番外】" + t
            elif ch.kind == "epilogue" and not re.search(r"後記|跋", t):
                t = "【後記】" + t
            prefix = "00" if ch.kind == "preface" else f"{idx + 1:02d}"
            stem = f"{prefix}_{t}"
            body_crlf = (ch.body or "").replace("\r\n", "\n").replace("\n", "\r\n")
            zf.writestr(stem + ".txt", body_crlf.encode("utf-8-sig"))
            for name, data in chapter_image_files(stem, ch):
                zf.writestr(name, data)
    return buf.getvalue()
