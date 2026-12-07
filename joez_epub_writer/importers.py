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
    from .models import (
        IMG_SIZE_INI, AssetItem, BookMeta, Chapter, ChapterImage, PageItem, ProjectState,
    )
except ImportError:  # 平面資料夾執行時
    from epub_builder import FONT_META, ext_of, stem_of  # type: ignore
    from font_subset import font_ini_lines, match_font_hint  # type: ignore
    from models import (  # type: ignore
        IMG_SIZE_INI, AssetItem, BookMeta, Chapter, ChapterImage, PageItem, ProjectState,
    )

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
    "底圖填滿": "bg_fit",
    "繪本": "picture_book",
    "頁面尺寸": "pb_size",
    "翻頁方向": "pb_dir",
    "填滿方式": "pb_fit",
    "背景色": "pb_bg",
    "附版權頁": "pb_copy",
}
BOOL_ATTRS = {"picture_book", "pb_copy"}
PAGE_STEM_RE = re.compile(r"^頁_(\d+)$")           # 繪本頁面圖：頁_001.png
IMG_N_RE = re.compile(r"^(?P<base>.+)\.圖(?P<n>\d+)$")  # 章節的第 N 張圖：章名.圖2.png（第 1 張＝同名圖）


def parse_image_ini(text: str) -> Dict[str, str]:
    """章節插圖的 .ini：第一行＝替代文字；「說明：」＝圖說；「版面：」＝小／中／內文寬／滿版。"""
    out = {"alt": "", "cap": "", "size": "auto"}
    got = False
    rev = {v: k for k, v in IMG_SIZE_INI.items()}
    for raw in (text or "").lstrip("\ufeff").splitlines():
        t = raw.strip()
        if not t:
            continue
        m = re.match(r"^說明[：:]\s*(.*)$", t)
        if m:
            out["cap"] = m.group(1).strip()
            continue
        m = re.match(r"^版面[：:]\s*(.*)$", t)
        if m:
            out["size"] = rev.get(m.group(1).strip(), out["size"])
            continue
        if not got:
            out["alt"] = t
            got = True
    return out


def image_ini_text(im: ChapterImage) -> str:
    """寫出章節插圖的 .ini 內容；沒有任何資訊回傳空字串（不必寫檔）。"""
    rows: List[str] = []
    if (im.alt or "").strip():
        rows.append(re.sub(r"\s*\n\s*", " ", im.alt.strip()))
    if (im.cap or "").strip():
        rows.append("說明：" + re.sub(r"\s*\n\s*", " ", im.cap.strip()))
    if im.size and im.size != "auto":
        rows.append("版面：" + IMG_SIZE_INI.get(im.size, "內文寬"))
    return ("\r\n".join(rows) + "\r\n") if rows else ""


def parse_page_ini(text: str) -> Dict[str, str]:
    """繪本頁面的 .ini：第一行＝替代文字（可含該頁文字）；「目錄：」＝目錄標題。"""
    out = {"alt": "", "toc": ""}
    got = False
    for raw in (text or "").lstrip("\ufeff").splitlines():
        t = raw.strip()
        if not t:
            continue
        m = re.match(r"^目錄[：:]\s*(.*)$", t)
        if m:
            out["toc"] = m.group(1).strip()
        elif not got:
            out["alt"] = t
            got = True
    return out


def page_ini_text(pg: PageItem) -> str:
    rows: List[str] = []
    if (pg.alt or "").strip():
        rows.append(re.sub(r"\s*\n\s*", " ", pg.alt.strip()))
    if (pg.toc or "").strip():
        rows.append("目錄：" + pg.toc.strip())
    return ("\r\n".join(rows) + "\r\n") if rows else ""


