from __future__ import annotations
import os
import posixpath
import re
import shutil
import subprocess
import sys
from typing import List, Tuple
import xml.etree.ElementTree as ET

try:
    from .epub_builder import BuiltEpub, build_epub, used_chars
    from .models import ProjectState
except ImportError:  # 單檔 / 平面資料夾執行時
    from epub_builder import BuiltEpub, build_epub, used_chars
    from models import ProjectState


def isbn_valid(code: str) -> bool:
    if len(code) == 13:
        if not code.isdigit():
            return False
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


def find_epubcheck_jar(saved: str = "") -> str:
    """依序尋找 epubcheck.jar：已儲存路徑 → 程式資料夾 → 目前工作目錄 → 常見下載位置。"""
    here = os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0] else __file__))
    cands = [saved, os.path.join(here, "epubcheck.jar"), os.path.join(os.getcwd(), "epubcheck.jar")]
    home = os.path.expanduser("~")
    for sub in ("Downloads", "Desktop", "Documents", "."):
        base = os.path.join(home, sub)
        cands.append(os.path.join(base, "epubcheck.jar"))
        if os.path.isdir(base):
            try:
                for d in sorted(os.listdir(base), reverse=True):
                    if d.lower().startswith("epubcheck"):
                        cands.append(os.path.join(base, d, "epubcheck.jar"))
            except OSError:
                pass
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return ""


def run_epubcheck_cli(epub_path: str, jar_path: str = "epubcheck.jar") -> str:
    if not shutil.which("java"):
        return "找不到 java 指令，請先安裝 Java 11 以上版本。"
    if not os.path.isfile(jar_path):
        return f"找不到 epubcheck.jar：{jar_path}"
    flags = 0x08000000 if sys.platform == "win32" else 0  # CREATE_NO_WINDOW，避免 --noconsole 打包後跳出黑視窗
    proc = subprocess.run(
        ["java", "-jar", jar_path, epub_path],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        creationflags=flags,
    )
    return (proc.stdout + "\n" + proc.stderr).strip()


def summarize_epubcheck(output: str) -> str:
    """從 EPUBCheck 輸出擷取一行結論。"""
    m = re.search(r"Messages:\s*(\d+) fatals? / (\d+) errors? / (\d+) warnings?", output)
    if not m:
        return "無法解析 EPUBCheck 輸出，請檢視完整訊息"
    fatal, err, warn = (int(x) for x in m.groups())
    if fatal == 0 and err == 0 and warn == 0:
        return "✔ 0 errors / 0 warnings，可以上架"
    tag = "✖" if fatal or err else "⚠"
    return f"{tag} {fatal} fatals / {err} errors / {warn} warnings"


def app_dir() -> str:
    """程式所在資料夾（打包成 exe 時是 exe 所在位置）。"""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(sys.argv[0] if sys.argv and sys.argv[0] else __file__))


def find_local_epubcheck(folder: str = "") -> str:
    """找 epubcheck.jar。搜尋順序：工作資料夾的 tools/ → 工作資料夾本身 → 程式資料夾 → 目前工作目錄；
    每個位置都會看 epubcheck.jar 本身，以及其下名稱以 epubcheck 開頭的子資料夾（解壓縮出來的 epubcheck-5.x.x）。
    找不到回傳空字串。"""
    bases: List[str] = []
    if folder:
        bases += [os.path.join(folder, "tools"), folder]
    bases += [os.path.join(app_dir(), "tools"), app_dir(), os.getcwd()]
    seen: List[str] = []
    for base in bases:
        if base in seen or not os.path.isdir(base):
            continue
        seen.append(base)
        direct = os.path.join(base, "epubcheck.jar")
        if os.path.isfile(direct):
            return direct
        try:
            for d in sorted(os.listdir(base), reverse=True):
                cand = os.path.join(base, d, "epubcheck.jar")
                if d.lower().startswith("epubcheck") and os.path.isfile(cand):
                    return cand
        except OSError:
            pass
    return ""
