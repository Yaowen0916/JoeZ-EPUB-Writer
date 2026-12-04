"""字庫掃描：從資料夾內的 EPUB / TXT / DOCX 取出用字，用來合併多本書的字型字庫。

取代原本「EPUB → DOCX → TXT → chars.txt」的多步驟流程：直接讀原檔，不產生中間檔。
只用標準庫（zipfile、xml.etree、re、html）。
"""
from __future__ import annotations

from dataclasses import dataclass, field
import html
import os
import re
import xml.etree.ElementTree as ET
import zipfile
from typing import Callable, Dict, List, Optional, Tuple

try:
    from .layout import DIR_BOOKS
except ImportError:  # 平面資料夾執行時
    from layout import DIR_BOOKS  # type: ignore

SOURCE_EXTS = (".epub", ".txt", ".docx", ".zip")  # .zip＝原稿資料夾包（章節 txt）
# 這些 txt 不是書稿（說明文件…），不納入字庫
_SKIP_STEM = re.compile(r"^(_chars_tmp|requirements|readme.*|licen[sc]e.*|notice.*|copying.*|changelog.*)$", re.I)
# 其他書匯出的字元表（chars.txt＝全書用字、chars_title.txt＝標題用字）：只有放在 books/ 才納入；
# 放在根目錄的 chars*.txt 多半是本書自己的輸出，不納入，避免循環
_CHARS_STEM = re.compile(r"^chars", re.I)
# 原稿 zip 內不是章節的 txt
_ZIP_SKIP_STEM = re.compile(r"^(metadata|index|author|isbn|version|chars.*|readme.*)$", re.I)
_HEAD_RE = re.compile(r"<(h[1-6])\b[^>]*>(.*?)</\1>", re.S | re.I)
_W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


@dataclass
class CorpusFile:
    name: str
    kind: str
    chars: int = 0          # 該檔的不重複字元數
    error: str = ""


@dataclass
class Corpus:
    folder: str
    files: List[CorpusFile] = field(default_factory=list)
    chars: str = ""         # 全部來源的用字（去重、排序）
    title_chars: str = ""   # 全部來源的標題用字（EPUB 的 h1~h6、DOCX 的標題樣式；TXT 沒有標題資訊）

    @property
    def ok_files(self) -> List[CorpusFile]:
        return [f for f in self.files if not f.error]


def list_sources(folders) -> List[str]:
    """可納入字庫的檔案路徑（不含子資料夾）。folders 可以是單一路徑或依優先順序排列的多個路徑；同檔名以先出現的為準。"""
    if isinstance(folders, str):
        folders = [folders]
    out: List[str] = []
    seen = set()
    for folder in folders:
        if not folder or not os.path.isdir(folder):
            continue
        for name in sorted(os.listdir(folder)):
            stem, ext = os.path.splitext(name)
            full = os.path.join(folder, name)
            if name in seen or not os.path.isfile(full) or name.startswith(("~$", ".")):
                continue
            if ext.lower() not in SOURCE_EXTS:
                continue
            if ext.lower() == ".txt":
                if _SKIP_STEM.match(stem):
                    continue
                if _CHARS_STEM.match(stem) and os.path.basename(os.path.normpath(folder)) != DIR_BOOKS:
                    continue
            seen.add(name)
            out.append(full)
    return out


def _plain(fragment: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", fragment))


def _read_epub(path: str) -> Tuple[str, str]:
    body: List[str] = []
    heads: List[str] = []
    with zipfile.ZipFile(path) as zf:
        for n in zf.namelist():
            if not n.lower().endswith((".xhtml", ".html", ".htm")):
                continue
            doc = zf.read(n).decode("utf-8", errors="ignore")
            body.append(_plain(doc))
            heads.extend(_plain(m.group(2)) for m in _HEAD_RE.finditer(doc))
    return "".join(body), "".join(heads)


def _decode_text(raw: bytes) -> str:
    for enc in ("utf-8-sig", "cp950", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def _read_txt(path: str) -> Tuple[str, str]:
    with open(path, "rb") as fh:
        text = _decode_text(fh.read())
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    if _CHARS_STEM.match(stem):  # 字元表：chars_title* 只含標題用字，其餘為內文用字
        return text, (text if stem.startswith("chars_title") else "")
    return re.sub(r"<[^>]+>", "", text), ""


def _clean_stem_title(stem: str) -> str:
    """原稿檔名 → 章名（去掉開頭的編號與【序】等前綴）。"""
    t = re.sub(r"^\d+[._\-、\s]+", "", stem).strip()
    return re.sub(r"^【(序|番外|後記)】", "", t) or stem


def _read_zip(path: str) -> Tuple[str, str]:
    body: List[str] = []
    heads: List[str] = []
    with zipfile.ZipFile(path) as zf:
        for info in zf.infolist():
            base = os.path.basename(info.filename)
            stem, ext = os.path.splitext(base)
            if info.is_dir() or not base or base.startswith(".") or info.filename.startswith("__MACOSX/"):
                continue
            if ext.lower() not in (".txt", ".html", ".htm") or _ZIP_SKIP_STEM.match(stem):
                continue
            text = _decode_text(zf.read(info.filename))
            body.append(re.sub(r"<[^>]+>", "", text))
            heads.append(_clean_stem_title(stem))  # 原稿包的章名就在檔名裡
    return "".join(body), "".join(heads)


def _read_docx(path: str) -> Tuple[str, str]:
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("word/document.xml"))
    body: List[str] = []
    heads: List[str] = []
    for p in root.iter(f"{_W_NS}p"):
        text = "".join(t.text or "" for t in p.iter(f"{_W_NS}t"))
        if not text:
            continue
        body.append(text)
        st = p.find(f"{_W_NS}pPr/{_W_NS}pStyle")
        style = st.get(f"{_W_NS}val", "") if st is not None else ""
        if re.match(r"^(heading|title|標題)", style, re.I):
            heads.append(text)
    return "\n".join(body), "".join(heads)


_READERS: Dict[str, Callable[[str], Tuple[str, str]]] = {".epub": _read_epub, ".txt": _read_txt, ".docx": _read_docx, ".zip": _read_zip}


def _clean(chars: set) -> str:
    return "".join(sorted(c for c in chars if ord(c) >= 32 and not c.isspace()))


def scan_corpus(folder, skip_names: Tuple[str, ...] = (), progress: Optional[Callable[[str], None]] = None) -> Corpus:
    """讀取資料夾內所有來源檔，合併用字。skip_names：要略過的檔名（例如本書自己先前輸出的檔）。"""
    result = Corpus(folder=folder if isinstance(folder, str) else ";".join(folder))
    body: set = set()
    heads: set = set()
    skip = {n.lower() for n in skip_names}
    for path in list_sources(folder):
        name = os.path.basename(path)
        if name.lower() in skip:
            continue
        ext = os.path.splitext(name)[1].lower()
        if progress:
            progress(f"讀取字庫來源：{name}")
        try:
            text, head = _READERS[ext](path)
        except Exception as exc:  # noqa: BLE001  壞檔不影響其他來源
            result.files.append(CorpusFile(name, ext[1:], 0, str(exc)))
            continue
        chars = {c for c in text if not c.isspace()}
        body.update(chars)
        heads.update(c for c in head if not c.isspace())
        result.files.append(CorpusFile(name, ext[1:], len(chars)))
    result.chars = _clean(body)
    result.title_chars = _clean(heads)
    return result