def group_chapter_images(stem: str, images: Dict[str, AssetItem], inis: Dict[str, str]) -> List[ChapterImage]:
    """從資料夾／zip 的圖片與 .ini 組出一章的插圖：「章名.png」＝圖1；「章名.圖N.png」＝圖N（同號時以 .圖N 為準）。"""
    found: Dict[int, Tuple[AssetItem, str]] = {}
    if stem in images:
        found[1] = (images[stem], inis.get(stem, ""))
    for key, item in images.items():
        m = IMG_N_RE.match(key)
        if m and m.group("base") == stem:
            found[int(m.group("n"))] = (item, inis.get(key, ""))
    out: List[ChapterImage] = []
    for n in sorted(found):
        item, ini_txt = found[n]
        info = parse_image_ini(ini_txt)
        out.append(ChapterImage(n=n, name=item.name, data=item.data, alt=info["alt"], cap=info["cap"], size=info["size"]))
    return out


def collect_pages(images: Dict[str, AssetItem], inis: Dict[str, str]) -> List[PageItem]:
    """從圖片（頁_001.png …）與 .ini 組出繪本頁面，依頁號排序。"""
    keyed = sorted((int(m.group(1)), k) for k in images for m in [PAGE_STEM_RE.match(k)] if m)
    pages: List[PageItem] = []
    for _n, k in keyed:
        info = parse_page_ini(inis.get(k, ""))
        pages.append(PageItem(name=images[k].name, data=images[k].data, alt=info["alt"], toc=info["toc"]))
    return pages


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
        elif attr in BOOL_ATTRS:
            setattr(meta, attr, val.strip().lower() in ("1", "true", "yes", "是"))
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
    if m.bg_fit == "cover":
        rows.append(("底圖填滿", "cover"))
    if m.picture_book:
        rows += [
            ("繪本", "1"),
            ("頁面尺寸", m.pb_size or "auto"),
            ("翻頁方向", m.pb_dir or "ltr"),
            ("填滿方式", m.pb_fit or "contain"),
            ("背景色", m.pb_bg or "#ffffff"),
            ("附版權頁", "1" if m.pb_copy else "0"),
        ]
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


def is_picture_book_epub(raw: bytes) -> bool:
    """是不是本工具（或其他）輸出的固定版式繪本 EPUB（OPF 有 rendition:layout＝pre-paginated）。"""
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as zf:
            cx = decode_text(zf.read("META-INF/container.xml"))
            m_op = re.search(r'full-path="([^"]+)"', cx)
            if not m_op:
                return False
            opf_txt = decode_text(zf.read(m_op.group(1)))
        return bool(re.search(r'rendition:layout[^>]*>\s*pre-paginated', opf_txt))
    except Exception:
        return False


