from __future__ import annotations
import io
import os
import posixpath
import re
from typing import Dict, List, Optional, Tuple
import xml.etree.ElementTree as ET
import zipfile

try:
    from .epub_builder import FONT_META, ext_of, stem_of
    from .font_subset import font_ini_lines, match_font_hint
    from .models import AssetItem, BookMeta, Chapter, ProjectState
except ImportError:  # 平面資料夾執行時
    from epub_builder import FONT_META, ext_of, stem_of  # type: ignore
    from font_subset import font_ini_lines, match_font_hint  # type: ignore
    from models import AssetItem, BookMeta, Chapter, ProjectState  # type: ignore

WNS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

INI_KEYS = {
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
    "版權": "copyright",
    "出版者地址": "address",
    "聯絡資訊": "contact",
    "字型名稱": "font_name",
    "字型授權": "font_license",
    "主題": "subjects",
    "簡介": "summary",
}


def decode_text(raw: bytes) -> str:
    for enc in ("utf-8-sig", "utf-8", "big5", "cp950"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def clean_title(s: str) -> str:
    return re.sub(r"^\d+[._\-、\s]+", "", s).strip()


def kind_of(title: str) -> str:
    m = re.search(r"\d+", title)
    if "序" in title or (m and int(m.group(0)) == 0):
        return "preface"
    if re.search(r"後記|跋", title):
        return "epilogue"
    if re.search(r"番外|外傳", title):
        return "side"
    return "chapter"


def parse_ini(text: str, meta: BookMeta) -> Dict[str, str]:
    """解析 metadata.ini 寫入 meta；回傳 ini 指定的字型檔名 {fontR: ..., fontB: ...}。"""
    font_hints: Dict[str, str] = {}
    multiline: Optional[List[str]] = None
    subjects: List[str] = []
    for raw in text.splitlines():
        s = raw.strip()
        if multiline is None:
            hint = match_font_hint(s)
            if hint:
                font_hints[hint[0]] = hint[1]
                continue
        idx = s.find("：")
        key = s[:idx].strip() if idx > 0 else ""
        if multiline is not None and key not in INI_KEYS:
            multiline.append(s)
            continue
        if not s:
            continue
        if multiline is not None:
            meta.summary = "\n".join(multiline).strip()
            multiline = None
        if key not in INI_KEYS:
            continue
        val = s[idx + 1 :].strip()
        attr = INI_KEYS[key]
        if attr == "subjects":
            if val:
                subjects.append(val)
        elif attr == "summary":
            meta.summary = val
            if not val:
                multiline = []
        else:
            setattr(meta, attr, val)
    if multiline is not None:
        meta.summary = "\n".join(multiline).strip()
    if subjects:
        meta.subjects = ", ".join(subjects)
    return font_hints


def build_ini(state: ProjectState) -> str:
    m = state.meta
    rows = [
        ("書名", m.title),
        ("作者", m.author),
        ("出版者", m.publisher),
        ("出版日期", m.pub_date),
        ("版次", m.version),
        ("定價", m.price),
        ("ISBN", m.isbn),
        ("language", m.language),
    ]
    for k, v in [
        ("系列", m.series),
        ("系列序號", m.series_pos),
        ("版權", m.rendered_copyright),
        ("出版者地址", m.address),
        ("字型名稱", m.font_name),
        ("字型授權", m.font_license),
    ]:
        if v:
            rows.append((k, v))
    for line in font_ini_lines(state.assets):
        k, v = line.split("：", 1)
        rows.append((k, v))
    out = [f"{k}：{v or ''}" for k, v in rows]
    for subj in re.split(r"[,，\n]", m.subjects or ""):
        if subj.strip():
            out.append(f"主題：{subj.strip()}")
    out.extend(["簡介：", m.summary or ""])
    return "\n".join(out) + "\n"


def parse_docx_blocks(raw: bytes) -> List[Dict[str, object]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        doc_xml = ET.fromstring(zf.read("word/document.xml"))
        h1_ids = set()
        title_ids = set()
        if "word/styles.xml" in zf.namelist():
            st_xml = ET.fromstring(zf.read("word/styles.xml"))
            for st in st_xml.findall(f".//{WNS}style"):
                sid = st.attrib.get(f"{WNS}styleId", "")
                nm_el = st.find(f"{WNS}name")
                nm = (nm_el.attrib.get(f"{WNS}val", "") if nm_el is not None else "").lower()
                ol_el = st.find(f".//{WNS}outlineLvl")
                ol = ol_el.attrib.get(f"{WNS}val", "") if ol_el is not None else ""
                if re.fullmatch(r"(heading ?1|標題 ?1|标题 ?1)", nm) or ol == "0":
                    h1_ids.add(sid)
                if nm == "title":
                    title_ids.add(sid)

    def _on(el: Optional[ET.Element]) -> bool:
        if el is None:
            return False
        v = el.attrib.get(f"{WNS}val", "1")
        return v not in ("0", "false")

    def _p_text(p_el: ET.Element, plain: bool = False) -> str:
        segs: List[Dict[str, object]] = []

        def push(txt: str, fmt: Dict[str, bool]) -> None:
            if not txt:
                return
            if segs and segs[-1]["b"] == fmt["b"] and segs[-1]["i"] == fmt["i"] and segs[-1]["c"] == fmt["c"]:
                segs[-1]["t"] = str(segs[-1]["t"]) + txt
            else:
                segs.append({"t": txt, **fmt})

        def walk(node: ET.Element, fmt: Dict[str, bool]) -> None:
            for child in node:
                tag = child.tag
                if tag == f"{WNS}r":
                    g = dict(fmt)
                    rp = child.find(f"{WNS}rPr")
                    if rp is not None:
                        rs_el = rp.find(f"{WNS}rStyle")
                        rs = rs_el.attrib.get(f"{WNS}val", "") if rs_el is not None else ""
                        rf_el = rp.find(f"{WNS}rFonts")
                        rf = rf_el.attrib.get(f"{WNS}ascii", "") if rf_el is not None else ""
                        if _on(rp.find(f"{WNS}b")) or re.fullmatch(r"strong", rs, re.I):
                            g["b"] = True
                        if _on(rp.find(f"{WNS}i")) or re.fullmatch(r"emphasis", rs, re.I):
                            g["i"] = True
                        if rs == "JoeZCode" or re.match(r"^(courier|consolas|menlo|monaco|source code|lucida console)", rf, re.I):
                            g["c"] = True
                    for sub in child:
                        if sub.tag == f"{WNS}t":
                            push(sub.text or "", g)
                        elif sub.tag == f"{WNS}tab":
                            push("\t", g)
                        elif sub.tag in (f"{WNS}br", f"{WNS}cr"):
                            push("\x01", g)
                elif tag == f"{WNS}t":
                    push(child.text or "", fmt)
                else:
                    walk(child, fmt)

        walk(p_el, {"b": False, "i": False, "c": False})
        parts = []
        for seg in segs:
            t = str(seg["t"]).replace("\x01", " " if plain else "<br>")
            if not plain:
                if seg["c"]:
                    t = f"<code>{t}</code>"
                if seg["i"]:
                    t = f"<i>{t}</i>"
                if seg["b"]:
                    t = f"<b>{t}</b>"
            parts.append(t)
        return "".join(parts)

    body = doc_xml.find(f"{WNS}body")
    blocks: List[Dict[str, object]] = []
    if body is None:
        return blocks

    for el in body:
        if el.tag == f"{WNS}p":
            t0 = _p_text(el, plain=True).strip()
            if not t0:
                continue
            if re.fullmatch(r"(＊|\*|＊＊＊|\*\*\*|\*\s\*\s\*)", t0):
                blocks.append({"t": "", "h": False, "ti": False})
                continue
            pp = el.find(f"{WNS}pPr")
            ps_el = pp.find(f"{WNS}pStyle") if pp is not None else None
            ps = ps_el.attrib.get(f"{WNS}val", "") if ps_el is not None else ""
            ol_el = pp.find(f"{WNS}outlineLvl") if pp is not None else None
            ol = ol_el.attrib.get(f"{WNS}val", "") if ol_el is not None else ""
            is_h1 = ps in h1_ids or ol == "0"
            is_ti = ps in title_ids
            blocks.append({"h": is_h1, "ti": is_ti, "t": t0 if (is_h1 or is_ti) else _p_text(el).strip()})
        elif el.tag == f"{WNS}tbl":
            for tr in el.findall(f".//{WNS}tr"):
                cells = []
                for tc in tr.findall(f"{WNS}tc"):
                    cells.append(" / ".join(_p_text(p).strip() for p in tc.findall(f"{WNS}p")))
                blocks.append({"h": False, "ti": False, "t": "\t".join(cells).rstrip()})
            blocks.append({"h": False, "ti": False, "t": ""})
    return blocks


def split_docx_blocks(blocks: List[Dict[str, object]]) -> Optional[Dict[str, object]]:
    if sum(1 for b in blocks if b.get("h")) < 2:
        return None
    chapters: List[Dict[str, object]] = []
    mode: Optional[str] = None
    cur: Optional[Dict[str, object]] = None
    summary: Optional[List[str]] = None
    ignored = 0
    for b in blocks:
        txt = str(b.get("t", ""))
        if b.get("h"):
            cur = None
            if re.fullmatch(r"(目錄|目次|contents|table of contents)", txt, re.I):
                mode = "skip"
                continue
            if txt == "故事簡介":
                mode = "sum"
                summary = []
                continue
            mode = "ch"
            cur = {"title": txt, "lines": []}
            chapters.append(cur)
            continue
        if b.get("ti"):
            continue
        if mode == "ch" and cur is not None:
            cur["lines"].append(txt)
        elif mode == "sum" and summary is not None:
            summary.append(txt)
        elif mode is None:
            ignored += len(txt)
    return {
        "chapters": [{"title": c["title"], "body": "\n".join(c["lines"]).strip()} for c in chapters],
        "summary": "\n".join(x for x in summary if x) if summary else None,
        "ignored": ignored,
    }


def html_to_lines(raw: str) -> str:
    m = re.search(r"<body[^>]*>([\s\S]*?)<\/body>", raw, re.I)
    c = m.group(1) if m else raw
    c = re.sub(r"<style[\s\S]*?<\/style>", "", c, flags=re.I)
    c = re.sub(r"<script[\s\S]*?<\/script>", "", c, flags=re.I)
    c = re.sub(r"<h[12][^>]*>[\s\S]*?<\/h[12]>", "", c, count=1, flags=re.I)
    c = re.sub(r"\s*\n\s*", "", c)
    c = re.sub(r"<br\s*\/?>", "\n", c, flags=re.I)
    c = re.sub(r"<\/p\s*>\s*<p[^>]*>", "\n", c, flags=re.I)
    c = re.sub(r"<\/div\s*>\s*<div[^>]*>", "\n", c, flags=re.I)
    c = re.sub(r"<\/?(?:p|div|font|span)[^>]*>", "\n", c, flags=re.I)
    return c.strip()


def import_epub_bytes(raw: bytes, state: ProjectState) -> List[Chapter]:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = set(zf.namelist())
        if "META-INF/encryption.xml" in names:
            enc_txt = decode_text(zf.read("META-INF/encryption.xml"))
            algos = re.findall(r'Algorithm="([^"]+)"', enc_txt)
            if any("idpf.org/2008/embedding" not in a and "ns.adobe.com/pdf/enc#RC" not in a for a in algos):
                raise ValueError("此 EPUB 含加密 / DRM 內容，無法匯入")
        cx = decode_text(zf.read("META-INF/container.xml"))
        m_op = re.search(r'full-path="([^"]+)"', cx)
        if not m_op or m_op.group(1) not in names:
            raise ValueError("找不到 OPF（檔案結構不完整）")
        opf_path = m_op.group(1)
        base = posixpath.dirname(opf_path)
        opf = ET.fromstring(zf.read(opf_path))

        manifest: Dict[str, Dict[str, str]] = {}
        for item in opf.findall(".//{*}item"):
            href = item.attrib.get("href", "")
            full = posixpath.normpath(posixpath.join(base, href)) if base else posixpath.normpath(href)
            manifest[item.attrib.get("id", "")] = {
                "href": full,
                "mt": item.attrib.get("media-type", ""),
                "pr": item.attrib.get("properties", ""),
            }

        def _node_inline(el: ET.Element) -> str:
            parts = [el.text or ""]
            for child in el:
                tag = child.tag.split("}")[-1].lower()
                inner = _node_inline(child)
                if tag in ("b", "strong"):
                    parts.append(f"<b>{inner}</b>")
                elif tag in ("i", "em"):
                    parts.append(f"<i>{inner}</i>")
                elif tag == "code":
                    parts.append(f"<code>{inner}</code>")
                elif tag == "br":
                    parts.append("<br>")
                else:
                    parts.append(inner)
                parts.append(child.tail or "")
            return "".join(parts)

        chapters: List[Chapter] = []
        intro_txt = ""
        k = 0
        for ir in opf.findall(".//{*}itemref"):
            it = manifest.get(ir.attrib.get("idref", ""))
            if not it or it["href"] not in names:
                continue
            if re.search(r"(^|/)intro\.xhtml$", it["href"], re.I):
                doc = ET.fromstring(zf.read(it["href"]))
                intro_txt = "\n".join(_node_inline(p).strip() for p in doc.findall(".//{*}p") if _node_inline(p).strip())
                continue
            if "html" not in it["mt"] or "nav" in it["pr"] or re.search(
                r"(^|/)(nav|toc|cover|title_page|copyright|intro)\.xhtml$", it["href"], re.I
            ):
                continue
            k += 1
            doc = ET.fromstring(zf.read(it["href"]))
            hd = doc.find(".//{*}h1") or doc.find(".//{*}h2") or doc.find(".//{*}h3")
            title_el = doc.find(".//{*}title")
            ctitle = ("".join(hd.itertext()) if hd is not None else ("".join(title_el.itertext()) if title_el is not None else f"第{k}章")).strip()
            lines: List[str] = []
            for p in doc.findall(".//{*}body//{*}p"):
                if "scene-break" in p.attrib.get("class", ""):
                    if lines and lines[-1] != "":
                        lines.append("")
                else:
                    t = _node_inline(p).replace("︙", "……").replace("︱︱", "——").replace("︱", "—").strip()
                    if t:
                        lines.append(t)
            ch = Chapter(title=ctitle, body="\n".join(lines).strip(), kind=kind_of(ctitle))
            im = doc.find(".//{*}img")
            if im is not None and im.attrib.get("src"):
                img_path = posixpath.normpath(posixpath.join(posixpath.dirname(it["href"]), im.attrib["src"]))
                if img_path in names:
                    ch.img = AssetItem(name=posixpath.basename(img_path), data=zf.read(img_path))
                    alt = im.attrib.get("alt", "")
                    if alt.startswith(ctitle):
                        alt = alt[len(ctitle) :]
                    ch.alt = alt.strip()
            chapters.append(ch)

        for it in manifest.values():
            if it["href"] not in names:
                continue
            bn = posixpath.basename(it["href"])
            data = zf.read(it["href"])
            if "cover-image" in it["pr"]:
                state.assets["cover"] = AssetItem(bn, data)
            elif bn.startswith("background."):
                state.assets["bg"] = AssetItem(bn, data)
            elif bn.startswith("title_logo."):
                state.assets["titleLogo"] = AssetItem(bn, data)
            elif bn.startswith("copyright_logo."):
                state.assets["pubLogo"] = AssetItem(bn, data)
            elif bn.startswith(("embedded_font_body", "embedded_font_regular")):
                state.assets["fontR"] = AssetItem(bn, data)
            elif bn.startswith(("embedded_font_title", "embedded_font_bold")):
                state.assets["fontB"] = AssetItem(bn, data)

        def _g(tag: str) -> str:
            el = opf.find(f".//{{*}}{tag}")
            return (el.text or "").strip() if el is not None else ""

        m = state.meta
        if _g("title"):
            m.title = _g("title")
        if _g("creator"):
            m.author = _g("creator")
        if _g("publisher"):
            m.publisher = _g("publisher")
        if _g("date"):
            m.pub_date = _g("date")[:7]
        if intro_txt or _g("description"):
            m.summary = intro_txt or _g("description")
        if _g("language"):
            m.language = _g("language")
        subjs = [(e.text or "").strip() for e in opf.findall(".//{*}subject") if (e.text or "").strip()]
        if subjs:
            m.subjects = ", ".join(subjs)
        for ident in opf.findall(".//{*}identifier"):
            c = re.sub(r"[-\s]", "", re.sub(r"^urn:isbn:", "", (ident.text or "").strip(), flags=re.I))
            if re.fullmatch(r"(\d{13}|\d{9}[\dXx])", c):
                m.isbn = c.upper()
                break
        return chapters
