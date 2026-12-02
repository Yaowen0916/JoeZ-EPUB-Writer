from __future__ import annotations
import posixpath
import re
import shutil
import subprocess
from typing import List, Tuple
import xml.etree.ElementTree as ET

from .epub_builder import BuiltEpub, build_epub, used_chars
from .models import ProjectState


def isbn_valid(code: str) -> bool:
    if len(code) == 13:
        total = sum(int(ch) * (3 if i % 2 else 1) for i, ch in enumerate(code))
        return total % 10 == 0
    if len(code) == 10:
        if "X" in code[:-1]:
            return False
        total = sum((10 if ch == "X" else int(ch)) * (10 - i) for i, ch in enumerate(code))
        return total % 11 == 0
    return False


def check_epub_spec(built: BuiltEpub) -> List[Tuple[str, str]]:
    issues: List[Tuple[str, str]] = []
    names = {n for n, _ in built.files}
    if built.files[0][0] != "mimetype" or built.files[0][1] != b"application/epub+zip":
        issues.append(("er", "mimetype 必須是第一個檔案，內容為 application/epub+zip"))

    opf = ET.fromstring(built.file_map["OEBPS/content.opf"])
    items = opf.findall(".//{*}item")
    ids = [it.attrib.get("id", "") for it in items]
    if len(set(ids)) != len(ids):
        issues.append(("er", "manifest 有重複的 id"))

    href_set = {"OEBPS/" + it.attrib.get("href", "") for it in items}
    for it in items:
        h = it.attrib.get("href", "")
        if "OEBPS/" + h not in names:
            issues.append(("er", f"manifest 指向不存在的檔案：{h}"))
    for n in names:
        if n.startswith("OEBPS/") and n != "OEBPS/content.opf" and n not in href_set:
            issues.append(("er", f"檔案沒有列入 manifest：{n}"))

    id_set = set(ids)
    for ir in opf.findall(".//{*}itemref"):
        ref = ir.attrib.get("idref", "")
        if ref not in id_set:
            issues.append(("er", f"spine 引用不存在的項目：{ref}"))

    if not any(re.search(r"(^|\s)nav(\s|$)", it.attrib.get("properties", "")) for it in items):
        issues.append(("er", "缺少 nav 導覽文件"))

    for tag in ("identifier", "title", "language"):
        el = opf.find(f".//{{http://purl.org/dc/elements/1.1/}}{tag}")
        if el is None or not (el.text or "").strip():
            issues.append(("er", f"書目缺少 dc:{tag}"))

    for name, raw in built.files:
        if not name.endswith((".xhtml", ".css")):
            continue
        base_dir = posixpath.dirname(name)
        txt = raw.decode("utf-8", errors="ignore")
        refs: List[str] = []
        if name.endswith(".css"):
            refs.extend(re.findall(r"url\('([^']+)'\)", txt))
        else:
            refs.extend(re.findall(r'(?:src|href)="([^"]+)"', txt))
        for u in refs:
            if re.match(r"^(#|data:|[a-z][a-z0-9+.-]*:)", u, re.I):
                continue
            target = posixpath.normpath(posixpath.join(base_dir, u.split("#")[0]))
            if target not in names:
                issues.append(("er", f"{name.replace('OEBPS/', '')} 引用了不存在的檔案：{u}"))
    return issues


def run_full_check(state: ProjectState) -> Tuple[List[Tuple[str, str]], int]:
    results: List[Tuple[str, str]] = []
    m = state.meta
    if not m.title.strip():
        results.append(("er", "尚未填寫書名"))
    else:
        results.append(("ok", f"書名：{m.title}"))

    ci = re.sub(r"[^0-9X]", "", (m.isbn or "").upper())
    if not ci:
        results.append(("wn", "ISBN 尚未填寫（版權頁會顯示「待取得ISBN後補上」）"))
    elif len(ci) not in (10, 13):
        results.append(("er", "ISBN 位數不正確（應為 10 或 13 碼）"))
    elif not isbn_valid(ci):
        results.append(("er", f"ISBN 檢查碼不正確，請核對最後一碼（{m.isbn}）"))
    else:
        results.append(("ok", "ISBN 位數與檢查碼正確"))
        if len(ci) == 13 and not ci.startswith(("978", "979")):
            results.append(("wn", "13 碼 ISBN 通常以 978 或 979 開頭，請再確認"))

    if "cover" not in state.assets:
        results.append(("wn", "沒有封面圖"))
    if not (m.summary or "").strip():
        results.append(("wn", "沒有故事簡介"))
    if "fontR" not in state.assets and "fontB" not in state.assets:
        results.append(("wn", "沒有內嵌字型，將使用閱讀器預設字型"))

    for idx, ch in enumerate(state.chapters, 1):
        if not (ch.body or "").strip():
            results.append(("wn", f"第 {idx} 章「{ch.title}」沒有內容"))
        if not (ch.title or "").strip():
            results.append(("wn", f"第 {idx} 章沒有標題"))
        if ch.img and not (ch.alt or "").strip():
            results.append(("wn", f"「{ch.title}」的插圖沒有替代文字，將視為裝飾圖"))

    titles = [c.title for c in state.chapters]
    if len(set(titles)) < len(titles):
        results.append(("wn", "有重複的章節標題"))

    for mode in ("hor", "ver"):
        tag = "直版" if mode == "ver" else "橫版"
        built = build_epub(state, mode)
        for w in built.warnings:
            results.append(("wn", f"[{tag}] {w}"))
        bad = 0
        for name, raw in built.files:
            if name.endswith((".xhtml", ".opf", ".ncx")):
                try:
                    ET.fromstring(raw)
                except ET.ParseError as exc:
                    bad += 1
                    results.append(("er", f"[{tag}] {name} 不是合法 XML：{exc}"))
        if bad == 0:
            results.append(("ok", f"{tag}：所有 XHTML / OPF / NCX 結構檢查通過"))
        for level, msg in check_epub_spec(built):
            results.append((level, f"[{tag}] {msg}"))

    return results, len(used_chars(state))


def run_epubcheck_cli(epub_path: str, jar_path: str = "epubcheck.jar") -> str:
    if not shutil.which("java"):
        return "找不到 java 指令，請先安裝 Java 11 以上版本。"
    proc = subprocess.run(
        ["java", "-jar", jar_path, epub_path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return (proc.stdout + "\n" + proc.stderr).strip()