def import_picture_book_epub(raw: bytes, state: ProjectState) -> int:
    """把固定版式繪本 EPUB 還原成頁面（每個 spine 頁取其圖片與替代文字）。回傳頁數；同時設定繪本模式與封面。"""
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        names = set(zf.namelist())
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
            manifest[item.attrib.get("id", "")] = {"href": full, "mt": item.attrib.get("media-type", ""), "pr": item.attrib.get("properties", "")}
        # 目錄標題（nav）：href → 標題
        toc: Dict[str, str] = {}
        for it in manifest.values():
            if "nav" in it["pr"].split() and it["href"] in names:
                nav = ET.fromstring(zf.read(it["href"]))
                for a in nav.iter():
                    if a.tag.split("}")[-1].lower() == "a" and a.attrib.get("href"):
                        toc[posixpath.basename(a.attrib["href"])] = "".join(a.itertext()).strip()
        pages: List[PageItem] = []
        for ir in opf.findall(".//{*}itemref"):
            it = manifest.get(ir.attrib.get("idref", ""))
            if not it or it["href"] not in names or "html" not in it["mt"]:
                continue
            bn = posixpath.basename(it["href"])
            if not re.match(r"^page_\d+\.xhtml$", bn):
                continue  # 封面、版權頁、導覽不當成頁面
            doc = ET.fromstring(zf.read(it["href"]))
            im = next((x for x in doc.iter() if x.tag.split("}")[-1].lower() == "img"), None)
            if im is None or not im.attrib.get("src"):
                continue
            img_path = posixpath.normpath(posixpath.join(posixpath.dirname(it["href"]), im.attrib["src"]))
            if img_path not in names:
                continue
            t = toc.get(bn, "")
            pages.append(PageItem(name=posixpath.basename(img_path), data=zf.read(img_path), alt=im.attrib.get("alt", "").strip(), toc="" if t == "開始閱讀" else t))
        for it in manifest.values():
            if "cover-image" in it["pr"] and it["href"] in names:
                state.assets["cover"] = AssetItem(posixpath.basename(it["href"]), zf.read(it["href"]))
        def _g(tag: str) -> str:
            el = opf.find(f".//{{*}}{tag}")
            return (el.text or "").strip() if el is not None else ""
        m = state.meta
        for attr, tag in (("title", "title"), ("author", "creator"), ("publisher", "publisher"), ("language", "language")):
            if _g(tag):
                setattr(m, attr, _g(tag))
        if _g("date"):
            m.pub_date = _g("date")[:7]
        if _g("description"):
            m.summary = _g("description")
        opf_txt = ET.tostring(opf, encoding="unicode")
        m.picture_book = True
        m.pb_dir = "rtl" if 'page-progression-direction="rtl"' in opf_txt else "ltr"
        res = re.search(r'original-resolution"[^>]*content="(\d+x\d+)"', opf_txt) or re.search(r'content="(\d+x\d+)"[^>]*original-resolution', opf_txt)
        m.pb_size = res.group(1) if res else "auto"
        m.pb_copy = any(posixpath.basename(it["href"]) == "copyright.xhtml" for it in manifest.values())
        state.pages = pages
        return len(pages)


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
            figs: List[Tuple[ET.Element, ET.Element]] = []  # (img 元素, 外框元素)
            for el in doc.iter():
                tag = el.tag.split("}")[-1].lower()
                cls = el.attrib.get("class", "")
                if tag == "figure" or (tag == "div" and "illustration" in cls.split()):
                    im_el = next((x for x in el.iter() if x.tag.split("}")[-1].lower() == "img"), None)
                    if im_el is not None:
                        figs.append((im_el, el))
                        lines.append(f"[[圖{len(figs)}]]")
                elif tag == "p":
                    if "scene-break" in cls:
                        if lines and lines[-1] != "":
                            lines.append("")
                    else:
                        t = _node_inline(el).replace("︙", "……").replace("︱︱", "——").replace("︱", "—").strip()
                        if t:
                            lines.append(t)
            while lines and re.fullmatch(r"\[\[圖\d+\]\]", lines[-1]):
                lines.pop()  # 結尾的圖本來就會放章末，不留標記
            ch = Chapter(title=ctitle, body="\n".join(lines).strip(), kind=kind_of(ctitle))
            if not figs:  # 第三方 EPUB：沿用舊行為，取第一張圖
                im0 = doc.find(".//{*}img")
                if im0 is not None and im0.attrib.get("src"):
                    figs.append((im0, None))  # type: ignore[arg-type]
            for n, (im_el, box) in enumerate(figs, 1):
                src_attr = im_el.attrib.get("src", "")
                if not src_attr:
                    continue
                img_path = posixpath.normpath(posixpath.join(posixpath.dirname(it["href"]), src_attr))
                if img_path not in names:
                    continue
                alt = im_el.attrib.get("alt", "")
                if alt.startswith(ctitle):
                    alt = alt[len(ctitle) :]
                cap = ""
                size = "auto"
                if box is not None:
                    cap_el = next((x for x in box.iter() if "caption" in x.attrib.get("class", "").split() or x.tag.split("}")[-1].lower() == "figcaption"), None)
                    cap = "".join(cap_el.itertext()).strip() if cap_el is not None else ""
                    classes = box.attrib.get("class", "").split()
                    size = next((c for c in ("sm", "md", "full") if c in classes), "auto")
                ch.imgs.append(ChapterImage(n=n, name=posixpath.basename(img_path), data=zf.read(img_path), alt=alt.strip(), cap=cap, size=size))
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
